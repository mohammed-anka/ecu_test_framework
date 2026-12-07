"""Small synchronous DoIP client for sending UDS requests over TCP.

This module implements the DoIP generic header, routing activation, diagnostic
message framing, and response address checks using only Python's standard
library. It does not perform vehicle discovery or provide TLS by default.
"""

from __future__ import annotations

import socket
import struct
from typing import Final


class DoIPProtocolError(RuntimeError):
    """Raised when a DoIP peer sends an invalid or unsuccessful response."""


class DoipClientSender:
    """Send UDS messages to a DoIP entity over a TCP connection.

    Args:
        host: DoIP entity IP address or hostname.
        target_address: Logical address of the ECU receiving diagnostics.
        source_address: Logical address assigned to this diagnostic tester.
        port: DoIP TCP data port (normally 13400).
        activation_type: Routing activation type (normally 0x00).
        protocol_version: DoIP protocol version byte (0x02 by default).
        timeout: Socket timeout in seconds.
        max_payload_length: Maximum accepted incoming payload size.

    ``connect()`` opens TCP and completes routing activation. Call
    ``send_uds_message()`` and ``receive_response()`` while connected, then
    ``disconnect()`` (or use this class as a context manager).
    """

    _HEADER: Final[struct.Struct] = struct.Struct("!BBHI")
    _ROUTING_ACTIVATION_REQUEST: Final[int] = 0x0005
    _ROUTING_ACTIVATION_RESPONSE: Final[int] = 0x0006
    _DIAGNOSTIC_MESSAGE: Final[int] = 0x8001
    _DIAGNOSTIC_POSITIVE_ACK: Final[int] = 0x8002
    _DIAGNOSTIC_NEGATIVE_ACK: Final[int] = 0x8003
    _ROUTING_ACTIVATION_SUCCESS: Final[int] = 0x10

    def __init__(
        self,
        host: str,
        target_address: int,
        source_address: int,
        port: int = 13400,
        activation_type: int = 0x00,
        protocol_version: int = 0x02,
        timeout: float = 5.0,
        max_payload_length: int = 1_048_576,
    ) -> None:
        self.host = host
        self.target_address = self._validate_address(target_address, "target_address")
        self.source_address = self._validate_address(source_address, "source_address")
        if not 1 <= port <= 65535:
            raise ValueError("port must be in [1, 65535]")
        if not 0 <= activation_type <= 0xFF:
            raise ValueError("activation_type must fit in one byte")
        if not 0 <= protocol_version <= 0xFF:
            raise ValueError("protocol_version must fit in one byte")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        if not 0 <= max_payload_length <= 0xFFFFFFFF:
            raise ValueError("max_payload_length must fit in the DoIP 4-byte length field")

        self.port = port
        self.activation_type = activation_type
        self.protocol_version = protocol_version
        self.timeout = timeout
        self.max_payload_length = max_payload_length
        self._socket: socket.socket | None = None
        self._routing_active = False
        self._next_diagnostic_ack: tuple[int, bytes] | None = None

    @staticmethod
    def _validate_address(value: int, name: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 0xFFFF:
            raise ValueError(f"{name} must be a 16-bit logical address")
        return value

    @property
    def connected(self) -> bool:
        """Whether the TCP socket is currently open."""
        return self._socket is not None

    @property
    def routing_active(self) -> bool:
        """Whether routing activation completed successfully."""
        return self._routing_active

    def connect(self) -> None:
        """Open the TCP connection and perform routing activation."""
        if self._socket is not None:
            raise RuntimeError("already connected")

        connection = socket.create_connection((self.host, self.port), timeout=self.timeout)
        connection.settimeout(self.timeout)
        self._socket = connection
        try:
            self.routing_activation()
        except Exception:
            self.disconnect()
            raise

    def routing_activation(self) -> bytes:
        """Request diagnostic routing and return the complete response payload.

        The base request uses the 7-byte form: tester logical address,
        activation type, and four reserved zero bytes. A successful response
        has response code ``0x10``.
        """
        connection = self._require_socket()
        if self._routing_active:
            raise RuntimeError("routing is already active")

        request = struct.pack("!HB4s", self.source_address, self.activation_type, b"\x00" * 4)
        connection.sendall(self.build_payload(self._ROUTING_ACTIVATION_REQUEST, request))
        payload_type, payload = self._receive_doip_payload()
        if payload_type != self._ROUTING_ACTIVATION_RESPONSE:
            raise DoIPProtocolError(
                f"expected routing activation response 0x0006, got 0x{payload_type:04X}"
            )
        if len(payload) < 5:
            raise DoIPProtocolError("routing activation response payload is shorter than 5 bytes")

        tester_address, entity_address, response_code = struct.unpack("!HHB", payload[:5])
        if tester_address != self.source_address:
            raise DoIPProtocolError(
                f"routing response tester address 0x{tester_address:04X} does not match "
                f"0x{self.source_address:04X}"
            )
        if response_code != self._ROUTING_ACTIVATION_SUCCESS:
            raise DoIPProtocolError(
                f"routing activation rejected with response code 0x{response_code:02X} "
                f"(DoIP entity 0x{entity_address:04X})"
            )
        self._routing_active = True
        return payload

    def build_payload(self, payload_type: int, payload: bytes) -> bytes:
        """Build a complete DoIP message (8-byte generic header + payload)."""
        if not 0 <= payload_type <= 0xFFFF:
            raise ValueError("payload_type must fit in two bytes")
        if not isinstance(payload, bytes):
            raise TypeError("payload must be bytes")
        if len(payload) > 0xFFFFFFFF:
            raise ValueError("payload is too large for the DoIP header")
        inverse_version = self.protocol_version ^ 0xFF
        return self._HEADER.pack(
            self.protocol_version,
            inverse_version,
            payload_type,
            len(payload),
        ) + payload

    def send_uds_message(self, uds_message: bytes) -> None:
        """Send one UDS request, wrapped as a DoIP diagnostic message.

        The DoIP diagnostic payload is tester logical address, ECU logical
        address, then the raw UDS request bytes.
        """
        connection = self._require_socket()
        if not self._routing_active:
            raise RuntimeError("routing is not active; call connect() first")
        if not isinstance(uds_message, bytes) or not uds_message:
            raise ValueError("uds_message must be non-empty bytes")

        diagnostic_payload = struct.pack("!HH", self.source_address, self.target_address) + uds_message
        connection.sendall(self.build_payload(self._DIAGNOSTIC_MESSAGE, diagnostic_payload))
        self._next_diagnostic_ack = None

    def receive_response(self) -> bytes:
        """Receive the next UDS response and return its raw UDS bytes.

        A DoIP diagnostic positive acknowledgement is consumed and checked
        before waiting for the actual UDS response. A negative acknowledgement
        raises :class:`DoIPProtocolError`.
        """
        self._require_socket()
        if not self._routing_active:
            raise RuntimeError("routing is not active; call connect() first")

        while True:
            payload_type, payload = self._receive_doip_payload()
            if payload_type in (self._DIAGNOSTIC_POSITIVE_ACK, self._DIAGNOSTIC_NEGATIVE_ACK):
                if len(payload) < 5:
                    raise DoIPProtocolError("diagnostic acknowledgement payload is shorter than 5 bytes")
                source, target = struct.unpack("!HH", payload[:4])
                if source != self.target_address or target != self.source_address:
                    raise DoIPProtocolError(
                        f"diagnostic acknowledgement addresses are 0x{source:04X}->0x{target:04X}, "
                        f"expected 0x{self.target_address:04X}->0x{self.source_address:04X}"
                    )
                self._next_diagnostic_ack = (payload_type, payload[4:])
                if payload_type == self._DIAGNOSTIC_NEGATIVE_ACK:
                    ack_code = payload[4]
                    raise DoIPProtocolError(f"DoIP diagnostic message rejected (NACK 0x{ack_code:02X})")
                continue

            if payload_type != self._DIAGNOSTIC_MESSAGE:
                raise DoIPProtocolError(f"unexpected DoIP payload type 0x{payload_type:04X}")
            if len(payload) < 5:
                raise DoIPProtocolError("diagnostic message payload is shorter than 5 bytes")

            source, target = struct.unpack("!HH", payload[:4])
            if source != self.target_address or target != self.source_address:
                raise DoIPProtocolError(
                    f"diagnostic response addresses are 0x{source:04X}->0x{target:04X}, "
                    f"expected 0x{self.target_address:04X}->0x{self.source_address:04X}"
                )
            return payload[4:]

    def recieve_response(self) -> bytes:
        """Compatibility spelling for :meth:`receive_response`."""
        return self.receive_response()

    def disconnect(self) -> None:
        """Close the TCP socket and clear routing state."""
        connection, self._socket = self._socket, None
        self._routing_active = False
        self._next_diagnostic_ack = None
        if connection is not None:
            try:
                connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            connection.close()

    def _require_socket(self) -> socket.socket:
        if self._socket is None:
            raise RuntimeError("not connected; call connect() first")
        return self._socket

    def _receive_doip_payload(self) -> tuple[int, bytes]:
        connection = self._require_socket()
        header = self._recv_exact(self._HEADER.size)
        version, inverse_version, payload_type, payload_length = self._HEADER.unpack(header)
        if version != self.protocol_version or inverse_version != (version ^ 0xFF):
            raise DoIPProtocolError(
                f"invalid DoIP protocol version bytes 0x{version:02X}/0x{inverse_version:02X}"
            )
        if payload_length > self.max_payload_length:
            raise DoIPProtocolError(
                f"incoming DoIP payload length {payload_length} exceeds configured limit "
                f"{self.max_payload_length}"
            )
        return payload_type, self._recv_exact(payload_length)

    def _recv_exact(self, length: int) -> bytes:
        connection = self._require_socket()
        chunks = bytearray()
        while len(chunks) < length:
            block = connection.recv(length - len(chunks))
            if not block:
                raise ConnectionError("DoIP peer closed the connection")
            chunks.extend(block)
        return bytes(chunks)

    def __enter__(self) -> "DoipClientSender":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.disconnect()
