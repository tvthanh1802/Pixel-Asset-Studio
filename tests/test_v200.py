import unittest
from src.quality.smoke import run_smoke

class TestSmoke(unittest.TestCase):
    def test_full_pipeline(self):
        r=run_smoke()
        self.assertTrue(r["passed"],r)
        self.assertEqual(len(r["steps"]),6)
        self.assertFalse(r["live_ai"])
        self.assertFalse(r["godot_runtime"])
