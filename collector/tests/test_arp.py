
import unittest
import json
import subprocess
from unittest.mock import patch, MagicMock

from collector.app.discovery.arp import ARPScanner
from collector.app.models.device import Device


class TestARPScanner(unittest.TestCase):

    def setUp(self):
        self.scanner = ARPScanner("192.168.1.0/24")

    def test_network_initialization(self):
        self.assertEqual(
            str(self.scanner.network),
            "192.168.1.0/24"
        )

    def test_invalid_network(self):
        with self.assertRaises(ValueError):
            ARPScanner("192.168.1.999/24")

    def test_remove_duplicates(self):
        devices = [
            Device("192.168.1.10", "AA:BB:CC:DD:EE:01"),
            Device("192.168.1.10", "AA:BB:CC:DD:EE:01"),
            Device("192.168.1.11", "AA:BB:CC:DD:EE:02"),
        ]

        result = self.scanner._remove_duplicates(devices)

        self.assertEqual(len(result), 2)
        self.assertEqual(
            [device.ip_address for device in result],
            ["192.168.1.10", "192.168.1.11"]
        )

    @patch("collector.app.discovery.arp.platform.uname")
    def test_wsl_detection(self, mock_uname):
        mock_uname.return_value = MagicMock(
            release="6.6.87.2-microsoft-standard-WSL2"
        )

        self.assertTrue(self.scanner._is_wsl())

    @patch("collector.app.discovery.arp.platform.uname")
    def test_linux_detection(self, mock_uname):
        mock_uname.return_value = MagicMock(
            release="6.8.0-generic"
        )

        self.assertFalse(self.scanner._is_wsl())


    @patch("collector.app.discovery.arp.subprocess.run")
    @patch("collector.app.discovery.arp.Path.exists", return_value=True)
    def test_windows_arp_table(self, mock_exists, mock_run):
        mock_run.return_value = MagicMock(
            stdout=json.dumps([
                {
                    "IPAddress": "192.168.1.10",
                    "LinkLayerAddress": "aa-bb-cc-dd-ee-01",
                    "State": "Reachable"
                },
                {
                    "IPAddress": "192.168.2.10",
                    "LinkLayerAddress": "aa-bb-cc-dd-ee-02",
                    "State": "Reachable"
                }
            ])
        )

        devices = self.scanner._scan_windows_arp_table()

        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].ip_address, "192.168.1.10")
        self.assertEqual(
            devices[0].mac_address,
            "AA:BB:CC:DD:EE:01"
        )

    @patch("collector.app.discovery.arp.subprocess.run")
    @patch("collector.app.discovery.arp.Path.exists", return_value=True)
    def test_empty_windows_arp_table(self, mock_exists, mock_run):
        mock_run.return_value = MagicMock(stdout="")

        devices = self.scanner._scan_windows_arp_table()

        self.assertEqual(devices, [])

    @patch("collector.app.discovery.arp.subprocess.run")
    @patch("collector.app.discovery.arp.Path.exists", return_value=True)
    def test_single_windows_arp_entry(self, mock_exists, mock_run):
        mock_run.return_value = MagicMock(
            stdout=json.dumps({
                "IPAddress": "192.168.1.20",
                "LinkLayerAddress": "AA-BB-CC-DD-EE-20",
                "State": "Reachable"
            })
        )

        devices = self.scanner._scan_windows_arp_table()

        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].ip_address, "192.168.1.20")

    @patch("collector.app.discovery.arp.subprocess.run")
    @patch("collector.app.discovery.arp.Path.exists", return_value=True)
    def test_invalid_mac_is_skipped(self, mock_exists, mock_run):
        mock_run.return_value = MagicMock(
            stdout=json.dumps([
                {
                    "IPAddress": "192.168.1.30",
                    "LinkLayerAddress": "INVALID",
                    "State": "Reachable"
                }
            ])
        )

        devices = self.scanner._scan_windows_arp_table()

        self.assertEqual(devices, [])


    @patch("collector.app.discovery.arp.subprocess.run")
    @patch("collector.app.discovery.arp.Path.exists", return_value=True)
    def test_windows_arp_timeout(self, mock_exists, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(
            cmd="powershell",
            timeout=15
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Windows ARP scan timed out"
        ):
            self.scanner._scan_windows_arp_table()

    @patch("collector.app.discovery.arp.subprocess.run")
    @patch("collector.app.discovery.arp.Path.exists", return_value=True)
    def test_windows_arp_command_error(self, mock_exists, mock_run):
        mock_run.side_effect = subprocess.CalledProcessError(
            returncode=1,
            cmd="powershell",
            stderr="Access denied"
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Access denied"
        ):
            self.scanner._scan_windows_arp_table()


    @patch("collector.app.discovery.arp.subprocess.run")
    @patch("collector.app.discovery.arp.Path.exists", return_value=True)
    def test_broadcast_address_is_skipped(self, mock_exists, mock_run):
        mock_run.return_value = MagicMock(
            stdout=json.dumps([
                {
                    "IPAddress": "192.168.1.10",
                    "LinkLayerAddress": "AA-BB-CC-DD-EE-10",
                    "State": "Reachable"
                },
                {
                    "IPAddress": "192.168.1.255",
                    "LinkLayerAddress": "FF-FF-FF-FF-FF-FF",
                    "State": "Reachable"
                }
            ])
        )

        devices = self.scanner._scan_windows_arp_table()

        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].ip_address, "192.168.1.10")



if __name__ == "__main__":
    unittest.main()
