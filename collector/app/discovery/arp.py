import json
import platform
import subprocess
from ipaddress import IPv4Network, ip_address
from pathlib import Path

from collector.app.models.device import Device

POWERSHELL_PATH = (
    "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
)


class ARPScanner:
    """ Discovers local network devices using ARP information """

    def __init__(self, network: str):
        self.network = IPv4Network(network, strict=False)

    def scan(self) -> list[Device]:
        if self._is_wsl():
            return self._scan_windows_arp_table()

        return self._scan_linux_arp()

    @staticmethod
    def _is_wsl() -> bool:
        return "microsoft" in platform.uname().release.lower()

    def _scan_windows_arp_table(self) -> list[Device]:
        if not Path(POWERSHELL_PATH).exists():
            raise RuntimeError("Powershell executable not found.")

        script = (
            "Get-NetNeighbor -AddressFamily IPv4 "
            "| Where-Object {$_.State -notin @('Unreachable', 'Incomplete')}"
            "| Select-Object IPAddress, LinkLayerAddress, State "
            "| ConvertTo-Json -Compress"
        )

        try:
            result = subprocess.run(
                [POWERSHELL_PATH, "-NoProfile", "-Command", script],
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                "Windows ARP scan timed out."
            ) from exc
        except subprocess.CalledProcessError as exc:
            error_message = exc.stderr.strip() if exc.stderr else str(exc)

            raise RuntimeError(
                f"Windows ARP scan failed: {error_message}"
            ) from exc

        if not result.stdout.strip():
            return []

        entries = json.loads(result.stdout)

        if isinstance(entries, dict):
            entries = [entries]

        devices = []

        for entry in entries:
            ip = entry.get("IPAddress")
            mac = entry.get("LinkLayerAddress")

            if mac:
                mac = mac.replace("-", ":")

            if not ip or not mac:
                continue

            device_ip = ip_address(ip)

            if device_ip not in self.network:
                continue

            if device_ip == self.network.broadcast_address:
                continue

            if mac == "FF:FF:FF:FF:FF:FF":
                continue

            try:
                devices.append(
                    Device(
                        ip_address=ip,
                        mac_address= mac,
                    )
                )
            except ValueError:
                continue

        return self._remove_duplicates(devices)

    def _scan_linux_arp(self) -> list[Device]:
        try:
            from scapy.all import ARP, Ether, srp
        except ImportError as exc:
            raise RuntimeError(
                "Scapy is required for Linux ARP scanning."
            ) from exc

        answered, _ = srp(
            Ether(dst = "ff:ff:ff:ff:ff:ff")
            / ARP(pdst = str(self.network)),
            timeout = 3,
            verbose = False,
        )

        devices = []

        for _, response in answered:
            devices.append(
                Device(
                    ip_address=response.psrc,
                    mac_address = response.hwsrc,
                )
            )

        return self._remove_duplicates(devices)

    @staticmethod
    def _remove_duplicates(devices: list[Device]) -> list[Device]:
        unique_devices = {}

        for device in devices:
            unique_devices[device.ip_address] = device

        return list(unique_devices.values())