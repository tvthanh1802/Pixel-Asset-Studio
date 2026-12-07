import tempfile,unittest
from pathlib import Path
from src.core.registry import Registry
from src.factory.planner import animation_plan
from test_release import png
from src.quality.acceptance import acceptance_report

class TestAcceptance(unittest.TestCase):
    def test_export_and_drift(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);game=root/"game";game.mkdir();(game/"project.godot").touch()
            r=Registry(root/"studio")
            try:
                s=animation_plan("Elara","walk")[0];sid=s["id"];r.load_plan([s])
                self.assertFalse(acceptance_report(r,game)["static_pass"])
                r.ingest(sid,png(s));r.approve(sid)
                self.assertGreater(acceptance_report(r,game)["counts"]["missing"],0)
                r.export(sid,game);report=acceptance_report(r,game)
                self.assertTrue(report["static_pass"]);self.assertFalse(report["runtime_verified"])
                path=game/s["cells"][0]["path"];path.write_bytes(b"changed")
                metadata=game/"assets/sprites/generated/metadata"/(sid.lower()+".tres");metadata.unlink()
                report=acceptance_report(r,game)
                self.assertEqual(report["counts"]["conflict"],1);self.assertEqual(report["counts"]["missing"],1)
                self.assertFalse(report["static_pass"]);self.assertEqual(path.read_bytes(),b"changed")
                r.cells(sid)[0].unlink()
                self.assertEqual(acceptance_report(r,game)["counts"]["source_error"],1)
                (game/"scene.tscn").write_text('"res://missing.png"')
                self.assertEqual(acceptance_report(r,game)["counts"]["reference_missing"],1)
            finally:r.db.close()

    def test_symlink_and_empty(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);game=root/"game";game.mkdir();(game/"project.godot").touch()
            r=Registry(root/"studio")
            try:
                self.assertFalse(acceptance_report(r,game)["static_pass"])
                s={"id":"tree","rows":1,"cols":1,"width":16,"height":16,"cells":[{"name":"tree","path":"assets/sprites/tree.png"}]}
                r.load_plan([s]);r.ingest("tree",png(s));r.approve("tree");r.export("tree",game)
                dst=game/s["cells"][0]["path"];dst.unlink()
                try:dst.symlink_to(r.cells("tree")[0])
                except OSError:self.skipTest("Symlink unavailable")
                self.assertEqual(acceptance_report(r,game)["counts"]["unsafe"],1)
                self.assertTrue(dst.is_symlink())
            finally:r.db.close()
