import tempfile,unittest
from pathlib import Path
from src.core.registry import Registry
from src.core.operations import Queue
from src.factory.scheduler import schedule

class TestProductionControl(unittest.TestCase):
    def test_shared_priority_and_queue_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);game=root/"game";game.mkdir();(game/"project.godot").touch()
            r=Registry(root/"studio")
            try:
                paths=["assets/sprites/tree.png","assets/sprites/rock.png","assets/sprites/flower.png"]
                r.load_plan([dict(id=name,rows=1,cols=1,width=16,height=16,cells=[dict(name=name,path=p)]) for name,p in zip(("tree","rock","flower"),paths)])
                for folder,filename,refs in (("village","a",[paths[0],paths[1]]),("forest","b",[paths[0],paths[2]]),("forest","c",[paths[0]])):
                    (game/folder).mkdir(exist_ok=True);(game/folder/(filename+".tscn")).write_text("\n".join('"res://'+p+'"' for p in refs))
                p=schedule(r,game,limit=1)
                self.assertEqual(p["totals"]["total"],3)
                self.assertEqual(sum(a["total"] for a in p["areas"]),4)
                self.assertEqual(p["batch"][0]["id"],"tree")
                self.assertEqual(p["batch"][0]["sources"],3)
                self.assertIsNone(r.db.execute("SELECT 1 FROM sqlite_master WHERE name='jobs'").fetchone())
                self.assertEqual({x["id"] for x in schedule(r,game,"forest")["batch"]},{"tree","flower"})
                self.assertEqual(schedule(r,game,"forest")["batch"][0]["sources"],2)
                Queue(r).create(["tree"],"Muse")
                p=schedule(r,game);self.assertEqual(p["deferred"],1)
                self.assertEqual({x["id"] for x in p["batch"]},{"rock","flower"})
                with self.assertRaises(ValueError):schedule(r,game,"unknown")
                with self.assertRaises(ValueError):schedule(r,game,limit=101)
            finally:r.db.close()
