from dataclasses import dataclass, field
from datetime import datetime, timezone
from ipaddress import ip_address
import re
from typing import Optional

@dataclass
class Device:
    """ Represents a device discovered on a local network """

    ip_address: str
    mac_address: Optional[str] = None
    hostname: Optional[str] = None
    vendor: Optional[str] = None
    is_online: bool = True
    discovered_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self):
        self._validate_ip()
        self._validate_mac()

    def _validate_ip(self):
        try:
            ip_address(self.ip_address)
        except ValueError:
            raise ValueError(f"Invalid IP address: {self.ip_address}")

    def _validate_mac(self):
        if self.mac_address is None:
            return

        mac_pattern = r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$"

        if not re.match(mac_pattern, self.mac_address):
            raise ValueError(f"Invalid MAC address: {self.mac_address}")

        self.mac_address = self.mac_address.upper()

    def __str__(self):
        return (
            f"Device(IP={self.ip_address}, "
            f"MAC={self.mac_address}, "
            f"Hostname={self.hostname}, "
            f"Vendor={self.vendor}, "
            f"Online={self.is_online})"
        )