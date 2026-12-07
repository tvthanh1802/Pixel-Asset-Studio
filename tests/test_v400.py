import io,tempfile,unittest
from pathlib import Path
from PIL import Image
from src.core.registry import Registry
from src.processing.atlas_import import prepare,import_atlas

def sample():
    im=Image.new("RGBA",(35,35))
    for y in range(2):
        for x in range(2):
            a,b=1+x*17,1+y*17
            im.paste((x*100,y*100,200,255),(a,b,a+16,b+16))
    b=io.BytesIO();im.save(b,format="PNG");return b.getvalue()

class AtlasTest(unittest.TestCase):
    def test_animation_export(self):
        raw=sample()
        spec,boxes,digest=prepare(raw,"hero",2,2,1,1,1,1,"animation","down,up",8)
        self.assertEqual(boxes,[(1,1,17,17),(18,1,34,17),(1,18,17,34),(18,18,34,34)])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);reg=Registry(root/"studio")
            try:
                with self.assertRaises(ValueError):import_atlas(reg,raw+b"x",spec,boxes,digest)
                self.assertEqual(len(reg.rows()),0)
                sid=import_atlas(reg,raw,spec,boxes,digest)
                self.assertEqual(reg.get(sid)[0]["status"],"review")
                with Image.open(reg.cells(sid)[3]) as im:
                    self.assertEqual(im.size,(16,16));self.assertEqual(im.getpixel((0,0)),(100,100,200,255))
                with self.assertRaises(ValueError):import_atlas(reg,raw,spec,boxes,digest)
                reg.edit_cell(sid,3)
                with Image.open(reg.cells(sid)[3]) as im:
                    self.assertEqual(im.getpixel((0,0)),(100,100,200,255))
                game=root/"game";game.mkdir();(game/"project.godot").touch()
                reg.approve(sid);reg.export(sid,game)
                tres=(game/"assets/sprites/generated/metadata/hero.tres").read_text()
                self.assertIn('&"down"',tres);self.assertIn('&"up"',tres)
                self.assertTrue((game/spec["cells"][3]["path"]).exists())
            finally:reg.db.close()
    def test_invalid(self):
        raw=sample()
        for args in [("bad/id",2,2,1,1,1,1),("hero",2,2,0,0,0,0),("hero",2,2,1,1,1,1,"animation","up,up",8),("hero",2,2,1,1,1,1,"animation","up,down",0)]:
            with self.assertRaises(ValueError):prepare(raw,*args)
    def test_sprites(self):
        spec,_,_=prepare(sample(),"trees",2,2,1,1,1,1)
        self.assertEqual(spec["cells"][3]["path"],"assets/sprites/generated/trees/trees_02_02.png")
