import json,tempfile,unittest
from src.ai.prompt_director import plan,parse
class DirectorTest(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            def fake(p,k):
                calls.append(p)
                return json.dumps({"assets":[{"id":"oak","description":"A rounded spring oak with warm bark and bright green leaves."}]})
            self.assertEqual(len(plan(d,"forest","environment","cozy",1,1,"",request=fake)),1)
            self.assertEqual(len(plan(d,"forest","environment","cozy",1,1,"",request=fake)),1)
            self.assertEqual(len(calls),1)
    def test_invalid(self):
        with self.assertRaises(ValueError):parse("not JSON",1)
        with self.assertRaises(ValueError):parse('{"assets":[]}',1)
