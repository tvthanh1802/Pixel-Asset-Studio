"""Local ComfyUI API workflow adapter. User supplies an API-format workflow."""
import json,time,uuid,urllib.request,urllib.parse,copy
from pathlib import Path
from src.core.registry import prompt,MAX_IMAGE
BASE="http://127.0.0.1:8188"

def prepare_workflow(workflow,spec,reference=None):
    if not isinstance(workflow,dict) or not workflow:raise ValueError("Expected API-format workflow")
    graph=copy.deepcopy(workflow)
    count=0;refs=0
    for node in graph.values():
        if not isinstance(node,dict) or "class_type" not in node or not isinstance(node.get("inputs",{}),dict):raise ValueError("Expected API-format workflow")
        for key,value in node.get("inputs",{}).items():
            if value=="{{REFERENCE}}":
                if node["class_type"]!="LoadImage" or key!="image":raise ValueError("Reference marker only in LoadImage.image")
                if not reference or not isinstance(reference,str) or not __import__("re").fullmatch(r"[A-Za-z0-9_.-]+\.(?:png|jpg|jpeg|webp)",reference,__import__("re").I) or reference.startswith("."):raise ValueError("Choose a reference filename in ComfyUI input")
                node["inputs"][key]=reference;refs+=1
            if isinstance(value,str) and "{{PROMPT}}" in value:
                from src.ai.provider_assets import provider_prompt
                node["inputs"][key]=value.replace("{{PROMPT}}",provider_prompt(spec,"ComfyUI"));count+=value.count("{{PROMPT}}")
    if reference and refs!=1:raise ValueError("Use exactly one LoadImage reference marker")
    if count!=1:raise ValueError("Put exactly one {{PROMPT}} marker in the positive prompt")
    return graph

def generate_comfy(spec,workflow,timeout=600,reference=None):
    graph=prepare_workflow(workflow,spec,reference)
    def request(path,data=None):
        req=urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=30) as response:return json.load(response)
    result=request("/prompt",{"prompt":graph,"client_id":str(uuid.uuid4())})
    job=result["prompt_id"];deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        history=request("/history/"+urllib.parse.quote(job,safe="")).get(job)
        if history:
            if history.get("status",{}).get("status_str")=="error":raise RuntimeError("ComfyUI job failed")
            images=[im for node in history.get("outputs",{}).values() for im in node.get("images",[]) if im.get("type")=="output"]
            if len(images)!=1:raise ValueError("Workflow must output exactly one image")
            im=images[0];query=urllib.parse.urlencode({k:im.get(k,"") for k in ("filename","subfolder","type")})
            with urllib.request.urlopen(BASE+"/view?"+query,timeout=60) as r:return r.read(MAX_IMAGE+1)
        time.sleep(2)
    raise TimeoutError("ComfyUI job timeout; check history before retry")
