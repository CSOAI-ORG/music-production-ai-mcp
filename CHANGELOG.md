# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.10] - Unreleased

### Changed

- Remote metering is disabled unless explicitly enabled with MEOK_ENABLE_REMOTE_METERING=1.
- Opted-in failures refuse the calculation; key prefixes no longer grant entitlement.
- Runtime descriptions now state the actual data handling and local limits.
- The unused MAC helper requires an explicit key; it is not independent attestation.
- Installation uses the implemented MCP v1 API (mcp>=1.0.0,<2).
- The static tempo schema and console-command documentation match the implementation.
- Unsupported blanket compliance, readiness and plan claims have been removed.

### Validation and release scope

- Calculation functions and music tables retain the behavior of published 1.0.9.
- Source tests, built distributions and native stdio calls are checked before publication.
- The publication workflow requires a manual request, matching version/source revision,
  successful validation and a separately verified PyPI trusted-publisher binding.
- No external evaluation, regulatory endorsement or fleet-wide audit is implied.

## [1.0.0] - 2026-05-07

### Added

- Initial public release
- Full MCP server implementation with stdio transport
- HMAC-SHA256 signed attestation support
- Comprehensive tool documentation
- PyPI package distribution
- MIT License

### Security

- Server-side API key validation
- Rate limiting per tier
- Input sanitization on all parameters
