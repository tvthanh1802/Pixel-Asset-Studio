import tempfile,unittest
from src.core.registry import Registry
from src.factory.starter_plans import factory_plan
from src.release.environment import pixelfantasy_plan
from src.core.asset_index import AssetIndex,sheet_detail

class TestV40(unittest.TestCase):
    def test_catalog_scale(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);r.load_plan(factory_plan());idx=AssetIndex(r)
            p=idx.page();self.assertEqual(p["total"],755);self.assertEqual(p["cells"],10256)
            self.assertEqual(len(p["rows"]),50);self.assertEqual(p["pages"],16)
            self.assertEqual(idx.page(page=999)["page"],15)
            self.assertTrue(idx.page("farmer walk",category="animation")["total"])
            self.assertEqual(idx.page(status="approved")["total"],0)
            r.db.close()
    def test_detail_and_pack(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);s=pixelfantasy_plan()[0];r.load_plan(pixelfantasy_plan())
            idx=AssetIndex(r);self.assertIn(s["pack"],idx.facets()["pack"])
            self.assertTrue(all(x["pack"]==s["pack"] for x in idx.page(pack=s["pack"])["rows"]))
            detail=sheet_detail(r,s["id"]);self.assertEqual(len(detail["cells"]),len(s["cells"]))
            self.assertEqual(detail["cells"][0]["path"],s["cells"][0]["path"])
            self.assertTrue(detail["prompt"]);r.db.close()
