import unittest,tempfile,io
from pathlib import Path
from PIL import Image
from src.core.registry import Registry, safe_path
class TestStudio(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(Path(d)/"work")
            spec=dict(id="test",rows=1,cols=2,width=16,height=16,cells=[dict(name="a",path="assets/sprites/a.png"),dict(name="b",path="assets/sprites/b.png")])
            r.load_plan([spec]);r.load_plan([spec])
            im=Image.new("RGBA",(32,16),"red");im.paste("blue",(16,0,32,16));b=io.BytesIO();im.save(b,format="PNG")
            r.ingest("test",b.getvalue())
            with self.assertRaises(ValueError):r.ingest("test",b.getvalue())
            p=Path(d)/"game";p.mkdir();(p/"project.godot").touch()
            with self.assertRaises(ValueError):r.export("test",p)
            r.approve("test");r.export("test",p)
            self.assertEqual(Image.open(p/"assets/sprites/b.png").getpixel((0,0)),(0,0,255,255))
            self.assertEqual(r.get("test")[0]["status"],"exported")
            r.db.close()
    def test_path(self):
        with self.assertRaises(ValueError):safe_path("assets/sprites/../../x.png")

class TestPlanner(unittest.TestCase):
    def test_catalog(self):
        from src.factory.planner import catalog_plan, animation_plan, portrait_plan
        from src.core.registry import validate
        plan=catalog_plan()
        self.assertEqual(sum(len(s["cells"]) for s in plan),196)
        for s in plan+animation_plan("Elara","walk")+portrait_plan("Elara","green dress"):validate(s)
    def test_processing(self):
        from src.processing.image_tools import quality,remove_border_background
        im=Image.new("RGBA",(16,16),"white");im.paste("red",(4,4,12,12))
        out=remove_border_background(im)
        self.assertEqual(out.getpixel((0,0))[3],0)
        self.assertEqual(out.getpixel((8,8)),(255,0,0,255))
        self.assertTrue(quality([out,out]))

    def test_tileset(self):
        from src.factory.planner import tileset_plan
        from src.core.registry import validate
        s=tileset_plan("grass to dirt")[0];validate(s)
        self.assertEqual(len(s["cells"]),16)
        self.assertEqual(s["width"],16)
    def test_crop_and_manifest(self):
        from src.factory.planner import animation_plan
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);s=animation_plan("Hero","walk")[0];r.load_plan([s])
            im=Image.new("RGBA",(64,64),"white");b=io.BytesIO();im.save(b,format="PNG")
            r.ingest(s["id"],b.getvalue())
            self.assertIn("padded",r.get(s["id"])[0]["error"])
            r.edit_cell(s["id"],0,(0,0,16,16))
            self.assertEqual(r.manifest(s["id"])["cells"][4]["row"],1)
            self.assertTrue(r.report(s["id"]))
            r.db.close()

    def test_production_and_revision(self):
        from src.factory.planner import production_plan
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);p=production_plan();r.load_plan(p);r.load_plan(p)
            self.assertEqual(sum(len(s["cells"]) for s in p),1088)
            new=r.revision(p[0]["id"])
            self.assertEqual(r.get(new)[1]["revision_of"],p[0]["id"])
            self.assertEqual(r.stats()["pending"],(153,1092))
            r.db.close()

    def test_godot_resource(self):
        from src.factory.planner import animation_plan
        with tempfile.TemporaryDirectory() as d:
            r=Registry(Path(d)/"work");s=animation_plan("Hero","walk")[0];r.load_plan([s])
            b=io.BytesIO();Image.new("RGBA",(64,128),"red").save(b,format="PNG")
            r.ingest(s["id"],b.getvalue());r.approve(s["id"])
            p=Path(d)/"game";p.mkdir();(p/"project.godot").touch()
            r.export(s["id"],p)
            dest=p/"assets/sprites/generated/metadata"
            txt=(dest/(s["id"]+".tres")).read_text()
            self.assertEqual(txt.count('[ext_resource'),16)
            self.assertIn('"name": &"down"',txt)
            self.assertTrue((dest/(s["id"]+".json")).is_file())
            r.db.close()

    def test_mouse_crop_palette(self):
        from src.processing.image_tools import crop_from_display,process_cell
        self.assertEqual(crop_from_display((50,60),(10,20),(0,0),2,(32,32)),(5,10,25,30))
        im=Image.new("RGBA",(8,8),(0,0,0,0));im.paste((255,0,0,255),(2,2,6,6))
        result=process_cell(im,2,True)
        self.assertEqual(result.size,(4,4))
        self.assertEqual(result.getchannel("A").getextrema(),(255,255))

    def test_undo(self):
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d)
            spec=dict(id="edit",rows=1,cols=1,width=16,height=16,cells=[dict(name="a",path="assets/sprites/a.png")])
            r.load_plan([spec]);im=Image.new("RGBA",(32,32),"white");im.paste("red",(8,8,24,24));b=io.BytesIO();im.save(b,format="PNG")
            r.ingest("edit",b.getvalue());p=r.cells("edit")[0];original=p.read_bytes()
            r.edit_cell("edit",0,(8,8,24,24));changed=p.read_bytes();self.assertNotEqual(original,changed)
            r.undo_cell("edit",0);self.assertEqual(p.read_bytes(),original)
            r.undo_cell("edit",0);self.assertEqual(p.read_bytes(),changed);r.db.close()

    def test_character_profile(self):
        from src.factory.character import save_profile,profiles,character_plan
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);p=save_profile(r,"Elara","green dress","green gold")
            self.assertEqual(profiles(r)[0],p)
            self.assertIn("green dress",character_plan(p)[1]["style"]);r.db.close()

    def test_world(self):
        from src.godot.world import tile_preview,tileset_resource
        from src.factory.planner import tileset_plan
        im=Image.new("RGBA",(16,16),"red");other=Image.new("RGBA",(16,16),"blue")
        out,w=tile_preview([im,other],[[0,1]])
        self.assertEqual(out.size,(32,16));self.assertEqual(len(w),1)
        self.assertIn('sources/15',tileset_resource(tileset_plan("grass")[0]))

    def test_timeline(self):
        from src.factory.planner import animation_plan
        from src.godot.export import sprite_frames
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);s=animation_plan("Hero","walk")[0];r.load_plan([s])
            b=io.BytesIO();Image.new("RGBA",(64,128),"red").save(b,format="PNG")
            r.ingest(s["id"],b.getvalue());r.animation_settings(s["id"],12,[3,2,1,0])
            r.load_plan([s])
            txt=sprite_frames(r.get(s["id"])[1])
            self.assertIn('"speed": 12.0',txt);self.assertIn('ExtResource("4")',txt)
            r.db.close()

