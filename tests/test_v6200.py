import io,tempfile,unittest
from pathlib import Path
from PIL import Image
from src.core.registry import Registry
from src.ai.asset_factory import compile_list
from src.ai.recovery import save_result,get_result,has_result,ingest_saved
from src.core.operations import Queue,snapshot,restore_snapshot
from src.quality.diagnostics import preflight
from src.ai.game_bible import save_draft,load_draft

class RecoveryTests(unittest.TestCase):
    @staticmethod
    def png(size):
        im=Image.new("RGBA",size,(80,120,40,255));out=io.BytesIO();im.save(out,format="PNG");return out.getvalue()

    def test_failed_split_survives_restart_and_backup(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);reg=Registry(root/"workspace")
            specs=compile_list("a | oak\nb | rock\nc | seed\nd | mushroom","demo","item","cozy",2,True)
            sid=specs[0]["id"];reg.load_plan(specs)
            q=Queue(reg);batch=q.create([sid],"Muse");self.assertTrue(q.begin(batch,sid))
            original=self.png((65,64));save_result(reg,sid,original)
            with self.assertRaises(ValueError):ingest_saved(reg,sid)
            q.finish(batch,sid,"grid mismatch");reg.db.close()
            reg=Registry(root/"workspace")
            try:
                self.assertEqual(get_result(reg,sid),(original,"PNG"))
                self.assertFalse(preflight(reg,"Muse",[sid],key_configured=True)["passed"])
                with self.assertRaises(ValueError):save_result(reg,sid,self.png((64,64)))
                backup=root/"backup.zip";snapshot(reg,backup);restore_snapshot(backup,root/"restored")
                restored=Registry(root/"restored")
                try:self.assertEqual(get_result(restored,sid),(original,"PNG"))
                finally:restored.db.close()
                ingest_saved(reg,sid,[(0,0,32,32),(32,0,64,32),(0,32,32,64),(32,32,64,64)])
                self.assertFalse(has_result(reg,sid))
                self.assertEqual(reg.get(sid)[0]["status"],"review")
                q=Queue(reg);q.reconcile();self.assertEqual(q.remaining(batch),[])
            finally:reg.db.close()

    def test_invalid_and_success(self):
        with tempfile.TemporaryDirectory() as d:
            reg=Registry(d)
            try:
                spec=compile_list("a | oak","demo","item","cozy")[0];sid=spec["id"];reg.load_plan([spec])
                with self.assertRaises(OSError):save_result(reg,sid,b"not image")
                self.assertFalse(has_result(reg,sid))
                raw=self.png((32,32));save_result(reg,sid,raw);save_result(reg,sid,raw)
                ingest_saved(reg,sid);self.assertFalse(has_result(reg,sid))
            finally:reg.db.close()

    def test_draft_local_and_backup(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);reg=Registry(root/"workspace")
            try:
                draft=dict(name="PixelFantasy",context="Aether",style="Bright Cozy",docs="GDD text",assets="item | wood | oak | Tree",
                           pack="demo",maximum="24",source="9Router",model="my-model",reference="",key="do not store")
                saved=save_draft(reg.root,draft)
                self.assertEqual(load_draft(reg.root),saved)
                self.assertNotIn("key",saved)
                backup=root/"backup.zip";snapshot(reg,backup);restore_snapshot(backup,root/"restored")
                self.assertEqual(load_draft(root/"restored"),saved)
                with self.assertRaises(ValueError):save_draft(reg.root,{**draft,"reference":"../file"})
            finally:reg.db.close()
