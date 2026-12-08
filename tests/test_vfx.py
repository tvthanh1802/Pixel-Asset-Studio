import io,json,os,tempfile,unittest
from pathlib import Path
from PIL import Image
from src.vfx.studio import defaults,settings,parse_suggestion,quality,atlas_data,export,catalog,render,render_pack

def sample():
    a=Image.new("RGBA",(8,8));a.putpixel((3,4),(255,124,80,128))
    b=a.copy();b.putpixel((3,4),(255,220,99,255))
    return {"meta":dict(id="fire/campfire",config=defaults("Harvest Ember"),loop=True,pivot=[4,6],
                        source={"url":"https://github.com/patch-gg/pixelfx","revision":"test","license":"MIT sample","notice":"Sample"}),
            "frames":[a,b]}

class VfxTests(unittest.TestCase):
    def test_settings(self):
        self.assertEqual(defaults("Leyline Water")["fps"],12)
        for key,val in (("fps",31),("seed",True),("light",float("nan")),("palette",["not-color"]),("scale",0),("speed",2),("shape",{"height":100})):
            with self.assertRaises(ValueError):settings(dict(defaults(),**{key:val}))

    def test_ai_suggestion(self):
        c=defaults("Leyline Wood");c.pop("seed");c["reason"]="Lighter nature spell"
        c["shape"]={"height":18}
        self.assertEqual(parse_suggestion(json.dumps(c),9,"fire/campfire")[0]["seed"],9)
        with self.assertRaises(ValueError):parse_suggestion(json.dumps(c),9,"water/ripples")
        with self.assertRaises(ValueError):parse_suggestion(json.dumps(dict(c,code="run")),9,"fire/campfire")

    def test_atlas_exact_alpha(self):
        r=sample();sheet,data=atlas_data(r,"test")
        for im,e in zip(r["frames"],data["frames"]):
            f=e["frame"];self.assertEqual(sheet.crop((f["x"],f["y"],f["x"]+f["w"],f["y"]+f["h"])).tobytes(),im.tobytes())
        self.assertEqual(data["meta"]["pixelfx"]["pivot"],[4,6])

    def test_qc_blank_and_static(self):
        r=sample();self.assertTrue(quality(r["frames"],r["meta"])["passed"])
        self.assertFalse(quality([r["frames"][0]]*2,r["meta"])["passed"])
        self.assertFalse(quality([Image.new("RGBA",(8,8))]*2,r["meta"])["passed"])

    def test_export_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"project.godot").touch()
            dest=export(sample(),p,"demo",True)
            self.assertTrue((dest/"ATTRIBUTION.txt").is_file())
            self.assertIn("res://assets/sprites/vfx/demo/demo.png",(dest/"demo.tres").read_text())
            self.assertIn("offset=Vector2(-4, -6)",(dest/"PIVOT.txt").read_text())
            with self.assertRaises(FileExistsError):export(sample(),p,"demo",True)
            with self.assertRaises(ValueError):export(sample(),p,"../unsafe",True)

    def test_catalog(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"tools/lib").mkdir(parents=True);(p/"src/fx/fire").mkdir(parents=True)
            for f in ("LICENSE","NOTICE.md","tools/lib/fxlib.mjs","tools/lib/png.mjs","src/fx/fire/campfire.js","src/fx/fire/_lib.js"):(p/f).touch()
            self.assertEqual(catalog(p),["fire/campfire"])

    @unittest.skipUnless(os.environ.get("PIXELFX_TEST_ROOT"),"Optional real upstream render")
    def test_real_render(self):
        root=os.environ["PIXELFX_TEST_ROOT"]
        self.assertGreaterEqual(len(catalog(root)),244)
        cfg=dict(defaults("Harvest Ember"),shape={"height":18})
        a=render(root,"fire/campfire",cfg);b=render(root,"fire/campfire",cfg)
        self.assertTrue(a["qc"]["passed"])
        self.assertEqual([x.tobytes() for x in a["frames"]],[x.tobytes() for x in b["frames"]])
        for effect,preset in (("nature/healing-bloom","Leyline Wood"),("water/ripples","Leyline Water")):
            self.assertTrue(render(root,effect,defaults(preset))["qc"]["passed"])
