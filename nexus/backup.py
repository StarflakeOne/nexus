"""Backing up chosen add-ons to one zip file and restoring them from it.

A backup holds each add-on's files, whether it was enabled, its preferences
and its Nexus placement, favorite mark and group, described in nexus-backup.json.
Add-ons that come with Blender are never backed up: Blender brings them along.
"""

import datetime
import json
import os
import shutil
import tempfile
import zipfile

import addon_utils
import bpy

from . import addons, settings

FORMAT = 1
MANIFEST = "nexus-backup.json"
DEFAULT_REPO = "user_default"


# ---- Reading and writing an add-on's preferences --------------------------

SIMPLE_TYPES = {"BOOLEAN", "INT", "FLOAT", "STRING", "ENUM"}


def _read_props(struct, depth=0):
    values = {}
    for prop in struct.bl_rna.properties:
        name = prop.identifier
        if name in {"rna_type", "bl_idname"}:
            continue
        try:
            value = getattr(struct, name)
        except AttributeError:
            continue
        if prop.type in SIMPLE_TYPES and not prop.is_readonly:
            if prop.type == "ENUM" and prop.is_enum_flag:
                value = sorted(value)
            elif prop.type != "ENUM" and getattr(prop, "array_length", 0):
                value = list(value)
            values[name] = value
        elif prop.type == "POINTER" and depth < 4 and value is not None and not isinstance(value, bpy.types.ID):
            nested = _read_props(value, depth + 1)
            if nested:
                values[name] = nested
    return values


def _write_props(struct, values):
    for name, value in values.items():
        try:
            if isinstance(value, dict):
                _write_props(getattr(struct, name), value)
            elif isinstance(value, list) and value and isinstance(value[0], str):
                setattr(struct, name, set(value))
            else:
                setattr(struct, name, value)
        except (AttributeError, TypeError, ValueError):
            pass  # A setting the installed version no longer has, or can't take.


def _preferences(module):
    addon = bpy.context.preferences.addons.get(module)
    prefs = getattr(addon, "preferences", None) if addon else None
    return _read_props(prefs) if prefs is not None else {}


# ---- Finding installed add-ons -------------------------------------------

def _modules():
    return {mod.__name__: mod for mod in addon_utils.modules(refresh=False)}


def _version(mod):
    return list(addon_utils.module_bl_info(mod).get("version", ()))


def _installed_as(entry, mods):
    """The module name the backed-up add-on has here now, or ''."""
    if entry["kind"] == "extension":
        for module in mods:
            parts = module.split(".")
            if len(parts) == 3 and parts[0] == "bl_ext" and parts[2] == entry["pkg_id"]:
                return module
        return ""
    return entry["module"] if entry["module"] in mods else ""


def status(entry, mods=None):
    """'new', 'same' or 'other' (another version is installed)."""
    mods = _modules() if mods is None else mods
    module = _installed_as(entry, mods)
    if not module:
        return "new"
    return "same" if _version(mods[module]) == entry["version"] else "other"


# ---- Back up --------------------------------------------------------------

def default_name():
    return f"Add-on Nexus Backup {datetime.date.today().isoformat()}.zip"


def write(path, modules):
    """Back up the given add-on modules to a zip file. Returns how many were written."""
    mods = _modules()
    enabled = addons.enabled_modules()
    group_ids = set()
    entries = []
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for index, module in enumerate(sorted(modules)):
            mod = mods.get(module)
            if mod is None or not getattr(mod, "__file__", None):
                continue
            source = mod.__file__
            is_package = os.path.basename(source) == "__init__.py"
            if is_package:
                source = os.path.dirname(source)
            folder = f"files/{index:03d}"
            base = os.path.basename(source)
            if is_package:
                for root, dirs, files in os.walk(source):
                    dirs[:] = [d for d in dirs if d != "__pycache__"]
                    for name in files:
                        full = os.path.join(root, name)
                        archive.write(full, f"{folder}/{base}/{os.path.relpath(full, source)}")
            else:
                archive.write(source, f"{folder}/{base}")

            parts = module.split(".")
            mode, tab = settings.get(module)
            group = settings.group_of(module)
            if group:
                group_ids.add(group)
            entries.append({
                "module": module,
                "name": addon_utils.module_bl_info(mod).get("name") or module,
                "kind": "extension" if parts[0] == "bl_ext" else "addon",
                "repo": parts[1] if parts[0] == "bl_ext" else "",
                "pkg_id": parts[2] if parts[0] == "bl_ext" else "",
                "version": _version(mod),
                "path": f"{folder}/{base}",
                "package": is_package,
                "enabled": module in enabled,
                "preferences": _preferences(module) if module in enabled else {},
                "nexus": {"mode": mode, "tab": tab, "favorite": settings.is_favorite(module),
                          "group": group},
            })
        all_groups = settings.groups()
        manifest = {
            "format": FORMAT,
            "blender": bpy.app.version_string,
            "created": datetime.datetime.now().isoformat(timespec="seconds"),
            "groups": {gid: {"name": all_groups[gid][0], "color": all_groups[gid][1]}
                       for gid in group_ids if gid in all_groups},
            "entries": entries,
        }
        archive.writestr(MANIFEST, json.dumps(manifest, indent=2))
    return len(entries)


