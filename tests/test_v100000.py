import tempfile,json,unittest
from pathlib import Path
from src.core.registry import Registry
from src.factory.starter_plans import factory_plan
from src.core.cell_library import CellLibrary
from test_release import png

class TestLibrary(unittest.TestCase):
    def test_large_catalog(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d)
            try:
                r.load_plan(factory_plan());lib=CellLibrary(r)
                p=lib.page();self.assertEqual(p["total"],10256);self.assertEqual(len(p["rows"]),24)
                self.assertEqual(lib.page(page=100000)["page"],p["pages"]-1)
                self.assertIsNone(lib.thumbnail(p["rows"][0]))
                self.assertTrue(lib.page(category="animation")["total"])
                row=p["rows"][0];self.assertEqual(lib.page(query=row["path"])["total"],1)
                dest=Path(d)/"filtered.json";self.assertEqual(lib.export(dest,query=row["path"]),1)
                self.assertEqual(json.loads(dest.read_text())["assets"][0]["path"],row["path"])
                with self.assertRaises(FileExistsError):lib.export(dest)
            finally:r.db.close()
    def test_thumbnail(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d)
            try:
                s=dict(id="tree",rows=1,cols=1,width=16,height=32,cells=[dict(name="Tree",path="assets/sprites/tree.png")])
                r.load_plan([s]);r.ingest("tree",png(s));lib=CellLibrary(r);row=lib.page()["rows"][0]
                im=lib.thumbnail(row);self.assertEqual(im.size,(64,64));self.assertIsNotNone(im.getbbox())
                r.cells("tree")[0].unlink();self.assertIsNone(lib.thumbnail(row))
            finally:r.db.close()
