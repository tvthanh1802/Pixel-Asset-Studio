"""Production art guidance shared by preview and both provider adapters."""
from studio import validate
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
    from suite_v9 import provider_prompt
    s=validate(spec);text=provider_prompt(s,provider);warnings=[]
    if len(s["cells"])>64:warnings.append("Large grid: consider smaller sheets for reliable mapping")
    if s.get("category")=="animation" and (s["width"],s["height"])!=(16,32):warnings.append("Nonstandard PixelFantasy character cell size; verify intended scale")
    if s.get("category")=="tileset" and (s["width"],s["height"])!=(16,16):warnings.append("Nonstandard PixelFantasy tile dimensions")
    return {"provider":provider,"sheet":s["id"],"cells":len(s["cells"]),"prompt":text,"sha256":sha256(text.encode()).hexdigest(),"warnings":warnings}
