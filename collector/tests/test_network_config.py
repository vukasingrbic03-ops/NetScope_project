
import unittest

from ipaddress import IPv4Address

from collector.app.network.network_config import NetworkConfig


class TestNetworkConfig(unittest.TestCase):

    def setUp(self):
        self.config = NetworkConfig(
            interface="Wi-Fi",
            address="192.168.1.102",
            prefix=24,
            gateway="192.168.1.1",
            source="Test",
        )

    def test_network_address(self):
        self.assertEqual(
            self.config.network.network_address,
            IPv4Address("192.168.1.0"),
        )

    def test_subnet_mask(self):
        self.assertEqual(
            self.config.subnet_mask,
            IPv4Address("255.255.255.0"),
        )

    def test_broadcast_address(self):
        self.assertEqual(
            self.config.broadcast,
            IPv4Address("192.168.1.255"),
        )

    def test_usable_hosts_count(self):
        self.assertEqual(self.config.usable_hosts, 254)

    def test_usable_ip_range(self):
        self.assertEqual(
            self.config.usable_range,
            ("192.168.1.1", "192.168.1.254"),
        )

    def test_different_subnet(self):
        config = NetworkConfig(
            interface="eth0",
            address="172.17.176.138",
            prefix=20,
            gateway="172.17.176.1",
            source="Test",
        )

        self.assertEqual(str(config.network), "172.17.176.0/20")
        self.assertEqual(str(config.broadcast), "172.17.191.255")
        self.assertEqual(config.usable_hosts, 4094)

    def test_small_network(self):
        config = NetworkConfig(
            interface="eth0",
            address="192.168.1.2",
            prefix=30,
            gateway="192.168.1.1",
            source="Test",
        )

        self.assertEqual(config.usable_hosts, 2)
        self.assertEqual(
            config.usable_range,
            ("192.168.1.1", "192.168.1.2"),
        )

    def test_point_to_point_network(self):
        config = NetworkConfig(
            interface="eth0",
            address="192.168.1.2",
            prefix=31,
            gateway="192.168.1.3",
            source="Test",
        )

        self.assertEqual(config.usable_hosts, 2)
        self.assertEqual(
            config.usable_range,
            ("192.168.1.2", "192.168.1.3"),
        )

    def test_single_address_network(self):
        config = NetworkConfig(
            interface="eth0",
            address="192.168.1.2",
            prefix=32,
            gateway="Unknown",
            source="Test",
        )

        self.assertEqual(config.usable_hosts, 1)
        self.assertEqual(
            config.usable_range,
            ("192.168.1.2", "192.168.1.2"),
        )


if __name__ == "__main__":
    unittest.main()
