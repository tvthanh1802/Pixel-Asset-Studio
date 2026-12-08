"""Curated CC0 source references: immutable original images, provenance and bounded AI planning."""
import base64
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile
from PIL import Image
from src.ai.asset_factory import CATEGORIES
from src.ai.references import store_reference_bytes
from src.ai.prompt_director import chat, router_chat, question, parse

RESOURCE = Path(__file__).resolve().parents[1] / "resources" / "git_samples"

def catalog():
    return json.loads((RESOURCE / "catalog.json").read_text(encoding="utf-8"))

def sample(sample_id):
    row = next((r for r in catalog() if r["id"] == sample_id), None)
    if row is None or row["license"] != "CC0-1.0":
        raise ValueError("Unknown or unapproved sample")
    with ZipFile(RESOURCE / "samples.zip") as z:
        if z.getinfo(row["file"]).file_size > 12*1024**2:
            raise ValueError("Source sample too large")
        raw = z.read(row["file"])
    if hashlib.sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError("Source sample checksum mismatch")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format != "PNG" or list(im.size) != row["size"] or im.width*im.height > 16_000_000:
            raise ValueError("Invalid source image")
        im.load()
    return row, raw

def reference(root, sample_id):
    """Keep the exact original provenance alongside the normalized reference digest."""
    row, raw = sample(sample_id)
    digest = store_reference_bytes(root, vision_preview(raw))
    folder = Path(root) / "references"
    path = folder / f"{digest}.source-{sample_id}.json"
    data = dict(row, reference_digest=digest, reference_transform="nearest-neighbor preview, source image retained")
    if path.is_symlink():
        raise ValueError("Unsafe provenance path")
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != data:
            raise ValueError("Conflicting provenance")
    else:
        with path.open("x", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    return digest

def vision_preview(raw):
    # Upscale tiny pixel samples without interpolation so the model sees the silhouette.
    with Image.open(io.BytesIO(raw)) as image:
        im = image.convert("RGBA")
    if max(im.size) < 256:
        n = min(16, max(1, 512//max(im.size)))
        im = im.resize((im.width*n, im.height*n), Image.Resampling.NEAREST)
    else:
        im.thumbnail((1024,1024), Image.Resampling.NEAREST)
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()

def improve(sample_id, category, brief, style, count, key, provider, model="", request=None):
    if category not in CATEGORIES or type(count) is not int or not 1 <= count <= 25:
        raise ValueError("Choose category and 1–25 assets")
    row, raw = sample(sample_id)
    prompt = question(brief, category, style, 1, count)
    prompt += ("\nThe attached CC0 source is reference only. Inspect its pixel density, material readability, silhouettes and palette. "
               "Propose distinct new assets from the game brief; do not reproduce character identities, exact sprites, sheet arrangement or source names. "
               "Use the target size and game art direction even when the sample differs. Each description must concretely state how to improve this kind of asset: "
               "cleaner shapes, readable outlines, restrained highlights and coherent colors; no text, labels, gradients or anti-aliasing. "
               "If the source is an animation sheet, use it only for visual structure, never promise that these static outputs are animation-ready. "
               "Source hint: " + row["notes"])
    parts = [{"type":"text","text":prompt},{"type":"image_url","image_url":{"url":"data:image/png;base64,"+base64.b64encode(vision_preview(raw)).decode("ascii")}}]
    if provider not in ("Muse Chat","9Router"):
        raise ValueError("Unknown AI provider")
    if not key:
        raise ValueError("Missing provider key")
    if request is None:
        request = chat if provider == "Muse Chat" else lambda p,k:router_chat(p,k,model)
    return parse(request(parts,key),count)
