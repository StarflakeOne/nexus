"""Moving and hiding other add-ons' 3D Viewport sidebar panels.

Nothing here touches files on disk. Panel classes are changed in memory and
registered again; every change is recorded so it can be undone exactly, and
restore_all() puts every panel back as its add-on made it.
"""

import bpy

SPACE = "VIEW_3D"
REGION = "UI"
NEXUS_TAB = "Nexus"

# Panel class -> {attribute: (had_own_value, own_value)} as the add-on made it.
_originals = {}
# Add-on module -> (mode, tab) currently applied.
_applied = {}


# ---- Finding panels -------------------------------------------------------

def _all_panels():
    found = []
    stack = list(bpy.types.Panel.__subclasses__())
    while stack:
        cls = stack.pop(0)
        found.append(cls)
        stack.extend(cls.__subclasses__())
    return found


def _sidebar_panels():
    return [
        cls for cls in _all_panels()
        if getattr(cls, "bl_space_type", "") == SPACE
        and getattr(cls, "bl_region_type", "") == REGION
        and cls.is_registered
    ]


def _belongs(cls, module):
    return cls.__module__ == module or cls.__module__.startswith(module + ".")


def _idname(cls):
    return getattr(cls, "bl_idname", "") or cls.__name__


def _parent_id(cls):
    return getattr(cls, "bl_parent_id", "")


def family(module, panels=None):
    """The add-on's sidebar panels and their sub-panels, parents first."""
    panels = _sidebar_panels() if panels is None else panels
    tops = [c for c in panels if _belongs(c, module) and not _parent_id(c)]
    ordered = list(tops)
    ids = {_idname(c) for c in ordered}
    added = True
    while added:
        added = False
        for cls in panels:
            if cls not in ordered and _parent_id(cls) in ids:
                ordered.append(cls)
                ids.add(_idname(cls))
                added = True
    return ordered


def top_panels(module):
    tops = [c for c in family(module) if not _parent_id(c)]
    return sorted(tops, key=lambda c: getattr(c, "bl_order", 0))


def children(cls):
    parent = _idname(cls)
    return [c for c in _sidebar_panels() if _parent_id(c) == parent]


def panel_modules():
    """Python modules that own registered sidebar panels."""
    return {c.__module__ for c in _sidebar_panels()}


def has_panels(module, modules=None):
    modules = panel_modules() if modules is None else modules
    return any(m == module or m.startswith(module + ".") for m in modules)


def category(module):
    tops = top_panels(module)
    return getattr(tops[0], "bl_category", "") if tops else ""


# ---- Changing and restoring class attributes ------------------------------

def _set(cls, attr, value):
    record = _originals.setdefault(cls, {})
    if attr not in record:
        record[attr] = (attr in cls.__dict__, cls.__dict__.get(attr))
    setattr(cls, attr, value)


def _restore(cls):
    for attr, (had, value) in _originals.pop(cls, {}).items():
        if had:
            setattr(cls, attr, value)
        elif attr in cls.__dict__:
            delattr(cls, attr)


def original_poll(cls):
    """The poll the add-on gave the panel, even while Nexus hides it."""
    record = _originals.get(cls, {})
    if "poll" not in record:
        return getattr(cls, "poll", None)
    had, value = record["poll"]
    if had:
        return value.__get__(None, cls)
    for base in cls.__mro__[1:]:
        if "poll" in base.__dict__:
            return base.__dict__["poll"].__get__(None, cls)
    return None


def _hidden_poll(cls, context):
    return False


# ---- Registering again ----------------------------------------------------

def _parents_first(classes):
    """Classes ordered so every panel comes after its parent, otherwise as given."""
    by_id = {_idname(c): c for c in _all_panels()}

    def depth(cls):
        d, parent = 0, _parent_id(cls)
        while parent in by_id and d < 32:
            d, parent = d + 1, _parent_id(by_id[parent])
        return d

    return sorted(classes, key=depth)


def _reregister(classes, change):
    """Unregister classes (sub-panels first), call change(), register them again."""
    registered = _parents_first([c for c in classes if c.is_registered])
    for cls in reversed(registered):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError as error:
            print(f"Add-on Nexus: couldn't unregister {cls.__name__}: {error}")
    change()
    for cls in registered:
        try:
            bpy.utils.register_class(cls)
        except (RuntimeError, ValueError) as error:
            print(f"Add-on Nexus: couldn't register {cls.__name__}: {error}")


def apply(module, mode, tab=""):
    """Give an enabled add-on's sidebar panels a mode: own, nexus, custom or hidden."""
    if _applied.get(module, ("own", "")) == (mode, tab):
        return
    classes = family(module)
    tops = [c for c in classes if _belongs(c, module) and not _parent_id(c)]
    if not tops:
        _applied.pop(module, None)
        return

    def change():
        for cls in classes:
            _restore(cls)
        target = NEXUS_TAB if mode == "nexus" else (tab.strip() or NEXUS_TAB)
        for cls in classes:
            # Sub-panels follow their parent's tab.
            if mode in ("nexus", "custom"):
                _set(cls, "bl_category", target)
            elif mode == "hidden" and cls in tops:
                _set(cls, "poll", classmethod(_hidden_poll))

    _reregister(classes, change)
    if mode == "own":
        _applied.pop(module, None)
    else:
        _applied[module] = (mode, tab)


def applied_modules():
    return list(_applied)


def is_applied(module, mode, tab):
    return _applied.get(module, ("own", "")) == (mode, tab)


def forget(module):
    """After an add-on was disabled: undo changes on its unregistered classes."""
    for cls in [c for c in _originals if _belongs(c, module)]:
        if not cls.is_registered:
            _restore(cls)
    _applied.pop(module, None)


def restore_all():
    """Put every panel Nexus changed back as its add-on made it."""
    classes = list(_originals)
    ids = {_idname(c) for c in classes}

    # Sub-panels of changed panels must be registered again after their parents.
    sidebar = _sidebar_panels()
    added = True
    while added:
        added = False
        for cls in sidebar:
            if cls not in classes and _parent_id(cls) in ids:
                classes.append(cls)
                ids.add(_idname(cls))
                added = True

    def change():
        for cls in list(_originals):
            _restore(cls)

    _reregister(classes, change)
    _applied.clear()

