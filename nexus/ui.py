"""Add-on Nexus interface: the add-on list, the top bar menu, the add-on popover and the launcher."""

import types

import bpy

from . import addons, panels, settings, shortcuts, updates

SYNC_SECONDS = 2.0

MODE_ITEMS = [
    ("custom", "Custom tab", "Show the add-on's panels in a sidebar tab you name", "SMALL_CAPS", 0),
    ("hidden", "Hidden", "Keep the add-on enabled, but out of the sidebar", "HIDE_ON", 1),
    ("nexus", "Nexus tab", "Show the add-on's panels in the Nexus sidebar tab", "COLLAPSEMENU", 2),
    ("own", "Own tab", "Leave the add-on's panels in its own sidebar tab", "MENU_PANEL", 3),
]

_syncing = False
_last_enabled = None
_popover_module = ""
_keymaps = []


# ---- Add-on list ----------------------------------------------------------

def _mode_changed(item, context):
    if _syncing:
        return
    settings.store(item.module, item.mode, item.tab)
    if item.enabled:
        panels.apply(item.module, item.mode, item.tab)


def _favorite_changed(item, context):
    if not _syncing:
        settings.store_favorite(item.module, item.favorite)


def _group_changed(item, context):
    if not _syncing:
        settings.store_group_of(item.module, "" if item.group == "NONE" else item.group)


_group_items_cache = []  # Blender needs enum item strings kept alive.


def group_items(self, context):
    """No Group, then every group in alphabetical order with its color."""
    items = [("NONE", "No Group", "Not in a group", "OUTLINER_COLLECTION", 0)]
    for group in sorted(context.window_manager.nexus_groups, key=lambda g: g.name.casefold()):
        items.append((group.gid, group.name, f"In the group {group.name}",
                      f"COLLECTION_COLOR_0{group.color}", int(group.gid)))
    _group_items_cache[:] = items
    return _group_items_cache


def _group_edited(group, context):
    if not _syncing:
        settings.store_group(group.gid, group.name.strip() or "Group", group.color)


class NexusGroupItem(bpy.types.PropertyGroup):
    gid: bpy.props.StringProperty()
    name: bpy.props.StringProperty(name="Name", update=_group_edited)
    color: bpy.props.IntProperty(min=1, max=settings.GROUP_COLORS, default=1, update=_group_edited)


class NexusClashItem(bpy.types.PropertyGroup):
    keys: bpy.props.StringProperty()
    keymap: bpy.props.StringProperty()
    first: bpy.props.StringProperty()
    second: bpy.props.StringProperty()


class NexusAddonItem(bpy.types.PropertyGroup):
    module: bpy.props.StringProperty()
    enabled: bpy.props.BoolProperty()
    protected: bpy.props.BoolProperty()
    extension: bpy.props.BoolProperty()
    has_panels: bpy.props.BoolProperty()
    mode: bpy.props.EnumProperty(name="Sidebar", items=MODE_ITEMS, default="own", update=_mode_changed)
    tab: bpy.props.StringProperty(name="Tab", update=_mode_changed)
    favorite: bpy.props.BoolProperty(name="Favorite", update=_favorite_changed,
                                     description="Show the add-on first in the Add-ons menu and the launcher")
    group: bpy.props.EnumProperty(name="Group", items=group_items, update=_group_changed)
    selected: bpy.props.BoolProperty(name="Select", description="Select the add-on to change it with others")
    version: bpy.props.StringProperty()
    doc_url: bpy.props.StringProperty()
    update_version: bpy.props.StringProperty()
    backup: bpy.props.BoolProperty(name="Back Up", default=True)


def refresh_list():
    global _syncing
    wm = bpy.context.window_manager
    modules = panels.panel_modules()
    _syncing = True
    try:
        wm.nexus_groups.clear()
        for gid, (name, color) in settings.groups().items():
            group = wm.nexus_groups.add()
            group.gid, group.name, group.color = gid, name, color
        selected = {i.module for i in wm.nexus_addons if i.selected}
        newer = updates.available()
        wm.nexus_addons.clear()
        for info in addons.collect():
            item = wm.nexus_addons.add()
            item.name = info.name
            item.module = info.module
            item.enabled = info.enabled
            item.protected = info.protected
            item.extension = info.module.startswith("bl_ext.")
            item.has_panels = info.enabled and panels.has_panels(info.module, modules)
            item.mode, item.tab = settings.get(info.module)
            item.favorite = settings.is_favorite(info.module)
            item.group = settings.group_of(info.module) or "NONE"
            item.selected = info.module in selected
            item.version = info.version
            item.doc_url = info.doc_url
            item.update_version = newer.get(info.module, "")
        wm.nexus_clashes.clear()
        for keys, keymap, first, second in shortcuts.clashes():
            clash = wm.nexus_clashes.add()
            clash.keys, clash.keymap, clash.first, clash.second = keys, keymap, first, second
    finally:
        _syncing = False


