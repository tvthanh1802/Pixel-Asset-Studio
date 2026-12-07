import io, json, tempfile, unittest
from pathlib import Path
from PIL import Image
from src.core.registry import Registry
from src.ai.prompt_director import plan
from src.ai.asset_factory import compile_list, register_plan, next_batch
from src.core.operations import Queue
from src.quality.sheet_quality import inspect_sheet, retry_plan

class ProductionWorkflow(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            reg=Registry(Path(d)/"workspace")
            try:
                def fake(prompt,key):
                    self.assertIn("Category art constraints",prompt)
                    return json.dumps({"assets":[{"id":"moonroot","description":"A warm purple magical root with crisp leaves and a distinctive silhouette."}]})
                rows=plan(reg.root,"Greenhaven farming","item","Bright Cozy",1,1,"",request=fake)
                specs=compile_list("\n".join(r["id"]+" | "+r["description"] for r in rows),"demo","item","Bright Cozy",1,True)
                register_plan(reg,specs,"Muse")
                sid=specs[0]["id"]
                q=Queue(reg);batch=q.create(next_batch(reg,[sid],10),"Muse")
                self.assertTrue(q.begin(batch,sid))
                im=Image.new("RGBA",(32,32));im.paste((180,100,200,255),(5,5,27,27))
                buffer=io.BytesIO();im.save(buffer,format="PNG")
                reg.ingest(sid,buffer.getvalue());q.finish(batch,sid)
                self.assertEqual(inspect_sheet(reg,sid)["counts"],{"clean":1})
                rev=retry_plan(reg,sid,"Make the leaf silhouette more distinctive")
                self.assertEqual(reg.get(rev)[0]["status"],"pending")
                self.assertIn("Correction:",reg.get(rev)[1]["style"])
                retry_plan(reg,sid,"Use brighter leaf color")
                with self.assertRaises(ValueError):retry_plan(reg,sid,"Change shape")
                self.assertEqual(reg.get(sid)[0]["status"],"review")
                reg.approve(sid)
                game=Path(d)/"game";game.mkdir();(game/"project.godot").touch()
                paths=reg.export(sid,game)
                self.assertTrue(Path(paths[0]).is_file())
            finally:reg.db.close()

    def test_tile_and_invalid_cell(self):
        with tempfile.TemporaryDirectory() as d:
            reg=Registry(d)
            try:
                spec=compile_list("grass | bright grass","demo","tile","cozy")[0]
                reg.load_plan([spec]);sid=spec["id"]
                im=Image.new("RGBA",(16,16),(2,100,4,255));b=io.BytesIO();im.save(b,format="PNG")
                reg.ingest(sid,b.getvalue())
                self.assertEqual(inspect_sheet(reg,sid)["counts"],{"clean":1})
                Image.new("RGBA",(16,16)).save(reg.cells(sid)[0])
                self.assertEqual(inspect_sheet(reg,sid)["counts"],{"error":1})
            finally:reg.db.close()

    def test_router_request(self):
        from unittest.mock import patch
        from src.ai.prompt_director import router_chat
        with patch.dict("os.environ",{"NINEROUTER_URL":"http://localhost:20128/v1"}):
            with patch("src.ai.prompt_director._chat_request",return_value="ok") as req:
                self.assertEqual(router_chat("prompt","local","ag/gemini-3-flash"),"ok")
                req.assert_called_once_with("http://localhost:20128/v1/chat/completions","ag/gemini-3-flash","prompt","local")
        with patch.dict("os.environ",{"NINEROUTER_URL":"https://example.com/v1"}):
            with self.assertRaises(ValueError):router_chat("prompt","local")
