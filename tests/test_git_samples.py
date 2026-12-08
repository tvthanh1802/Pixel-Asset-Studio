import base64
import io
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from src.ai.git_samples import catalog, sample, reference, improve, vision_preview
from src.ai.asset_factory import compile_list
from src.ai.reference_studio import apply_references
from src.core.registry import Registry

class GitSampleTests(unittest.TestCase):
    def test_frozen_samples(self):
        rows=catalog()
        self.assertEqual(len(rows),13)
        self.assertEqual(len({r["repo"] for r in rows}),2)
        for row in rows:
            self.assertEqual(row["license"],"CC0-1.0")
            record,raw=sample(row["id"])
            self.assertEqual(row,record)
            self.assertTrue(raw.startswith(b"\x89PNG"))
        with self.assertRaises(ValueError):sample("../evil")

    def test_reference_provenance_and_mapping(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            reg=Registry(root)
            digest=reference(root,"ninja_crate")
            self.assertEqual(reference(root,"ninja_crate"),digest)
            proof=json.loads((root/"references"/f"{digest}.source-ninja_crate.json").read_text())
            self.assertEqual(proof["reference_digest"],digest)
            self.assertEqual(proof["license"],"CC0-1.0")
            specs=compile_list("farm_crate | wooden crate with leaf motif","test","prop","Bright Cozy",1,True)
            result=apply_references(reg,specs,"Muse",manual=digest)
            self.assertEqual(result[0]["reference_digest"],digest)
            self.assertTrue(result[0]["layout_digest"])
            self.assertTrue(result[0]["cells"][0]["path"].endswith("farm_crate.png"))

    def test_ai_request_contains_real_pixels_and_target(self):
        seen=[]
        def fake(parts,key):
            seen.append(parts)
            self.assertEqual(key,"test-only")
            self.assertIn("32x32",parts[0]["text"])
            self.assertIn("do not reproduce",parts[0]["text"])
            raw=base64.b64decode(parts[1]["image_url"]["url"].split(",")[1])
            with Image.open(io.BytesIO(raw)) as im:
                self.assertGreater(im.width,100)
            return json.dumps({"assets":[{"id":"herb_crate","description":"A warm oak herb crate with a leaf motif and clearly readable edges."}]})
        rows=improve("ninja_crate","prop","Farm game","Bright Cozy",1,"test-only","Muse Chat",request=fake)
        self.assertEqual(rows[0]["id"],"herb_crate")
        self.assertEqual(len(seen),1)
        with self.assertRaises(ValueError):
            improve("ninja_crate","prop","Farm game","Bright Cozy",26,"test-only","Muse Chat",request=fake)
        with self.assertRaises(ValueError):
            improve("ninja_crate","prop","Farm game","Bright Cozy",1,"test-only","Muse Chat",request=lambda *_:"not JSON")
