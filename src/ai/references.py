"""Immutable style reference snapshots for Muse multimodal requests."""
import base64,hashlib,io,re
from pathlib import Path
from PIL import Image

def store_reference(root,source):
    with Path(source).open("rb") as f:raw=f.read(12*1024**2+1)
    return store_reference_bytes(root,raw)

def store_reference_bytes(root,raw):
    if len(raw)>12*1024**2:raise ValueError("Reference exceeds 12 MB")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format not in ("PNG","JPEG","WEBP") or im.width*im.height>16_000_000:raise ValueError("Invalid reference image")
        im=im.convert("RGBA");im.thumbnail((1024,1024));out=io.BytesIO();im.save(out,format="PNG")
    raw=out.getvalue();digest=hashlib.sha256(raw).hexdigest()
    folder=Path(root)/"references"
    if folder.is_symlink():raise ValueError("Unsafe reference folder")
    folder.mkdir(exist_ok=True)
    dest=folder/(digest+".png")
    if dest.is_symlink():raise ValueError("Unsafe reference")
    if not dest.exists():
        with dest.open("xb") as f:f.write(raw)
    reference_data(root,digest)
    return digest

def reference_data(root,digest):
    if not isinstance(digest,str) or not re.fullmatch("[a-f0-9]{64}",digest):raise ValueError("Invalid reference ID")
    folder=Path(root)/"references";p=folder/(digest+".png")
    if folder.is_symlink() or p.is_symlink():raise ValueError("Unsafe reference")
    with p.open("rb") as f:raw=f.read(5*1024**2+1)
    if len(raw)>5*1024**2 or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("Reference missing or changed")
    return "data:image/png;base64,"+base64.b64encode(raw).decode("ascii")
