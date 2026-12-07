import json,tempfile,unittest,zipfile
from pathlib import Path
from src.core.registry import Registry
from test_release import png
from src.godot.bridge import export_addon,export_catalog,ADDON

class TestBridge(unittest.TestCase):
    def test_package_and_catalog(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);game=root/"game";game.mkdir();(game/"project.godot").write_text('[application]\nconfig/name="PixelFantasy"\n')
            r=Registry(root/"studio")
            try:
                s=dict(id="tree",rows=1,cols=1,width=16,height=16,cells=[dict(name="Tree",path="assets/sprites/tree.png")])
                r.load_plan([s])
                p=root/"pending.json";self.assertEqual(export_catalog(r,game,p),1)
                data=json.loads(p.read_text());self.assertEqual(data["project_name"],"PixelFantasy");self.assertEqual(data["assets"][0]["state"],"pending")
                r.ingest("tree",png(s));r.approve("tree");r.export("tree",game)
                p2=root/"approved.json";export_catalog(r,game,p2)
                self.assertEqual(json.loads(p2.read_text())["assets"][0]["state"],"match")
                with self.assertRaises(FileExistsError):export_catalog(r,game,p2)
                z=root/"addon.zip";export_addon(z)
                with zipfile.ZipFile(z) as q:
                    self.assertEqual(set(q.namelist()),{ADDON+"plugin.cfg",ADDON+"bridge.gd"})
                    self.assertIn(b"navigate_to_path",q.read(ADDON+"bridge.gd"))
                with self.assertRaises(FileExistsError):export_addon(z)
                self.assertFalse((game/"addons").exists())
            finally:r.db.close()
