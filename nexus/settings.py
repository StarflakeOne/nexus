"""Nexus settings: each add-on's sidebar mode, favorites and the Interface options, kept in a JSON file in Nexus's user folder."""

import json
import os

import bpy

FILE_NAME = "nexus.json"

MODES = ("custom", "hidden", "nexus", "own")
DEFAULT_MODE = "own"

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
        if isinstance(loaded.get("addons"), dict):
            _data["addons"] = loaded["addons"]
        if isinstance(loaded.get("interface"), dict):
            _data["interface"] = loaded["interface"]
        if isinstance(loaded.get("favorites"), list):
            _data["favorites"] = loaded["favorites"]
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


INTERFACE_DEFAULTS = {
    "properties_button": False,
    "properties_icon_size": 2.5,
}


def interface():
    """The Interface settings, with defaults for anything not saved."""
    saved = _load().get("interface", {})
    return {key: saved.get(key, default) for key, default in INTERFACE_DEFAULTS.items()}


def store_interface(key, value):
    _load().setdefault("interface", {})[key] = value
    _save()


def is_favorite(module):
    return module in _load().get("favorites", [])


def store_favorite(module, favorite):
    favorites = [m for m in _load().get("favorites", []) if m != module]
    if favorite:
        favorites.append(module)
    _load()["favorites"] = sorted(favorites)
    _save()


def changed_modules():
    """Add-ons whose saved mode isn't the default."""
    return [m for m, e in _load()["addons"].items() if e.get("mode", DEFAULT_MODE) != DEFAULT_MODE]


def reset_cache():
    global _data
    _data = None
