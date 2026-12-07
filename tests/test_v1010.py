import tempfile,unittest
from pathlib import Path
from src.core.registry import Registry
from src.release.environment import pixelfantasy_plan
from test_release import png
from src.release.readiness import readiness_report,prepare_release
from src.release.updates import CHECKS
from src.release.bundle import verify_bundle

class TestProductionGate(unittest.TestCase):
    def test_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");s=pixelfantasy_plan()[0];r.load_plan([s])
            self.assertFalse(readiness_report(r)["local_pass"])
            r.ingest(s["id"],png(s));r.approve(s["id"])
            report=readiness_report(r);self.assertTrue(report["local_pass"]);self.assertFalse(report["release_ready"])
            game=root/"game";game.mkdir();(game/"project.godot").touch()
            self.assertTrue(readiness_report(r,project=game,checks=dict.fromkeys(CHECKS,"pass"))["release_ready"])
            p=root/"release.zip";prepare_release(r,p,"rc1");self.assertEqual(verify_bundle(p)["release"],"rc1")
            r.cells(s["id"])[0].unlink()
            with self.assertRaises(ValueError):prepare_release(r,root/"bad.zip","rc2")
            self.assertFalse((root/"bad.zip").exists());r.db.close()
    def test_orphan_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");s=pixelfantasy_plan()[0];r.load_plan([s]);r.ingest(s["id"],png(s));r.approve(s["id"])
            (r.root/"review"/"orphan").mkdir()
            self.assertFalse(readiness_report(r)["local_pass"]);r.db.close()
