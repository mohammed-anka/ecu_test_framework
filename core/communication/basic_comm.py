"""Common interfaces for transport implementations."""

from __future__ import annotations

from abc import ABC, abstractmethod


class BasicCommunication(ABC):
    """Small lifecycle interface shared by communication adapters."""

    @abstractmethod
    def connect(self) -> None:
        """Open the transport."""

    @abstractmethod
    def disconnect(self) -> None:
        """Close the transport and release resources."""

