"""Regression tests for the explicit offline helper adoption tool."""
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("migration", Path(__file__).parents[1] / "scripts/migrate_standard_helpers.py")
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.storage = self.root / ".storage"
        self.storage.mkdir()
        entries = [{"domain": migration.DOMAIN, "entry_id": "account", "version": 2, "data": {"id": "test"}}]
        entities, restore = [], []
        db = sqlite3.connect(self.root / "home-assistant_v2.db")
        db.executescript("CREATE TABLE states_meta (metadata_id INTEGER, entity_id TEXT); CREATE TABLE states (state_id INTEGER, metadata_id INTEGER, state TEXT); CREATE TABLE statistics_meta (statistic_id TEXT, unit_of_measurement TEXT, has_sum INTEGER)")
        def record(name, state):
            n = len(entities)
            db.execute("INSERT INTO states_meta VALUES (?,?)", (n,name))
            db.execute("INSERT INTO states VALUES (?,?,?)", (n,n,state))
        for key, name in migration.RAW.items():
            for alias, suffix in (("",key), ("legacy_", "legacy"+key[0].upper()+key[1:])):
                eid = f"sensor.ecactusecos_{alias}{name}"
                entities.append({"id":eid,"entity_id":eid,"platform":"ecactusecos","unique_id":f"ecactusecos_test_{suffix}_rate","config_entry_id":"account","device_id":"device","disabled_by":None,"hidden_by":None})
                record(eid,"42")
        for key, source in {**migration.ENERGY, **migration.POWER}.items():
            eid = "sensor."+key
            energy = key in migration.ENERGY
            domain = "integration" if energy else "template"
            options = {"source":source,"unit_prefix":"k","unit_time":"h","method":"trapezoidal"} if energy else {"state":sorted(migration.APPROVED_TEMPLATES[key])[0],"unit_of_measurement":"W"}
            entries.append({"domain":domain,"entry_id":key,"data":{},"options":options,"disabled_by":None})
            entities.append({"id":eid,"entity_id":eid,"platform":domain,"unique_id":key,"config_entry_id":key,"device_id":None,"disabled_by":None,"hidden_by":None,"capabilities":{"state_class":"total" if energy else "measurement"}})
            value = "12.34567890123456789012345678"
            record(eid,value)
            if energy:
                restore.append({"state":{"entity_id":eid},"extra_data":{"native_unit_of_measurement":"kWh","native_value":{"decimal_str":value}}})
                db.execute("INSERT INTO statistics_meta VALUES (?,?,1)", (eid,"Wh" if key=="solar_energy" else "kWh"))
        db.commit()
        db.close()
        for name,data in (("core.config_entries",{"entries":entries}),("core.entity_registry",{"entities":entities}),("core.restore_state",restore)):
            (self.storage/name).write_text(json.dumps({"data":data}))
        self.backup = self.root / "backup"
        self.backup.mkdir()
        for name in ("core.config_entries","core.entity_registry"):
            (self.backup/name).write_bytes((self.storage/name).read_bytes())

    def test_apply_preserves_ids_and_totals(self):
        before = json.loads((self.storage/"core.entity_registry").read_text())["data"]["entities"]
        db_before = (self.root/"home-assistant_v2.db").read_bytes()
        plan = migration.migrate(self.root,True,self.backup)
        after = json.loads((self.storage/"core.entity_registry").read_text())["data"]["entities"]
        self.assertEqual(len(plan["adopted"]),12)
        self.assertEqual(len(plan["legacy_hidden"]),7)
        self.assertEqual(plan["totals"]["solar_energy"]["statistics_unit"],"Wh")
        self.assertEqual([x["id"] for x in before],[x["id"] for x in after])
        self.assertEqual([x["entity_id"] for x in before],[x["entity_id"] for x in after])
        self.assertEqual((self.root/"home-assistant_v2.db").read_bytes(),db_before)
        self.assertTrue(all(x["platform"]=="ecactusecos" for x in after))

    def test_abort_if_restore_mismatch(self):
        p = self.storage/"core.restore_state"
        r = json.loads(p.read_text())
        r["data"][0]["extra_data"]["native_value"]["decimal_str"]="0"
        p.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError,"Restore and last Recorder value differ"):
            migration.migrate(self.root,True,self.backup)
        for name in ("core.config_entries","core.entity_registry"):
            self.assertEqual((self.storage/name).read_bytes(),(self.backup/name).read_bytes())

    def test_dry_run_changes_nothing(self):
        plan = migration.migrate(self.root)
        self.assertEqual(len(plan["adopted"]),12)
        for name in ("core.config_entries","core.entity_registry"):
            self.assertEqual((self.storage/name).read_bytes(),(self.backup/name).read_bytes())


if __name__ == "__main__":
    unittest.main()
