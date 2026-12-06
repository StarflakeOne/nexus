"""Nexus settings: sidebar modes, favorites, recently used add-ons and groups, kept in a JSON file in Nexus's user folder."""

import json
import os

import bpy

FILE_NAME = "nexus.json"

MODES = ("custom", "hidden", "nexus", "own")
DEFAULT_MODE = "own"
RECENT_COUNT = 5
GROUP_COLORS = 8  # Blender's collection colors, COLLECTION_COLOR_01 to 08.

_data = None


def _path():
    return os.path.join(bpy.utils.extension_path_user(__package__, create=True), FILE_NAME)


def _load():
    global _data
    if _data is not None:
        return _data
    _data = {"addons": {}}
    try:
        with open(_path(), encoding="utf-8") as f:
            loaded = json.load(f)
        for key, kind in (("addons", dict), ("favorites", list), ("recent", list),
                          ("groups", dict), ("group_of", dict)):
            if isinstance(loaded.get(key), kind):
                _data[key] = loaded[key]
    except (OSError, ValueError, AttributeError):
        pass
    return _data


def _save():
    try:
        with open(_path(), "w", encoding="utf-8") as f:
            json.dump(_load(), f, indent=2, sort_keys=True)
    except OSError as error:
        print(f"Add-on Nexus: couldn't save settings: {error}")


def get(module):
    """The (mode, tab) saved for an add-on."""
    entry = _load()["addons"].get(module, {})
    mode = entry.get("mode", DEFAULT_MODE)
    if mode not in MODES:
        mode = DEFAULT_MODE
    return mode, entry.get("tab", "")


def store(module, mode, tab):
    addons = _load()["addons"]
    if mode == DEFAULT_MODE and not tab:
        addons.pop(module, None)
    else:
        addons[module] = {"mode": mode, "tab": tab}
    _save()


def is_favorite(module):
    return module in _load().get("favorites", [])


def store_favorite(module, favorite):
    favorites = [m for m in _load().get("favorites", []) if m != module]
    if favorite:
        favorites.append(module)
    _load()["favorites"] = sorted(favorites)
    _save()


def recent():
    """Add-ons opened lately, the latest first."""
    return list(_load().get("recent", []))


def store_recent(module):
    latest = [module] + [m for m in _load().get("recent", []) if m != module]
    _load()["recent"] = latest[:RECENT_COUNT]
    _save()


# ---- Groups ---------------------------------------------------------------
# groups: {id: {"name": str, "color": 1-8}}; group_of: {module: id}.

def groups():
    """{id: (name, color)}."""
    return {gid: (g.get("name", ""), int(g.get("color", 1))) for gid, g in _load().get("groups", {}).items()}


def new_group(name):
    existing = _load().setdefault("groups", {})
    gid = str(max((int(k) for k in existing if k.isdigit()), default=0) + 1)
    existing[gid] = {"name": name, "color": (len(existing) % GROUP_COLORS) + 1}
    _save()
    return gid


def store_group(gid, name, color):
    group = _load().setdefault("groups", {}).get(gid)
    if group is not None:
        group["name"], group["color"] = name, color
        _save()


def remove_group(gid):
    _load().get("groups", {}).pop(gid, None)
    group_of = _load().get("group_of", {})
    for module in [m for m, g in group_of.items() if g == gid]:
        del group_of[module]
    _save()


def group_of(module):
    gid = _load().get("group_of", {}).get(module, "")
    return gid if gid in _load().get("groups", {}) else ""


def store_group_of(module, gid):
    members = _load().setdefault("group_of", {})
    if gid:
        members[module] = gid
    else:
        members.pop(module, None)
    _save()


def forget_module(module):
    """Drop everything saved about an uninstalled add-on."""
    data = _load()
    data["addons"].pop(module, None)
    data.get("group_of", {}).pop(module, None)
    for key in ("favorites", "recent"):
        if module in data.get(key, []):
            data[key] = [m for m in data[key] if m != module]
    _save()


def changed_modules():
    """Add-ons whose saved mode isn't the default."""
    return [m for m, e in _load()["addons"].items() if e.get("mode", DEFAULT_MODE) != DEFAULT_MODE]


def reset_cache():
    global _data
    _data = None
