import tempfile,unittest,json
from unittest.mock import patch
from src.core.registry import Registry
from src.core.operations import Queue
from src.quality.diagnostics import preflight,diagnostics

class TestDiagnostics(unittest.TestCase):
    def test_preflight_and_private_report(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d)
            try:
                s=dict(id="tree",rows=1,cols=1,width=16,height=16,cells=[dict(name="tree",path="assets/sprites/tree.png")])
                r.load_plan([s])
                self.assertFalse(preflight(r,"Muse",["tree"])["passed"])
                self.assertTrue(preflight(r,"Muse",["tree"],key_configured=True)["passed"])
                self.assertFalse(preflight(r,"ComfyUI",["tree"])["passed"])
                folder=r.root/"review"/"tree";folder.mkdir(parents=True);(folder/"partial.png").touch()
                self.assertFalse(preflight(r,"Muse",["tree"],key_configured=True)["passed"])
                q=Queue(r);b=q.create(["tree"],"Muse");q.begin(b,"tree");q.finish(b,"tree","secret-error")
                with patch.dict("os.environ",{"MUSE_GATEWAY_KEY":"secret-key"}):
                    report=diagnostics(r,"Muse",{"secret":"workflow"},"secret-reference")
                self.assertTrue(report["database_ok"]);self.assertEqual(report["jobs"],{"error":1})
                self.assertNotIn("secret",json.dumps(report))
                self.assertEqual(report["services"],{})
            finally:r.db.close()
