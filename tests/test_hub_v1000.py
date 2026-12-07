import tempfile,unittest
from pathlib import Path
from src.core.registry import Registry
from test_v400 import sample
from src.processing.atlas_import import prepare,import_atlas
from src.quality.readiness import readiness,eligible_ids,export_selected

class HubTest(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);game=root/"game";game.mkdir();(game/"project.godot").touch()
            reg=Registry(root/"reg")
            try:
                self.assertFalse(readiness(reg,game)["acceptance"]["static_pass"])
                raw=sample();spec,boxes,h=prepare(raw,"hero",2,2,1,1,1,1)
                sid=import_atlas(reg,raw,spec,boxes,h)
                self.assertEqual(readiness(reg,game)["actions"],{"review":1})
                (game/"sample.tscn").write_text(' "res://'+spec["cells"][0]["path"]+'"')
                reg.approve(sid)
                self.assertEqual(eligible_ids(readiness(reg,game)),[sid])
                export_selected(reg,game,[sid])
                self.assertEqual(readiness(reg,game)["actions"],{"installed":1})
                p=game/spec["cells"][0]["path"];p.write_bytes(b"conflict")
                self.assertEqual(readiness(reg,game)["actions"],{"blocked":1})
                with self.assertRaises(ValueError):export_selected(reg,game,[sid])
                self.assertEqual(p.read_bytes(),b"conflict")
            finally:reg.db.close()
