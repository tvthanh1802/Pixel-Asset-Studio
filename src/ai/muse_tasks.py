"""Local Muse Task API client: one durable intent per sheet, no automatic resubmission."""
import hashlib
import json
import re
import time
import urllib.request
import urllib.error
import uuid
from urllib.parse import urlsplit
from src.core.registry import MAX_IMAGE, validate

BASE = "http://127.0.0.1:1413/v1"
TASK_ID = re.compile(r"task_[a-f0-9]{24}")
ACTIVE = ("queued", "running")
TERMINAL = ("failed", "cancelled")

class TaskPaused(Exception):
    """Local polling stopped; Gateway task is not cancelled."""

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def _request(path, key, payload=None, media=False):
    # No redirects or proxies: credentials and game references stay on the local API.
    headers = {} if media else {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    req = urllib.request.Request(path, data=json.dumps(payload).encode() if payload is not None else None, headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(req, timeout=30) as response:
        cap = MAX_IMAGE if media else 2_000_000
        raw = response.read(cap + 1)
    if len(raw) > cap:
        raise ValueError("Gateway response exceeds size limit")
    return raw if media else json.loads(raw)

def task_payload(spec, root):
    from src.ai.provider_assets import provider_prompt
    from src.ai.references import reference_data
    spec = validate(spec)
    w, h = spec["cols"] * spec["width"], spec["rows"] * spec["height"]
    # Only ratios actually accepted by parseTaskInput in supplied Gateway.
    import math
    ratios = [(1,1),(16,9),(9,16),(4,3),(3,4)]
    a,b = min(ratios, key=lambda r:abs(math.log((w/h)/(r[0]/r[1]))))
    prompt = provider_prompt(spec, "Muse")
    images = []
    if spec.get("reference_digest"):
        images.append(reference_data(root, spec["reference_digest"]))
        if not spec.get("layout_digest"):
            prompt += ("\nPreserve the character identity in the attached reference." if spec.get("reference_role") == "identity" else "\nUse the attached image as style reference only.")
    if spec.get("layout_digest"):
        images.append(reference_data(root, spec["layout_digest"]))
    prompt += f"\nReturn exactly ONE sprite sheet image. Canvas ratio {a}:{b}."
    if len(prompt.encode("utf-16-le")) // 2 > 20000:
        raise ValueError("Muse prompt exceeds 20,000 characters; split the sheet")
    return {"model":"muse-image","prompt":prompt,"images":images,"ratio":f"{a}:{b}","count":1,"new_chat":True}

def _ensure(reg):
    with reg.db:
        reg.db.execute("""CREATE TABLE IF NOT EXISTS muse_tasks(
          sheet TEXT PRIMARY KEY, intent TEXT NOT NULL, fingerprint TEXT NOT NULL,
          task_id TEXT, state TEXT NOT NULL, updated REAL NOT NULL)""")

def linked_task(reg, sid):
    if not reg.db.execute("SELECT 1 FROM sqlite_master WHERE name='muse_tasks' AND type='table'").fetchone():
        return None
    row = reg.db.execute("SELECT * FROM muse_tasks WHERE sheet=?", (sid,)).fetchone()
    return dict(row) if row else None

def _update(reg, sid, task_id, status):
    with reg.db:
        reg.db.execute("UPDATE muse_tasks SET task_id=?,state=?,updated=? WHERE sheet=?", (task_id,status,time.time(),sid))

def _validate_view(result, expected=None):
    if not isinstance(result,dict) or not isinstance(result.get("id"),str) or not TASK_ID.fullmatch(result["id"]):
        raise ValueError("Invalid Gateway task ID")
    if expected and result["id"] != expected:
        raise ValueError("Gateway returned a different task")
    if result.get("model") != "muse-image" or result.get("kind") != "image":
        raise ValueError("Unexpected Gateway task model")
    if result.get("status") not in (*ACTIVE,*TERMINAL,"succeeded"):
        raise ValueError("Unknown Gateway task state")
    return result

def media_url(result):
    if result.get("partial") is not False:
        raise ValueError("Partial or unverified Muse result")
    items = result.get("media")
    if not isinstance(items,list) or len(items)!=1 or not isinstance(items[0],dict) or items[0].get("kind")!="image":
        raise ValueError("Expected exactly one image, not a preview or other media")
    value=items[0].get("url")
    if not isinstance(value,str):
        raise ValueError("Missing Gateway media URL")
    if value.startswith("/api/media/"):
        value = "http://127.0.0.1:1413" + value
    parsed = urlsplit(value)
    if parsed.scheme!="http" or parsed.netloc not in ("127.0.0.1:1413","localhost:1413") or parsed.query or parsed.fragment or not re.fullmatch(r"/api/media/[A-Za-z0-9_.-]+\.(?:png|jpe?g|webp)",parsed.path,re.I):
        raise ValueError("Expected a local Gateway media file")
    return value

def generate_task(reg, sid, key, stop=lambda:False, progress=lambda status:None,
                  request=None, timeout=900, interval=2):
    """Continue by GET when ID known. Unknown submission is intentionally not resent."""
    from src.ai.recovery import get_result, has_result, save_result
    request=request or _request
    if has_result(reg,sid):
        return get_result(reg,sid)[0]
    row,spec=reg.get(sid)
    if row["status"]!="pending" or not key:
        raise ValueError("Pending sheet and Gateway key required")
    payload=task_payload(spec,reg.root)
    fingerprint=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    _ensure(reg)
    link=linked_task(reg,sid)
    if link:
        if link["fingerprint"]!=fingerprint:
            raise ValueError("Sheet prompt changed after submission; inspect the original task")
        if not link["task_id"]:
            raise ValueError("Gateway submission not confirmed; check Activity and import original result. No automatic resend.")
        task_id=link["task_id"]
        view=None
    else:
        if stop():raise TaskPaused("Polling paused")
        intent="pixel-"+uuid.uuid4().hex
        with reg.db:
            reg.db.execute("INSERT INTO muse_tasks VALUES(?,?,?,NULL,'submitting',?)",(sid,intent,fingerprint,time.time()))
        payload["idempotency_key"]=intent
        # Commit intent before network; no POST retry on timeout or uncertain delivery.
        try:
            response=request(BASE+"/tasks",key,payload)
        except (urllib.error.HTTPError,urllib.error.URLError) as exc:
            # Explicit rejection by local route, or refused TCP connection: request was not accepted.
            rejected=(isinstance(exc,urllib.error.HTTPError) and exc.code in (400,401,403,404,405,429)
                      or isinstance(exc.reason,ConnectionRefusedError))
            if rejected:
                with reg.db:
                    reg.db.execute("DELETE FROM muse_tasks WHERE sheet=? AND intent=? AND task_id IS NULL",(sid,intent))
            raise
        view=_validate_view(response)
        task_id=view["id"]
        _update(reg,sid,task_id,view["status"])
    deadline=time.monotonic()+timeout
    while True:
        if stop():raise TaskPaused("Polling paused; task ID saved")
        if view is None:
            view=_validate_view(request(BASE+"/tasks/"+task_id,key),task_id)
            _update(reg,sid,task_id,view["status"])
        state=view["status"]
        progress(state)
        if state=="succeeded":
            raw=request(media_url(view),key,media=True)
            save_result(reg,sid,raw)
            return raw
        if state in TERMINAL:
            raise ValueError(f"Muse task {state}; inspect Gateway Activity before retry")
        if time.monotonic()>=deadline:
            raise TimeoutError("Gateway task still active; resume polling without resubmitting")
        time.sleep(interval)
        view=None

def reset_failed(reg,sid,key,request=None):
    """Explicit retry preparation only for confirmed terminal remote failures."""
    from src.ai.recovery import has_result
    link=linked_task(reg,sid)
    if not link or not link["task_id"] or has_result(reg,sid) or reg.get(sid)[0]["status"]!="pending":
        raise ValueError("No eligible failed task")
    if not key:raise ValueError("Missing Gateway key")
    view=_validate_view((request or _request)(BASE+"/tasks/"+link["task_id"],key),link["task_id"])
    if view["status"] not in TERMINAL:
        raise ValueError("Only confirmed failed or cancelled tasks can be retried")
    with reg.db:
        reg.db.execute("DELETE FROM muse_tasks WHERE sheet=? AND task_id=?",(sid,link["task_id"]))
