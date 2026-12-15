
from collector.app.discovery.arp import ARPScanner
from collector.app.discovery.ping import PingScanner
from collector.app.discovery.vendor import VendorLookup
from collector.app.models.device import Device


class NetworkScanner:
    """Coordinates ping, ARP and vendor discovery."""

    def __init__(
        self,
        network: str,
        timeout_ms: int = 500,
        max_workers: int = 32,
        vendor_lookup: VendorLookup | None = None,
    ):
        self.ping_scanner = PingScanner(
            network=network,
            timeout_ms=timeout_ms,
            max_workers=max_workers,
        )

        self.arp_scanner = ARPScanner(network=network)
        self.vendor_lookup = vendor_lookup or VendorLookup()

    def scan(self) -> list[Device]:
        """Discover devices and identify their manufacturers."""

        ping_devices = self.ping_scanner.scan()
        arp_devices = self.arp_scanner.scan()

        devices = self._merge_devices(
            ping_devices,
            arp_devices,
        )

        for device in devices:
            if device.mac_address:
                vendor = self.vendor_lookup.lookup(
                    device.mac_address
                )

                if vendor:
                    device.vendor = vendor

        return devices

    @staticmethod
    def _merge_devices(
        ping_devices: list[Device],
        arp_devices: list[Device],
    ) -> list[Device]:
        """Merge devices by IP address and enrich their information."""

        devices_by_ip = {
            device.ip_address: device
            for device in ping_devices
        }

        for arp_device in arp_devices:
            existing_device = devices_by_ip.get(
                arp_device.ip_address
            )

            if existing_device is None:
                devices_by_ip[arp_device.ip_address] = arp_device
                continue

            if arp_device.mac_address:
                existing_device.mac_address = arp_device.mac_address

            if arp_device.hostname:
                existing_device.hostname = arp_device.hostname

            if arp_device.vendor:
                existing_device.vendor = arp_device.vendor

        return sorted(
            devices_by_ip.values(),
            key=lambda device: tuple(
                int(part) for part in device.ip_address.split(".")
            ),
        )
