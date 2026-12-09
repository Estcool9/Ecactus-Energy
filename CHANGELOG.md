# Changelog

## 0.2.1

- Correct battery power direction: positive charge, negative discharge, verified against live power balance and state-of-charge changes.
- Preserve all raw and native sensor identifiers and cumulative counter totals; prior misclassified energy is not rewritten.
- Add a charge/discharge energy regression test and update the migration guide for existing helpers.

## 0.2.0 — initial independent release

- Resilient cloud polling with bounded transport retries and one coordinator.
- Preserve legacy account entries, raw sensor identifiers, per-device sensors, and linked energy helpers.
- No redundant device sensors for new single-inverter setups.
- Native directional power and seven cumulative estimated energy sensors for fresh installations.
- Restore native energy counters and avoid integration through missing/long-gap samples.
- UI setup in English/French; HACS manifests, checks, license and migration documentation.

Cloud only; no local or write controls. Existing helper history is preserved, not repaired retroactively.
