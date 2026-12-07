import tempfile,unittest,zipfile,json,hashlib
from pathlib import Path
from src.core.registry import Registry
from src.release.environment import pixelfantasy_plan
from test_release import png
from src.release.bundle import release_bundle
from src.release.verify import verify_release

class TestVerifier(unittest.TestCase):
    def test_release_and_install(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");s=pixelfantasy_plan()[0];r.load_plan([s]);r.ingest(s["id"],png(s));r.approve(s["id"])
            p=root/"pack.zip";release_bundle(r,p,"1")
            self.assertTrue(verify_release(p)["metadata_pass"])
            game=root/"game";game.mkdir();(game/"project.godot").touch()
            self.assertFalse(verify_release(p,game)["installed_match"])
            r.export(s["id"],game);self.assertTrue(verify_release(p,game)["installed_match"])
            r.db.close()
    def test_semantically_bad_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");s=pixelfantasy_plan()[0];r.load_plan([s]);r.ingest(s["id"],png(s));r.approve(s["id"])
            p=root/"pack.zip";release_bundle(r,p,"1")
            with zipfile.ZipFile(p) as z:data={n:z.read(n) for n in z.namelist()}
            n=next(n for n in data if "/metadata/" in n and n.endswith(".json"));m=json.loads(data[n]);m["cell_size"]=[1,1];data[n]=json.dumps(m).encode()
            manifest=json.loads(data["release-manifest.json"]);manifest["files"][n]={"sha256":hashlib.sha256(data[n]).hexdigest(),"bytes":len(data[n])};data["release-manifest.json"]=json.dumps(manifest).encode()
            bad=root/"bad.zip"
            with zipfile.ZipFile(bad,"w") as z:
                for n,b in data.items():z.writestr(n,b)
            result=verify_release(bad);self.assertTrue(result["checksum_pass"]);self.assertFalse(result["metadata_pass"]);r.db.close()
