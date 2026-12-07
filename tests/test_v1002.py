import tempfile,unittest
from src.core.registry import Registry
from src.factory.character_consistency import identity_plan
class TestConsistency(unittest.TestCase):
    def test_identity_revision(self):
        p=dict(name="Elara",description="Green cloak",identity="Brown hair",palette="green")
        a=identity_plan(p,["walk","attack"])
        self.assertEqual(len(a),3)
        self.assertEqual(len({s["identity_revision"] for s in a}),1)
        self.assertTrue(all("Brown hair" in s["style"] for s in a))
        b=identity_plan({**p,"description":"Blue cloak"},["walk","attack"])
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);r.load_plan(a);r.load_plan(a);r.load_plan(b);self.assertEqual(len(r.rows()),6);r.db.close()
    def test_invalid(self):
        with self.assertRaises(ValueError):identity_plan(dict(name="Elara",description="Green"),["bad"])
    def test_frame_variants(self):
        p=dict(name="Elara",description="Green")
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);r.load_plan(identity_plan(p,["walk"],frames=4));r.load_plan(identity_plan(p,["walk"],frames=6));self.assertEqual(len(r.rows()),3);r.db.close()