class TestFactory(unittest.TestCase):
    def test_factory_idempotence(self):
        from src.factory.starter_plans import factory_plan
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);p=factory_plan();r.load_plan(p);r.load_plan(p)
            self.assertEqual(len(r.rows()),len(p))
            self.assertGreaterEqual(sum(len(s["cells"]) for s in p),10_000)
            r.db.close()

    def test_project_audit(self):
        from src.factory.starter_plans import audit_project
        with tempfile.TemporaryDirectory() as d:
            r=Registry(Path(d)/"work")
            r.load_plan([dict(id="audit",rows=1,cols=2,width=16,height=16,cells=[dict(name="a",path="assets/sprites/a.png"),dict(name="b",path="assets/sprites/b.png")])])
            b=io.BytesIO();Image.new("RGBA",(32,16),"red").save(b,format="PNG")
            r.ingest("audit",b.getvalue())
            p=Path(d)/"game";p.mkdir();(p/"project.godot").touch()
            self.assertEqual(audit_project(r,p)["missing"],2)
            target=p/"assets/sprites/a.png";target.parent.mkdir(parents=True);target.write_bytes(b"existing")
            self.assertEqual(audit_project(r,p)["conflicts"],1)
            self.assertEqual(target.read_bytes(),b"existing")
            r.db.close()

    def test_workflow_marker(self):
        from src.ai.providers import prepare_workflow
        from src.factory.planner import portrait_plan
        spec=portrait_plan("Hero","green")[0]
        graph={"1":{"class_type":"CLIPTextEncode","inputs":{"text":"{{PROMPT}}"}}}
        result=prepare_workflow(graph,spec)
        self.assertNotEqual(result,graph)
        self.assertEqual(graph["1"]["inputs"]["text"],"{{PROMPT}}")
        graph["1"]["inputs"]["text"]="{{PROMPT}} {{PROMPT}}"
        with self.assertRaises(ValueError):prepare_workflow(graph,spec)

