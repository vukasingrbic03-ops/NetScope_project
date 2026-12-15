
import subprocess
import unittest
from unittest.mock import patch, MagicMock

import dns.exception

from collector.app.discovery.hostname import HostnameResolver


class TestHostnameResolver(unittest.TestCase):

    def setUp(self):
        self.resolver = HostnameResolver()

    def test_invalid_dns_timeout(self):
        with self.assertRaises(ValueError):
            HostnameResolver(dns_timeout=0)

        with self.assertRaises(ValueError):
            HostnameResolver(dns_timeout=-1)

    @patch("collector.app.discovery.hostname.dns.resolver.resolve")
    def test_successful_dns_lookup(self, mock_lookup):
        mock_lookup.return_value = ["router.local."]

        result = self.resolver.resolve_dns("192.168.1.1")

        self.assertEqual(result, "router.local")
        mock_lookup.assert_called_once()

        args, kwargs = mock_lookup.call_args

        self.assertEqual(
            args[0].to_text(),
            "1.1.168.192.in-addr.arpa."
        )
        self.assertEqual(args[1], "PTR")
        self.assertEqual(kwargs["lifetime"], 2.0)

    @patch("collector.app.discovery.hostname.dns.resolver.resolve")
    def test_dns_lookup_failure(self, mock_lookup):
        mock_lookup.side_effect = dns.exception.DNSException(
            "DNS lookup failed"
        )

        result = self.resolver.resolve_dns("192.168.1.100")

        self.assertIsNone(result)

    @patch("collector.app.discovery.hostname.dns.resolver.resolve")
    def test_dns_timeout(self, mock_lookup):
        mock_lookup.side_effect = dns.exception.Timeout

        result = self.resolver.resolve_dns("192.168.1.100")

        self.assertIsNone(result)

    @patch("collector.app.discovery.hostname.dns.resolver.resolve")
    def test_dns_empty_response(self, mock_lookup):
        mock_lookup.return_value = []

        result = self.resolver.resolve_dns("192.168.1.100")

        self.assertIsNone(result)

    @patch("collector.app.discovery.hostname.sys.platform", "linux")
    @patch("collector.app.discovery.hostname.Path.is_file", return_value=True)
    @patch("collector.app.discovery.hostname.subprocess.run")
    def test_successful_netbios_lookup(
        self, mock_run, mock_is_file
    ):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=(
                "Node IpAddress: [192.168.1.100]\n"
                "DESKTOP-PC     <00>  UNIQUE  Registered\n"
                "WORKGROUP      <00>  GROUP   Registered\n"
            ),
            stderr=""
        )

        result = self.resolver.resolve_netbios("192.168.1.100")

        self.assertEqual(result, "DESKTOP-PC")

    @patch("collector.app.discovery.hostname.sys.platform", "linux")
    @patch("collector.app.discovery.hostname.Path.is_file", return_value=True)
    @patch("collector.app.discovery.hostname.subprocess.run")
    def test_netbios_ignores_group_name(
        self, mock_run, mock_is_file
    ):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="WORKGROUP <00> GROUP Registered",
            stderr=""
        )

        result = self.resolver.resolve_netbios("192.168.1.100")

        self.assertIsNone(result)

    @patch("collector.app.discovery.hostname.sys.platform", "linux")
    @patch("collector.app.discovery.hostname.Path.is_file", return_value=True)
    @patch("collector.app.discovery.hostname.subprocess.run")
    def test_netbios_timeout(self, mock_run, mock_is_file):
        mock_run.side_effect = subprocess.TimeoutExpired(
            cmd="nbtstat", timeout=3
        )

        result = self.resolver.resolve_netbios("192.168.1.100")

        self.assertIsNone(result)

    @patch("collector.app.discovery.hostname.sys.platform", "linux")
    @patch("collector.app.discovery.hostname.Path.is_file", return_value=True)
    @patch("collector.app.discovery.hostname.subprocess.run")
    def test_netbios_command_error(self, mock_run, mock_is_file):
        mock_run.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="Host not found"
        )

        result = self.resolver.resolve_netbios("192.168.1.100")

        self.assertIsNone(result)

    @patch("collector.app.discovery.hostname.sys.platform", "linux")
    @patch("collector.app.discovery.hostname.Path.is_file", return_value=False)
    def test_netbios_executable_missing(self, mock_is_file):
        result = self.resolver.resolve_netbios("192.168.1.100")

        self.assertIsNone(result)

    @patch("collector.app.discovery.hostname.sys.platform", "linux")
    @patch("collector.app.discovery.hostname.Path.is_file", return_value=True)
    @patch("collector.app.discovery.hostname.subprocess.run")
    def test_netbios_os_error(self, mock_run, mock_is_file):
        mock_run.side_effect = OSError("Execution failed")

        result = self.resolver.resolve_netbios("192.168.1.100")

        self.assertIsNone(result)

    @patch.object(HostnameResolver, "_get_local_identity", return_value=(None, None))
    @patch.object(HostnameResolver, "resolve_dns")
    @patch.object(HostnameResolver, "resolve_netbios")
    def test_resolve_uses_dns_first(self, mock_netbios,  mock_dns, mock_local):
        mock_dns.return_value = "router.local"

        result = self.resolver.resolve("192.168.1.1")

        self.assertEqual(result, "router.local")
        mock_dns.assert_called_once_with("192.168.1.1")
        mock_netbios.assert_not_called()

    @patch.object(HostnameResolver, "_get_local_identity", return_value=(None, None))
    @patch.object(HostnameResolver, "resolve_dns")
    @patch.object(HostnameResolver, "resolve_netbios")
    def test_resolve_uses_netbios_if_dns_fails(
        self, mock_netbios, mock_dns, mock_local
    ):
        mock_dns.return_value = None
        mock_netbios.return_value = "DESKTOP-PC"

        result = self.resolver.resolve("192.168.1.100")

        self.assertEqual(result, "DESKTOP-PC")
        mock_dns.assert_called_once()
        mock_netbios.assert_called_once_with("192.168.1.100")


    @patch.object(HostnameResolver, "_get_local_identity", return_value=(None, None))
    @patch.object(HostnameResolver, "resolve_dns")
    @patch.object(HostnameResolver, "resolve_netbios")
    def test_resolve_returns_none_if_both_fail(
        self, mock_netbios, mock_dns, mock_local
    ):
        mock_dns.return_value = None
        mock_netbios.return_value = None

        result = self.resolver.resolve("192.168.1.100")

        self.assertIsNone(result)

    
    @patch("collector.app.discovery.hostname.get_network_config")
    @patch("collector.app.discovery.hostname.socket.gethostname")
    @patch.object(HostnameResolver, "resolve_dns")
    @patch.object(HostnameResolver, "resolve_netbios")
    def test_resolve_local_hostname(
        self, mock_netbios, mock_dns, mock_hostname, mock_config
    ):
        mock_config.return_value = MagicMock(
            address="192.168.1.101"
        )
        mock_hostname.return_value = "DESKTOP-94B6VHE"

        result = self.resolver.resolve("192.168.1.101")

        self.assertEqual(result, "DESKTOP-94B6VHE")
        mock_dns.assert_not_called()
        mock_netbios.assert_not_called()

    @patch("collector.app.discovery.hostname.get_network_config")
    @patch.object(HostnameResolver, "resolve_dns")
    @patch.object(HostnameResolver, "resolve_netbios")
    def test_resolve_uses_dns_for_remote_device(
        self, mock_netbios, mock_dns, mock_config
    ):
        mock_config.return_value = MagicMock(
            address="192.168.1.101"
        )
        mock_dns.return_value = "router.local"

        result = self.resolver.resolve("192.168.1.1")

        self.assertEqual(result, "router.local")
        mock_dns.assert_called_once_with("192.168.1.1")
        mock_netbios.assert_not_called()

    @patch("collector.app.discovery.hostname.get_network_config")
    @patch.object(HostnameResolver, "resolve_dns")
    @patch.object(HostnameResolver, "resolve_netbios")
    def test_resolve_falls_back_if_local_config_fails(
        self, mock_netbios, mock_dns, mock_config
    ):
        mock_config.side_effect = RuntimeError(
            "Network configuration unavailable"
        )
        mock_dns.return_value = None
        mock_netbios.return_value = "DESKTOP-PC"

        result = self.resolver.resolve("192.168.1.100")

        self.assertEqual(result, "DESKTOP-PC")
        mock_dns.assert_called_once_with("192.168.1.100")
        mock_netbios.assert_called_once_with("192.168.1.100")

    @patch("collector.app.discovery.hostname.get_network_config")
    @patch("collector.app.discovery.hostname.socket.gethostname")
    def test_local_identity_is_cached(
        self, mock_hostname, mock_config
    ):
        mock_config.return_value = MagicMock(
            address="192.168.1.101"
        )
        mock_hostname.return_value = "DESKTOP-94B6VHE"

        self.resolver._get_local_identity()
        self.resolver._get_local_identity()

        mock_config.assert_called_once()
        mock_hostname.assert_called_once()



if __name__ == "__main__":
    unittest.main()
