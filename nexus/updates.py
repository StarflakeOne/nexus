"""Extension updates, read the way Blender's Get Extensions page reads them.

Only extensions from an online repository can have updates. Their newest
versions come from the repository's index, which Blender downloads when it
checks for updates.
"""

import sys

import bpy


def _store():
    pkg = sys.modules.get("bl_pkg")
    return pkg.repo_cache_store_ensure() if pkg else None


def available():
    """{module: newest version} for installed extensions with a newer version online."""
    found = {}
    try:
        store = _store()
        if store is None:
            return found
        for repo in bpy.context.preferences.extensions.repos:
            if not repo.enabled or not repo.use_remote_url:
                continue
            local = store.refresh_local_from_directory(directory=repo.directory, error_fn=lambda error: None)
            remote = store.refresh_remote_from_directory(directory=repo.directory, error_fn=lambda error: None)
            if not local or not remote:
                continue
            for pkg_id, item in local.items():
                newest = remote.get(pkg_id)
                if newest is not None and newest.version != item.version:
                    found[f"bl_ext.{repo.module}.{pkg_id}"] = newest.version
    except Exception as error:  # Blender's own code; never let it break the list.
        print(f"Add-on Nexus: couldn't read extension updates: {error}")
    return found


def can_go_online():
    return bpy.app.online_access


def check():
    """Download every online repository's index, as Check for Updates does."""
    bpy.ops.extensions.repo_sync_all("INVOKE_DEFAULT")


def update_all():
    bpy.ops.extensions.package_upgrade_all("INVOKE_DEFAULT")


def update(module):
    parts = module.split(".")
    for index, repo in enumerate(bpy.context.preferences.extensions.repos):
        if repo.module == parts[1]:
            bpy.ops.extensions.package_install(
                "INVOKE_DEFAULT", repo_directory=repo.directory, repo_index=index, pkg_id=parts[2])
            return
