# Roadmap

- **0.2.x** — cloud reliability, native read-only directional power and energy for new installations, compatibility with existing entity IDs, assisted standard-helper adoption, signed net-meter energy, regression tests and HACS packaging.
- **0.3.x** — safe reauthentication, further diagnostics, multi-inverter topology refresh and model coverage (basic polling options and redacted diagnostics shipped in 0.2.4).
- **0.4.x** — validated vendor energy counters, daily/monthly/yearly views, optional tariffs, self-consumption and autonomy calculations; avoid duplicate energy series.
- **0.5.x** — research documented LAN interfaces and Modbus support per device model; identify protocol and validate telemetry on test equipment.
- **0.6.x** — optional local-first transport with measured fallback only if a verified local protocol is available; read-only first.
- **1.0** — stable API and migration tests, community hardware coverage, documentation and reliability evidence.

Roadmap items are planned, not current features. No local protocol or battery write command is assumed. Do not share raw authenticated traffic or private inverter identifiers in public issues.

## Upstream issue coverage

- [Issue #3: slow telemetry](https://github.com/sjhoeksma/ecactus-ecos-cloud/issues/3): 0.2.4 adds configurable polling and response/change diagnostics. Cloud publication cadence remains outside the integration's control. Next: investigate verified source timestamps, official cumulative counters, and supported read-only local transport.
- [Issue #1: working mode control](https://github.com/sjhoeksma/ecactus-ecos-cloud/issues/1): the original public API client is read-only. Control remains a future investigation, dependent on documented supported commands and safety validation. No unsupported writes.
