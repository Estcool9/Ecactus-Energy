# Ecactus Energy

Independent, community-maintained Home Assistant integration for Ecactus Ecos / Weiheng solar and battery systems.

**Read-only cloud monitoring** · Energy dashboard · History-safe upgrades · Marketplace / HACS catalog

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Estcool9&repository=Ecactus-Energy&category=integration)

## Features

- One coordinated cloud polling loop per account with bounded retry/backoff and standard TLS verification.
- Aggregate PV, household, grid, meter, EPS and battery power, plus battery SOC.
- On a fresh single-inverter installation, no redundant per-inverter copies. Existing per-device entities are retained on upgrades; multi-inverter sites expose individual readings.
- Fresh installations automatically expose four directional power sensors (charge/discharge/import/export) and eight estimated kWh sensors (PV, home, EPS, signed net meter, charge, discharge, import, export).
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

New users: select the native solar energy sensor for production, grid import/export energy for grid, battery discharge/charge energy for battery, and the battery SOC sensor. Native energy estimates are kWh. New nonnegative counters use total_increasing; the signed net meter and adopted historical Integration helpers use total to preserve their existing semantics. Do not select the signed net meter in place of separate grid import/export counters. Grid direction uses signed meter power; positive meter = import, negative = export. Positive battery = charge, negative = discharge (validated against site power balance and battery SOC). For the Energy dashboard instantaneous battery flow, use its inversion option when needed; the raw signed sensor is unchanged. Verify sign convention against your model and the official app before using derived counters. These are sampled estimates, not certified billing meters or vendor lifetime counters.

## Roadmap

See [ROADMAP](docs/ROADMAP.md). Local access and control are not implemented or promised for any particular inverter. Issues and model-specific feedback welcome; remove credentials and personal information from logs.

## Attribution and license

Independent successor derived from [Ecactus Ecos Cloud](https://github.com/sjhoeksma/ecactus-ecos-cloud) by S.J. Hoeksma, under Apache-2.0. Retains the third-party `ecactus-ecos-client` dependency. See LICENSE and NOTICE. Not an official vendor product.
