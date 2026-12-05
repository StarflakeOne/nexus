"""Add-on Nexus interface: the top bar menu, the add-on popover and the preferences."""

import types

import bpy

from . import addons, panels, properties_tabs, settings

SYNC_SECONDS = 2.0

MODE_ITEMS = [
    ("custom", "Custom tab", "Show the add-on's panels in a sidebar tab you name"),
    ("hidden", "Hidden", "Keep the add-on enabled, but out of the sidebar"),
    ("nexus", "Nexus tab", "Show the add-on's panels in the Nexus sidebar tab"),
    ("own", "Own tab", "Leave the add-on's panels in its own sidebar tab"),
]

FILTER_ITEMS = [
    ("ALL", "All", "Every installed add-on"),
    ("ENABLED", "Enabled", "Enabled add-ons"),
    ("DISABLED", "Disabled", "Disabled add-ons"),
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


class NexusAddonItem(bpy.types.PropertyGroup):
    module: bpy.props.StringProperty()
    enabled: bpy.props.BoolProperty()
    protected: bpy.props.BoolProperty()
    has_panels: bpy.props.BoolProperty()
    mode: bpy.props.EnumProperty(name="Sidebar", items=MODE_ITEMS, default="own", update=_mode_changed)
    tab: bpy.props.StringProperty(name="Tab", update=_mode_changed)
    favorite: bpy.props.BoolProperty(name="Favorite", update=_favorite_changed,
                                     description="Show the add-on first in the Add-ons menu and the launcher")


def refresh_list():
    global _syncing
    wm = bpy.context.window_manager
    modules = panels.panel_modules()
    _syncing = True
    try:
        wm.nexus_addons.clear()
        for info in addons.collect():
            item = wm.nexus_addons.add()
            item.name = info.name
            item.module = info.module
            item.enabled = info.enabled
            item.protected = info.protected
            item.has_panels = info.enabled and panels.has_panels(info.module, modules)
            item.mode, item.tab = settings.get(info.module)
            item.favorite = settings.is_favorite(info.module)
    finally:
        _syncing = False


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


class NEXUS_OT_manage(bpy.types.Operator):
    bl_idname = "nexus.manage"
    bl_label = "Add-on Nexus"
    bl_description = "Enable, disable, place and uninstall add-ons"

    def invoke(self, context, event):
        refresh_list()
        width = round(640 * (context.preferences.system.ui_scale or 1.0))
        return context.window_manager.invoke_props_dialog(self, width=width, confirm_text="Close")

    def draw(self, context):
        draw_addon_list(self.layout, context.window_manager)

    def execute(self, context):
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
        settings.store(self.module, settings.DEFAULT_MODE, "")
        settings.store_favorite(self.module, False)
        sync()
        refresh_list()
        return {"FINISHED"}


class NEXUS_OT_set_all(bpy.types.Operator):
    bl_idname = "nexus.set_all"
    bl_label = "Set All"
    bl_description = "Give every enabled add-on with sidebar panels this placement"

    mode: bpy.props.EnumProperty(items=MODE_ITEMS)

    def execute(self, context):
        for item in context.window_manager.nexus_addons:
            if item.enabled and item.has_panels and item.mode != self.mode:
                item.mode = self.mode
        return {"FINISHED"}


class NEXUS_OT_refresh(bpy.types.Operator):
    bl_idname = "nexus.refresh"
    bl_label = "Refresh"
    bl_description = "Read the list of installed add-ons again"

    def execute(self, context):
        refresh_list()
        return {"FINISHED"}


# ---- Top bar menu ---------------------------------------------------------

class NEXUS_MT_addons(bpy.types.Menu):
    bl_idname = "NEXUS_MT_addons"
    bl_label = "Add-ons"

    def draw(self, context):
        layout = self.layout
        favorites, others = _menu_entries(context)
        for item in favorites:
            layout.operator("nexus.open_addon", text=item.name, icon="SOLO_ON").module = item.module
        if favorites and others:
            layout.separator()
        for item in others:
            layout.operator("nexus.open_addon", text=item.name).module = item.module
        if not favorites and not others:
            layout.label(text="No add-ons with sidebar panels")
        layout.separator()
        layout.operator("nexus.launcher", text="Search…", icon="VIEWZOOM")
        layout.operator("nexus.manage", text="Manage…", icon="PREFERENCES")


def _menu_entries(context):
    """Enabled add-ons with sidebar panels: (favorites, the rest), each alphabetical."""
    entries = [i for i in context.window_manager.nexus_addons if i.enabled and i.has_panels]
    return [i for i in entries if i.favorite], [i for i in entries if not i.favorite]


# ---- Launcher -------------------------------------------------------------

_launcher_items_cache = []  # Blender needs enum item strings kept alive.


def _launcher_items(self, context):
    favorites, others = _menu_entries(context)
    items = [
        (item.module, item.name, "", "SOLO_ON" if item.favorite else "NONE", index)
        for index, item in enumerate(favorites + others)
    ]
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


# ---- Manage (add-on preferences) ------------------------------------------

def _shown(item, wm):
    if wm.nexus_filter == "ENABLED" and not item.enabled:
        return False
    if wm.nexus_filter == "DISABLED" and item.enabled:
        return False
    search = wm.nexus_search.strip().casefold()
    return not search or search in item.name.casefold()


class NEXUS_UL_addons(bpy.types.UIList):
    """Every installed add-on, one row each, filtered by Nexus's search and Show."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_property, index):
        split = layout.split(factor=0.45)

        left = split.row(align=True)
        left.prop(item, "favorite", text="", emboss=False,
                  icon="SOLO_ON" if item.favorite else "SOLO_OFF")
        left.operator(
            "nexus.toggle_addon", text="", emboss=False,
            icon="CHECKBOX_HLT" if item.enabled else "CHECKBOX_DEHLT",
        ).module = item.module
        left.label(text=item.name)

        right = split.split(factor=0.82)
        place = right.row(align=True)
        if item.enabled and item.has_panels:
            place.prop(item, "mode", text="")
            if item.mode == "custom":
                place.prop(item, "tab", text="", placeholder="Tab name")
        elif item.enabled:
            place.label(text="No sidebar panels")
        else:
            place.label(text="")

        actions = right.row(align=True)
        actions.alignment = "RIGHT"
        actions.operator("preferences.addon_show", text="", icon="PREFERENCES", emboss=False).module = item.module
        if item.protected:
            actions.label(text="", icon="LOCKED")
        else:
            actions.operator("nexus.uninstall_addon", text="", icon="TRASH", emboss=False).module = item.module

    def draw_filter(self, context, layout):
        pass  # Nexus's own search and Show are above the list.

    def filter_items(self, context, data, property):
        wm = context.window_manager
        items = getattr(data, property)
        flags = [self.bitflag_filter_item if _shown(i, wm) else 0 for i in items]
        return flags, []


def draw_addon_list(layout, wm):
    """The add-on list, shared by the Manage window and Nexus's preferences."""
    row = layout.row()
    row.prop(wm, "nexus_search", text="", icon="VIEWZOOM", placeholder="Search add-ons…")
    row.prop(wm, "nexus_filter", expand=True)
    row.operator("nexus.refresh", text="", icon="FILE_REFRESH")

    row = layout.row(align=True)
    row.operator("nexus.set_all", text="Hide All").mode = "hidden"
    row.operator("nexus.set_all", text="All to Nexus Tab").mode = "nexus"
    row.operator("nexus.set_all", text="Restore All").mode = "own"

    layout.template_list("NEXUS_UL_addons", "", wm, "nexus_addons", wm, "nexus_active", rows=14)


def _interface_changed(prefs, context):
    if _syncing:
        return
    old = settings.interface()
    for key in settings.INTERFACE_DEFAULTS:
        value = getattr(prefs, key)
        if value != old[key]:
            settings.store_interface(key, value)
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "PROPERTIES":
                area.tag_redraw()


def load_interface():
    """Show the saved Interface settings in the preferences."""
    global _syncing
    prefs = bpy.context.preferences.addons[__package__].preferences
    _syncing = True
    try:
        for key, value in settings.interface().items():
            setattr(prefs, key, value)
    finally:
        _syncing = False


class NEXUS_AP_preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    properties_button: bpy.props.BoolProperty(
        name="Tabs Button in Properties", default=False, update=_interface_changed,
        description="Add a Tabs button to the Properties editor's header with every tab as a large icon")
    properties_icon_size: bpy.props.FloatProperty(
        name="Icon Size", min=1.0, max=4.0, default=2.5, step=10, precision=1, update=_interface_changed)

    def draw(self, context):
        layout = self.layout

        header, body = layout.panel("nexus_prefs_interface")
        header.label(text="Interface")
        if body:
            self.draw_interface(body, context)

        header, body = layout.panel("nexus_prefs_addons")
        header.label(text="Add-ons")
        if body:
            self.draw_addons(body, context.window_manager)

    def draw_interface(self, layout, context):
        layout.use_property_split = True
        layout.use_property_decorate = False
        col = layout.column()
        col.prop(self, "properties_button")
        sub = col.column()
        sub.active = self.properties_button
        sub.prop(self, "properties_icon_size", slider=True)

        col.separator()
        kmi = _user_launcher_kmi(context)
        if kmi:
            col.prop(kmi, "type", text="Launcher Shortcut", full_event=True)

    def draw_addons(self, layout, wm):
        draw_addon_list(layout, wm)


# ---- Registration ---------------------------------------------------------

classes = (
    NexusAddonItem,
    NEXUS_PT_popover,
    NEXUS_OT_open_addon,
    NEXUS_OT_show_in_sidebar,
    NEXUS_OT_manage,
    NEXUS_OT_toggle_addon,
    NEXUS_OT_uninstall_addon,
    NEXUS_OT_set_all,
    NEXUS_OT_refresh,
    NEXUS_MT_addons,
    NEXUS_OT_launcher,
    NEXUS_UL_addons,
    NEXUS_AP_preferences,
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


def _user_launcher_kmi(context):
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
    properties_tabs.register()
    _register_keymap()
    bpy.types.WindowManager.nexus_addons = bpy.props.CollectionProperty(type=NexusAddonItem)
    bpy.types.WindowManager.nexus_search = bpy.props.StringProperty(name="Search", options={"TEXTEDIT_UPDATE"})
    bpy.types.WindowManager.nexus_filter = bpy.props.EnumProperty(name="Show", items=FILTER_ITEMS, default="ALL")
    bpy.types.WindowManager.nexus_active = bpy.props.IntProperty(options={"HIDDEN"})
    bpy.types.TOPBAR_MT_editor_menus.append(_draw_topbar)
    bpy.app.timers.register(_start_timer, first_interval=0.1, persistent=True)
    bpy.app.timers.register(_sync_timer, first_interval=0.5, persistent=True)


def _start_timer():
    try:
        load_interface()
    except (KeyError, AttributeError) as error:
        print(f"Add-on Nexus: {error}")
    return None


def unregister():
    for timer in (_start_timer, _sync_timer):
        if bpy.app.timers.is_registered(timer):
            bpy.app.timers.unregister(timer)
    bpy.types.TOPBAR_MT_editor_menus.remove(_draw_topbar)
    # Everything Nexus moved or hid goes back first, whatever else fails.
    panels.restore_all()
    del bpy.types.WindowManager.nexus_active
    del bpy.types.WindowManager.nexus_filter
    del bpy.types.WindowManager.nexus_search
    del bpy.types.WindowManager.nexus_addons
    _unregister_keymap()
    properties_tabs.unregister()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