class TestArtTools(unittest.TestCase):
    def test_regions_and_import(self):
        from src.processing.image_tools import detect_regions
        im=Image.new("RGBA",(35,17));im.paste("red",(2,2,7,8));im.paste("blue",(20,3,30,12))
        boxes=detect_regions(im);self.assertEqual(boxes,[(2,2,7,8),(20,3,30,12)])
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);r.load_plan([dict(id="irregular",rows=1,cols=2,width=16,height=16,cells=[dict(name="a",path="assets/sprites/a.png"),dict(name="b",path="assets/sprites/b.png")])])
            b=io.BytesIO();im.save(b,format="PNG");r.ingest("irregular",b.getvalue(),boxes)
            self.assertEqual(r.get("irregular")[0]["status"],"review")
            with Image.open(r.cells("irregular")[1]) as cell:self.assertEqual(cell.getpixel((8,8)),(0,0,255,255))
            r.db.close()
    def test_palette_and_alpha(self):
        from src.processing.image_tools import save_palette,load_palette,remap_palette,color_report
        colors=["#000000","#ffffff"]
        with tempfile.TemporaryDirectory() as d:
            save_palette(Path(d),colors);self.assertEqual(load_palette(Path(d)),colors)
        im=Image.new("RGBA",(2,1));im.putdata([(240,240,240,128),(10,10,10,0)])
        result=remap_palette(im,colors)
        self.assertEqual(result.getpixel((0,0)),(255,255,255,128))
        self.assertEqual(result.getpixel((1,0))[3],0)
        self.assertEqual(color_report(result,colors)["match"],100)
    def test_layers(self):
        from src.processing.image_tools import compose_layers
        a=Image.new("RGBA",(2,2),"red");b=Image.new("RGBA",(2,2));b.putpixel((0,0),(0,0,255,255))
        out=compose_layers([a,b]);self.assertEqual(out.getpixel((0,0)),(0,0,255,255));self.assertEqual(out.getpixel((1,1)),(255,0,0,255))
        with self.assertRaises(ValueError):compose_layers([a,Image.new("RGBA",(1,1))])

class TestGameTools(unittest.TestCase):
    def test_auto_match(self):
        from src.core.game_data import auto_layout,edge_score
        images=[Image.new("RGBA",(16,16),c) for c in ("red","blue")]
        self.assertEqual(auto_layout(images,3,2,1),[[1,1,1],[1,1,1]])
        self.assertEqual(edge_score(images[0],images[0],"left"),0)
        self.assertGreater(edge_score(images[0],images[1],"top"),0)
    def test_collision_export(self):
        from src.factory.planner import tileset_plan
        from src.godot.world import tileset_resource
        with tempfile.TemporaryDirectory() as d:
            r=Registry(Path(d)/"work");s=tileset_plan("test ground")[0];r.load_plan([s])
            b=io.BytesIO();Image.new("RGBA",(64,64),"green").save(b,format="PNG");r.ingest(s["id"],b.getvalue())
            r.collision_settings(s["id"],[2,2,5]);r.load_plan([s])
            self.assertEqual(r.manifest(s["id"])["collision"],[2,5])
            txt=tileset_resource(r.get(s["id"])[1]);self.assertEqual(txt.count("polygon_0/points"),2)
            self.assertIn("physics_layer_0/collision_layer = 1",txt)
            r.approve(s["id"])
            p=Path(d)/"game";p.mkdir();(p/"project.godot").touch();r.export(s["id"],p)
            self.assertEqual((p/"assets/sprites/generated/metadata"/(s["id"]+".tres")).read_text(),txt)
            r.db.close()
    def test_items(self):
        from src.core.game_data import save_item,item_db
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);item=dict(id="moonroot",name="Moonroot",category="seed",rarity="rare",price=25,icon="assets/sprites/moonroot.png")
            save_item(root,item);self.assertEqual(item_db(root)["moonroot"],item)
            with self.assertRaises(ValueError):save_item(root,{**item,"price":-1})
            self.assertEqual(item_db(root)["moonroot"],item)

