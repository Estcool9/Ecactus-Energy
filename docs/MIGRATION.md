# History-safe migration

1. Make a full Home Assistant backup including Recorder database, config entries, entity registry, device registry, restore-state store, and Energy preferences. Verify the backup.
2. Keep the existing Ecactus Ecos config entry. Replace the component directory in place and restart. Do not uninstall the previous entry through HA.
3. Migration from config entry v1 changes only the config entry unique_id to a string and version to 2; CONF_ID and all historical sensor unique IDs are preserved. v2 entries are accepted unchanged. Single-inverter per-device sensors already registered are preserved.
4. Existing template/Integration helpers that refer to registered aggregate sensors are detected and retained. The integration deliberately does not adopt other integrations' unique IDs or rewrite their Recorder statistics. Fresh installations get native automatic power and energy entities. If you have a partial custom helper configuration, review it manually rather than creating duplicate cumulative series.
5. Check every existing entity, your Energy settings, units, statistics and last recorded totals. If a helper's source is incorrect (e.g. battery discharge integrating charge power), edit that helper in place without resetting the total. Past erroneous values are not automatically recalculated. Ensure missing source states remain unavailable.
6. Rollback: restore component files compatible with config entry version 2 (or restore matching config entry backup as appropriate). Never blindly restore an older full database over newer measurements. Review backup/restore with HA stopped where required.

### Battery direction correction in 0.2.1

Cloud battery power is positive while charging and negative while discharging on the validated model. Version 0.2.0 reversed native directional sensors. Version 0.2.1 corrects the interpretation without renaming or resetting their energy counters. Existing template helpers are not rewritten by the integration: if they used the old convention, change charge to `max(0, power)` and discharge to `max(0, -power)` in place; keep the associated Integration helpers and statistics IDs. Previous misclassified energy stays in historical records. Review any automations that relied on the old directional values. Raw battery power, grid sign, Energy dashboard configuration and SOC are unchanged.

No automatic backfill is performed. Native estimates start from zero on first creation and restore from HA after restarts; they skip invalid samples and gaps longer than 150 seconds. Existing historical helper totals remain owned by their original helper integrations.

## Optional standard helper adoption (0.2.2)

Fresh installs create four directional power sensors and eight estimated energy sensors automatically. Existing installations are conservative: their helpers remain unchanged unless an administrator explicitly migrates the supported layout.

The advanced offline tool [scripts/migrate_standard_helpers.py](../scripts/migrate_standard_helpers.py) supports one Ecactus account, the exact standard aggregate entity IDs, the eight trapezoidal kWh Integration helpers and four simple directional Template helpers listed in the script. It checks every energy helper's saved native value against the last Recorder value and verifies historical statistics metadata. Other layouts or inconsistent values abort. It does not edit Recorder or Energy dashboard preferences, and does not delete any entity or helper entry. It reassigns the 12 entity registry entries in place to the Ecactus integration, preserving their entity IDs and registry UUIDs, disables the previous helper entries for rollback, and hides a verified complete single-inverter duplicate group while continuing to update those sensors. Technical unique IDs and config-entry ownership of adopted helpers change; device associations move to Ecactus. Review device-based automations before proceeding.

**This is an advanced, opt-in offline migration, not an automatic HACS update.** Tested on HA 2026.12.1. Make and verify a full backup including Recorder and all storage files, stop Home Assistant, and first run the tool on a private stopped configuration copy. Inspect the dry-run plan, which contains local counter totals. Do not post that plan publicly.

Example dry run (with the stopped configuration directory as argument):
```sh
python3 scripts/migrate_standard_helpers.py /path/to/stopped/config
```

For application, a private backup directory must contain byte-identical copies of core.config_entries and core.entity_registry from the stopped configuration, in addition to your separately verified full backup. Replace the component with 0.2.2 or newer and run only while HA is stopped:
```sh
python3 scripts/migrate_standard_helpers.py /path/to/stopped/config --apply --confirmed-stopped --backup /path/to/private/backup
```

Restart and verify all adopted IDs, exact initial energy totals, historical statistics, device automations and Energy settings. Migrated sensors retain the existing total state class and kWh state unit; compatible historical statistics units (including Wh) are left alone. Meter energy is signed. A migrated counter with missing or invalid restore data remains unavailable rather than starting at zero. Do not delete the disabled former helper entries until you have a verified rollback strategy. If rollback is necessary, stop HA and restore the matching pre-migration component and registry/config entries; retain current Recorder history. A later rollback must also transfer the current counter totals back to the former helpers, so seek assistance rather than blindly restoring old state files.

Historical misclassified battery values are not rewritten. Native integration intentionally skips unavailable samples, restarts and long gaps rather than fabricating energy.

## Minimal profile (0.2.4)

The new-install default is 11 enabled Energy dashboard sensors. Optional entities are disabled only when first registered; previously active auxiliary entities are hidden using the HA entity registry, not disabled. Their existing states, IDs, Recorder statistics and automations are retained. The Configure option Minimal Energy dashboard sensor view can be turned off to unhide integration-hidden auxiliaries. User-hidden aliases are untouched. No Energy preferences or counter baselines are changed.

## Compact registration (0.2.5)

A new minimal installation registers only 11 essential entities. Existing registered optional entities are intentionally preserved on upgrade to avoid breaking references. A site administrator who wants to retire old optional sensors must first audit references and back up Recorder, the entity registry and restore data. Remove only unused entities using a validated migration; do not purge their statistics. Explicitly removed auxiliaries are not recreated in minimal view. Full view can register optional sensors again, but retired counters no longer accumulate while absent and their previous totals require valid restore data or an assisted recovery from backup. Never reset a migrated counter to zero. Do not remove the Home Assistant Energy-managed inverted battery sensor when the dashboard uses it.
