
# NetScope Architecture

## Overview

NetScope is a local network monitoring system designed to discover
devices, monitor network availability, analyze network activity,
and visualize collected information.

## Current Architecture

### Network Configuration Analyzer

The first implemented component is the Network Configuration Analyzer.

Responsibilities:

- Detect the operating system environment.
- Retrieve local network configuration.
- Identify the active network interface.
- Calculate IPv4 network parameters.

### Execution Environments

NetScope currently supports two execution environments:

1. Native Linux
2. Ubuntu running inside WSL2

When running inside WSL2, the analyzer retrieves the Windows
network configuration through Windows PowerShell.

When running on native Linux, it retrieves network information
using Linux networking commands.

## Planned Architecture

- Python Collector: Network discovery and monitoring.
- Node.js / Express: Backend API.
- PostgreSQL: Persistent storage.
- Angular: Web dashboard.

## Development Principles

- Modular architecture.
- Separation of responsibilities.
- Automated testing.
- Cross-platform compatibility where possible.
- Incremental development using Git feature branches.
