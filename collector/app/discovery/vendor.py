
import json
import re
from pathlib import Path


DEFAULT_DATABASE_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "ouidb.json"
)


class VendorLookup:
    """Identifies network device manufacturers using a local OUI database."""

    def __init__(self, database_path: str | Path = DEFAULT_DATABASE_PATH):
        self.database_path = Path(database_path)
        self.vendors = {}
        self._load_database()

    def _load_database(self):
        """Load OUI assignments from a JSON database."""

        if not self.database_path.exists():
            return

        try:
            with self.database_path.open(
                "r",
                encoding="utf-8",
            ) as database:
                entries = json.load(database)
        except (json.JSONDecodeError, OSError):
            return

        if not isinstance(entries, list):
            return

        for entry in entries:
            if not isinstance(entry, dict):
                continue

            prefix = entry.get("prefix")
            organization = entry.get("organization")

            if not isinstance(prefix, str):
                continue

            if not isinstance(organization, dict):
                continue

            vendor = organization.get("name")

            prefix = prefix.upper()

            if (
                not re.fullmatch(r"[0-9A-F]{6}", prefix)
                or not isinstance(vendor, str)
                or not vendor.strip()
            ):
                continue

            self.vendors[prefix] = vendor.strip()

    @staticmethod
    def _normalize_mac(mac_address: str) -> str | None:
        """Normalize a MAC address to 12 uppercase hexadecimal characters."""

        if not isinstance(mac_address, str):
            return None

        normalized = re.sub(r"[:-]", "", mac_address.strip())

        if not re.fullmatch(r"[0-9A-Fa-f]{12}", normalized):
            return None

        return normalized.upper()

    def lookup(self, mac_address: str) -> str | None:
        """Return the manufacturer associated with a MAC address."""

        normalized = self._normalize_mac(mac_address)

        if normalized is None:
            return None

        oui = normalized[:6]

        return self.vendors.get(oui)
