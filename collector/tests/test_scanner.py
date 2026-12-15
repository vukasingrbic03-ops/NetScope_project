
import unittest
from unittest.mock import patch, MagicMock

from collector.app.discovery.scanner import NetworkScanner
from collector.app.models.device import Device


class TestNetworkScanner(unittest.TestCase):

    def setUp(self):
        self.scanner = NetworkScanner("192.168.1.0/24")

    def test_initialization(self):
        self.assertIsNotNone(self.scanner.ping_scanner)
        self.assertIsNotNone(self.scanner.arp_scanner)

    def test_merge_devices_without_duplicates(self):
        ping_devices = [
            Device(ip_address="192.168.1.1"),
            Device(ip_address="192.168.1.5"),
        ]

        arp_devices = [
            Device(ip_address="192.168.1.1"),
            Device(ip_address="192.168.1.3"),
        ]

        result = self.scanner._merge_devices(
            ping_devices,
            arp_devices,
        )

        ips = [device.ip_address for device in result]

        self.assertEqual(
            ips,
            [
                "192.168.1.1",
                "192.168.1.3",
                "192.168.1.5",
            ],
        )

    def test_merge_adds_mac_address(self):
        ping_devices = [
            Device(ip_address="192.168.1.1"),
        ]

        arp_devices = [
            Device(
                ip_address="192.168.1.1",
                mac_address="AA:BB:CC:DD:EE:FF",
            ),
        ]

        result = self.scanner._merge_devices(
            ping_devices,
            arp_devices,
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0].mac_address,
            "AA:BB:CC:DD:EE:FF",
        )

    def test_merge_preserves_hostname_and_vendor(self):
        ping_devices = [
            Device(ip_address="192.168.1.1"),
        ]

        arp_devices = [
            Device(
                ip_address="192.168.1.1",
                hostname="router",
                vendor="TP-Link",
            ),
        ]

        result = self.scanner._merge_devices(
            ping_devices,
            arp_devices,
        )

        self.assertEqual(result[0].hostname, "router")
        self.assertEqual(result[0].vendor, "TP-Link")

    def test_arp_only_devices_are_preserved(self):
        arp_devices = [
            Device(
                ip_address="192.168.1.10",
                mac_address="AA:BB:CC:DD:EE:10",
            ),
        ]

        result = self.scanner._merge_devices(
            [],
            arp_devices,
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0].ip_address,
            "192.168.1.10",
        )

    def test_ping_only_devices_are_preserved(self):
        ping_devices = [
            Device(ip_address="192.168.1.20"),
        ]

        result = self.scanner._merge_devices(
            ping_devices,
            [],
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0].ip_address,
            "192.168.1.20",
        )

    def test_empty_results(self):
        result = self.scanner._merge_devices([], [])

        self.assertEqual(result, [])

    @patch("collector.app.discovery.scanner.ARPScanner")
    @patch("collector.app.discovery.scanner.PingScanner")
    def test_scan_calls_both_scanners(
        self,
        mock_ping_class,
        mock_arp_class,
    ):
        mock_ping = MagicMock()
        mock_arp = MagicMock()

        mock_ping_class.return_value = mock_ping
        mock_arp_class.return_value = mock_arp

        mock_ping.scan.return_value = [
            Device(ip_address="192.168.1.1"),
        ]

        mock_arp.scan.return_value = [
            Device(
                ip_address="192.168.1.1",
                mac_address="AA:BB:CC:DD:EE:FF",
            ),
        ]

        scanner = NetworkScanner("192.168.1.0/24")
        result = scanner.scan()

        mock_ping.scan.assert_called_once()
        mock_arp.scan.assert_called_once()

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0].mac_address,
            "AA:BB:CC:DD:EE:FF",
        )


    def test_scan_identifies_vendor(self):
        vendor_lookup = MagicMock()
        vendor_lookup.lookup.return_value = "TP-Link"

        scanner = NetworkScanner(
            "192.168.1.0/24",
            vendor_lookup=vendor_lookup,
        )

        scanner.ping_scanner.scan = MagicMock(
            return_value=[
                Device(ip_address="192.168.1.1"),
            ]
        )

        scanner.arp_scanner.scan = MagicMock(
            return_value=[
                Device(
                    ip_address="192.168.1.1",
                    mac_address="AA:BB:CC:DD:EE:FF",
                ),
            ]
        )

        devices = scanner.scan()

        self.assertEqual(devices[0].vendor, "TP-Link")
        vendor_lookup.lookup.assert_called_once_with(
            "AA:BB:CC:DD:EE:FF"
        )

    def test_unknown_vendor_does_not_remove_device(self):
        vendor_lookup = MagicMock()
        vendor_lookup.lookup.return_value = None

        scanner = NetworkScanner(
            "192.168.1.0/24",
            vendor_lookup=vendor_lookup,
        )

        scanner.ping_scanner.scan = MagicMock(
            return_value=[
                Device(ip_address="192.168.1.1"),
            ]
        )

        scanner.arp_scanner.scan = MagicMock(
            return_value=[
                Device(
                    ip_address="192.168.1.1",
                    mac_address="AA:BB:CC:DD:EE:FF",
                ),
            ]
        )

        devices = scanner.scan()

        self.assertEqual(len(devices), 1)
        self.assertIsNone(devices[0].vendor)
        self.assertEqual(
            devices[0].mac_address,
            "AA:BB:CC:DD:EE:FF",
        )

    def test_scan_resolves_missing_hostname(self):
        hostname_resolver = MagicMock()
        hostname_resolver.resolve.return_value = "DESKTOP-PC"

        scanner = NetworkScanner(
            "192.168.1.0/24",
            hostname_resolver=hostname_resolver,
        )

        scanner.ping_scanner.scan = MagicMock(
            return_value=[
                Device(ip_address="192.168.1.100"),
            ]
        )

        scanner.arp_scanner.scan = MagicMock(return_value=[])

        devices = scanner.scan()

        self.assertEqual(devices[0].hostname, "DESKTOP-PC")
        hostname_resolver.resolve.assert_called_once_with(
            "192.168.1.100"
        )

    def test_scan_preserves_existing_hostname(self):
        hostname_resolver = MagicMock()

        scanner = NetworkScanner(
            "192.168.1.0/24",
            hostname_resolver=hostname_resolver,
        )

        scanner.ping_scanner.scan = MagicMock(
            return_value=[
                Device(
                    ip_address="192.168.1.1",
                    hostname="router",
                ),
            ]
        )

        scanner.arp_scanner.scan = MagicMock(return_value=[])

        devices = scanner.scan()

        self.assertEqual(devices[0].hostname, "router")
        hostname_resolver.resolve.assert_not_called()

    def test_scan_keeps_hostname_none_if_resolution_fails(self):
        hostname_resolver = MagicMock()
        hostname_resolver.resolve.return_value = None

        scanner = NetworkScanner(
            "192.168.1.0/24",
            hostname_resolver=hostname_resolver,
        )

        scanner.ping_scanner.scan = MagicMock(
            return_value=[
                Device(ip_address="192.168.1.100"),
            ]
        )

        scanner.arp_scanner.scan = MagicMock(return_value=[])

        devices = scanner.scan()

        self.assertIsNone(devices[0].hostname)
        hostname_resolver.resolve.assert_called_once_with(
            "192.168.1.100"
        )

    def test_scan_resolves_only_devices_without_hostname(self):
        hostname_resolver = MagicMock()
        hostname_resolver.resolve.return_value = "UNKNOWN-PC"

        scanner = NetworkScanner(
            "192.168.1.0/24",
            hostname_resolver=hostname_resolver,
        )

        scanner.ping_scanner.scan = MagicMock(
            return_value=[
                Device(
                    ip_address="192.168.1.1",
                    hostname="router",
                ),
                Device(ip_address="192.168.1.100"),
            ]
        )

        scanner.arp_scanner.scan = MagicMock(return_value=[])

        devices = scanner.scan()

        self.assertEqual(devices[0].hostname, "router")
        self.assertEqual(devices[1].hostname, "UNKNOWN-PC")

        hostname_resolver.resolve.assert_called_once_with(
            "192.168.1.100"
        )



if __name__ == "__main__":
    unittest.main()
