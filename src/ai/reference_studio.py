"""Project-local reference selection and deterministic layout guides."""
import io
import json
from pathlib import Path

from PIL import Image, ImageDraw

from src.ai.asset_factory import CATEGORIES
from src.ai.references import reference_data, store_reference, store_reference_bytes
from src.core.game_data import atomic_json
from src.core.registry import validate

BUILTINS = Path(__file__).resolve().parents[1] / "resources" / "bright_cozy"
SETTINGS = "reference-studio.json"


def settings(root):
    p = Path(root) / SETTINGS
    if p.is_symlink():
        raise ValueError("Unsafe reference settings")
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    if not isinstance(data, dict) or not isinstance(data.get("custom", {}), dict):
        raise ValueError("Invalid reference settings")
    custom = data.get("custom", {})
    for kind, digest in custom.items():
        if kind not in CATEGORIES:
            raise ValueError("Unknown reference category")
        reference_data(root, digest)
    enabled = data.get("enabled", True)
    if type(enabled) is not bool:
        raise ValueError("Invalid reference setting")
    return {"enabled": enabled, "custom": custom}


def configure(root, enabled, category=None, source=None):
    data = settings(root)
    data["enabled"] = bool(enabled)
    if category is not None:
        if category not in CATEGORIES:
            raise ValueError("Unknown reference category")
        if source:
            data["custom"][category] = store_reference(root, source)
        else:
            data["custom"].pop(category, None)
    atomic_json(Path(root) / SETTINGS, data)
    return data


def style_path(root, category, config=None):
    if category not in CATEGORIES:
        raise ValueError("Unknown reference category")
    config = settings(root) if config is None else config
    custom = config["custom"].get(category)
    if custom:
        return Path(root) / "references" / (custom + ".png")
    path = BUILTINS / (category + ".png")
    if not path.is_file():
        raise ValueError("Missing packaged reference: " + category)
    return path


def layout_image(spec):
    """A technical diagram, not an art reference. Equal row-major cells."""
    s = validate(spec)
    rows, cols, w, h = (s[k] for k in ("rows", "cols", "width", "height"))
    scale = min(16, 960 // max(cols * w, rows * h))
    # A guide is only needed for supported small batch sheets.
    if scale < 1:
        raise ValueError("Layout guide too large")
    cw, ch = w * scale, h * scale
    image = Image.new("RGB", (cols * cw, rows * ch), "#f8fafc")
    draw = ImageDraw.Draw(image)
    tile = s.get("category") in ("tile", "tileset")
    for y in range(rows):
        for x in range(cols):
            left, top = x * cw, y * ch
            pad = 0 if tile else max(1, min(cw, ch) // 8)
            draw.rectangle((left, top, left+cw-1, top+ch-1), outline="#64748b", width=1)
            if not tile:
                draw.rectangle((left+pad, top+pad, left+cw-pad-1, top+ch-pad-1),
                               outline="#94a3b8", width=1)
            label = str(y * cols + x + 1)
            draw.text((left+cw//2, top+ch//2), label, fill="#334155", anchor="mm")
    return image


def layout_digest(root, spec):
    out = io.BytesIO()
    layout_image(spec).save(out, "PNG")
    return store_reference_bytes(root, out.getvalue())


def apply_references(reg, specs, provider, manual=""):
    """Freeze selected references only on new jobs; don't rewrite old registered sheets."""
    config = settings(reg.root)
    existing = {r["id"]: json.loads(r["spec"]) for r in reg.rows()}
    result = []
    styles, layouts = {}, {}
    if manual and provider != "Muse":
        raise ValueError("Manual reference requires Muse")
    if manual:
        reference_data(reg.root, manual)
    for candidate in specs:
        s = dict(candidate)
        old = existing.get(s["id"])
        if old is not None:
            stripped = {k:v for k,v in old.items() if k not in ("reference_digest", "layout_digest")}
            if stripped == s:
                result.append(old)
                continue
        if provider == "Muse" and (manual or config["enabled"]):
            if manual:
                s["reference_digest"] = manual
            elif s.get("category") in CATEGORIES:
                # Custom art always takes precedence. Built-ins only for the
                # intended Bright Cozy art direction, not unrelated games.
                category = s["category"]
                if category in config["custom"] or "bright cozy" in s.get("style", "").lower():
                    if category not in styles:
                        styles[category] = store_reference(reg.root, style_path(reg.root, category, config))
                    s["reference_digest"] = styles[category]
            if s.get("reference_digest"):
                key = (s["category"], s["rows"], s["cols"], s["width"], s["height"])
                if key not in layouts:
                    layouts[key] = layout_digest(reg.root, s)
                s["layout_digest"] = layouts[key]
        result.append(validate(s))
    return result


def inspect_layout(spec, image):
    """Conservative checks before splitting; cannot recognize asset identity."""
    s = validate(spec)
    rows, cols = s["rows"], s["cols"]
    if image.width % cols or image.height % rows:
        raise ValueError("Image does not divide evenly into grid")
    cw, ch = image.width // cols, image.height // rows
    warnings = []
    if cw * s["height"] != ch * s["width"]:
        warnings.append("Layout aspect ratio differs")
    if s.get("category") in ("tile", "tileset"):
        return warnings
    alpha = image.convert("RGBA").getchannel("A")
    if alpha.getextrema() == (255, 255):
        return warnings + ["Opaque atlas: check background and cell isolation"]
    for y in range(rows):
        for x in range(cols):
            cell = alpha.crop((x*cw,y*ch,(x+1)*cw,(y+1)*ch))
            bounds = cell.getbbox()
            if bounds is None:
                raise ValueError(f"Empty cell {y*cols+x+1}")
            if bounds[0] == 0 or bounds[1] == 0 or bounds[2] == cw or bounds[3] == ch:
                warnings.append(f"Cell {y*cols+x+1} touches edge")
    return warnings
