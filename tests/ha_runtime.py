"""Run in Home Assistant's Python environment, no live credentials or API."""
import asyncio
from decimal import Decimal
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).parents[1]))

from custom_components.ecactusecos import async_migrate_entry
from custom_components.ecactusecos.client import ResilientEcactusEcos
from custom_components.ecactusecos.coordinator import EcactusCoordinator
from custom_components.ecactusecos.sensor import async_setup_entry, EnergySensor
from custom_components.ecactusecos.const import poll_interval
from custom_components.ecactusecos.diagnostics import async_get_config_entry_diagnostics
from homeassistant.helpers.entity_registry import RegistryEntryHider
from ecactusecos import EcactusEcos, EcactusEcosConnectionException
from yarl import URL


def fixture():
    values = {"batterySoc": 80, "batteryPower": -400, "meterPower": -100, "solarPower": 500}
    return SimpleNamespace(
        data={"values": values, "devices": {"d1": values}, "aliases": {"d1": "Inverter"}, "timestamp": 10},
        last_update_success=True,
    )


class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_native_fresh_and_legacy(self):
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                coordinator = fixture()
                entry = SimpleNamespace(data={"id": True} if legacy else {"id": "test", "native_energy": True}, runtime_data=coordinator, entry_id="test_entry", options={})
                registry = MagicMock()
                registry.async_get.return_value = SimpleNamespace(hidden_by=None)
                registry.async_get_entity_id.side_effect = lambda domain, platform, uid: ("sensor.ecactusecos_solar_power" if uid.endswith("_solarPower_rate") else "sensor." + uid) if legacy else None
                helpers = [SimpleNamespace(domain="integration", data={}, options={"source":"sensor.ecactusecos_solar_power"})] if legacy else []
                hass = SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda: helpers))
                add = MagicMock()
                with patch("custom_components.ecactusecos.sensor.er.async_get", return_value=registry):
                    await async_setup_entry(hass, entry, add)
                entities = add.call_args.args[0]
                self.assertEqual(len(entities), 14 if legacy else 11)
                self.assertEqual(len({entity.unique_id for entity in entities}), len(entities))
                self.assertEqual(sum(isinstance(e, EnergySensor) for e in entities), 0 if legacy else 6)
                if not legacy:
                    self.assertEqual(sum(e.entity_registry_enabled_default for e in entities), 11)
                    self.assertEqual(sum(not e.entity_registry_enabled_default for e in entities), 0)
                if legacy:
                    self.assertIn("ecactusecos_True_inverterSolarPower_rate", [e.unique_id for e in entities])

    async def test_energy_sensor_recovery(self):
        c = fixture()
        e = EnergySensor(c, SimpleNamespace(entry_id="test"), "test_energy", "solar_energy", "solarPower")
        e._restore_baseline(SimpleNamespace(native_unit_of_measurement="kWh", native_value=Decimal("12.5")))
        e._sample()
        c.data["timestamp"] = 70
        e._sample()
        self.assertAlmostEqual(float(e.native_value), 12.5 + 500 * 60 / 3_600_000, places=6)
        c.last_update_success = False
        e._sample()
        before = e.native_value
        c.last_update_success = True
        c.data["timestamp"] = 130
        e._sample()
        self.assertEqual(e.native_value, before)

    async def test_adopted_restore_exact_and_signed(self):
        c = fixture()
        entry = SimpleNamespace(entry_id="test")
        e = EnergySensor(c, entry, "existing", "solar_energy", "solarPower", adopted=True)
        self.assertIsNone(e.native_value)
        e._restore_baseline(None)
        self.assertIsNone(e.native_value)
        self.assertFalse(e.available)
        baseline = Decimal("3184.123456789012345678901234")
        e._restore_baseline(SimpleNamespace(native_unit_of_measurement="kWh", native_value=baseline))
        self.assertEqual(e.native_value, baseline)
        self.assertEqual(e.state_class.value, "total")
        e._sample()
        c.data["timestamp"] = 70
        e._sample()
        self.assertGreater(e.native_value, baseline)
        meter = EnergySensor(c, entry, "meter", "meter_energy", "meterPower", adopted=True)
        meter._restore_baseline(SimpleNamespace(native_unit_of_measurement="kWh", native_value=Decimal("-5.25")))
        self.assertEqual(meter.native_value, Decimal("-5.25"))
        meter._sample()
        c.data["timestamp"] = 130
        meter._sample()
        self.assertLess(meter.native_value, Decimal("-5.25"))

    async def test_retry(self):
        c = ResilientEcactusEcos("fake", "fake")
        with patch.object(EcactusEcos, "request", new=AsyncMock(side_effect=[EcactusEcosConnectionException("simulated"), {"ok": True}])) as req:
            self.assertEqual(await c.request("GET", URL("https://example.com/")), {"ok": True})
            self.assertEqual(req.await_count, 2)

    async def test_coordinator_normalization(self):
        client = MagicMock()
        client.is_authenticated.return_value = True
        client.get_device_ids.return_value = ["d1"]
        client._devices = {"d1": {}}
        client.actuals = AsyncMock(return_value={"d1": {"batterySoc": .8, "solarPower": 500, "batteryPower": -100, "meterPower": 200}})
        data = await EcactusCoordinator._fetch(SimpleNamespace(client=client))
        self.assertEqual(data["values"]["batterySoc"], 80)
        self.assertEqual(data["values"]["battery_charge_power"], 0)
        self.assertEqual(data["values"]["battery_discharge_power"], 100)
        self.assertIsNone(data["values"]["homePower"])

    async def test_poll_options_and_diagnostics(self):
        for value in (30, 60, 120):
            self.assertEqual(poll_interval({"poll_interval": value}), value)
        for value in (5, 0, "bad", None):
            self.assertEqual(poll_interval({"poll_interval": value}), 60)
        c = SimpleNamespace(last_success_at=None, last_change_at=None, _last_values=None)
        EcactusCoordinator._record_success(c, {"timestamp": 10, "values": {"solarPower": 500}})
        EcactusCoordinator._record_success(c, {"timestamp": 40, "values": {"solarPower": 500}})
        self.assertEqual(c.last_change_at, 10)
        self.assertEqual(c.last_success_at, 40)
        EcactusCoordinator._record_success(c, {"timestamp": 70, "values": {"solarPower": 600}})
        self.assertEqual(c.last_change_at, 70)
        c.data = {"devices": {"private-inverter": {}}, "values": {"solarPower": 600}}
        c.last_update_success = True
        d = await async_get_config_entry_diagnostics(None, SimpleNamespace(runtime_data=c, options={"poll_interval":30}))
        self.assertEqual(d["device_count"],1)
        self.assertFalse(d["source_timestamp_verified"])
        self.assertNotIn("private-inverter", str(d))
        self.assertNotIn("600", str(d["available_measurement_fields"]))

    async def test_existing_auxiliaries_are_hidden_not_disabled(self):
        c = fixture()
        entry = SimpleNamespace(data={"id":"test","native_energy":True}, runtime_data=c, entry_id="existing", options={})
        registry = MagicMock()
        registry.async_get_entity_id.side_effect = lambda domain, platform, uid: "sensor."+uid if "device_" not in uid and "inverter" not in uid else None
        registry.async_get.return_value = SimpleNamespace(hidden_by=None)
        hass = SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda: []))
        with patch("custom_components.ecactusecos.sensor.er.async_get",return_value=registry):
            await async_setup_entry(hass,entry,MagicMock())
        self.assertEqual(registry.async_update_entity.call_count,8)
        self.assertTrue(all(call.kwargs == {"hidden_by": RegistryEntryHider.INTEGRATION} for call in registry.async_update_entity.call_args_list))

    async def test_optional_profile_and_explicitly_removed_entities(self):
        for minimal, expected in ((True, 11), (False, 19)):
            with self.subTest(minimal=minimal):
                c = fixture()
                entry = SimpleNamespace(data={"id":"test","native_energy":True,"adopted_helpers":["meter_energy","eps_energy"]},
                                        runtime_data=c,entry_id="test",options={"minimal_view":minimal})
                registry = MagicMock()
                # Deleted registry entries are not returned by async_get_entity_id.
                registry.async_get_entity_id.return_value = None
                hass = SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda: []))
                add = MagicMock()
                with patch("custom_components.ecactusecos.sensor.er.async_get",return_value=registry):
                    await async_setup_entry(hass,entry,add)
                entities = add.call_args.args[0]
                self.assertEqual(len(entities),expected)
                self.assertEqual(sum(e.essential for e in entities),11)
                self.assertEqual(sum(isinstance(e,EnergySensor) for e in entities),6 if minimal else 8)
                self.assertFalse(any("inverter" in e.unique_id for e in entities))
                registry.async_update_entity.assert_not_called()

    async def test_migration(self):
        entry = SimpleNamespace(version=1, data={"host": "example.com", "username": "fake@example.com", "id": True})
        def update(target, **kw):
            target.version = kw["version"]
        manager = MagicMock()
        manager.async_update_entry.side_effect = update
        self.assertTrue(await async_migrate_entry(SimpleNamespace(config_entries=manager), entry))
        self.assertEqual(entry.data["id"], True)
        self.assertEqual(manager.async_update_entry.call_args.kwargs["version"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

