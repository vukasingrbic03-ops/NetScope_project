
# NetScope – Python Collector

Python Collector is responsible for discovering devices on the local network and collecting basic network information.

## Features

- Local network configuration detection.
- Device discovery using ICMP ping.
- ARP-based device discovery.
- Device information merging.
- MAC address validation and normalization.
- Manufacturer identification using an offline IEEE OUI database.
- Hostname resolution using DNS reverse lookup (PTR).
- NetBIOS hostname discovery as a DNS fallback.
- Local machine identification using its active network configuration.
- Duplicate and broadcast address filtering.

## Project structure

```text
collector/
├── app/
│   ├── discovery/
│   │   ├── arp.py
│   │   ├── hostname.py
│   │   ├── ping.py
│   │   ├── scanner.py
│   │   └── vendor.py
│   ├── models/
│   │   └── device.py
│   ├── network/
│   │   └── network_config.py
│   └── main.py
├── data/
│   └── ouidb.json
├── tests/
└── requirements.txt
```

## Device discovery

The `NetworkScanner` coordinates multiple discovery mechanisms:

1. `PingScanner` sends ICMP echo requests to usable IP addresses.
2. `ARPScanner` retrieves MAC address information from the ARP/neighbour table.
3. Results are merged using IP addresses as unique identifiers.
4. `VendorLookup` identifies manufacturers using MAC address prefixes.
5. `HostnameResolver` enriches devices with hostname information.

Devices discovered through either ping or ARP are preserved.

A successful ping indicates that a device responded to ICMP. A device that does not respond to ping is not necessarily offline.

## Hostname resolution

The `HostnameResolver` uses the following resolution order:

1. Local identity check: compares the device IP address with the local machine's active network IP address. If they match, the local hostname is returned.
2. DNS reverse lookup: sends a PTR query to resolve the IP address into a hostname.
3. NetBIOS fallback: uses `nbtstat` to retrieve a NetBIOS computer name when DNS resolution fails.

The local network identity is cached by the resolver to avoid repeatedly querying the network configuration.

DNS queries and NetBIOS commands use timeouts to prevent discovery from waiting indefinitely.

Hostname resolution is best-effort. Some devices do not expose DNS PTR records or support NetBIOS, so their hostname may remain unavailable.

## Platform support

- Windows: uses the native Windows ping executable, PowerShell for neighbour-table access, and `nbtstat` for NetBIOS resolution.
- WSL: uses Windows networking tools to access the physical Windows network, including `nbtstat.exe`.
- Linux: uses native ping and Scapy for ARP scanning. NetBIOS resolution requires a supported `nbtstat` executable.

## Manufacturer database

The Collector uses `data/ouidb.json` for offline MAC manufacturer identification.

The database contains 40,693 MA-L (24-bit) assignments in the currently included version.

Database source:
https://github.com/jfisbein/ouidb-json

The database is a third-party mirror of IEEE registration data. It does not currently provide MA-M or MA-S prefix coverage.

The database is loaded locally, so manufacturer lookup does not require an internet connection.

## Dependencies

Install the Collector dependencies using:

```bash
pip install -r collector/requirements.txt
```

The requirements include:

- `scapy` for ARP discovery on Linux.
- `dnspython` for DNS reverse lookups.

## Running tests

From the project root:

```bash
python3 -m unittest discover -s collector/tests -v
```

## Running a network scan

Example:

```python
from collector.app.discovery.scanner import NetworkScanner

scanner = NetworkScanner("192.168.1.0/24")
devices = scanner.scan()

for device in devices:
    print(device)
```

Only scan networks that you own or have explicit permission to monitor.
