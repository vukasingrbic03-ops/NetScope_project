
"""
NetScope - NS-001
Local Network Configuration Analyzer

Supports:
- Ubuntu / Linux
- Ubuntu running inside WSL2 (reads Windows LAN configuration)
"""

import json
import platform
import subprocess
from dataclasses import dataclass
from ipaddress import IPv4Interface


POWERSHELL_PATH = (
    "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
)


@dataclass
class NetworkConfig:
    interface: str
    address: str
    prefix: int
    gateway: str
    source: str

    @property
    def ipv4_interface(self):
        return IPv4Interface(f"{self.address}/{self.prefix}")

    @property
    def network(self):
        return self.ipv4_interface.network

    @property
    def subnet_mask(self):
        return self.ipv4_interface.netmask

    @property
    def broadcast(self):
        return self.network.broadcast_address

    @property
    def usable_hosts(self):
        if self.prefix >= 31:
            return self.network.num_addresses

        return self.network.num_addresses - 2

    @property
    def usable_range(self):
        if self.prefix >= 31:
            hosts = list(self.network.hosts())
            return str(hosts[0]), str(hosts[-1])

        first = self.network.network_address + 1
        last = self.network.broadcast_address - 1

        return str(first), str(last)


def is_wsl():
    """Check whether Python is running inside WSL."""

    release = platform.uname().release.lower()

    return "microsoft" in release or "wsl" in release


def get_windows_network_config():
    """Read the active Windows network configuration from WSL."""

    import os

    if not os.path.exists(POWERSHELL_PATH):
        raise RuntimeError("Windows PowerShell was not found.")

    command = (
        "$configs = @(Get-NetIPConfiguration | "
        "Where-Object { $_.IPv4Address -and $_.IPv4DefaultGateway }); "
        "$result = @($configs | ForEach-Object { "
        "[PSCustomObject]@{ "
        "interface = $_.InterfaceAlias; "
        "address = $_.IPv4Address[0].IPAddress; "
        "prefix = $_.IPv4Address[0].PrefixLength; "
        "gateway = $_.IPv4DefaultGateway[0].NextHop "
        "} }); "
        "ConvertTo-Json -InputObject $result -Compress"
    )

    result = subprocess.run(
        [
            POWERSHELL_PATH,
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            command,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        check=True,
    )

    data = json.loads(result.stdout.strip())

    if isinstance(data, dict):
        data = [data]

    if not data:
        raise RuntimeError("No active Windows network adapter was found.")

    # Prefer Wi-Fi when it is available.
    selected = next(
        (
            item for item in data
            if "wi-fi" in item["interface"].lower()
        ),
        data[0],
    )

    return NetworkConfig(
        interface=selected["interface"],
        address=selected["address"],
        prefix=int(selected["prefix"]),
        gateway=selected["gateway"],
        source="Windows via WSL2",
    )


def get_linux_network_config():
    """Read the active Linux network configuration."""

    route_result = subprocess.run(
        ["ip", "-j", "route", "show", "default"],
        capture_output=True,
        text=True,
        check=True,
    )

    routes = json.loads(route_result.stdout)

    if not routes:
        raise RuntimeError("Default gateway was not found.")

    route = routes[0]
    interface_name = route["dev"]
    gateway = route.get("gateway", "Unknown")

    address_result = subprocess.run(
        ["ip", "-j", "-4", "addr", "show", "dev", interface_name],
        capture_output=True,
        text=True,
        check=True,
    )

    interfaces = json.loads(address_result.stdout)

    for interface in interfaces:
        for address_info in interface.get("addr_info", []):
            if address_info.get("scope") == "global":
                return NetworkConfig(
                    interface=interface_name,
                    address=address_info["local"],
                    prefix=int(address_info["prefixlen"]),
                    gateway=gateway,
                    source="Linux",
                )

    raise RuntimeError("No global IPv4 address was found.")


def get_network_config():
    """Select the appropriate network configuration source."""

    if is_wsl():
        return get_windows_network_config()

    return get_linux_network_config()


def display_network_config(config):
    """Display the collected network information."""

    first_host, last_host = config.usable_range

    print("=" * 48)
    print("          NetScope Network Analyzer")
    print("=" * 48)

    print(f"Source:           {config.source}")
    print(f"Network Interface: {config.interface}")
    print(f"IPv4 Address:     {config.address}")
    print(f"Subnet Mask:      {config.subnet_mask}")
    print(f"Network Address:  {config.network.network_address}")
    print(f"Broadcast:        {config.broadcast}")
    print(f"Default Gateway:  {config.gateway}")
    print(f"Usable IP Range:  {first_host} - {last_host}")
    print(f"Total Hosts:      {config.usable_hosts}")

    print("=" * 48)


def main():
    try:
        config = get_network_config()
        display_network_config(config)

    except (
        RuntimeError,
        subprocess.SubprocessError,
        json.JSONDecodeError,
        KeyError,
        ValueError,
    ) as error:
        print(f"NetScope error: {error}")


if __name__ == "__main__":
    main()
