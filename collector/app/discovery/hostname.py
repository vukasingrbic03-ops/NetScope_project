
import json
import re
import socket
import subprocess
import sys
from pathlib import Path
from typing import Optional

import dns.exception
import dns.reversename
import dns.resolver

from collector.app.network.network_config import get_network_config


class HostnameResolver:
    """Resolves device hostnames using local identity, DNS and NetBIOS."""

    def __init__(self, dns_timeout: float = 2.0):
        if dns_timeout <= 0:
            raise ValueError("DNS timeout must be positive")

        self.dns_timeout = dns_timeout

        # Local identity is loaded only once, when first needed.
        self._local_identity_loaded = False
        self._local_ip = None
        self._local_hostname = None

    def _get_local_identity(self):
        """Loads and caches the local machine's IP and hostname."""

        if not self._local_identity_loaded:
            self._local_identity_loaded = True

            try:
                config = get_network_config()
                self._local_ip = config.address
                self._local_hostname = socket.gethostname()

            except (
                RuntimeError,
                OSError,
                subprocess.SubprocessError,
                json.JSONDecodeError,
                KeyError,
                ValueError,
            ):
                self._local_ip = None
                self._local_hostname = None

        return self._local_ip, self._local_hostname

    def resolve_dns(self, ip_address: str) -> Optional[str]:
        """Resolves an IPv4 address using a DNS PTR query."""

        try:
            reverse_name = dns.reversename.from_address(ip_address)

            answers = dns.resolver.resolve(
                reverse_name,
                "PTR",
                lifetime=self.dns_timeout
            )

            if not answers:
                return None

            hostname = str(answers[0]).rstrip(".")

            return hostname or None

        except (
            dns.exception.DNSException,
            ValueError,
            OSError
        ):
            return None

    def resolve_netbios(self, ip_address: str) -> Optional[str]:
        """Attempts to resolve a NetBIOS hostname using nbtstat."""

        if sys.platform == "win32":
            executable = "nbtstat"
        else:
            windows_nbtstat = Path(
                "/mnt/c/Windows/System32/nbtstat.exe"
            )

            if not windows_nbtstat.is_file():
                return None

            executable = str(windows_nbtstat)

        try:
            result = subprocess.run(
                [executable, "-A", ip_address],
                capture_output=True,
                text=True,
                timeout=3,
                check=False
            )

            if result.returncode != 0:
                return None

            output = result.stdout + "\n" + result.stderr

            match = re.search(
                r"^\s*([^\s<]+)\s+<00>\s+UNIQUE\b",
                output,
                re.IGNORECASE | re.MULTILINE
            )

            if match:
                return match.group(1)

            return None

        except (subprocess.TimeoutExpired, OSError):
            return None

    def resolve(self, ip_address: str) -> Optional[str]:
        """Tries local identity first, then DNS and NetBIOS."""

        local_ip, local_hostname = self._get_local_identity()

        if ip_address == local_ip and local_hostname:
            return local_hostname

        hostname = self.resolve_dns(ip_address)

        if hostname:
            return hostname

        return self.resolve_netbios(ip_address)
