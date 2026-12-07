import tempfile,unittest
from src.factory.design_director import TEMPLATE,compile_design,audit,apply_plan
from src.core.registry import Registry
from src.core.operations import Queue

class TestDirector(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);rows=compile_design(TEMPLATE,r.root)
            self.assertEqual(len(rows),6)
            self.assertEqual([e["priority"] for e in rows],["P0"]*3+["P1"]*2+["P2"])
            ids=apply_plan(r,rows);self.assertEqual(len(ids),6)
            self.assertEqual(apply_plan(r,rows),ids)
            q=Queue(r);b=q.create(ids,"Muse")
            self.assertEqual(q.remaining(b),ids)
            self.assertTrue(all(e["state"]=="pending" for e in audit(r,rows)))
            r.db.close()
    def test_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);rows=compile_design(TEMPLATE,r.root);apply_plan(r,rows)
            changed=compile_design(TEMPLATE.replace("green cloak, warm smile","blue coat"),r.root)
            self.assertIn("conflict",[e["state"] for e in audit(r,changed)])
            with self.assertRaises(ValueError):apply_plan(r,changed)
            self.assertEqual(len(r.rows()),6);r.db.close()
    def test_dedup_and_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);line="ASSET | P2 | village | building | forge | greenhaven"
            rows=compile_design(line+"\n"+line.replace("P2","P0"),r.root)
            self.assertEqual(len(rows),1);self.assertEqual(rows[0]["priority"],"P0")
            with self.assertRaises(ValueError):compile_design(line.replace("P2","P9"),r.root)
            with self.assertRaises(ValueError):compile_design(line+"\n"+line.replace("greenhaven","mistwood"),r.root)
            r.db.close()
