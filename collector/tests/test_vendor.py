import json
import tempfile
import unittest
from pathlib import Path

from collector.app.discovery.vendor import VendorLookup


class TestVendorLookup(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.database_path = Path(self.temp_dir.name) / "oui.json"

        test_data = [
            {
                "prefix": "AABBCC",
                "organization": {
                    "name": "Example Technologies"
                }
            },
            {
                "prefix": "112233",
                "organization": {
                    "name": "Network Devices Inc."
                }
            },
            {
                "prefix": "INVALID",
                "organization": {
                    "name": "Invalid Entry"
                }
            },
            {
                "prefix": "DDEEFF",
                "organization": {
                    "name": ""
                }
            }
        ]

        self.database_path.write_text(
            json.dumps(test_data),
            encoding="utf-8",
        )

        self.lookup = VendorLookup(self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_database_loading(self):
        self.assertEqual(len(self.lookup.vendors), 2)

    def test_successful_lookup(self):
        result = self.lookup.lookup("AA:BB:CC:12:34:56")

        self.assertEqual(result, "Example Technologies")

    def test_lookup_with_hyphens(self):
        result = self.lookup.lookup("11-22-33-44-55-66")

        self.assertEqual(result, "Network Devices Inc.")

    def test_lookup_case_insensitive(self):
        result = self.lookup.lookup("aa:bb:cc:12:34:56")

        self.assertEqual(result, "Example Technologies")

    def test_unknown_vendor(self):
        result = self.lookup.lookup("FF:FF:FF:12:34:56")

        self.assertIsNone(result)

    def test_invalid_mac(self):
        result = self.lookup.lookup("INVALID-MAC")

        self.assertIsNone(result)

    def test_missing_database(self):
        missing_path = (
            Path(self.temp_dir.name) / "missing.json"
        )

        lookup = VendorLookup(missing_path)

        self.assertEqual(lookup.vendors, {})
        self.assertIsNone(
            lookup.lookup("AA:BB:CC:12:34:56")
        )

    def test_invalid_database_entry_is_ignored(self):
        self.assertNotIn("DDEEFF", self.lookup.vendors)
        self.assertNotIn("INVALID", self.lookup.vendors)

    def test_invalid_json(self):
        invalid_path = Path(self.temp_dir.name) / "invalid.json"

        invalid_path.write_text(
            "{ invalid json }",
            encoding="utf-8",
        )

        lookup = VendorLookup(invalid_path)

        self.assertEqual(lookup.vendors, {})

    def test_invalid_database_structure(self):
        invalid_path = Path(self.temp_dir.name) / "structure.json"

        invalid_path.write_text(
            json.dumps({"prefix": "AABBCC"}),
            encoding="utf-8",
        )

        lookup = VendorLookup(invalid_path)

        self.assertEqual(lookup.vendors, {})


if __name__ == "__main__":
    unittest.main()