def refresh_later(*seconds):
    """Read the list again after Blender has had time to finish a download or install."""
    for delay in seconds:
        bpy.app.timers.register(lambda: (refresh_list(), None)[1], first_interval=delay)


def _item(module):
    for item in bpy.context.window_manager.nexus_addons:
        if item.module == module:
            return item
    return None


def sync():
    """Follow add-ons enabled or disabled anywhere, and apply saved modes."""
    global _last_enabled
    enabled = addons.enabled_modules()
    if enabled != _last_enabled:
        for module in panels.applied_modules():
            if module not in enabled:
                panels.forget(module)
        refresh_list()
        _last_enabled = enabled
    for module in settings.changed_modules():
        if module in enabled:
            mode, tab = settings.get(module)
            if not panels.is_applied(module, mode, tab):
                panels.apply(module, mode, tab)
    return SYNC_SECONDS


def _sync_timer():
    try:
        return sync()
    except Exception as error:  # A timer that raises is never called again.
        print(f"Add-on Nexus: {error}")
        return SYNC_SECONDS


# ---- Finding the 3D Viewport ----------------------------------------------

def _viewport(context):
    """The 3D Viewport to show panels for: the current one, or the largest."""
    if context.area and context.area.type == "VIEW_3D":
        area = context.area
    else:
        areas = [a for a in context.window.screen.areas if a.type == "VIEW_3D"] if context.window else []
        if not areas:
            return None, None
        area = max(areas, key=lambda a: a.width * a.height)
    region = next((r for r in area.regions if r.type == "WINDOW"), None)
    return area, region


# ---- Drawing another add-on's panel in the popover -------------------------

class _PanelProxy:
    """Stands in for a panel instance so its draw functions can draw into our layout."""

    is_popover = True

    def __init__(self, cls, layout):
        self.__dict__["_cls"] = cls
        self.__dict__["layout"] = layout

    def __getattr__(self, name):
        value = getattr(self._cls, name)
        if isinstance(value, types.FunctionType):
            return types.MethodType(value, self)
        return value


def _can_draw(cls, context):
    poll = panels.original_poll(cls)
    try:
        return poll is None or bool(poll(context))
    except Exception:
        return False


def _draw_panel(cls, layout, context):
    if "HIDE_HEADER" in getattr(cls, "bl_options", set()):
        body = layout.column()
    else:
        closed = "DEFAULT_CLOSED" in getattr(cls, "bl_options", set())
        header, body = layout.panel(f"nexus_{panels._idname(cls)}", default_closed=closed)
        header_row = header.row(align=True)
        if hasattr(cls, "draw_header"):
            try:
                cls.draw_header(_PanelProxy(cls, header_row), context)
            except Exception:
                pass
        if getattr(cls, "bl_label", ""):
            header_row.label(text=cls.bl_label)
        if body is None:
            return
    try:
        if hasattr(cls, "draw"):
            cls.draw(_PanelProxy(cls, body), context)
    except Exception as error:
        body.label(text="This panel can't be shown here", icon="ERROR")
        print(f"Add-on Nexus: {cls.__name__}: {error}")
        return
    for child in sorted(panels.children(cls), key=lambda c: getattr(c, "bl_order", 0)):
        if _can_draw(child, context):
            _draw_panel(child, body, context)


class NEXUS_PT_popover(bpy.types.Panel):
    bl_idname = "NEXUS_PT_popover"
    bl_label = "Add-on"
    bl_space_type = "VIEW_3D"
    bl_region_type = "HEADER"
    bl_ui_units_x = 14

    def draw(self, context):
        layout = self.layout
        module = _popover_module
        mode, _tab = settings.get(module)

        row = layout.row()
        row.label(text=addons.display_name(module))
        if mode != "hidden":
            row.operator("nexus.show_in_sidebar", text="", icon="MENU_PANEL", emboss=False).module = module
        layout.separator()

        drawn = False
        for cls in panels.top_panels(module):
            if _can_draw(cls, context):
                _draw_panel(cls, layout, context)
                drawn = True
        if not drawn:
            layout.label(text="Nothing to show here right now", icon="INFO")


# ---- Operators ------------------------------------------------------------

class NEXUS_OT_open_addon(bpy.types.Operator):
    bl_idname = "nexus.open_addon"
    bl_label = "Open Add-on"
    bl_description = "Show the add-on's panels where you work"

    module: bpy.props.StringProperty(options={"HIDDEN"})

    def execute(self, context):
        global _popover_module
        area, region = _viewport(context)
        if area is None:
            self.report({"WARNING"}, "Open a 3D Viewport to show the add-on's panels")
            return {"CANCELLED"}
        _popover_module = self.module
        settings.store_recent(self.module)
        with context.temp_override(window=context.window, area=area, region=region):
            bpy.ops.wm.call_panel(name=NEXUS_PT_popover.bl_idname, keep_open=True)
        return {"FINISHED"}


