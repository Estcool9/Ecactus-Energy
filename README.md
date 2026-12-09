# Ecactus Energy

Independent, community-maintained Home Assistant integration for Ecactus Ecos / Weiheng solar and battery systems.

**Read-only cloud monitoring** · Energy dashboard · History-safe upgrades · HACS

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Estcool9&repository=Ecactus-Energy&category=integration)

## Features

- One coordinated cloud polling loop per account with bounded retry/backoff and standard TLS verification.
- Aggregate PV, household, grid, meter, EPS and battery power, plus battery SOC.
- On a fresh single-inverter installation, no redundant per-inverter copies. Existing per-device entities are retained on upgrades; multi-inverter sites expose individual readings.
- Fresh installations automatically expose four directional power sensors (charge/discharge/import/export) and seven cumulative estimated kWh sensors (PV, home, EPS, charge, discharge, import, export).
- Missing samples remain unavailable rather than becoming false zero values. Native energy estimates do not integrate across long outages, failed updates or restarts.
- English and French setup, no device control or changes to battery settings.

## Install

Requires Home Assistant 2026.12 or later (first release tested against 2026.12.1). HACS is optional.

**HACS custom repository:** HACS > menu > Custom repositories > paste `https://github.com/Estcool9/Ecactus-Energy`, category Integration > download > restart Home Assistant. For manual installation, copy only `custom_components/ecactusecos` from this repository into your HA `custom_components` directory and restart. Search for **Ecactus Energy** under Add integration and choose your existing Ecos cloud region.

This repository is prepared for HACS; default catalog inclusion is subject to HACS review. It is not a Supervisor add-on.

### Existing Ecactus Ecos users — read before upgrading

The technical domain is deliberately **ecactusecos**. Back up HA (including Recorder), then replace the old component files in place. Do not remove the integration, delete its entry, rename entities, purge statistics or install both projects simultaneously. Existing raw sensor unique IDs and entry IDs are retained, including the legacy boolean-based sensor ID prefix. If matching existing template or integration helpers are found, those energy helpers are retained instead of creating parallel counters. Existing energy dashboards and units are not rewritten. See [migration guide](docs/MIGRATION.md).

## Energy dashboard

New users: select the native solar energy sensor for production, grid import/export energy for grid, battery discharge/charge energy for battery, and the battery SOC sensor. All native energy estimates are kWh with total_increasing state class. Grid direction uses signed meter power; positive meter = import, negative = export. Positive battery = charge, negative = discharge (validated against site power balance and battery SOC). For the Energy dashboard instantaneous battery flow, use its inversion option when needed; the raw signed sensor is unchanged. Verify sign convention against your model and the official app before using derived counters. These are sampled estimates, not certified billing meters or vendor lifetime counters.

## Roadmap

See [ROADMAP](docs/ROADMAP.md). Local access and control are not implemented or promised for any particular inverter. Issues and model-specific feedback welcome; remove credentials and personal information from logs.

## Attribution and license

Independent successor derived from [Ecactus Ecos Cloud](https://github.com/sjhoeksma/ecactus-ecos-cloud) by S.J. Hoeksma, under Apache-2.0. Retains the third-party `ecactus-ecos-client` dependency. See LICENSE and NOTICE. Not an official vendor product.
