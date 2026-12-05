"""Build nexus/icons.npz: alpha masks of the Blender icons the Tabs button shows.

Run from the repository root with a Blender source checkout:
    python3 tools/build_icons.py <path to blender source>

Needs numpy and cairosvg. The icons come from Blender's release/datafiles/icons_svg
(GPL, like Blender); each is kept as a 192 px alpha mask and its theme color group,
taken from source/blender/editors/include/UI_icons.hh.
"""

import io
import json
import re
import sys
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image

SIZE = 192

# Icons of the Properties editor's tabs; the Data tab's icon depends on the object.
TAB_ICONS = {
    "TOOL_SETTINGS", "SCENE", "OUTPUT", "SCENE_DATA", "RENDER_RESULT", "NODE_COMPOSITING",
    "WORLD", "GROUP", "OBJECT_DATA", "CONSTRAINT", "MODIFIER", "BONE_DATA", "CONSTRAINT_BONE",
    "MATERIAL", "TEXTURE", "PARTICLES", "PHYSICS", "SHADERFX", "SEQ_STRIP", "SEQ_STRIP_MODIFIER",
}

GROUPS = {
    "DEF_ICON_SCENE": "scene",
    "DEF_ICON_COLLECTION": "collection",
    "DEF_ICON_OBJECT": "object",
    "DEF_ICON_OBJECT_DATA": "object_data",
    "DEF_ICON_MODIFIER": "modifier",
    "DEF_ICON_SHADING": "shading",
    "DEF_ICON": "",
}


def main(blender):
    header = (blender / "source/blender/editors/include/UI_icons.hh").read_text()
    svg_dir = blender / "release/datafiles/icons_svg"
    groups = {}
    for macro, name in re.findall(r"^(DEF_ICON\w*)\((\w+)\)", header, re.M):
        if macro in GROUPS and (name in TAB_ICONS or macro == "DEF_ICON_OBJECT_DATA"):
            groups[name] = GROUPS[macro]

    masks = {}
    for name in sorted(groups):
        svg = svg_dir / f"{name.lower()}.svg"
        if not svg.exists():
            print(f"missing: {svg.name}")
            continue
        png = cairosvg.svg2png(url=str(svg), output_width=SIZE, output_height=SIZE)
        masks[name] = np.array(Image.open(io.BytesIO(png)).convert("RGBA"))[:, :, 3]

    out = Path(__file__).resolve().parent.parent / "nexus" / "icons.npz"
    np.savez_compressed(out, groups=np.array(json.dumps({n: groups[n] for n in masks})), **masks)
    print(f"{len(masks)} icons -> {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
