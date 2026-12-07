import unittest,tempfile,io
from pathlib import Path
from PIL import Image
from studio import Registry, safe_path
class TestStudio(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(Path(d)/"work")
            spec=dict(id="test",rows=1,cols=2,width=16,height=16,cells=[dict(name="a",path="assets/sprites/a.png"),dict(name="b",path="assets/sprites/b.png")])
            r.load_plan([spec]);r.load_plan([spec])
            im=Image.new("RGBA",(32,16),"red");im.paste("blue",(16,0,32,16));b=io.BytesIO();im.save(b,format="PNG")
            r.ingest("test",b.getvalue())
            with self.assertRaises(ValueError):r.ingest("test",b.getvalue())
            p=Path(d)/"game";p.mkdir();(p/"project.godot").touch()
            with self.assertRaises(ValueError):r.export("test",p)
            r.approve("test");r.export("test",p)
            self.assertEqual(Image.open(p/"assets/sprites/b.png").getpixel((0,0)),(0,0,255,255))
            self.assertEqual(r.get("test")[0]["status"],"exported")
            r.db.close()
    def test_path(self):
        with self.assertRaises(ValueError):safe_path("assets/sprites/../../x.png")
