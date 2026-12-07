import tempfile,unittest
from src.core.registry import Registry
from src.core.operations import Queue
from src.ai.asset_factory import compile_list,inspect_plan,register_plan,next_batch

class FactoryTest(unittest.TestCase):
    def test_large_plan(self):
        specs=compile_list("\n".join(f"item_{i} | original item {i}" for i in range(1000)),"demo","item","Bright Cozy",4)
        self.assertEqual(sum(len(s["cells"]) for s in specs),1000)
        self.assertEqual(len(specs),70)
        self.assertEqual(len({c["path"] for s in specs for c in s["cells"]}),1000)
    def test_register_and_queue(self):
        with tempfile.TemporaryDirectory() as d:
            reg=Registry(d)
            try:
                specs=compile_list("tree | oak\nrock | stone","demo","prop","original",1)
                register_plan(reg,specs,"Muse")
                self.assertEqual([r["state"] for r in register_plan(reg,specs,"Muse")],["pending"]*2)
                ids=[s["id"] for s in specs];self.assertEqual(next_batch(reg,ids,1),ids[:1])
                Queue(reg).create(ids[:1],"Muse")
                with self.assertRaises(ValueError):next_batch(reg,ids,100)
                from test_release import png
                reg.ingest(ids[0],png(specs[0]))
                self.assertEqual(next_batch(reg,ids,100),ids[1:])
                changed=compile_list("tree | birch","demo","prop","original",1)
                with self.assertRaises(ValueError):register_plan(reg,changed,"Muse")
                self.assertEqual(len(reg.rows()),2)
            finally:reg.db.close()
    def test_invalid(self):
        for text in ("../bad | thing","a | x\na | y","bad line"):
            with self.assertRaises(ValueError):compile_list(text,"demo","item","style")
