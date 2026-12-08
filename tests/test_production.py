import io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from src.core.registry import Registry,generate
from src.core.operations import Queue
from src.ai.asset_factory import compile_list
from src.ai.recovery import save_result
from src.quality.visual_review import review_input,parse_verdict,request_review,save_review,current_reviews
from src.quality.cell_repair import repair_plan,apply_repair
from src.processing.image_tools import clean_sprite
from src.factory.character import save_profile
from src.factory.character_consistency import reference_identity_plan
from src.factory.production import production_state,new_jobs
from src.ai.provider_assets import provider_prompt


def png(size,color):
    b=io.BytesIO();Image.new("RGBA",size,color).save(b,"PNG");return b.getvalue()


class ProductionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.reg=Registry(Path(self.tmp.name)/"work");self.addCleanup(self.reg.db.close)
        s=compile_list("\n".join(f"item_{i} | object {i}" for i in range(4)),"test","item","Bright Cozy",2,True)[0]
        self.reg.load_plan([s]);self.sid=s["id"]
        self.reg.ingest(self.sid,png((64,64),"red"))

    def test_review_json_and_staleness(self):
        snap=review_input(self.reg,self.sid,[1,2])
        response=json.dumps({"cells":[{"index":2,"verdict":"fail","reason":"wrong object"},{"index":1,"verdict":"pass","reason":"matches"}]})
        with patch("src.quality.visual_review.router_chat",return_value=response) as mock:
            verdict=request_review(snap,"9Router","dummy","vision-model")
        self.assertEqual(verdict[0]["index"],1)
        self.assertEqual(mock.call_args.args[0][1]["type"],"image_url")
        self.assertEqual(mock.call_args.args[2],"vision-model")
        save_review(self.reg,snap,"9Router","vision-model",verdict)
        self.assertEqual(len(current_reviews(self.reg,self.sid)),2)
        self.reg.replace_cell(self.sid,0,Image.new("RGBA",(32,32),"blue"))
        self.assertEqual(current_reviews(self.reg,self.sid),[])
        with self.assertRaisesRegex(ValueError,"changed"):
            save_review(self.reg,snap,"9Router","vision-model",verdict)

    def test_invalid_review(self):
        for rows in ([],[{"index":True,"verdict":"pass","reason":"ok"}],
                     [{"index":1,"verdict":"unknown","reason":"ok"}]):
            with self.assertRaises(ValueError):parse_verdict(json.dumps({"cells":rows}),[1])

    def test_repair_and_undo(self):
        before=[p.read_bytes() for p in self.reg.cells(self.sid)]
        rid=repair_plan(self.reg,self.sid,2,"correct material")
        _,spec=self.reg.get(rid)
        self.assertEqual((spec["rows"],spec["cols"]),(1,1))
        self.reg.ingest(rid,png((32,32),"green"))
        with self.assertRaises(ValueError):self.reg.approve(rid)
        apply_repair(self.reg,rid)
        after=[p.read_bytes() for p in self.reg.cells(self.sid)]
        self.assertNotEqual(before[1],after[1])
        self.assertEqual(before[0],after[0]);self.assertEqual(before[2:],after[2:])
        with self.assertRaisesRegex(ValueError,"stale"):apply_repair(self.reg,rid)
        self.reg.undo_cell(self.sid,1)
        self.assertEqual(before,[p.read_bytes() for p in self.reg.cells(self.sid)])
        repair_plan(self.reg,self.sid,2,"second try")
        with self.assertRaises(ValueError):repair_plan(self.reg,self.sid,2,"third try")

    def test_approved_cannot_modify(self):
        rid=repair_plan(self.reg,self.sid,1,"fix")
        self.reg.ingest(rid,png((32,32),"blue"));self.reg.approve(self.sid)
        with self.assertRaises(ValueError):apply_repair(self.reg,rid)
        with self.assertRaises(ValueError):self.reg.replace_cell(self.sid,0,Image.new("RGBA",(32,32),"blue"))

    def test_clean_sprite(self):
        im=Image.new("RGBA",(32,32),"white");im.paste("red",(12,10,20,26))
        result=clean_sprite(im,(32,32),0,2)
        self.assertEqual(result.size,(32,32));self.assertEqual(result.getchannel("A").getbbox(),(9,2,23,30))
        with self.assertRaises(ValueError):clean_sprite(Image.new("RGBA",(32,32),"white"),(32,32))

    def test_character_ref_revision(self):
        p=Path(self.tmp.name)/"char.png";p.write_bytes(png((32,64),"red"))
        profile=save_profile(self.reg,"Elara","green coat",reference=p)
        a=reference_identity_plan(self.reg,profile,["walk"])
        self.assertEqual(a[0]["reference_digest"],a[1]["reference_digest"])
        self.assertNotEqual(a[0]["layout_digest"],a[1]["layout_digest"])
        self.assertIn("defines the character identity",provider_prompt(a[1],"Muse"))
        p.write_bytes(png((32,64),"blue"));profile=save_profile(self.reg,"Elara","green coat",reference=p)
        b=reference_identity_plan(self.reg,profile,["walk"])
        self.assertNotEqual(a[0]["id"],b[0]["id"])

    def test_queue_state_recovery(self):
        a=repair_plan(self.reg,self.sid,1,"fix")
        b=repair_plan(self.reg,self.sid,2,"fix")
        self.assertEqual(new_jobs(self.reg,[a,b],1),[a])
        Queue(self.reg).create([a],"Muse")
        with self.assertRaises(ValueError):new_jobs(self.reg,[b])
        save_result(self.reg,a,png((32,32),"blue"))
        state={r["id"]:r["action"] for r in production_state(self.reg)["rows"]}
        self.assertEqual(state[a],"recover");self.assertEqual(state[b],"create")
