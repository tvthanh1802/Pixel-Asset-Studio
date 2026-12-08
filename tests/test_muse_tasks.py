import io
import tempfile
import unittest
import urllib.error
from pathlib import Path
from PIL import Image
from src.ai.asset_factory import compile_list
from src.ai.reference_studio import apply_references
from src.ai.references import reference_data
from src.ai.muse_tasks import generate_task, linked_task, task_payload, reset_failed, media_url, TaskPaused
from src.ai.recovery import get_result, has_result, ingest_saved
from src.core.registry import Registry, STYLE
from src.quality.diagnostics import preflight

TASK="task_"+"a"*24
URL="http://127.0.0.1:1413/api/media/media-test.png"
def view(status="succeeded", **extra):
    return dict(id=TASK,model="muse-image",kind="image",status=status,partial=False,media=[dict(kind="image",url=URL)],**extra)

class MuseTaskTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.reg=Registry(Path(self.tmp.name)/"work");self.addCleanup(self.reg.db.close)
        spec=compile_list("apple | red golden apple","demo","item",STYLE,1,True)[0]
        self.spec=apply_references(self.reg,[spec],"Muse")[0];self.sid=self.spec["id"]
        self.reg.load_plan([self.spec])
        b=io.BytesIO();Image.new("RGBA",(64,64),"red").save(b,"PNG");self.raw=b.getvalue()

    def test_payload_reference_order(self):
        data=task_payload(self.spec,self.reg.root)
        self.assertEqual(data["images"],[reference_data(self.reg.root,self.spec[k]) for k in ("reference_digest","layout_digest")])
        self.assertEqual(data["count"],1);self.assertTrue(data["new_chat"])
        self.assertIn("technical layout guide",data["prompt"])
        self.assertIn(data["ratio"],("1:1","16:9","9:16","4:3","3:4"))

    def test_submit_poll_save_and_ingest(self):
        calls=[]
        def request(path,key,payload=None,media=False):
            calls.append((path,payload,media))
            if payload:
                self.assertEqual(linked_task(self.reg,self.sid)["state"],"submitting")
                self.assertTrue(payload["idempotency_key"].startswith("pixel-"))
                return view("queued")
            return self.raw if media else view()
        self.assertEqual(generate_task(self.reg,self.sid,"fake",request=request,interval=0),self.raw)
        self.assertEqual([x[0].split("/")[-1] for x in calls],["tasks",TASK,"media-test.png"])
        self.assertEqual(get_result(self.reg,self.sid)[0],self.raw)
        self.assertEqual(generate_task(self.reg,self.sid,"fake",request=lambda *a: self.fail("No request")),self.raw)
        ingest_saved(self.reg,self.sid)
        self.assertEqual(self.reg.get(self.sid)[0]["status"],"review")

    def test_pause_and_reopen_only_get(self):
        def post(path,key,payload=None):
            return view("running")
        with self.assertRaises(TaskPaused):
            generate_task(self.reg,self.sid,"fake",request=post,stop=lambda:bool(linked_task(self.reg,self.sid)))
        reopened=Registry(self.reg.root)
        try:self.assertEqual(linked_task(reopened,self.sid)["task_id"],TASK)
        finally:reopened.db.close()
        def resume(path,key,payload=None,media=False):
            self.assertIsNone(payload)
            return self.raw if media else view()
        self.assertEqual(generate_task(self.reg,self.sid,"fake",request=resume),self.raw)

    def test_lost_post_never_resend(self):
        def request(*args):raise TimeoutError()
        with self.assertRaises(TimeoutError):generate_task(self.reg,self.sid,"fake",request=request)
        with self.assertRaisesRegex(ValueError,"not confirmed"):
            generate_task(self.reg,self.sid,"fake",request=lambda *a:self.fail("Do not resend"))
        self.assertFalse(preflight(self.reg,"ComfyUI",[self.sid],workflow={})["passed"])

    def test_failed_explicit_reset_only(self):
        with self.assertRaisesRegex(ValueError,"failed"):
            generate_task(self.reg,self.sid,"fake",request=lambda *a:view("failed"))
        with self.assertRaises(ValueError):reset_failed(self.reg,self.sid,"fake",request=lambda *a:view("running"))
        reset_failed(self.reg,self.sid,"fake",request=lambda *a:view("failed"))
        self.assertIsNone(linked_task(self.reg,self.sid))

    def test_wrong_id_and_untrusted_media(self):
        with self.assertRaises(ValueError):media_url(dict(partial=True,media=[]))
        for target in ("https://example.org/image.png","http://127.0.0.1:1413/api/media/..","http://127.0.0.1:1413/api/media/a.png?x=1"):
            with self.assertRaises(ValueError):media_url(dict(partial=False,media=[dict(kind="image",url=target)]))
        with self.assertRaises(ValueError):
            generate_task(self.reg,self.sid,"fake",request=lambda *a:dict(view(),id="invalid"))
        self.assertFalse(has_result(self.reg,self.sid))

    def test_failed_download_resumes_without_new_post(self):
        def first(path,key,payload=None,media=False):
            if media:raise TimeoutError()
            return view()
        with self.assertRaises(TimeoutError):generate_task(self.reg,self.sid,"fake",request=first)
        def resume(path,key,payload=None,media=False):
            self.assertIsNone(payload)
            return self.raw if media else view()
        self.assertEqual(generate_task(self.reg,self.sid,"fake",request=resume),self.raw)

    def test_explicit_rejection_allows_manual_retry(self):
        for error in (urllib.error.HTTPError(URL,429,"Limited",{},None),
                      urllib.error.URLError(ConnectionRefusedError())):
            def request(*args):
                raise error
            with self.assertRaises(urllib.error.URLError):
                generate_task(self.reg,self.sid,"fake",request=request)
            self.assertIsNone(linked_task(self.reg,self.sid))