class NEXUS_OT_show_in_sidebar(bpy.types.Operator):
    bl_idname = "nexus.show_in_sidebar"
    bl_label = "Show in Sidebar"
    bl_description = "Open the sidebar on this add-on's tab"

    module: bpy.props.StringProperty(options={"HIDDEN"})

    def execute(self, context):
        area, _region = _viewport(context)
        if area is None:
            self.report({"WARNING"}, "Open a 3D Viewport first")
            return {"CANCELLED"}
        area.spaces.active.show_region_ui = True
        sidebar = next((r for r in area.regions if r.type == "UI"), None)
        tab = panels.category(self.module)
        if sidebar and tab:
            try:
                sidebar.active_panel_category = tab
            except (TypeError, AttributeError):
                pass
        area.tag_redraw()
        return {"FINISHED"}


class NEXUS_OT_toggle_addon(bpy.types.Operator):
    bl_idname = "nexus.toggle_addon"
    bl_label = "Enable or Disable"
    bl_description = "Enable or disable the add-on"

    module: bpy.props.StringProperty(options={"HIDDEN"})

    def execute(self, context):
        try:
            if self.module in addons.enabled_modules():
                addons.disable(self.module)
                panels.forget(self.module)
            else:
                addons.enable(self.module)
                panels.apply(self.module, *settings.get(self.module))
        except Exception as error:
            self.report({"ERROR"}, str(error))
        sync()
        return {"FINISHED"}


class NEXUS_OT_uninstall_addon(bpy.types.Operator):
    bl_idname = "nexus.uninstall_addon"
    bl_label = "Uninstall"
    bl_description = "Remove the add-on from disk"

    module: bpy.props.StringProperty(options={"HIDDEN"})

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(
            self, event,
            title=f"Uninstall {addons.display_name(self.module)}?",
            message="The add-on's files are deleted from disk.",
            confirm_text="Uninstall",
            icon="WARNING",
        )

    def execute(self, context):
        item = _item(self.module)
        if item and item.protected:
            self.report({"WARNING"}, "Add-ons that come with Blender can't be uninstalled")
            return {"CANCELLED"}
        try:
            addons.uninstall(self.module)
        except Exception as error:
            self.report({"ERROR"}, str(error))
        panels.forget(self.module)
        settings.forget_module(self.module)
        sync()
        refresh_list()
        return {"FINISHED"}


class NEXUS_OT_refresh(bpy.types.Operator):
    bl_idname = "nexus.refresh"
    bl_label = "Refresh"
    bl_description = "Read the list of installed add-ons again"

    def execute(self, context):
        refresh_list()
        return {"FINISHED"}


# ---- Top bar menu ---------------------------------------------------------

def _open(layout, item, icon="NONE"):
    layout.operator("nexus.open_addon", text=item.name, icon=icon).module = item.module


class NEXUS_MT_addons(bpy.types.Menu):
    bl_idname = "NEXUS_MT_addons"
    bl_label = "Add-ons"

    def draw(self, context):
        layout = self.layout
        favorites, recent, grouped, others = menu_entries(context)
        blocks = 0
        for items, icon in ((favorites, "SOLO_ON"), (recent, "TIME")):
            if items:
                if blocks:
                    layout.separator()
                for item in items:
                    _open(layout, item, icon)
                blocks += 1
        if grouped:
            if blocks:
                layout.separator()
            for group in sorted(context.window_manager.nexus_groups, key=lambda g: g.name.casefold()):
                if group.gid in grouped:
                    layout.context_pointer_set("nexus_group", group)
                    layout.menu(NEXUS_MT_group.bl_idname, text=group.name,
                                icon=f"COLLECTION_COLOR_0{group.color}")
            blocks += 1
        if others:
            if blocks:
                layout.separator()
            for item in others:
                _open(layout, item)
            blocks += 1
        if not blocks:
            layout.label(text="No add-ons with sidebar panels")
        layout.separator()
        layout.operator("nexus.launcher", text="Search…", icon="VIEWZOOM")
        layout.operator("nexus.manage", text="Manage…", icon="PREFERENCES")


class NEXUS_MT_group(bpy.types.Menu):
    bl_idname = "NEXUS_MT_group"
    bl_label = "Group"

    def draw(self, context):
        layout = self.layout
        group = getattr(context, "nexus_group", None)
        if group is None:
            return
        for item in menu_entries(context)[2].get(group.gid, []):
            _open(layout, item)
        layout.separator()
        layout.operator("nexus.toggle_group", text="Turn Group On or Off", icon="CHECKBOX_HLT").gid = group.gid


