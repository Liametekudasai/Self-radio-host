"""
This module defines the CameraDevice data class.
"""

from dataclasses import dataclass, field
from .config import SecurityStatus

@dataclass
class CameraDevice:
    """Represents a discovered camera device."""
    ip: str
    open_ports: list = field(default_factory=list)
    brand: str = "unknown"
    model: str = ""
    stream_url: str = ""
    web_interface: str = ""
    requires_auth: bool = True
    credentials_found: tuple = None
    status: SecurityStatus = SecurityStatus.UNKNOWN
    details: str = ""
