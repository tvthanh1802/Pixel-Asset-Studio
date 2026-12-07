"""Versioned original art direction for batch image jobs; no network calls."""
from studio import validate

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
