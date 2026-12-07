import unittest
from src.factory.planner import animation_plan,portrait_plan,tileset_plan
from src.ai.prompts import prompt_report
from src.ai.provider_assets import provider_prompt
from src.ai.providers import prepare_workflow
class TestPromptLab(unittest.TestCase):
    def test_portrait_and_animation(self):
        a=animation_plan("Elara","walk")[0];p=portrait_plan("Elara","green cloak")[0]
        self.assertIn("fixed foot baseline",provider_prompt(a))
        self.assertIn("anime dialogue portraits",provider_prompt(p))
        self.assertNotIn("no photographic textures",provider_prompt(p))
        self.assertEqual(prompt_report(a,"Muse")["prompt"],provider_prompt(a))
    def test_workflow(self):
        s=tileset_plan("grass")[0]
        graph={"1":{"class_type":"CLIPTextEncode","inputs":{"text":"{{PROMPT}}"}}}
        self.assertEqual(prepare_workflow(graph,s)["1"]["inputs"]["text"],prompt_report(s,"ComfyUI")["prompt"])
        self.assertEqual(prompt_report(s,"Muse")["warnings"],[])
