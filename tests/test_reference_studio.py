import base64
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from src.ai.asset_factory import CATEGORIES, compile_list, register_plan
from src.ai.reference_studio import apply_references, configure, layout_image, settings, style_path
from src.ai.references import reference_data
from src.ai.recovery import save_result, ingest_saved, has_result
from src.core.registry import Registry, STYLE, generate
from src.quality.diagnostics import preflight


class ReferenceStudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.reg = Registry(Path(self.tmp.name) / "workspace")
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.reg.db.close)

    def specs(self, category="item", count=4, style=STYLE):
        return compile_list("\n".join(f"item_{i} | Original fantasy object {i}" for i in range(count)), "demo", category, style, 2, True)

    def test_builtin_images_and_grid_ratios(self):
        for category, (w,h) in CATEGORIES.items():
            with Image.open(style_path(self.reg.root, category)) as im:
                self.assertEqual(im.format, "PNG")
                self.assertGreater(im.width, 100)
            spec = self.specs(category)[0]
            guide = layout_image(spec)
            self.assertEqual(guide.width*h, guide.height*w)
            self.assertEqual(guide.width % 2, 0)
            self.assertEqual(guide.height % 2, 0)

    def test_new_jobs_reference_and_old_jobs_immutable(self):
        specs = self.specs()
        old = specs[0]
        self.reg.load_plan([old])
        self.assertEqual(apply_references(self.reg, specs, "Muse"), specs)
        new = self.specs("prop")
        guided = apply_references(self.reg, new, "Muse")
        self.assertIn("reference_digest", guided[0])
        self.assertIn("layout_digest", guided[0])
        self.assertEqual(apply_references(self.reg, new, "Muse"), guided)
        register_plan(self.reg, guided, "Muse")
        configure(self.reg.root, False)
        self.assertEqual(apply_references(self.reg, new, "Muse"), guided)
        self.assertEqual(apply_references(self.reg, self.specs("icon"), "Muse"), self.specs("icon"))

    def test_custom_reference_priority_and_unrelated_style(self):
        specs = self.specs(style="Monochrome ink")
        self.assertEqual(apply_references(self.reg, specs, "Muse"), specs)
        p = Path(self.tmp.name)/"my.jpg"
        Image.new("RGB",(64,64),"red").save(p)
        cfg = configure(self.reg.root, True, "item", p)
        r = apply_references(self.reg, specs, "Muse")[0]
        self.assertEqual(r["reference_digest"], cfg["custom"]["item"])
        self.assertEqual(apply_references(self.reg, specs, "ComfyUI"), specs)
        configure(self.reg.root, True, "item")
        self.assertEqual(settings(self.reg.root)["custom"], {})

    def test_request_two_refs_and_preflight(self):
        s=apply_references(self.reg,self.specs(),"Muse")[0]
        self.reg.load_plan([s])
        self.assertTrue(preflight(self.reg,"Muse",[s["id"]],key_configured=True)["passed"])
        calls=[]
        def request(req, timeout):
            calls.append(req)
            if len(calls)==1:
                return io.BytesIO(json.dumps({"muse":{"media":[{"kind":"image","url":"http://127.0.0.1:1413/api/media/result.png"}]}}).encode())
            return io.BytesIO(b"image")
        with patch("src.core.registry.urllib.request.urlopen",side_effect=request):
            self.assertEqual(generate(s,"fake",root=self.reg.root),b"image")
        parts=json.loads(calls[0].data)["messages"][0]["content"]
        self.assertIn("technical layout guide",parts[0]["text"])
        self.assertEqual([p["image_url"]["url"] for p in parts[1:]],
                         [reference_data(self.reg.root,s[k]) for k in ("reference_digest","layout_digest")])
        (self.reg.root/"references"/(s["layout_digest"]+".png")).write_bytes(b"bad")
        self.assertFalse(preflight(self.reg,"Muse",[s["id"]],key_configured=True)["passed"])

    def test_recovery_keeps_failed_layout(self):
        s=apply_references(self.reg,self.specs(),"Muse")[0]
        self.reg.load_plan([s])
        im=Image.new("RGBA",(64,64))
        im.paste("red",(4,4,24,24))
        buf=io.BytesIO();im.save(buf,"PNG")
        save_result(self.reg,s["id"],buf.getvalue())
        with self.assertRaisesRegex(ValueError,"Empty cell"):
            ingest_saved(self.reg,s["id"])
        self.assertTrue(has_result(self.reg,s["id"]))
        self.assertEqual(self.reg.get(s["id"])[0]["status"],"pending")
