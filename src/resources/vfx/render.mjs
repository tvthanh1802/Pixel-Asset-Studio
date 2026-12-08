// Bridge to an explicitly selected local pixelfx checkout. No AI-authored JS.
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { writeFileSync } from "node:fs";
const [root,id,out,raw] = process.argv.slice(2);
const cfg=JSON.parse(raw);
if (!/^[a-z0-9-]+\/[a-z0-9-]+$/.test(id)) throw Error("Invalid effect ID");
const {loadEffect,renderFrames}=await import(pathToFileURL(join(root,"tools/lib/fxlib.mjs")).href);
const {encodePNG}=await import(pathToFileURL(join(root,"tools/lib/png.mjs")).href);
const fx=await loadEffect(id);
const m=fx.meta,[w,h]=m.size,[x,y]=m.origin;
const fps=cfg.fps, n=Math.max(1,Math.round(m.duration*fps)+(m.loop?0:1));
if (![w,h].every(v=>Number.isInteger(v)&&v>0&&v<=512) ||
    ![x,y].every(Number.isFinite) || !Number.isFinite(m.duration) || m.duration<=0 ||
    !Number.isInteger(fps)||fps<4||fps>30||n>360||n*w*h>24_000_000)
  throw Error("Effect exceeds bounded render budget; lower FPS");
const options={light:cfg.light};
if(cfg.palette.length) options.palette=cfg.palette;
if (id==="fire/campfire" && Number.isInteger(cfg.shape?.height) && cfg.shape.height>=12 && cfg.shape.height<=34)
  options.height=cfg.shape.height;
const r=renderFrames(fx,{fps,seed:cfg.seed,bg:"none",actor:false,options});
for(let i=0;i<r.frames.length;i++)
  writeFileSync(join(out,String(i).padStart(4,"0")+".png"),encodePNG(r.w,r.h,r.frames[i].clear));
writeFileSync(join(out,"meta.json"),JSON.stringify({id,name:m.name,description:m.desc,loop:!!m.loop,
  pivot:[x,y],w,h,fps,n:r.frames.length,actor:!!m.actor,has_act:!!fx.mod.act,
  source_palette:m.options?.palette??[]}));
