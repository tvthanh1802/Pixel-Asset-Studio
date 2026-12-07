import unittest,tempfile,io
from PIL import Image
from src.processing.slicer import grid_regions,open_source
from src.core.registry import Registry

class TestSlicer(unittest.TestCase):
    def test_gap_and_margin(self):
        im=Image.new("RGBA",(22,12));im.paste("red",(2,3,9,9));im.paste("blue",(13,3,20,9))
        self.assertEqual(grid_regions(im,1,2,1,1,2,0),[(1,1,10,11),(12,1,21,11)])
        self.assertEqual(grid_regions(im,1,2,1,1,2,0,True),[(2,3,9,9),(13,3,20,9)])
        with self.assertRaises(ValueError):grid_regions(im,1,2,1,1,1,0)
    def test_empty(self):
        with self.assertRaises(ValueError):grid_regions(Image.new("RGBA",(16,16)),1,1)
    def test_import(self):
        im=Image.new("RGBA",(22,12));im.paste("red",(2,3,9,9));im.paste("blue",(13,3,20,9))
        b=io.BytesIO();im.save(b,format="PNG");raw=b.getvalue()
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);r.load_plan([dict(id="grid",rows=1,cols=2,width=9,height=10,cells=[dict(name=x,path=f"assets/sprites/{x}.png") for x in ("a","b")])])
            r.ingest("grid",raw,grid_regions(open_source(raw),1,2,1,1,2,0))
            with Image.open(r.cells("grid")[1]) as out:self.assertEqual(out.getpixel((4,4)),(0,0,255,255))
            r.db.close()
