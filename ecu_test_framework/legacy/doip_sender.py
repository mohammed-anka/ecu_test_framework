import argparse
import ast
from doipclient import DoIPClient
from doipclient.messages import RoutingActivationRequest


def parse_hex_list(raw: str) -> bytes:
    """Parse a string like '[0x11, 0x01]' or '11 01' into bytes."""
    cleaned = raw.strip()
    try:
        parsed = ast.literal_eval(cleaned)
        if isinstance(parsed, (list, tuple)):
            return bytes(int(x) & 0xFF for x in parsed)
    except (ValueError, SyntaxError):
        pass

    tokens = cleaned.replace(",", " ").split()
    return bytes(int(tok, 16) & 0xFF for tok in tokens)


def parse_hex_addr(raw: str) -> int:
    """Parse hex strings like '0x0E80' or '0E80' into an integer."""
    return int(raw.strip(), 16)


def send_diagnostic_message(
    doip_ip: str,
    uds_payload: bytes,
    port: int = 13400,
    ecu_logical_address: int = 0x0E80,
    client_logical_address: int = 0x0E00,
    timeout: float = 3.0,
) -> bytes:
    client = DoIPClient(
        ecu_ip_address=doip_ip,
        ecu_logical_address=ecu_logical_address,
        tcp_port=port,
        udp_port=port,
        activation_type=RoutingActivationRequest.ActivationType.Default,
        client_logical_address=client_logical_address,
    )
    try:
        response = client.send_diagnostic(uds_payload, timeout=timeout)
        return bytes(response) if response is not None else b""
    finally:
        client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Send a DoIP diagnostic message using doipclient.")
    parser.add_argument("--ip", required=True, help="Target DoIP IP address (e.g., 127.0.0.1 or WSL IP)")
    parser.add_argument("--port", type=int, default=13400, help="DoIP TCP/UDP port (default: 13400)")
    parser.add_argument(
        "--msg",
        required=True,
        help="Diagnostic payload as a hex list, e.g. '[0x11, 0x01]' or '11 01'",
    )
    parser.add_argument(
        "--ecu-addr",
        type=parse_hex_addr,
        default=0x0E80,
        help="Target ECU logical address in hex (default: 0x0E80)",
    )
    parser.add_argument(
        "--client-addr",
        type=parse_hex_addr,
        default=0x0E00,
        help="Client logical address in hex (default: 0x0E00)",
    )
    parser.add_argument("--timeout", type=float, default=13.0, help="Response timeout in seconds (default: 3.0)")

    args = parser.parse_args()
    uds_bytes = parse_hex_list(args.msg)

    print(f"Sending to {args.ip}:{args.port} (ECU=0x{args.ecu_addr:04X}, SA=0x{args.client_addr:04X})")
    print(f"TX UDS: {[hex(b) for b in uds_bytes]} | hex={uds_bytes.hex()}")

    resp_bytes = send_diagnostic_message(
        doip_ip=args.ip,
        uds_payload=uds_bytes,
        port=args.port,
        ecu_logical_address=args.ecu_addr,
        client_logical_address=args.client_addr,
        timeout=args.timeout,
    )

    print(f"RX UDS: {[hex(b) for b in resp_bytes]} | hex={resp_bytes.hex()}")


if __name__ == "__main__":
    main()
