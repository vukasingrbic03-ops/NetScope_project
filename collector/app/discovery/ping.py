
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from ipaddress import IPv4Network
from pathlib import Path

from collector.app.models.device import Device


WINDOWS_PING_PATH = "/mnt/c/Windows/System32/ping.exe"


class PingScanner:
    """Discovers online devices using ICMP echo requests."""

    def __init__(
        self,
        network: str,
        timeout_ms: int = 500,
        max_workers: int = 32,
    ):
        self.network = IPv4Network(network, strict=False)

        if timeout_ms <= 0:
            raise ValueError("Timeout must be greater than zero.")

        if max_workers <= 0:
            raise ValueError("Max workers must be greater than zero.")

        if self.network.num_addresses > 1024:
            raise ValueError("Network is too large to scan.")

        self.timeout_ms = timeout_ms
        self.max_workers = max_workers

    @staticmethod
    def _is_wsl() -> bool:
        return "microsoft" in platform.uname().release.lower()

    def scan(self) -> list[Device]:
        hosts = [str(ip) for ip in self.network.hosts()]

        with ThreadPoolExecutor(
            max_workers=self.max_workers
        ) as executor:
            results = executor.map(self._ping_host, hosts)

        return [
            Device(ip_address=ip, is_online=True)
            for ip, is_online in zip(hosts, results)
            if is_online
        ]

    def _ping_host(self, ip: str) -> bool:
        if self._is_wsl():
            command = [
                WINDOWS_PING_PATH,
                "-n", "1",
                "-w", str(self.timeout_ms),
                ip,
            ]
        else:
            timeout_seconds = max(
                1, (self.timeout_ms + 999) // 1000
            )

            command = [
                "ping",
                "-c", "1",
                "-W", str(timeout_seconds),
                ip,
            ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout_ms / 1000 + 2,
            )
        except subprocess.TimeoutExpired:
            return False
        except FileNotFoundError as exc:
            raise RuntimeError(
                "Ping executable was not found."
            ) from exc

        return result.returncode == 0
