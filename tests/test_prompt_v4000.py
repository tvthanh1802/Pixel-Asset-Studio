import unittest
from src.ai.asset_factory import compile_list,CATEGORIES
from src.ai.provider_assets import provider_prompt
from src.ai.prompts import PROFILES
class PremiumTest(unittest.TestCase):
    def test_profiles(self):
        for category in CATEGORIES:
            s=compile_list("oak | spring oak with green foliage","demo",category,"Bright Cozy",premium=True)[0]
            for provider in ("Muse","ComfyUI"):
                p=provider_prompt(s,provider)
                self.assertIn(PROFILES[category],p)
                self.assertIn("spring oak with green foliage",p)
                self.assertIn("Row 1, column 1",p)
                self.assertIn("Bright Cozy",p)
    def test_legacy(self):
        s=compile_list("oak | oak","demo","item","Bright Cozy")[0]
        self.assertNotIn("prompt_version",s)
        self.assertNotIn("ART DIRECTION:",provider_prompt(s))
    def test_grid(self):
        s=compile_list("a | oak\nb | rock\nc | leaf\nd | seed","demo","tile","Bright Cozy",2,True)[0]
        p=provider_prompt(s)
        self.assertIn("Row 2, column 2: seed",p)
        self.assertIn("Fill each tile completely",p)
        self.assertNotIn("Use transparent background",p)
