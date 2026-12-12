# NetScope - Requirements

## NS-001: Local Network Configuration Analyzer

### Description
The system shall detect and analyze the local network configuration.

### Functional Requirements

- FR-001: Detect whether the application is running on Linux or WSL2.
- FR-002: Retrieve the active Windows network configuration when running inside WSL2.
- FR-003: Retrieve the Linux network configuration when running on native Linux.
- FR-004: Identify the network interface.
- FR-005: Retrieve the IPv4 address and subnet prefix.
- FR-006: Retrieve the default gateway.
- FR-007: Calculate the subnet mask.
- FR-008: Calculate the network address.
- FR-009: Calculate the broadcast address.
- FR-010: Calculate the usable IP address range.
- FR-011: Calculate the number of usable addresses.

### Non-Functional Requirements

- NFR-001: The module should use Python standard libraries.
- NFR-002: The module should support Python 3.12+.
- NFR-003: The module should support WSL2 and native Linux.
- NFR-004: Network calculations should be covered by automated tests.
- NFR-005: Errors should be reported without an unhandled application crash.

### Acceptance Criteria

- The analyzer correctly detects the WSL2 environment.
- The analyzer retrieves the Windows Wi-Fi configuration from WSL2.
- The analyzer correctly calculates IPv4 network parameters.
- All automated unit tests pass.