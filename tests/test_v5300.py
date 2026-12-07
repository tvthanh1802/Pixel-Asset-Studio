import tempfile,json,unittest
from src.ai.prompt_director import plan,save_settings,load_settings
from src.ai.asset_factory import compile_list
class WorkflowTest(unittest.TestCase):
    def test_settings(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(load_settings(d,"item")["total"],20)
            save_settings(d,"item","cozy forest",50,10)
            self.assertEqual(load_settings(d,"item")["game"],"cozy forest")
            self.assertEqual(load_settings(d,"tile")["game"],"")
    def test_resume_after_failure(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            def reply(id):
                return json.dumps({"assets":[{"id":id,"description":"A distinctive original warm wooden object with a clear silhouette."}]})
            def fail(p,k):
                calls.append(p)
                if len(calls)==2:raise RuntimeError("offline")
                return reply("first")
            with self.assertRaises(RuntimeError):plan(d,"forest","prop","cozy",2,1,"",request=fail)
            result=plan(d,"forest","prop","cozy",2,1,"",request=lambda p,k:reply("second"))
            self.assertEqual([r["id"] for r in result],["first","second"])
            specs=compile_list("\n".join(r["id"]+" | "+r["description"] for r in result),"demo","prop","cozy",1,True)
            self.assertEqual(len(specs),2)
