import tempfile, unittest
from pathlib import Path
from src.core.registry import Registry
from src.godot.integration import audit, build_missing_plan

class TestIntegration(unittest.TestCase):
    def test_triage_and_plan(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); game=root/"game"; game.mkdir()
            (game/"project.godot").touch()
            reg=Registry(root/"studio")
            try:
                a="assets/sprites/tree.png"; b="assets/sprites/rock.png"; c="assets/sprites/present.png"
                (game/"assets/sprites").mkdir(parents=True); (game/c).touch()
                (game/"scene.tscn").write_text("\n".join(f'"res://{p}"' for p in (a,b,c,"music.wav","assets/sprites/blocked.png")))
                (game/"assets/sprites/blocked.png").mkdir()
                reg.load_plan([{"id":"rock","rows":1,"cols":1,"width":32,"height":32,"cells":[{"name":"rock","path":b}]}])
                r=audit(reg,game); actions={x["path"]:x["action"] for x in r["references"]}
                self.assertEqual(actions,{a:"plan",b:"create_existing",c:"none","music.wav":"manual","assets/sprites/blocked.png":"manual"})
                specs=build_missing_plan(reg,game,[a,a],16,32)
                self.assertEqual(len(specs),1); self.assertEqual(specs[0]["cells"][0]["path"],a)
                self.assertEqual(specs,build_missing_plan(reg,game,[a],16,32))
                with self.assertRaises(ValueError):build_missing_plan(reg,game,[a,b],16,32)
                with self.assertRaises(ValueError):build_missing_plan(reg,game,[a],0,32)
                reg.load_plan(specs)
                with self.assertRaises(ValueError):build_missing_plan(reg,game,[a],16,32)
                self.assertFalse((game/a).exists())
            finally:reg.db.close()
