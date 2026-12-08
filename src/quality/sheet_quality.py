"""Offline technical QA for generated game assets; not an AI semantic verdict."""
import hashlib
from collections import Counter
from PIL import Image
from src.core.registry import validate

def inspect_sheet(reg, sid):
    row, spec = reg.get(sid)
    spec = validate(spec)
    if row["status"] == "pending":
        raise ValueError("Sheet has no imported result")
    tile = spec.get("category") in ("tile", "tileset")
    cells, seen = [], {}
    for index, (cell, path) in enumerate(zip(spec["cells"], reg.cells(sid))):
        errors, warnings = [], []
        coverage = None
        try:
            with Image.open(path) as source:
                if source.format != "PNG" or source.size != (spec["width"], spec["height"]):
                    errors.append("Wrong PNG format or size")
                if source.width * source.height > 512 * 512:
                    raise ValueError("Oversized cell")
                im = source.convert("RGBA")
                alpha = im.getchannel("A")
                histogram = alpha.histogram()
                coverage = round(1 - histogram[0] / (im.width * im.height), 4)
                if not coverage:
                    errors.append("Empty cell")
                elif tile:
                    if histogram[255] != im.width * im.height:
                        warnings.append("Tile has transparent or translucent pixels")
                else:
                    if histogram[255] == im.width * im.height:
                        warnings.append("Opaque background")
                    if coverage < .08:
                        warnings.append("Very small visible content")
                    if alpha.getbbox() and coverage < 1:
                        x,y,r,b = alpha.getbbox()
                        if x == 0 or y == 0 or r == im.width or b == im.height:
                            warnings.append("Content touches cell edge")
                # Ignore invisible RGB values when comparing duplicate pixels.
                canonical = Image.new("RGBA", im.size)
                canonical.alpha_composite(im)
                digest = hashlib.sha256(str(im.size).encode()+canonical.tobytes()).hexdigest()
                if digest in seen:
                    warnings.append(f"Exact duplicate of cell {seen[digest]+1}")
                seen[digest] = index
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
        cells.append(dict(index=index+1, path=cell["path"], coverage=coverage,
                          errors=errors, warnings=warnings,
                          state="error" if errors else "warning" if warnings else "clean"))
    return dict(sheet=sid, cells=cells, counts=dict(Counter(c["state"] for c in cells)),
                source_warning=row["error"], semantic_verified=False)

def retry_plan(reg, sid, guidance):
    """Create a separate pending revision; never submit or overwrite an image."""
    guidance = guidance.strip()
    if not guidance or len(guidance)>1000:
        raise ValueError("Correction required (1–1000 characters)")
    row, spec = reg.get(sid)
    if row["status"] != "review" or spec.get("repair_of"):
        raise ValueError("Only review sheets can be revised here")
    # Traverse the root and cap extra attempts across this family.
    from src.ai.provider_assets import revision_family
    family = revision_family(reg, sid)
    # revision_family includes the root and its descendants.
    return _retry(reg, sid, spec, guidance, family)

def _retry(reg, sid, spec, guidance, family):
    if len(family) >= 3:
        raise ValueError("Maximum two corrective revisions per family")
    import copy
    updated = copy.deepcopy(spec)
    n = 2
    while reg.db.execute("SELECT 1 FROM sheets WHERE id=?", (f"{sid}_v{n}",)).fetchone():
        n += 1
    updated["id"] = f"{sid}_v{n}"
    updated["revision_of"] = sid
    updated.pop("source_regions", None)
    updated["style"] = (updated.get("style") or "") + "\nCorrection: " + guidance
    if len(updated["style"]) > 4000:
        raise ValueError("Style and correction exceed 4000 characters")
    for c in updated["cells"]:
        c["path"] = c["path"][:-4]+f"_v{n}.png"
    reg.load_plan([updated])
    return updated["id"]