class TestPacks(unittest.TestCase):
    def test_presets_and_pack(self):
        from src.factory.packs import library,save_entry,pack_plan,pack_summary
        from src.core.registry import prompt
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);data=library(r.root);save_entry(r.root,"styles","custom","Warm original pixels")
            self.assertEqual(library(r.root)["styles"]["custom"],"Warm original pixels")
            p=pack_plan("greenhaven","building",["forge","inn"],data["styles"]["bright_cozy"],data["templates"]["building"])
            self.assertEqual([c["variant"] for c in p[0]["cells"]],["spring","summer","autumn","winter"])
            self.assertIn("Exact 2 columns by 2 rows",prompt(p[0]))
            r.load_plan(p);r.load_plan(p)
            q=pack_plan("mistwood","building",["forge"],"style","template");r.load_plan(q)
            self.assertEqual(pack_summary(r)["greenhaven"]["cells"],8)
            self.assertEqual(pack_summary(r)["mistwood"]["pending"],1)
            with self.assertRaises(ValueError):pack_plan("greenhaven","building",["Forge","forge"],"a","b")
            with self.assertRaises(ValueError):r.load_plan(pack_plan("greenhaven","building",["forge"],"different style","template"))
            r.db.close()

class TestPipeline(unittest.TestCase):
    def test_new_pack_types_and_migration(self):
        import json
        from src.factory.packs import library,pack_plan
        from src.godot.export import sprite_frames
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"prompt_library.json").write_text(json.dumps({"styles":{"bright_cozy":"custom"},"templates":{"seasonal":"old"}}))
            data=library(root)
            self.assertEqual(data["styles"]["bright_cozy"],"custom");self.assertIn("creature",data["templates"])
            for kind,n in (("creature",16),("vfx",4),("ui",4)):
                s=pack_plan("world",kind,["test"],"style",data["templates"][kind])[0]
                self.assertEqual(len(s["cells"]),n)
                if kind=="creature":self.assertIn('"name": &"up"',sprite_frames(s))
    def test_workspace_and_zip(self):
        from src.core.pipeline import workspace_path,project_names,package_assets
        import zipfile,hashlib,json
        from src.factory.packs import pack_plan
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            a=Registry(workspace_path(base));b=Registry(workspace_path(base,"other"))
            self.assertEqual(project_names(base),["default","other"])
            with self.assertRaises(ValueError):workspace_path(base,"../bad")
            spec=pack_plan("greenhaven","ui",["map"],"style","template")[0]
            a.load_plan([spec]);self.assertEqual(len(b.rows()),0)
            out=base/"pack.zip"
            with self.assertRaises(ValueError):package_assets(a,out)
            self.assertFalse(out.exists())
            raw=io.BytesIO();Image.new("RGBA",(64,64),"green").save(raw,format="PNG")
            a.ingest(spec["id"],raw.getvalue());a.approve(spec["id"])
            manifest=package_assets(a,out,"greenhaven")
            with zipfile.ZipFile(out) as z:
                self.assertEqual(json.loads(z.read("asset-package.json")),manifest)
                for f in manifest["files"]:self.assertEqual(hashlib.sha256(z.read(f["path"])).hexdigest(),f["sha256"])
            self.assertEqual(a.get(spec["id"])[0]["status"],"approved")
            with self.assertRaises(FileExistsError):package_assets(a,out)
            a.db.close();b.db.close()

class TestOperations(unittest.TestCase):
    def test_resume_history(self):
        from src.core.operations import Queue
        from src.factory.packs import pack_plan
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);p=pack_plan("world","ui",["map","bag"],"style","template");r.load_plan(p)
            a,b=[s["id"] for s in p]
            q=Queue(r);batch=q.create([a,b],"Muse");self.assertTrue(q.begin(batch,a));self.assertFalse(q.begin(batch,a))
            raw=io.BytesIO();Image.new("RGBA",(64,64),"green").save(raw,format="PNG");r.ingest(a,raw.getvalue())
            q.begin(batch,b);r.db.close()
            r=Registry(d);q=Queue(r);q.reconcile()
            self.assertEqual([j["state"] for j in q.jobs(batch)],["done","uncertain"])
            self.assertEqual(q.remaining(batch),[b]);q.begin(batch,b);q.finish(batch,b,"429")
            self.assertEqual(q.jobs(batch)[1]["attempts"],2);self.assertEqual(q.jobs(batch)[1]["error"],"429");r.db.close()
    def test_backup_restore_and_paging(self):
        from src.core.operations import snapshot,restore_snapshot,catalog_page
        from src.factory.planner import production_plan
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"orig");r.load_plan(production_plan())
            rows,page,pages,total=catalog_page(r,page=1)
            self.assertEqual((page,pages,total),(1,2,152));self.assertEqual(len(rows),52)
            out=root/"backup.zip";snapshot(r,out);restore_snapshot(out,root/"restored")
            rr=Registry(root/"restored");self.assertEqual(rr.stats(),r.stats())
            with self.assertRaises(FileExistsError):restore_snapshot(out,root/"restored")
            rr.db.close();r.db.close()
    def test_instance_lock(self):
        from src.core.operations import instance_lock
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"lock"
            with instance_lock(p):
                with self.assertRaises(BlockingIOError):
                    with instance_lock(p):pass
            with instance_lock(p):pass

