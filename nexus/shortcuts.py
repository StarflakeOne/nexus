"""Shortcuts that two add-ons, or an add-on and Blender, put on the same key."""

from collections import defaultdict

import bpy

from . import addons


def _owner(idname, modules):
    """The add-on whose operator a shortcut runs, or '' for Blender's own."""
    try:
        category, name = idname.split(".", 1)
        cls = getattr(bpy.types, getattr(getattr(bpy.ops, category), name).idname(), None)
    except (AttributeError, ValueError, KeyError):
        return ""
    module = getattr(cls, "__module__", "") or ""
    return next((m for m in modules if module == m or module.startswith(m + ".")), "")


def clashes():
    """[(keys, keymap, first, second)] where at least one side belongs to an add-on, sorted."""
    keyconfigs = bpy.context.window_manager.keyconfigs
    installed = {a.module: a.name for a in addons.collect()}
    installed[addons.SELF] = "Add-on Nexus"  # Nexus's own shortcuts can clash too.
    by_key = defaultdict(dict)
    for keyconfig in (keyconfigs.user, keyconfigs.addon):
        if keyconfig is None:
            continue
        for keymap in keyconfig.keymaps:
            for item in keymap.keymap_items:
                if not item.active or item.map_type not in {"KEYBOARD", "MOUSE"}:
                    continue
                combo = (keymap.name, item.type, item.value, item.any, item.shift, item.ctrl,
                         item.alt, item.oskey, item.key_modifier)
                by_key[combo].setdefault(item.idname, item.to_string())

    found = []
    for combo, operators in by_key.items():
        owners = {}
        for idname, keys in operators.items():
            owner = _owner(idname, installed)
            owners.setdefault(owner, keys)
        added = [o for o in owners if o]
        if not added or len(owners) < 2:
            continue
        names = sorted(installed.get(o, "Blender") if o else "Blender" for o in owners)
        found.append((next(iter(owners.values())), combo[0], names[0], " and ".join(names[1:])))
    return sorted(found, key=lambda c: (c[1], c[0]))
