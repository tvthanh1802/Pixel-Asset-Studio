"""Art guidance, prompt reports and premium image profiles."""
from src.core.registry import validate
from hashlib import sha256

RULES={
"animation":"Use the same identity, body proportions, outfit and fixed foot baseline. Four-direction sheets: change facing only as specified. Each row is one direction; successive frames must depict a coherent action, not a new character.",
"portrait":"Detailed original anime dialogue portraits, consistent face, hair, eye color, clothes and framing; change expression only. Do not use tiny gameplay sprite proportions.",
"tileset":"Orthographic top-down 16-bit tile art. Preserve edge continuity and exact tile scale; no isolated object framing or perspective distortion. Follow each specified terrain transition.",
"building":"Top-down three-quarter orthographic view; maintain footprint, doorway, roof silhouette and scale across variants.",
"interior":"Consistent top-down three-quarter view, clearly readable furniture footprint, no surrounding room or floor unless requested.",
"creature":"Consistent creature anatomy, size and facing; fixed feet baseline, readable silhouette.",
"seasonal":"Keep trunk, footprint, anchor and silhouette consistent across seasons; vary foliage and surface detail.",
"ui":"Consistent icon silhouette and padding across states; no typography.",
"vfx":"Fixed effect center and canvas, readable stages, avoid unrelated backgrounds.",
}
def art_guidance(spec):
    s=validate(spec);kind=s.get("category","sprite")
    base=("Original production-ready game asset. Crisp deliberate pixel clusters, limited cohesive palette, "
          "no photographic textures, 3D rendering, blur or smooth antialiasing. " if kind!="portrait" else
          "Original detailed dialogue illustration, cohesive character palette and clean readable expression. ")
    return base+RULES.get(kind,"Keep object scale, silhouette and lighting consistent across cells.")+(
        f" Final cell target {s['width']} x {s['height']} pixels; maintain the matching aspect ratio at generation resolution. "
        "Use a uniform row-major grid, no overlap, no text, watermark or visible separators. "
        "Transparent background where supported; preserve tile edges for terrain.")

def prompt_report(spec,provider):
    from src.ai.provider_assets import provider_prompt
    s=validate(spec);text=provider_prompt(s,provider);warnings=[]
    if len(s["cells"])>64:warnings.append("Large grid: consider smaller sheets for reliable mapping")
    if s.get("category")=="animation" and (s["width"],s["height"])!=(16,32):warnings.append("Nonstandard PixelFantasy character cell size; verify intended scale")
    if s.get("category")=="tileset" and (s["width"],s["height"])!=(16,16):warnings.append("Nonstandard PixelFantasy tile dimensions")
    return {"provider":provider,"sheet":s["id"],"cells":len(s["cells"]),"prompt":text,"sha256":sha256(text.encode()).hexdigest(),"warnings":warnings}

PROFILES={
    "item": "Inventory sprite: one readable object, distinctive shape, material and color, consistent three-quarter view, no inventory slot or scenery.",
    "icon": "Interface icon: bold silhouette, central symbol, restrained palette, generous equal padding, legible at small size, no letters or UI frame.",
    "prop": "World prop: orthographic top-down three-quarter view, believable material, fixed bottom-center ground anchor, whole object visible.",
    "environment": "Isolated environmental object: clear natural silhouette, top-down three-quarter view, ground anchor at base, no landscape or horizon.",
    "building": "Fantasy architecture: orthographic three-quarter top-down view, readable roof, doorway and footprint, no cut-off walls or surrounding scenery.",
    "character": "Full-body gameplay sprite: compact stylized proportions, readable face and outfit, feet aligned to bottom-center, consistent scale, not a portrait.",
    "portrait": "Original illustrated dialogue portrait: expressive anime-inspired face, coherent hair and costume details, warm soft lighting, consistent head-and-shoulders framing. No gameplay sprite proportions.",
    "tile": "Orthographic top-down terrain tile: fill entire cell edge to edge, seamless edges for repeated placement, no transparent margins, isolated objects or perspective.",
}

def premium_prompt(spec,provider):
    s=validate(spec)
    category=s["category"]
    if category not in PROFILES:raise ValueError("Unknown premium art profile")
    if provider not in ("Muse","ComfyUI"):raise ValueError("Unknown provider")
    rows,cols,w,h=s["rows"],s["cols"],s["width"],s["height"]
    lines=[
        "Create one original, production-quality game asset sheet.",
        "ART DIRECTION: "+s["style"],
        "CATEGORY: "+PROFILES[category],
        ("TECHNIQUE: deliberate pixel clusters, hard pixel edges, limited cohesive colors, consistent warm light from upper left, no blur, gradients or photographic rendering." if category!="portrait" else "TECHNIQUE: clean detailed illustration, readable expression, coherent soft shading."),
        f"LAYOUT: exactly {rows} rows x {cols} columns; {len(s['cells'])} assets. Each cell has aspect ratio {w}:{h}; target post-processing size {w}x{h} pixels. Generate at available resolution with correct proportions.",
        "No text, watermark, labels, grid lines, overlapping objects or additional assets.",
        ("Fill each tile completely, preserving edge continuity." if category=="tile" else "Use transparent background where supported, with clear separation and no cast shadows outside the object. Keep each object fully inside its assigned cell."),
        "SUBJECTS (row-major; do not render these descriptions as text):",
    ]
    for i,c in enumerate(s["cells"]):
        lines.append(f"Row {i//cols+1}, column {i%cols+1}: {c['name']}")
    lines.append("Return only the completed sheet image.")
    return "\n".join(lines)
