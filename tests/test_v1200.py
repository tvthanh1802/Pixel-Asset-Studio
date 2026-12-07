import unittest,tempfile
from pathlib import Path
from PIL import Image
from src.core.registry import Registry
from src.factory.planner import animation_plan
from src.processing.animation import tracks,set_timing,export_gif
from src.godot.export import sprite_frames
from test_release import png

class TestTiming(unittest.TestCase):
    def test_timing(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);s=animation_plan("Elara","walk")[0];sid=s["id"];r.load_plan([s]);r.ingest(sid,png(s))
            vals=[1.0]*16;vals[0]=2.5;set_timing(r,sid,10,vals)
            spec=r.get(sid)[1];self.assertEqual(tracks(spec)["down"][0][2],2.5)
            self.assertIn('"duration": 2.5',sprite_frames(spec))
            r.approve(sid)
            with self.assertRaises(ValueError):set_timing(r,sid,10,vals)
            r.db.close()
    def test_gif(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.gif";imgs=[Image.new("RGBA",(8,8),c) for c in ("red","blue")]
            export_gif(imgs,[100,200],p)
            with Image.open(p) as im:
                self.assertEqual(im.info["duration"],100);im.seek(1);self.assertEqual(im.info["duration"],200)
            with self.assertRaises(FileExistsError):export_gif(imgs,[100,200],p)
