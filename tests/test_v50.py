import tempfile,unittest
from src.core.registry import Registry
from src.factory.starter_plans import factory_plan
from src.factory.batch_planner import production_plan
from src.core.operations import Queue
from src.release.environment import pixelfantasy_plan
from test_release import png

class TestV50(unittest.TestCase):
    def test_scale(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);r.load_plan(factory_plan())
            p=production_plan(r,limit=100);self.assertEqual(p["matched"],755);self.assertEqual(p["requests"],100)
            self.assertEqual(sum(p["counts"].values()),10256)
            self.assertEqual(len(set(p["ids"])),100)
            with self.assertRaises(ValueError):production_plan(r,limit=101)
            r.db.close()
    def test_skip_completed_and_uncertain(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);a,b,c=pixelfantasy_plan()[:3];r.load_plan([a,b,c])
            r.ingest(a["id"],png(a));q=Queue(r);batch=q.create([b["id"]],"Muse");q.begin(batch,b["id"]);q.reconcile()
            p=production_plan(r);self.assertEqual(p["ids"],[c["id"]]);self.assertEqual(p["deferred_attempted"],1)
            r.db.close()
    def test_filters(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);r.load_plan(pixelfantasy_plan())
            p=production_plan(r,category="animation",order="large")
            self.assertTrue(p["requests"]);self.assertTrue(all(x["category"]=="animation" for x in p["rows"]))
            r.db.close()
