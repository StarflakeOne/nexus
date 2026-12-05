"""Large icons in the theme's icon colors, for the Tabs button.

Blender colors icons only in its own tab column, the Outliner and the File
Browser, and only draws them large as previews. So Nexus keeps the tab icons as
alpha masks (icons.npz, made by tools/build_icons.py) and makes a preview of
each, colored from the active theme as Blender colors them.
"""

import json
import os

import bpy
import bpy.utils.previews
import numpy as np

ICON_SIZE = 32  # The small size every preview also needs.

_masks = None
_groups = {}
_names = {}
_previews = None


def _load():
    global _masks, _groups, _names
    if _masks is not None:
        return
    with np.load(os.path.join(os.path.dirname(__file__), "icons.npz")) as data:
        _groups = json.loads(str(data["groups"]))
        _masks = {name: data[name] for name in _groups}
    icon_enum = bpy.types.UILayout.bl_rna.functions["prop"].parameters["icon"].enum_items
    _names = {item.value: item.identifier for item in icon_enum}


def _color(group):
    """The color Blender gives an icon of this group in its tab column, and its alpha."""
    ui = bpy.context.preferences.themes[0].user_interface
    if not group:
        return tuple(ui.wcol_regular.text)[:3], 1.0
    # Blender draws colored icons a little dimmed, except under the mouse.
    return tuple(getattr(ui, f"icon_{group}"))[:3], 0.8


def _pixels(mask, rgb, alpha):
    """Premultiplied RGBA floats, bottom row first, as previews take them."""
    size = mask.shape[0]
    coverage = mask.astype(np.float32) / 255.0 * alpha
    rgba = np.empty((size, size, 4), dtype=np.float32)
    # Blender draws previews with premultiplied alpha.
    rgba[:, :, :3] = coverage[:, :, None] * np.array(rgb, dtype=np.float32)
    rgba[:, :, 3] = coverage
    return rgba[::-1]


def icon_id(icon_value):
    """A large, theme-colored version of a Blender icon, or 0 when Nexus doesn't have it."""
    _load()
    name = _names.get(icon_value)
    if name not in _masks or _previews is None:
        return 0
    rgb, alpha = _color(_groups[name])
    key = f"{name}:{rgb[0]:.3f}:{rgb[1]:.3f}:{rgb[2]:.3f}:{alpha}"
    preview = _previews.get(key)
    if preview is None:
        preview = _previews.new(key)
        mask = _masks[name]
        full = _pixels(mask, rgb, alpha)
        preview.image_size = full.shape[:2]
        preview.image_pixels_float.foreach_set(full.ravel())
        step = mask.shape[0] // ICON_SIZE
        small = full[: ICON_SIZE * step, : ICON_SIZE * step].reshape(ICON_SIZE, step, ICON_SIZE, step, 4).mean(axis=(1, 3))
        preview.icon_size = (ICON_SIZE, ICON_SIZE)
        preview.icon_pixels_float.foreach_set(small.ravel())
    return preview.icon_id


def register():
    global _previews
    _previews = bpy.utils.previews.new()


def unregister():
    global _previews
    if _previews is not None:
        bpy.utils.previews.remove(_previews)
        _previews = None