class TestV6(unittest.TestCase):
    def test_download_matching_import_qc_pixels(self):
        from src.processing.downloads import match_downloads,import_mapped,save_pixels,qc_project
        from src.factory.packs import pack_plan
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");p=pack_plan("world","ui",["map","bag"],"style","template");r.load_plan(p)
            a,b=[s["id"] for s in p];downloads=root/"downloads";downloads.mkdir()
            x=downloads/(a+"__download.png");y=downloads/"random.png"
            for f in (x,y):Image.new("RGBA",(64,64),"green").save(f)
            matches={f["path"].name:f["suggestion"] for f in match_downloads(r,downloads)}
            self.assertEqual(matches[x.name],a);self.assertIsNone(matches[y.name])
            with self.assertRaises(ValueError):import_mapped(r,[(a,x),(a,y)])
            self.assertEqual(import_mapped(r,[(a,x),(b,y)]),[(a,None),(b,None)])
            self.assertTrue(any("identical" in w["message"] for w in qc_project(r)["warnings"]))
            im=Image.new("RGBA",(32,32),"blue");save_pixels(r,a,0,im)
            with Image.open(r.cells(a)[0]) as saved:self.assertEqual(saved.getpixel((0,0)),(0,0,255,255))
            r.undo_cell(a,0)
            with Image.open(r.cells(a)[0]) as saved:self.assertEqual(saved.getpixel((0,0)),(0,128,0,255))
            r.db.close()
    def test_reference_marker(self):
        from src.ai.providers import prepare_workflow
        from src.factory.packs import pack_plan
        s=pack_plan("world","ui",["map"],"style","template")[0]
        g={"1":{"class_type":"CLIPTextEncode","inputs":{"text":"{{PROMPT}}"}},"2":{"class_type":"LoadImage","inputs":{"image":"{{REFERENCE}}"}}}
        with self.assertRaises(ValueError):prepare_workflow(g,s)
        with self.assertRaises(ValueError):prepare_workflow(g,s,"../ref.png")
        self.assertEqual(prepare_workflow(g,s,"ref.png")["2"]["inputs"]["image"],"ref.png")
        self.assertEqual(g["2"]["inputs"]["image"],"{{REFERENCE}}")
    def test_failed_import_no_partial_cells(self):
        from src.factory.packs import pack_plan
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);s=pack_plan("world","ui",["map"],"style","template")[0];r.load_plan([s])
            im=Image.new("RGBA",(64,64));im.paste("red",(0,0,32,32));raw=io.BytesIO();im.save(raw,format="PNG")
            with self.assertRaises(ValueError):r.ingest(s["id"],raw.getvalue())
            self.assertFalse(r.cells(s["id"])[0].exists());r.db.close()

class TestSuiteV7(unittest.TestCase):
    def test_design_dependencies(self):
        from src.processing.design_tools import design_plan,dependency_report
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work")
            s=design_plan("# Game\n- ASSET | greenhaven | building | forge | bright_cozy\n",r.root)
            r.load_plan(s);r.load_plan(s)
            game=root/"game";game.mkdir();(game/"project.godot").touch()
            path=s[0]["cells"][0]["path"]
            (game/"scene.tscn").write_text(f'[ext_resource path="res://{path}"]\n[ext_resource path="res://assets/sprites/unknown.png"]')
            report=dependency_report(r,game)
            self.assertEqual(report["missing"],2);self.assertEqual(report["unplanned_missing"],1)
            self.assertEqual(next(x for x in report["references"] if x["path"]==path)["sheet"],s[0]["id"])
            with self.assertRaises(ValueError):design_plan("narrative only",r.root)
            r.db.close()
    def test_atlas_pixels(self):
        from src.processing.design_tools import texture_atlas
        from src.factory.packs import pack_plan
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");s=pack_plan("world","ui",["map"],"style","template")[0];r.load_plan([s])
            im=Image.new("RGBA",(64,64),"red");im.paste("blue",(32,0,64,32))
            raw=io.BytesIO();im.save(raw,format="PNG");r.ingest(s["id"],raw.getvalue());r.approve(s["id"])
            output=root/"atlas.zip";m=texture_atlas(r,output,size=256)
            with zipfile.ZipFile(output) as z:
                for entry,p in zip(m["sprites"],r.cells(s["id"])):
                    x,y,w,h=entry["rect"]
                    with Image.open(io.BytesIO(z.read(f"atlas_{entry['page']:03d}.png"))) as atlas,Image.open(p) as source:
                        self.assertEqual(atlas.crop((x,y,x+w,y+h)).tobytes(),source.tobytes())
            with self.assertRaises(FileExistsError):texture_atlas(r,output)
            r.db.close()
    def test_fill_and_map(self):
        from src.processing.design_tools import flood_fill,composite_map
        im=Image.new("RGBA",(4,4),"red");im.paste("blue",(2,0,3,4))
        flood_fill(im,(0,0),(0,255,0,255))
        self.assertEqual(im.getpixel((3,0)),(255,0,0,255))
        out=composite_map([Image.new("RGBA",(16,16),"green")],[[0,0]],[(1,0,Image.new("RGBA",(8,8),"red"))])
        self.assertEqual(out.size,(32,16));self.assertEqual(out.getpixel((24,12)),(255,0,0,255))

