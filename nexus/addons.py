"""Installed add-ons and extensions: listing, enabling, disabling and uninstalling."""

import os
import tomllib
from dataclasses import dataclass

import addon_utils
import bpy

SELF = __package__


@dataclass
class AddonInfo:
    module: str
    name: str
    enabled: bool
    protected: bool
    version: str
    doc_url: str


def _protected_roots():
    roots = [bpy.utils.system_resource("SCRIPTS")]
    roots += [r.directory for r in bpy.context.preferences.extensions.repos if r.source == "SYSTEM"]
    return [os.path.normcase(os.path.realpath(r)) + os.sep for r in roots if r]


def _is_protected(mod, roots):
    path = getattr(mod, "__file__", None)
    if not path:
        return True
    path = os.path.normcase(os.path.realpath(path))
    return any(path.startswith(root) for root in roots)


def _website(mod):
    """An extension's website from its manifest; Blender doesn't pass it on as doc_url."""
    path = os.path.join(os.path.dirname(getattr(mod, "__file__", "") or ""), "blender_manifest.toml")
    try:
        with open(path, "rb") as f:
            website = tomllib.load(f).get("website", "")
    except (OSError, tomllib.TOMLDecodeError):
        return ""
    return website if isinstance(website, str) else ""


def enabled_modules():
    return frozenset(bpy.context.preferences.addons.keys())


def collect():
    """Every installed add-on and extension except Nexus, in alphabetical order."""
    enabled = enabled_modules()
    roots = _protected_roots()
    found = []
    for mod in addon_utils.modules(refresh=False):
        module = mod.__name__
        if module == SELF:
            continue
        info = addon_utils.module_bl_info(mod)
        found.append(AddonInfo(
            module=module,
            name=info.get("name") or module,
            enabled=module in enabled,
            protected=_is_protected(mod, roots),
            version=".".join(str(v) for v in info.get("version", ())),
            doc_url=info.get("doc_url") or _website(mod),
        ))
    found.sort(key=lambda a: a.name.casefold())
    return found


def display_name(module):
    for mod in addon_utils.modules(refresh=False):
        if mod.__name__ == module:
            return addon_utils.module_bl_info(mod).get("name") or module
    return module


def enable(module):
    bpy.ops.preferences.addon_enable(module=module)


def disable(module):
    bpy.ops.preferences.addon_disable(module=module)


def uninstall(module):
    """Remove an add-on from disk. Blender disables it first."""
    parts = module.split(".")
    if len(parts) == 3 and parts[0] == "bl_ext":
        for repo in bpy.context.preferences.extensions.repos:
            if repo.module == parts[1]:
                bpy.ops.extensions.package_uninstall(repo_directory=repo.directory, pkg_id=parts[2])
                return
        raise RuntimeError(f"No repository found for {module}")
    bpy.ops.preferences.addon_remove(module=module)
