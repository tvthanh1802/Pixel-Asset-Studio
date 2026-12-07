import tempfile,unittest
from pathlib import Path
from src.core.registry import Registry
from src.core.catalog import overview,snapshot_catalog,compare_catalogs,save_json,load_catalog
from test_release import png

class TestSuite(unittest.TestCase):
    def test_snapshot_diff(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d)
            try:
                s=dict(id="tree",rows=1,cols=1,width=16,height=16,pack="forest",cells=[dict(name="Tree",path="assets/sprites/tree.png")])
                r.load_plan([s]);old=snapshot_catalog(r);self.assertEqual(overview(r)["packs"][0]["total"],1)
                r.ingest("tree",png(s));new=snapshot_catalog(r)
                report=compare_catalogs(old,new);self.assertEqual(report["counts"]["changed"],1)
                self.assertIn("sha256",report["changes"][0]["fields"])
                r.cells("tree")[0].write_bytes(b"changed")
                self.assertEqual(compare_catalogs(new,snapshot_catalog(r))["changes"][0]["fields"],["sha256"])
                empty={"schema":2,"count":0,"assets":[]}
                self.assertEqual(compare_catalogs(empty,new)["counts"]["added"],1)
                self.assertEqual(compare_catalogs(new,empty)["counts"]["removed"],1)
                self.assertFalse(compare_catalogs({"schema":1,"count":1,"assets":old["assets"]},new)["content_comparison"])
                p=Path(d)/"snapshot.json";save_json(new,p);self.assertEqual(load_catalog(p),new)
                with self.assertRaises(FileExistsError):save_json(new,p)
                with self.assertRaises(ValueError):compare_catalogs(new,{"schema":2,"count":2,"assets":new["assets"]*2})
            finally:r.db.close()

    def test_large_snapshot(self):
        from src.factory.starter_plans import factory_plan
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d)
            try:
                r.load_plan(factory_plan());a=snapshot_catalog(r)
                self.assertEqual(a["count"],10256)
                self.assertEqual(compare_catalogs(a,a)["counts"]["unchanged"],10256)
                self.assertEqual(sum(p["total"] for p in overview(r)["packs"]),10256)
            finally:r.db.close()
