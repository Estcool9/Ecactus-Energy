# Ecactus Energy

Independent, community-maintained Home Assistant integration for Ecactus Ecos / Weiheng solar and battery systems.

**Read-only cloud monitoring** · Energy dashboard · History-safe upgrades · Marketplace / HACS catalog

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Estcool9&repository=Ecactus-Energy&category=integration)

## Features

- One coordinated cloud polling loop per account with bounded retry/backoff and standard TLS verification.
- Aggregate PV, household, grid, meter, EPS and battery power, plus battery SOC.
- On a fresh single-inverter installation, no redundant per-inverter copies. Existing per-device entities are retained on upgrades; multi-inverter sites expose individual readings.
- Fresh installations enable exactly 11 Energy dashboard sensors: six energy totals, four signed or unsigned power measurements, and battery SOC. Eight additional auxiliary measurement entities are not registered in minimal view; turn off minimal view to create them. On upgraded installations, minimal view hides existing auxiliary entities without disabling them, so historical data and automations continue to work.
- Configurable cloud polling every 30, 60 (default), or 120 seconds, bounded retries and a 120-second failure retry delay. Privacy-safe diagnostics distinguish time since a successful request from time since values changed.
- Missing samples remain unavailable rather than becoming false zero values. Native energy estimates do not integrate across long outages, failed updates or restarts.
- English and French setup, no device control or changes to battery settings.

## Install

Requires Home Assistant 2026.12 or later (first release tested against 2026.12.1). The built-in Marketplace replaces HACS starting with Home Assistant 2026.11.

**New installations:** Open Settings > Marketplace > Add from link, connect GitHub if prompted, and enter `https://github.com/Estcool9/Ecactus-Energy`. Select Integration if prompted. Open the Ecactus Energy listing, install the release, then restart if requested. Search for **Ecactus Energy** under Add integration and choose your Ecos cloud region.

This repository is distributed via the Marketplace custom-repository mechanism. Default catalog inclusion is subject to review by the HACS team. It is not a Supervisor add-on.

**Important for existing installations:** The Marketplace cannot install a second repository that owns the same integration domain. If the original Ecactus Ecos repository is still marked Installed, do not click Install or Uninstall as a way to transfer ownership; follow the migration guide below. Adding a repository to the catalog does not transfer installed-repository ownership. See [distribution notes](docs/DISTRIBUTION.md).

### Existing Ecactus Ecos users — read before upgrading

The technical domain is deliberately **ecactusecos**. Back up HA (including Recorder), then replace the old component files in place. Do not remove the integration, delete its entry, rename entities, purge statistics or install both projects simultaneously. Existing raw sensor unique IDs and entry IDs are retained, including the legacy boolean-based sensor ID prefix. If matching existing template or integration helpers are found, those energy helpers are retained instead of creating parallel counters by default. From 0.2.2, an explicit, offline migration tool is available for the strictly validated standard 12-helper layout. It keeps existing entity IDs and cumulative values, and hides one verified redundant legacy inverter alias group without deleting it. See the migration guide. Existing energy dashboards and units are not rewritten. See [migration guide](docs/MIGRATION.md).

## Energy dashboard

Under **Settings > Dashboards > Energy**, add the following sources. The names shown below are the default IDs for a fresh single-account install; if upgrading, select your original entity IDs instead (do not create replacements).

| Energy source | Energy sensor (kWh) | Optional live power (W) |
| --- | --- | --- |
| Solar panels | `sensor.ecactusecos_solar_energy` | `sensor.ecactusecos_solar_power` |
| Electricity grid import | `sensor.ecactusecos_grid_import_energy` | `sensor.ecactusecos_meter_power` (positive import) |
| Electricity grid export | `sensor.ecactusecos_grid_export_energy` | Same signed meter, negative export |
| Battery charge | `sensor.ecactusecos_battery_charge_energy` | `sensor.ecactusecos_battery_power` (positive charge) |
| Battery discharge | `sensor.ecactusecos_battery_discharge_energy` | Same signed battery, negative discharge |
| Home consumption | `sensor.ecactusecos_home_energy` | `sensor.ecactusecos_home_power` |

For battery state of charge select `sensor.ecactusecos_battery_soc` (%). Set the battery power sign convention in the Energy dashboard accordingly. Use a single signed power sensor for the grid and battery, not both a signed sensor and its directional components. Configure an independent whole-home meter only if the Ecos home reading actually represents your entire home. It overrides calculated home consumption; do not add it again as an individual device. Existing Energy preferences are never automatically rewritten.

All native energy estimates are kWh. New nonnegative counters use total_increasing; the signed net meter and adopted historical Integration helpers use total to preserve their existing semantics. Do not select the signed net meter instead of separate grid import/export totals. `gridPower` is not the signed site meter; use `meterPower` for import/export. Verify power direction and topology against your inverter model and official app.

The eight optional entities are EPS power/energy, inverter grid power, signed net meter energy, battery charge/discharge power and grid import/export power. Multi-inverter breakdowns are also optional. In Settings > Devices & services > Ecactus Energy > Configure, turn off Minimal Energy dashboard sensor view to unhide previously enabled auxiliaries. New auxiliary entities are created only when the full view is requested. Existing registered auxiliaries are retained to protect upgrades. Explicitly retired entities are not recreated in minimal view. No Recorder statistics are deleted by the integration.

### Cloud refresh rate and accuracy

The original project's [issue #3](https://github.com/sjhoeksma/ecactus-ecos-cloud/issues/3) reports 4–5 minute cloud telemetry updates. Observations from a real installation are consistent with that behavior. The request interval and actual inverter publication interval are distinct. Select 30 seconds in the integration options for a faster check, 60 seconds (default) for normal use, or 120 seconds for lower API load. A failed cloud update is retried after a longer delay rather than hammering the service. No sub-minute source publication cadence is guaranteed. Download integration diagnostics to distinguish the time since a successful response from the time since an observed value change; neither is a verified source timestamp. Repeated unchanged measurements may be valid. Native counters estimate energy from sampled power; no measurement is invented during outages or long gaps. A documented, validated local transport or vendor energy counters would improve accuracy more than excessive polling. No arbitrary battery mode control is provided.

## Roadmap

See [ROADMAP](docs/ROADMAP.md). Local access and control are not implemented or promised for any particular inverter. Issues and model-specific feedback welcome; remove credentials and personal information from logs.

## Attribution and license

Independent successor derived from [Ecactus Ecos Cloud](https://github.com/sjhoeksma/ecactus-ecos-cloud) by S.J. Hoeksma, under Apache-2.0. Retains the third-party `ecactus-ecos-client` dependency. See LICENSE and NOTICE. Not an official vendor product.
