"""Keep a validated provider image locally until atlas ingestion succeeds."""
import io,hashlib
from PIL import Image
from src.core.registry import MAX_IMAGE

def _ensure(reg):
    with reg.db:
        reg.db.execute("CREATE TABLE IF NOT EXISTS pending_results(sheet TEXT PRIMARY KEY, raw BLOB NOT NULL, digest TEXT NOT NULL, format TEXT NOT NULL)")

def save_result(reg,sid,raw):
    row,_=reg.get(sid)
    if row["status"]!="pending":raise ValueError("Only pending sheets")
    if not isinstance(raw,bytes) or len(raw)>MAX_IMAGE:raise ValueError("Image exceeds 32 MB")
    with Image.open(io.BytesIO(raw)) as im:
        fmt=im.format
        if fmt not in ("PNG","JPEG","WEBP") or im.width*im.height>32_000_000:raise ValueError("Invalid provider image")
        im.verify()
    digest=hashlib.sha256(raw).hexdigest()
    _ensure(reg)
    with reg.db:
        previous=reg.db.execute("SELECT digest FROM pending_results WHERE sheet=?",(sid,)).fetchone()
        if previous and previous[0]!=digest:raise ValueError("A different result is already saved; recover it first")
        reg.db.execute("INSERT OR IGNORE INTO pending_results VALUES(?,?,?,?)",(sid,raw,digest,fmt))
    return digest

def has_result(reg,sid):
    exists=reg.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pending_results'").fetchone()
    return bool(exists and reg.db.execute("SELECT 1 FROM pending_results WHERE sheet=?",(sid,)).fetchone())

def get_result(reg,sid):
    if not has_result(reg,sid):raise ValueError("No saved result for this sheet")
    row=reg.db.execute("SELECT raw,digest,format FROM pending_results WHERE sheet=?",(sid,)).fetchone()
    raw=row[0]
    if hashlib.sha256(raw).hexdigest()!=row[1]:raise ValueError("Saved image checksum mismatch")
    return raw,row[2]

def clear_result(reg,sid):
    if has_result(reg,sid):
        reg.db.execute("DELETE FROM pending_results WHERE sheet=?",(sid,))

def ingest_saved(reg,sid,regions=None):
    raw,_=get_result(reg,sid)
    reg.ingest(sid,raw,regions)
