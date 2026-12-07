import tempfile,unittest
from pathlib import Path
from PIL import Image
from src.core.registry import Registry
from src.godot.importer import scan,import_selected

class TestImporter(unittest.TestCase):
    def test_import_exact_and_stale(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);game=root/"game";game.mkdir();(game/"project.godot").touch()
            folder=game/"assets/sprites";folder.mkdir(parents=True)
            p=folder/"tree.png";Image.new("RGB",(16,32),"green").save(p)
            Image.new("RGBA",(16,16)).save(folder/"empty.png")
            r=Registry(root/"studio")
            try:
                rows=scan(r,game);a=next(x for x in rows if x["state"]=="ready")
                self.assertEqual(len(rows),2)
                Image.new("RGB",(16,32),"red").save(p)
                with self.assertRaises(ValueError):import_selected(r,game,[a])
                self.assertEqual(len(r.rows()),0)
                a=next(x for x in scan(r,game) if x["state"]=="ready")
                sid=import_selected(r,game,[a])[0]
                self.assertEqual(r.cells(sid)[0].read_bytes(),p.read_bytes())
                self.assertEqual(r.get(sid)[0]["status"],"review")
                r.approve(sid);r.export(sid,game)
                self.assertEqual(next(x for x in scan(r,game) if x["path"]==a["path"])["state"],"registered")
                with self.assertRaises(ValueError):import_selected(r,game,[a])
            finally:r.db.close()