# ---- Restore --------------------------------------------------------------

def read(path):
    """The backup's description, or raises ValueError."""
    try:
        with zipfile.ZipFile(path) as archive:
            manifest = json.loads(archive.read(MANIFEST))
    except (OSError, KeyError, zipfile.BadZipFile, json.JSONDecodeError) as error:
        raise ValueError("Not an Add-on Nexus backup") from error
    if manifest.get("format") != FORMAT:
        raise ValueError("Made by a newer Add-on Nexus")
    return manifest


def _install(archive, entry, temp):
    """Install the add-on's files from the backup and return its module name."""
    members = [n for n in archive.namelist() if n == entry["path"] or n.startswith(entry["path"] + "/")]
    for name in members:
        archive.extract(name, temp)
    source = os.path.join(temp, *entry["path"].split("/"))
    package = os.path.join(temp, "package.zip")

    if entry["kind"] == "extension":
        # Extensions install from a zip with their manifest at the top.
        shutil.make_archive(package[:-4], "zip", source)
        repos = {r.module for r in bpy.context.preferences.extensions.repos if r.source == "USER"}
        repo = entry["repo"] if entry["repo"] in repos else DEFAULT_REPO
        bpy.ops.extensions.package_install_files(
            filepath=package, repo=repo, enable_on_install=False, overwrite=True)
        addon_utils.modules(refresh=True)
        return f"bl_ext.{repo}.{entry['pkg_id']}"

    if entry["package"]:
        shutil.make_archive(package[:-4], "zip", os.path.dirname(source), os.path.basename(source))
        filepath = package
    else:
        filepath = source
    bpy.ops.preferences.addon_install(filepath=filepath, overwrite=True)
    addon_utils.modules(refresh=True)
    return entry["module"]


def restore(path, chosen):
    """Restore the chosen entries (indices). Returns (installed, settings_only, failed) names."""
    manifest = read(path)
    mods = _modules()
    group_map = {}
    existing_groups = {name: gid for gid, (name, _color) in settings.groups().items()}
    installed, settings_only, failed = [], [], []

    with zipfile.ZipFile(path) as archive:
        for index in chosen:
            entry = manifest["entries"][index]
            try:
                if status(entry, mods) == "same":
                    module = _installed_as(entry, mods)
                    settings_only.append(entry["name"])
                else:
                    with tempfile.TemporaryDirectory() as temp:
                        module = _install(archive, entry, temp)
                    mods = _modules()
                    installed.append(entry["name"])

                if entry["enabled"] and module not in addons.enabled_modules():
                    addons.enable(module)
                if entry["preferences"] and module in addons.enabled_modules():
                    _write_props(bpy.context.preferences.addons[module].preferences, entry["preferences"])

                nexus = entry.get("nexus", {})
                settings.store(module, nexus.get("mode", settings.DEFAULT_MODE), nexus.get("tab", ""))
                settings.store_favorite(module, nexus.get("favorite", False))
                gid = nexus.get("group", "")
                if gid and gid in manifest.get("groups", {}):
                    if gid not in group_map:
                        group = manifest["groups"][gid]
                        group_map[gid] = existing_groups.get(group["name"]) or settings.new_group(group["name"])
                        settings.store_group(group_map[gid], group["name"], group.get("color", 1))
                    settings.store_group_of(module, group_map[gid])
            except Exception as error:
                print(f"Add-on Nexus: couldn't restore {entry['name']}: {error}")
                failed.append(entry["name"])
    return installed, settings_only, failed
