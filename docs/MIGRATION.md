# History-safe migration

1. Make a full Home Assistant backup including Recorder database, config entries, entity registry, device registry, restore-state store, and Energy preferences. Verify the backup.
2. Keep the existing Ecactus Ecos config entry. Replace the component directory in place and restart. Do not uninstall the previous entry through HA.
3. Migration from config entry v1 changes only the config entry unique_id to a string and version to 2; CONF_ID and all historical sensor unique IDs are preserved. v2 entries are accepted unchanged. Single-inverter per-device sensors already registered are preserved.
4. Existing template/Integration helpers that refer to registered aggregate sensors are detected and retained. The integration deliberately does not adopt other integrations' unique IDs or rewrite their Recorder statistics. Fresh installations get native automatic power and energy entities. If you have a partial custom helper configuration, review it manually rather than creating duplicate cumulative series.
5. Check every existing entity, your Energy settings, units, statistics and last recorded totals. If a helper's source is incorrect (e.g. battery discharge integrating charge power), edit that helper in place without resetting the total. Past erroneous values are not automatically recalculated. Ensure missing source states remain unavailable.
6. Rollback: restore component files compatible with config entry version 2 (or restore matching config entry backup as appropriate). Never blindly restore an older full database over newer measurements. Review backup/restore with HA stopped where required.

No automatic backfill is performed. Native estimates start from zero on first creation and restore from HA after restarts; they skip invalid samples and gaps longer than 150 seconds. Existing historical helper totals remain owned by their original helper integrations.