class TestSuiteV8(unittest.TestCase):
    def test_godot_atlas_and_map(self):
        from src.processing.design_tools import texture_atlas
        from src.processing.map_tools import map_document,load_map_assets,production_report
        from src.factory.packs import pack_plan
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=Registry(root/"work");s=pack_plan("world","ui",["map"],"style","template")[0];r.load_plan([s])
            raw=io.BytesIO();Image.new("RGBA",(64,64),"green").save(raw,format="PNG");r.ingest(s["id"],raw.getvalue());r.approve(s["id"])
            path=root/"godot.zip";manifest=texture_atlas(r,path,size=256,godot=True)
            with zipfile.ZipFile(path) as z:
                entry=manifest["sprites"][0];txt=z.read(entry["resource"]).decode()
                self.assertIn('type="AtlasTexture"',txt)
                self.assertIn("res://assets/sprites/generated/atlases/atlas_000.png",txt)
                self.assertIn("assets/sprites/generated/atlases/atlas_000.png",z.namelist())
            tiles=[(s["cells"][0]["path"],Image.new("RGBA",(32,32),"green"))]
            doc=map_document(tiles,[[0]],tiles,{(0,0):0})
            t,o,l,m=load_map_assets(r,doc);self.assertEqual(l,[[0]]);self.assertEqual(m,{(0,0):0})
            self.assertEqual(t[0][1].size,(32,32));self.assertEqual(production_report(r)["quality"]["checked"],4)
            r.db.close()

class TestSuiteV9(unittest.TestCase):
    def test_prompt_normalizer(self):
        from src.ai.provider_assets import provider_prompt,normalize,visual_hash
        from src.factory.planner import animation_plan
        spec=animation_plan("Hero","walk")[0]
        self.assertIn("same identity",provider_prompt(spec,"Muse"))
        self.assertNotEqual(provider_prompt(spec,"Muse"),provider_prompt(spec,"ComfyUI"))
        im=Image.new("RGBA",(16,16),"white");im.paste("red",(5,4,11,12))
        out=normalize(im,(16,16),True,12,0,True)
        self.assertEqual(out.getchannel("A").getbbox(),(5,8,11,16))
        self.assertEqual(im.getpixel((0,0)),(255,255,255,255))
        self.assertEqual(visual_hash(out),visual_hash(out.copy()))
    def test_identity_revisions_readiness(self):
        from src.ai.provider_assets import revision_family,readiness,near_duplicates
        from src.factory.character import save_profile,character_plan
        with tempfile.TemporaryDirectory() as d:
            r=Registry(d);profile=save_profile(r,"Hero","green outfit",identity="amber eyes")
            self.assertIn("amber eyes",character_plan(profile)[1]["style"])
            spec=character_plan(profile)[0];r.load_plan([spec]);rev=r.revision(spec["id"])
            self.assertEqual({x["id"] for x in revision_family(r,rev)},{spec["id"],rev})
            raw=io.BytesIO();Image.new("RGBA",(384,192),"green").save(raw,format="PNG")
            r.ingest(spec["id"],raw.getvalue());r.approve(spec["id"])
            r.ingest(rev,raw.getvalue())
            self.assertEqual(readiness(r)["ready"],1)
            self.assertTrue(near_duplicates(r)["matches"]);r.db.close()
