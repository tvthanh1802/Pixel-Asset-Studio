import base64,io,json,tempfile,unittest,os
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from src.release.environment import pixelfantasy_plan,studio_home
from src.core.registry import Registry,generate
from src.ai.providers import generate_comfy,prepare_workflow
from src.ai.provider_assets import readiness
from src.core.pipeline import package_assets

def png(spec):
    w,h=spec["width"],spec["height"]
    im=Image.new("RGBA",(w*spec["cols"],h*spec["rows"]))
    for i in range(len(spec["cells"])):
        x,y=i%spec["cols"]*w,i//spec["cols"]*h
        im.paste((20+i*13,100,190,255),(x+2,y+2,x+w-2,y+h-2))
    b=io.BytesIO();im.save(b,format="PNG");return b.getvalue()

class TestRelease(unittest.TestCase):
    def test_pack_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work")
            plan=pixelfantasy_plan();r.load_plan(plan);r.load_plan(plan)
            self.assertEqual(len(r.rows()),50)
            s=next(s for s in plan if s["category"]=="animation")
            sid=s["id"];r.ingest(sid,png(s));r.approve(sid)
            game=root/"game";game.mkdir();(game/"project.godot").touch()
            self.assertEqual(readiness(r,game)["ready"],1)
            metadata=game/"assets/sprites/generated/metadata"/(sid+".tres")
            metadata.parent.mkdir(parents=True);metadata.write_text("existing")
            self.assertEqual(readiness(r,game)["ready"],0)
            with self.assertRaises(FileExistsError):r.export(sid,game)
            self.assertFalse((game/s["cells"][0]["path"]).exists())
            metadata.unlink();r.export(sid,game);r.export(sid,game)
            self.assertTrue(metadata.exists())
            self.assertEqual(readiness(r,game)["ready"],1)
            self.assertEqual(len(package_assets(r,root/"pack.zip")["sheets"]),1)
            r.db.close()
    def test_casefold(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);s=pixelfantasy_plan()[0];r.load_plan([s])
            other={**s,"id":s["id"].upper(),"cells":[{**c,"path":c["path"].replace(".png","_2.png")} for c in s["cells"]]}
            with self.assertRaises(ValueError):r.load_plan([other])
            self.assertEqual(len(r.rows()),1);r.db.close()
    def test_muse_mock(self):
        s=pixelfantasy_plan()[0];raw=png(s)
        with patch("urllib.request.urlopen",return_value=io.BytesIO(json.dumps({"data":[{"b64_json":base64.b64encode(raw).decode()}]}).encode())) as url:
            self.assertEqual(generate(s,"fake-test-key"),raw)
            self.assertEqual(url.call_count,1)
            self.assertEqual(json.loads(url.call_args.args[0].data)["n"],1)
    def test_comfy_mock(self):
        s=pixelfantasy_plan()[0];raw=png(s)
        graph={"1":{"class_type":"CLIPTextEncode","inputs":{"text":"{{PROMPT}}"}}}
        history={"job":{"outputs":{"2":{"images":[{"filename":"a.png","type":"output"}]}}}}
        with patch("urllib.request.urlopen",side_effect=[io.BytesIO(b'{"prompt_id":"job"}'),io.BytesIO(json.dumps(history).encode()),io.BytesIO(raw)]) as url:
            self.assertEqual(generate_comfy(s,graph),raw)
            self.assertEqual(url.call_count,3)
        with self.assertRaises(ValueError):prepare_workflow({"1":{"class_type":"X","inputs":[]}},s)
    def test_shared_home(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"PIXEL_STUDIO_HOME":str(Path(d)/"custom")}):
            self.assertEqual(studio_home(),Path(d)/"custom")
            self.assertTrue(studio_home().is_dir())
