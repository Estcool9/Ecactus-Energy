"""Strict opt-in offline migration of the standard Ecactus energy helper layout.

Run on a STOPPED HA configuration copy first. Back up the entire configuration
and Recorder database. This tool never changes the Recorder or Energy settings.
No credentials or raw configuration are printed. Only the exact supported
helper layout is migrated; unsupported or inconsistent installations abort.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile

DOMAIN = "ecactusecos"
RAW = {"batterySoc": "battery_soc", "batteryPower": "battery_power", "epsPower": "eps_power",
       "gridPower": "grid_power", "homePower": "home_power", "meterPower": "meter_power",
       "solarPower": "solar_power"}
ENERGY = {
    "solar_energy": "sensor.ecactusecos_solar_power",
    "home_energy": "sensor.ecactusecos_home_power",
    "meter_energy": "sensor.ecactusecos_meter_power",
    "eps_energy": "sensor.ecactusecos_eps_power",
    "battery_charge_energy": "sensor.battery_charge_power",
    "battery_discharge_energy": "sensor.battery_discharge_power",
    "grid_import_energy": "sensor.grid_import_power",
    "grid_export_energy": "sensor.grid_export_power",
}
POWER = {
    "battery_charge_power": "sensor.ecactusecos_battery_power",
    "battery_discharge_power": "sensor.ecactusecos_battery_power",
    "grid_import_power": "sensor.ecactusecos_meter_power",
    "grid_export_power": "sensor.ecactusecos_meter_power",
}
APPROVED_TEMPLATES = {
    "battery_charge_power": {"{{ max(0, states('sensor.ecactusecos_battery_power') | float(0)) }}",
        "{% set p = states('sensor.ecactusecos_battery_power') | float(0) %} {{ max(0, 0 - p) }}"},
    "battery_discharge_power": {"{{ max(0, -(states('sensor.ecactusecos_battery_power') | float(0))) }}",
        "{% set p = states('sensor.ecactusecos_battery_power') | float(0) %} {{ max(0, p) }}"},
    "grid_import_power": {"{% set power = states('sensor.ecactusecos_meter_power') | float(0) %} {{ [0, power] | max }}"},
    "grid_export_power": {"{% set power = states('sensor.ecactusecos_meter_power') | float(0) %} {{ [0, -power] | max }}"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decimal(value):
    if isinstance(value, dict):
        value = value.get("decimal_str")
    if value is None or isinstance(value, bool):
        raise ValueError("Missing or invalid restore value")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Invalid numerical value") from exc
    require(result.is_finite(), "Nonfinite numerical value")
    return result


def read(path):
    return json.loads(path.read_text())


def replace(path, obj):
    st = path.stat()
    fd, temp = tempfile.mkstemp(prefix="." + path.name + ".ecactus-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as out:
            json.dump(obj, out, ensure_ascii=False, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.chmod(temp, st.st_mode & 0o777)
        if hasattr(os, "chown"):
            os.chown(temp, st.st_uid, st.st_gid)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def migrate(root, apply=False, backup=None):
    """Prepare a plan and optionally apply only two storage files."""
    storage = root / ".storage"
    config_path = storage / "core.config_entries"
    registry_path = storage / "core.entity_registry"
    cfg, reg = read(config_path), read(registry_path)
    entries = cfg["data"]["entries"]
    entities = reg["data"]["entities"]
    ec = [e for e in entries if e["domain"] == DOMAIN]
    require(len(ec) == 1, "Exactly one Ecactus entry is required")
    entry = ec[0]
    require(entry["version"] == 2 and not entry.get("disabled_by"), "Unsupported entry or disabled Ecactus")
    require(not entry["data"].get("adopted_helpers") and not entry["data"].get("native_energy"),
            "Native energy already enabled; do not run migration twice")
    account = entry["data"]["id"]
    raw = [e for e in entities if e.get("config_entry_id") == entry["entry_id"] and e.get("platform") == DOMAIN]
    by_uid = {e["unique_id"]: e for e in raw}
    aggregates = {}
    for key, name in RAW.items():
        e = by_uid.get(f"{DOMAIN}_{account}_{key}_rate")
        require(e is not None and e["entity_id"] == f"sensor.{DOMAIN}_{name}",
                f"Unexpected aggregate entity: {name}")
        require(not e.get("disabled_by"), f"Aggregate entity disabled: {name}")
        aggregates[key] = e
    device = aggregates["solarPower"].get("device_id")
    require(device and all(e.get("device_id") == device for e in aggregates.values()),
            "Aggregate sensors do not share one device")
    restore = {r["state"]["entity_id"]: r for r in read(storage / "core.restore_state")["data"]}
    by_id = {e["entity_id"]: e for e in entities}
    entry_by_id = {e["entry_id"]: e for e in entries}
    totals = {}
    moved = []
    helper_ids = set()
    db = sqlite3.connect("file:" + str(root / "home-assistant_v2.db") + "?mode=ro", uri=True, timeout=10)
    try:
        def latest(entity_id):
            row = db.execute(
                "SELECT s.state FROM states s JOIN states_meta m ON s.metadata_id=m.metadata_id "
                "WHERE m.entity_id=? ORDER BY s.state_id DESC LIMIT 1", (entity_id,)).fetchone()
            require(row is not None, f"Missing Recorder state: {entity_id}")
            return decimal(row[0])

        for key in (*POWER, *ENERGY):
            entity_id = f"sensor.{key}"
            e = by_id.get(entity_id)
            expected = "integration" if key in ENERGY else "template"
            require(e is not None and e["platform"] == expected and not e.get("disabled_by"),
                    f"Unexpected or disabled helper: {entity_id}")
            owner = entry_by_id.get(e["config_entry_id"])
            require(owner is not None and owner["domain"] == expected and not owner.get("disabled_by"),
                    f"Unexpected helper config: {entity_id}")
            require(sum(x.get("config_entry_id") == owner["entry_id"] for x in entities) == 1,
                    f"Helper entry has other entities: {entity_id}")
            require(owner["entry_id"] not in helper_ids, "Multiple helpers share one entry")
            options = {**owner.get("data", {}), **owner.get("options", {})}
            target_uid = f"{DOMAIN}_{account}_{key}"
            require(not any(x["platform"] == DOMAIN and x["unique_id"] == target_uid for x in entities),
                    f"Native entity already exists: {entity_id}")
            if key in ENERGY:
                require(options.get("source") == ENERGY[key] and options.get("unit_prefix") == "k"
                        and options.get("unit_time") == "h" and options.get("method") == "trapezoidal",
                        f"Unsupported integration helper settings: {entity_id}")
                require(e.get("capabilities", {}).get("state_class") == "total",
                        f"Unexpected energy state class: {entity_id}")
                old = restore.get(entity_id, {}).get("extra_data", {})
                require(old.get("native_unit_of_measurement") == "kWh", f"Missing kWh restore: {entity_id}")
                baseline = decimal(old.get("native_value"))
                require(baseline == latest(entity_id), f"Restore and last Recorder value differ: {entity_id}")
                require(key == "meter_energy" or baseline >= 0, f"Negative cumulative energy: {entity_id}")
                meta = db.execute("SELECT unit_of_measurement,has_sum FROM statistics_meta WHERE statistic_id=?",
                                  (entity_id,)).fetchone()
                require(meta is not None and meta[0] in ("Wh", "kWh") and meta[1] == 1,
                        f"Missing compatible historical statistics: {entity_id}")
                totals[key] = {"value": str(baseline), "native_unit": "kWh", "statistics_unit": meta[0]}
            else:
                normalized = " ".join(options.get("state", "").split())
                require(normalized in APPROVED_TEMPLATES[key], f"Unsupported custom template: {entity_id}")
                require(options.get("unit_of_measurement") == "W", f"Unexpected power unit: {entity_id}")
                require(e.get("capabilities", {}).get("state_class") == "measurement",
                        f"Unexpected power state class: {entity_id}")
            helper_ids.add(owner["entry_id"])
            owner["disabled_by"] = "user"
            e["platform"] = DOMAIN
            e["config_entry_id"] = entry["entry_id"]
            e["config_subentry_id"] = None
            e["unique_id"] = target_uid
            e["device_id"] = device
            e["original_name"] = key.replace("_", " ").title()
            moved.append(entity_id)

        # Hide exactly one complete legacy alias group with matching values.
        # They continue to run and retain every registry and statistic ID.
        aliases = [e for e in raw if e not in aggregates.values()]
        hidden = []
        prefix = f"{DOMAIN}_{account}_"
        groups = {}
        for e in aliases:
            uid = e["unique_id"]
            for key in RAW:
                suffix = key[0].upper() + key[1:] + "_rate"
                if uid.startswith(prefix) and uid.endswith(suffix):
                    alias = uid[len(prefix):-len(suffix)]
                    groups.setdefault(alias, {})[key] = e
        if len(aliases) == len(RAW) and len(groups) == 1:
            group = next(iter(groups.values()))
            if set(group) == set(RAW) and all(latest(group[k]["entity_id"]) == latest(aggregates[k]["entity_id"]) for k in RAW):
                for e in group.values():
                    if not e.get("hidden_by"):
                        e["hidden_by"] = "user"
                    hidden.append(e["entity_id"])
        entry["data"]["native_energy"] = True
        entry["data"]["adopted_helpers"] = sorted([*POWER, *ENERGY])
    finally:
        db.close()

    plan = {"adopted": sorted(moved), "legacy_hidden": sorted(hidden), "totals": totals,
            "disabled_helper_entries": len(helper_ids)}
    if apply:
        require(backup is not None and backup.is_dir(), "A verified backup directory is required")
        for path in (config_path, registry_path):
            require((backup / path.name).is_file() and (backup / path.name).read_bytes() == path.read_bytes(),
                    "Backup does not match stopped configuration")
        try:
            replace(config_path, cfg)
            replace(registry_path, reg)
        except BaseException:
            for path in (config_path, registry_path):
                shutil.copy2(backup / path.name, path)
            raise
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirmed-stopped", action="store_true")
    parser.add_argument("--backup", type=Path)
    args = parser.parse_args()
    if args.apply and not args.confirmed_stopped:
        parser.error("--apply requires --confirmed-stopped and verified backup")
    try:
        plan = migrate(args.config, args.apply, args.backup)
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        parser.exit(1, f"Migration aborted: {exc}\n")
    print(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()

