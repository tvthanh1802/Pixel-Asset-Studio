import tempfile,unittest,zipfile,json
from pathlib import Path
from src.core.registry import Registry
from src.release.bundle import gate,release_bundle,verify_bundle,catalog,write_catalog
from src.release.environment import pixelfantasy_plan
from test_release import png
from src.factory.starter_plans import factory_plan

class TestV20(unittest.TestCase):
    def test_gate_and_release(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");s=pixelfantasy_plan()[0];r.load_plan([s])
            self.assertFalse(gate(r)["passed"])
            with self.assertRaises(ValueError):release_bundle(r,root/"blocked.zip","1")
            self.assertFalse((root/"blocked.zip").exists())
            r.ingest(s["id"],png(s));r.approve(s["id"])
            self.assertTrue(gate(r)["passed"])
            p=root/"release.zip";m=release_bundle(r,p,"1.0")
            self.assertEqual(verify_bundle(p),m)
            self.assertEqual(r.get(s["id"])[0]["status"],"approved")
            with self.assertRaises(FileExistsError):release_bundle(r,p,"1.0")
            with zipfile.ZipFile(p) as z,zipfile.ZipFile(root/"bad.zip","w") as bad:
                for n in z.namelist():bad.writestr(n,b"changed" if n.endswith(".png") else z.read(n))
            with self.assertRaises(ValueError):verify_bundle(root/"bad.zip")
            r.db.close()
    def test_large_catalog(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);r.load_plan(factory_plan())
            rows=list(catalog(r));self.assertEqual(len(rows),755)
            self.assertEqual(sum(x["cells"] for x in rows),10256)
            write_catalog(r,Path(d)/"catalog.csv",query="farmer")
            self.assertTrue(list(catalog(r,query="farmer")))
            self.assertFalse(gate(r,pack="nonexistent")["passed"]);r.db.close()
    def test_unsafe_zip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.zip"
            with zipfile.ZipFile(p,"w") as z:z.writestr("../file","bad")
            with self.assertRaises(ValueError):verify_bundle(p)
