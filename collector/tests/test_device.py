import unittest
from datetime import datetime, timezone

from collector.app.models.device import Device

class TestDevice(unittest.TestCase):

    def test_device_creation(self):
        device = Device(
            ip_address="192.168.1.105",
            mac_address="aa:bb:cc:dd:ee:ff",
            hostname="DESKTOP-PC",
            vendor="Intel"
        )

        self.assertEqual(device.ip_address, "192.168.1.105")
        self.assertEqual(device.mac_address, "AA:BB:CC:DD:EE:FF")
        self.assertEqual(device.hostname, "DESKTOP-PC")
        self.assertEqual(device.vendor, "Intel")
        self.assertTrue(device.is_online)

    def test_invalid_ip_address(self):
        with self.assertRaises(ValueError):
            Device(ip_address="999.999.999.999")

    def test_invalid_mac_address(self):
        with self.assertRaises(ValueError):
            Device(
                ip_address="192.168.1.105",
                mac_address="INVALID-MAC"
            )
    def test_optional_fields(self):
        device = Device(ip_address="192.168.1.105")

        self.assertIsNone(device.mac_address)
        self.assertIsNone(device.hostname)
        self.assertIsNone(device.vendor)

    def test_device_offline(self):
        device = Device(
            ip_address="192.168.1.105",
            is_online=False
        )

        self.assertFalse(device.is_online)

    def test_discovered_at(self):
        device = Device(ip_address="192.168.1.105")

        self.assertIsInstance(device.discovered_at, datetime)
        self.assertEqual(device.discovered_at.tzinfo, timezone.utc)


if __name__ == "__main__":
    unittest.main()