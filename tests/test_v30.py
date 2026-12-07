import tempfile,unittest
from pathlib import Path
from src.core.registry import Registry
from src.release.environment import pixelfantasy_plan
from src.release.bundle import release_bundle
from src.release.updates import compare_releases,inspect_update,stage_update,acceptance,CHECKS
from test_release import png

class TestV30(unittest.TestCase):
    def test_compare_stage(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");a,b=pixelfantasy_plan()[:2]
            r.load_plan([a]);r.ingest(a["id"],png(a));r.approve(a["id"])
            old=root/"old.zip";release_bundle(r,old,"1")
            r.load_plan([b]);r.ingest(b["id"],png(b));r.approve(b["id"])
            new=root/"new.zip";release_bundle(r,new,"2")
            report=compare_releases(old,new)
            self.assertEqual(len(report["added"]),5);self.assertEqual(len(report["unchanged"]),5)
            game=root/"game";game.mkdir();(game/"project.godot").touch()
            conflict=game/a["cells"][0]["path"];conflict.parent.mkdir(parents=True);conflict.write_bytes(b"existing")
            report=inspect_update(new,game);self.assertEqual(report["counts"]["conflict"],1)
            stage=root/"stage";stage_update(new,game,stage)
            self.assertFalse((stage/a["cells"][0]["path"]).exists())
            self.assertTrue((stage/b["cells"][0]["path"]).exists())
            self.assertEqual(conflict.read_bytes(),b"existing")
            self.assertFalse((game/b["cells"][0]["path"]).exists())
            with self.assertRaises(FileExistsError):stage_update(new,game,stage)
            with self.assertRaises(ValueError):stage_update(new,game,game/"stage")
            r.db.close()
    def test_acceptance(self):
        checks=dict.fromkeys(CHECKS,"not_run")
        self.assertFalse(acceptance(checks)["all_confirmed"])
        self.assertTrue(acceptance(dict.fromkeys(CHECKS,"pass"))["all_confirmed"])
        with self.assertRaises(ValueError):acceptance({})
    def test_disallowed_entry(self):
        from src.release.updates import asset_entries
        with self.assertRaises(ValueError):asset_entries({"files":{"project.godot":{}}})
        with self.assertRaises(ValueError):asset_entries({"files":{"assets/sprites/../a.png":{}}})
    def test_identical_and_removed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");a,b=pixelfantasy_plan()[:2]
            r.load_plan([a,b])
            for s in (a,b):r.ingest(s["id"],png(s));r.approve(s["id"])
            old=root/"old.zip";release_bundle(r,old,"1")
            with r.db:r.db.execute("DELETE FROM sheets WHERE id=?",(b["id"],))
            new=root/"new.zip";release_bundle(r,new,"2")
            self.assertEqual(len(compare_releases(old,new)["removed"]),5)
            game=root/"game";game.mkdir();(game/"project.godot").touch()
            r.export(a["id"],game)
            self.assertEqual(inspect_update(new,game)["counts"]["identical"],5)
            r.db.close()
