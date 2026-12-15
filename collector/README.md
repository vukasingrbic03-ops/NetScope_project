# NetScope – Python Collector

Python Collector is responsible for discovering devices on the local network and collecting basic network information.

## Features

- Local network configuration detection.
- Device discovery using ICMP ping.
- ARP-based device discovery.
- Device information merging.
- MAC address validation and normalization.
- Manufacturer identification using an offline IEEE OUI database.
- Duplicate and broadcast address filtering.

## Project structure

```text
collector/
├── app/
│   ├── discovery/
│   │   ├── arp.py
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

Devices discovered through either ping or ARP are preserved.

A successful ping indicates that a device responded to ICMP. A device that does not respond to ping is not necessarily offline.

## Platform support

- Windows: uses the native Windows ping executable and PowerShell for neighbour-table access.
- WSL: uses Windows networking tools to access the physical Windows network.
- Linux: uses native ping and Scapy for ARP scanning.

## Manufacturer database

The Collector uses `data/ouidb.json` for offline MAC manufacturer identification.

The database contains 40,693 MA-L (24-bit) assignments in the currently included version.

Database source:
https://github.com/jfisbein/ouidb-json

The database is a third-party mirror of IEEE registration data. It does not currently provide MA-M or MA-S prefix coverage.

The database is loaded locally, so manufacturer lookup does not require an internet connection.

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