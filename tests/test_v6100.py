import io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from src.core.registry import Registry,generate
from src.ai.game_bible import *
from src.core.operations import snapshot,restore_snapshot
from src.ai.references import store_reference,reference_data
from src.quality.diagnostics import preflight

class BibleTests(unittest.TestCase):
    def profile(self):
        return dict(name="PixelFantasy",context=PIXEL_CONTEXT,style=PIXEL_STYLE)
    def row(self,category,id,group="wood"):
        return dict(category=category,id=id,group=group,description="A distinctive original warm wooden object with a readable silhouette.")
    def test_docs_and_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"gdd.md";b=root/"art.txt"
            a.write_text("Aether and Leylines",encoding="utf-8");b.write_text("Bright Cozy",encoding="utf-8")
            self.assertIn("Bright Cozy",read_documents([a,b]))
            self.assertIn("Aether and Leylines",read_documents([a,b]))
            p=save_bible(root,self.profile());self.assertEqual(load_bible(root),p)
            self.assertIn("Aether",analysis_prompt(p,read_documents([a,b]),20))
            b.write_text("a"*48001)
            with self.assertRaises(ValueError):read_documents([b])
    def test_analysis_and_group_mapping(self):
        p=self.profile(); rows=[self.row("item",f"wood_{i}") for i in range(7)]+[self.row("portrait","elara","npc")]
        b,items=parse_analysis(json.dumps({**p,"assets":rows}),p["name"],10)
        self.assertEqual(parse_rows(rows_text(items)),items)
        specs=compile_catalog(b,items,"demo")
        self.assertEqual([s["cols"] for s in specs],[2,1,1,1,1])
        self.assertEqual(sum(len(s["cells"]) for s in specs),8)
        self.assertTrue(all("Aether" in s["style"] for s in specs))
        with self.assertRaises(ValueError):parse_analysis(json.dumps({**p,"assets":rows}),p["name"],10,[("item","wood_0")])
        with self.assertRaises(ValueError):compile_catalog(p,[rows[0],rows[0]],"demo")
    def test_reference_and_backup(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);reg=Registry(root/"workspace")
            try:
                p=root/"ref.png";Image.new("RGBA",(10,10),(255,80,0,255)).save(p)
                digest=store_reference(reg.root,p)
                self.assertTrue(reference_data(reg.root,digest).startswith("data:image/png;base64,"))
                s=compile_catalog(self.profile(),[self.row("item","oak")],"demo")[0]
                s["reference_digest"]=digest;reg.load_plan([s]);save_bible(reg.root,self.profile())
                self.assertTrue(preflight(reg,"Muse",[s["id"]],key_configured=True)["passed"])
                self.assertFalse(preflight(reg,"ComfyUI",[s["id"]],key_configured=True)["passed"])
                calls=[]
                def request(req,timeout):
                    calls.append(req)
                    if len(calls)==1:return io.BytesIO(json.dumps({"muse":{"media":[{"kind":"image","url":"http://127.0.0.1:1413/api/media/result.png"}]}}).encode())
                    return io.BytesIO(b"test-image")
                with patch("src.core.registry.urllib.request.urlopen",side_effect=request):
                    self.assertEqual(generate(s,"fake",root=reg.root),b"test-image")
                sent=json.loads(calls[0].data)
                self.assertEqual(sent["model"],"muse-image")
                self.assertEqual(sent["messages"][0]["content"][1]["type"],"image_url")
                backup=root/"backup.zip";snapshot(reg,backup);restore_snapshot(backup,root/"restored")
                self.assertEqual(load_bible(root/"restored"),self.profile())
                self.assertEqual(reference_data(root/"restored",digest),reference_data(reg.root,digest))
                (reg.root/"references"/(digest+".png")).write_bytes(b"changed")
                self.assertFalse(preflight(reg,"Muse",[s["id"]],key_configured=True)["passed"])
            finally:reg.db.close()
