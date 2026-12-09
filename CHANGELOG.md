# Changelog

## 0.2.5

- Minimal profile registers only the 11 Energy dashboard sensors on a new installation, rather than registering disabled auxiliaries.
- Existing auxiliary sensors are preserved on upgrade; an explicitly removed sensor is not recreated in minimal view. Full view can add optional measurements.
- Retain the single-inverter legacy alias IDs only when they are still registered. No automatic entity deletion, statistics purge, reset or Energy dashboard rewrite.

## 0.2.4

- Enable an 11-sensor Energy dashboard profile by default on new installations. Optional auxiliaries are disabled by default; existing auxiliary entities are hidden via the entity registry, never disabled or deleted. User-hidden legacy aliases stay hidden.
- Add a configuration options flow with 30/60/120-second cloud polling and a minimal-view switch.
- Add bounded failure retry delay and redacted diagnostics that distinguish successful cloud requests from observed value changes, without claiming verified inverter sample timestamps.
- Document recommended Energy dashboard sensor mapping and upstream cloud refresh limitations.
- Keep existing energy totals, statistic IDs, units, entity IDs and Energy preferences unchanged.

## 0.2.3

- Add Marketplace categories for solar/battery systems and energy metering, and cloud connectivity metadata.
- Document the built-in Marketplace installation flow and the existing-domain ownership limitation for history-preserving upgrades.
- No changes to sensor calculations, entity identifiers, stored energy values or migration behavior.

## 0.2.2

- Add native signed net-meter energy, for eight native energy sensors in new installations.
- Restore migrated helper totals with Decimal precision and preserve their total state class; do not reset a migrated counter when restore data is missing.
- Add a strict, opt-in offline migration tool for the standard 12-helper layout. Preserve entity IDs, registry UUIDs, historical statistics and Energy configuration; disable old helper entries for rollback.
- Hide a verified redundant single-device legacy alias group during assisted migration, without stopping its measurements or deleting its history.
- Add signed meter, restore and migration regression tests.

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
