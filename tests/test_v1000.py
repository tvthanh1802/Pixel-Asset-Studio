import tempfile,unittest
from pathlib import Path
from src.core.registry import Registry
from src.release.environment import pixelfantasy_plan
from src.core.operations import Queue,snapshot,restore_snapshot
from src.quality.workspace_audit import audit_workspace
from src.release.bundle import release_bundle,verify_bundle
from src.release.updates import stage_update
from test_release import png

class TestV1000(unittest.TestCase):
    def test_full_pipeline(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");s=pixelfantasy_plan()[0];sid=s["id"];r.load_plan([s])
            q=Queue(r);b=q.create([sid],"Muse");q.begin(b,sid);r.ingest(sid,png(s));q.finish(b,sid);r.approve(sid)
            report=audit_workspace(r);self.assertTrue(report["passed"]);self.assertEqual(report["sheets"][0]["job_history"][0]["provider"],"Muse")
            backup=root/"backup.zip";snapshot(r,backup);restore_snapshot(backup,root/"restored")
            rr=Registry(root/"restored");self.assertEqual(audit_workspace(rr),report)
            bundle=root/"release.zip";release_bundle(rr,bundle,"1");verify_bundle(bundle)
            game=root/"game";game.mkdir();(game/"project.godot").touch()
            stage_update(bundle,game,root/"stage");self.assertTrue((root/"stage"/s["cells"][0]["path"]).exists())
            r.db.close();rr.db.close()
    def test_missing_and_orphan(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);s=pixelfantasy_plan()[0];r.load_plan([s]);r.ingest(s["id"],png(s))
            r.cells(s["id"])[0].unlink();(r.root/"review"/"orphan").mkdir()
            a=audit_workspace(r);self.assertFalse(a["passed"]);self.assertEqual(a["orphan_review_entries"],["orphan"]);self.assertTrue(a["sheets"][0]["errors"]);r.db.close()
    def test_uncertain(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);s=pixelfantasy_plan()[0];r.load_plan([s]);q=Queue(r);b=q.create([s["id"]],"Muse");q.begin(b,s["id"]);q.reconcile()
            self.assertTrue(audit_workspace(r)["sheets"][0]["warnings"]);r.db.close()
