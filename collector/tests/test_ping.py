import unittest
from unittest.mock import patch, MagicMock

from collector.app.discovery.ping import PingScanner


class TestPingScanner(unittest.TestCase):

    def setUp(self):
        self.scanner = PingScanner("192.168.1.0/24")

    def test_network_initialization(self):
        self.assertEqual(
            str(self.scanner.network),
            "192.168.1.0/24"
        )

    def test_invalid_network(self):
        with self.assertRaises(ValueError):
            PingScanner("invalid-network")

    def test_invalid_timeout(self):
        with self.assertRaises(ValueError):
            PingScanner("192.168.1.0/24", timeout_ms=0)

    def test_invalid_max_workers(self):
        with self.assertRaises(ValueError):
            PingScanner("192.168.1.0/24", max_workers=0)

    def test_network_too_large(self):
        with self.assertRaises(ValueError):
            PingScanner("10.0.0.0/8")

    @patch("collector.app.discovery.ping.subprocess.run")
    @patch("collector.app.discovery.ping.platform.uname")
    def test_successful_windows_ping(self, mock_uname, mock_run):
        mock_uname.return_value = MagicMock(
            release="6.6.87.2-microsoft-standard-WSL2"
        )

        mock_run.return_value.returncode = 0

        result = self.scanner._ping_host("192.168.1.1")

        self.assertTrue(result)

        command = mock_run.call_args[0][0]

        self.assertEqual(command[0], "/mnt/c/Windows/System32/ping.exe")
        self.assertIn("-n", command)
        self.assertIn("-w", command)
        self.assertEqual(command[-1], "192.168.1.1")

    @patch("collector.app.discovery.ping.subprocess.run")
    @patch("collector.app.discovery.ping.platform.uname")
    def test_failed_windows_ping(self, mock_uname, mock_run):
        mock_uname.return_value = MagicMock(
            release="microsoft-standard-WSL2"
        )

        mock_run.return_value.returncode = 1

        result = self.scanner._ping_host("192.168.1.50")

        self.assertFalse(result)

    @patch("collector.app.discovery.ping.subprocess.run")
    @patch("collector.app.discovery.ping.platform.uname")
    def test_linux_ping_command(self, mock_uname, mock_run):
        mock_uname.return_value = MagicMock(
            release="6.8.0-generic"
        )

        mock_run.return_value.returncode = 0

        result = self.scanner._ping_host("192.168.1.1")

        self.assertTrue(result)

        command = mock_run.call_args[0][0]

        self.assertEqual(command[0], "ping")
        self.assertIn("-c", command)
        self.assertIn("-W", command)

    @patch("collector.app.discovery.ping.subprocess.run")
    @patch("collector.app.discovery.ping.platform.uname")
    def test_ping_timeout(self, mock_uname, mock_run):
        from subprocess import TimeoutExpired

        mock_uname.return_value = MagicMock(
            release="microsoft-standard-WSL2"
        )

        mock_run.side_effect = TimeoutExpired(
            cmd="ping",
            timeout=2.5
        )

        result = self.scanner._ping_host("192.168.1.50")

        self.assertFalse(result)

    @patch("collector.app.discovery.ping.subprocess.run")
    @patch("collector.app.discovery.ping.platform.uname")
    def test_ping_executable_missing(self, mock_uname, mock_run):
        mock_uname.return_value = MagicMock(
            release="microsoft-standard-WSL2"
        )

        mock_run.side_effect = FileNotFoundError

        with self.assertRaises(RuntimeError):
            self.scanner._ping_host("192.168.1.1")

    @patch("collector.app.discovery.ping.PingScanner._ping_host")
    def test_scan_returns_online_devices(self, mock_ping):
        mock_ping.side_effect = lambda ip: ip in [
            "192.168.1.1",
            "192.168.1.2",
        ]

        scanner = PingScanner(
            "192.168.1.0/29",
            max_workers=2
        )

        devices = scanner.scan()

        discovered_ips = [
            device.ip_address for device in devices
        ]

        self.assertEqual(
            discovered_ips,
            ["192.168.1.1", "192.168.1.2"]
        )

    @patch("collector.app.discovery.ping.PingScanner._ping_host")
    def test_scan_returns_device_objects(self, mock_ping):
        mock_ping.return_value = True

        scanner = PingScanner(
            "192.168.1.0/30",
            max_workers=2
        )

        devices = scanner.scan()

        self.assertEqual(len(devices), 2)

        for device in devices:
            self.assertTrue(device.is_online)


if __name__ == "__main__":
    unittest.main()