def menu_entries(context):
    """Enabled add-ons with sidebar panels, each list alphabetical:
    (favorites, recently opened, {group id: members}, the rest)."""
    entries = [i for i in context.window_manager.nexus_addons if i.enabled and i.has_panels]
    favorites = [i for i in entries if i.favorite]
    by_module = {i.module: i for i in entries if not i.favorite}
    recent = sorted((by_module[m] for m in settings.recent() if m in by_module), key=lambda i: i.name.casefold())
    grouped = {}
    others = []
    for item in entries:
        if item.favorite or item in recent:
            continue
        if item.group != "NONE":
            grouped.setdefault(item.group, []).append(item)
        else:
            others.append(item)
    return favorites, recent, grouped, others


# ---- Launcher -------------------------------------------------------------

_launcher_items_cache = []  # Blender needs enum item strings kept alive.


def _launcher_items(self, context):
    favorites, recent, grouped, others = menu_entries(context)
    rest = sorted([i for members in grouped.values() for i in members] + others, key=lambda i: i.name.casefold())
    ordered = [(i, "SOLO_ON") for i in favorites] + [(i, "TIME") for i in recent] + [(i, "NONE") for i in rest]
    items = [(item.module, item.name, "", icon, index) for index, (item, icon) in enumerate(ordered)]
    _launcher_items_cache[:] = items or [("NONE", "No add-ons with sidebar panels", "", "NONE", 0)]
    return _launcher_items_cache


class NEXUS_OT_launcher(bpy.types.Operator):
    bl_idname = "nexus.launcher"
    bl_label = "Search Add-ons"
    bl_description = "Find an add-on by name and show its panels"
    bl_property = "addon"

    addon: bpy.props.EnumProperty(items=_launcher_items)

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        if self.addon == "NONE":
            return {"CANCELLED"}
        return bpy.ops.nexus.open_addon(module=self.addon)


def _draw_topbar(self, context):
    self.layout.menu(NEXUS_MT_addons.bl_idname)


# ---- Registration ---------------------------------------------------------

classes = (
    NexusGroupItem,
    NexusClashItem,
    NexusAddonItem,
    NEXUS_PT_popover,
    NEXUS_OT_open_addon,
    NEXUS_OT_show_in_sidebar,
    NEXUS_OT_toggle_addon,
    NEXUS_OT_uninstall_addon,
    NEXUS_OT_refresh,
    NEXUS_MT_addons,
    NEXUS_MT_group,
    NEXUS_OT_launcher,
)


# ---- Launcher shortcut ----------------------------------------------------

KEYMAP = "3D View"


def _register_keymap():
    keyconfig = bpy.context.window_manager.keyconfigs.addon
    if keyconfig is None:  # Blender running without a user interface.
        return
    keymap = keyconfig.keymaps.new(name=KEYMAP, space_type="VIEW_3D")
    item = keymap.keymap_items.new(NEXUS_OT_launcher.bl_idname, "N", "PRESS", ctrl=True, alt=True)
    _keymaps.append((keymap, item))


def _unregister_keymap():
    for keymap, item in _keymaps:
        keymap.keymap_items.remove(item)
    _keymaps.clear()


def user_launcher_kmi(context):
    """The launcher's shortcut as the user has set it, saved with Blender's preferences."""
    keymap = context.window_manager.keyconfigs.user.keymaps.get(KEYMAP)
    if keymap is None:
        return None
    return next((k for k in keymap.keymap_items if k.idname == NEXUS_OT_launcher.bl_idname), None)


def register():
    global _last_enabled
    _last_enabled = None
    settings.reset_cache()
    for cls in classes:
        bpy.utils.register_class(cls)
    _register_keymap()
    bpy.types.WindowManager.nexus_groups = bpy.props.CollectionProperty(type=NexusGroupItem)
    bpy.types.WindowManager.nexus_clashes = bpy.props.CollectionProperty(type=NexusClashItem)
    bpy.types.WindowManager.nexus_addons = bpy.props.CollectionProperty(type=NexusAddonItem)
    bpy.types.TOPBAR_MT_editor_menus.append(_draw_topbar)
    bpy.app.timers.register(_sync_timer, first_interval=0.5, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(_sync_timer):
        bpy.app.timers.unregister(_sync_timer)
    bpy.types.TOPBAR_MT_editor_menus.remove(_draw_topbar)
    # Everything Nexus moved or hid goes back first, whatever else fails.
    panels.restore_all()
    del bpy.types.WindowManager.nexus_addons
    del bpy.types.WindowManager.nexus_groups
    del bpy.types.WindowManager.nexus_clashes
    _unregister_keymap()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
