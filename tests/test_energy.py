"""Offline regression tests, independent of HA and credentials."""
import importlib.util
from pathlib import Path
import sys
import unittest

spec = importlib.util.spec_from_file_location("energy", Path(__file__).parents[1] / "custom_components/ecactusecos/energy.py")
energy = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = energy
spec.loader.exec_module(energy)


class EnergyTests(unittest.TestCase):
    def test_signs(self):
        self.assertEqual(energy.split_power({"batteryPower": -400, "meterPower": -100}), {"battery_charge_power": 0, "battery_discharge_power": 400, "grid_import_power": 0, "grid_export_power": 100})
        self.assertEqual(energy.split_power({"batteryPower": 500, "meterPower": 200})["battery_charge_power"], 500)
        self.assertEqual(energy.split_power({"batteryPower": 500, "meterPower": 200})["grid_import_power"], 200)

    def test_charge_discharge_energy_direction(self):
        # Synthetic balanced solar charging and nighttime discharging samples.
        charge = energy.EnergyAccumulator(100)
        discharge = energy.EnergyAccumulator(200)
        for t, watts in [(0, 1200), (60, 1200), (120, 0), (180, -600), (240, -600)]:
            p = energy.split_power({"batteryPower": watts, "meterPower": 0})
            charge.add(p["battery_charge_power"], t)
            discharge.add(p["battery_discharge_power"], t)
        self.assertAlmostEqual(charge.total, 100 + 1800 / 60000)
        self.assertAlmostEqual(discharge.total, 200 + 900 / 60000)
        self.assertEqual(energy.split_power({"batteryPower": 0, "meterPower": 0}),
                         {"battery_charge_power": 0, "battery_discharge_power": 0,
                          "grid_import_power": 0, "grid_export_power": 0})

    def test_missing_not_zero(self):
        self.assertTrue(all(v is None for v in energy.split_power({}).values()))
        self.assertIsNone(energy.number(float("nan")))
        self.assertIsNone(energy.number(True))

    def test_aggregate(self):
        aggregate, per_device = energy.normalize_measurements({"a": {"solarPower": 100, "batterySoc": .8}, "b": {"solarPower": 200, "batterySoc": .7}})
        self.assertEqual(aggregate["solarPower"], 300)
        self.assertEqual(aggregate["batterySoc"], 70)
        self.assertIsNone(aggregate["homePower"])
        self.assertEqual(per_device["a"]["batterySoc"], 80)

    def test_incomplete_aggregate(self):
        aggregate, _ = energy.normalize_measurements({"a": {"solarPower": 10}, "b": {}})
        self.assertIsNone(aggregate["solarPower"])

    def test_energy_and_gaps(self):
        meter = energy.EnergyAccumulator(42)
        self.assertEqual(meter.add(1000, 0), 42)
        self.assertAlmostEqual(meter.add(1000, 60), 42 + 1/60)
        before = meter.total
        self.assertEqual(meter.add(None, 120), before)
        self.assertEqual(meter.add(1000, 180), before)
        self.assertEqual(meter.add(1000, 1000), before)
        self.assertEqual(meter.add(1000, 1000), before)
        self.assertAlmostEqual(meter.add(1000, 1060), before + 1/60)

    def test_signed_meter(self):
        meter = energy.EnergyAccumulator(signed=True)
        meter.add(-1000, 0)
        meter.add(-1000, 60)
        self.assertAlmostEqual(meter.total, -1 / 60)
        meter.add(1000, 120)
        meter.add(1000, 180)
        self.assertAlmostEqual(meter.total, 0)

    def test_legacy_id(self):
        self.assertEqual(energy.legacy_device_key("Inverter", "batterySoc"), "inverterBatterySoc")
        self.assertEqual(energy.name_key("inverterBatterySoc"), "inverter_battery_soc")


if __name__ == "__main__":
    unittest.main()
