"""The Manage window: the add-on list with groups, selection, backup and restore."""

import os

import bpy

from . import addons, backup, panels, settings, ui, updates

MANAGE_WIDTH = 600  # Blender scales dialog widths by the interface scale itself.

FILTER_ITEMS = [
    ("ALL", "All", "Every installed add-on"),
    ("ENABLED", "Enabled", "Enabled add-ons"),
    ("DISABLED", "Disabled", "Disabled add-ons"),
]

ACTION_ITEMS = [
    ("DISABLE", "Disable", "Disable the selected add-ons"),
    ("ENABLE", "Enable", "Enable the selected add-ons"),
    ("FAVORITE", "Favorite", "Make the selected add-ons favorites"),
    ("UNFAVORITE", "Not Favorite", "Make the selected add-ons no longer favorites"),
]

STATUS_TEXT = {"new": "Not installed", "same": "Installed", "other": "Other version installed"}


# ---- Filtering ------------------------------------------------------------

_group_filter_cache = []


def _group_filter_items(self, context):
    items = [("ALL", "All Groups", "Add-ons in any group or none", "OUTLINER_COLLECTION", 0)]
    items += [i for i in ui.group_items(self, context)[1:]]
    _group_filter_cache[:] = items
    return _group_filter_cache


def _shown(item, wm):
    if wm.nexus_filter == "ENABLED" and not item.enabled:
        return False
    if wm.nexus_filter == "DISABLED" and item.enabled:
        return False
    if wm.nexus_group_filter not in {"ALL", ""} and item.group != wm.nexus_group_filter:
        return False
    search = wm.nexus_search.strip().casefold()
    return not search or search in item.name.casefold()


def _selected(wm):
    return [i for i in wm.nexus_addons if i.selected and _shown(i, wm)]


# ---- Drawing --------------------------------------------------------------

def _draw_row(layout, item, wm):
    """One add-on: selection, favorite, enabled, kind, name, group, placement, preferences, uninstall."""
    row = layout.row(align=True)
    split = row.split(factor=0.5)

    left = split.row(align=True)
    if wm.nexus_select_mode:
        left.prop(item, "selected", text="", icon="RESTRICT_SELECT_OFF")
    left.prop(item, "favorite", text="", emboss=False, icon="SOLO_ON" if item.favorite else "SOLO_OFF")
    left.operator(
        "nexus.toggle_addon", text="", emboss=False,
        icon="CHECKBOX_HLT" if item.enabled else "CHECKBOX_DEHLT",
    ).module = item.module
    kind = "BLENDER" if item.protected else ("PACKAGE" if item.extension else "PLUGIN")
    left.label(text=item.name, icon=kind)

    right = split.split(factor=0.7)
    place = right.row(align=True)
    place.prop(item, "group", text="", icon_only=True)
    if item.enabled and item.has_panels:
        place.prop(item, "mode", text="")
        if item.mode == "custom":
            place.prop(item, "tab", text="", placeholder="Tab name")
    else:
        place.label(text="")

    actions = right.row(align=True)
    actions.alignment = "RIGHT"
    if item.update_version:
        actions.operator("nexus.update_addon", text="", icon="IMPORT", emboss=False).module = item.module
    else:
        actions.label(text="", icon="BLANK1")
    if item.doc_url:
        actions.operator("wm.url_open", text="", icon="HELP", emboss=False).url = item.doc_url
    else:
        actions.label(text="", icon="BLANK1")
    actions.operator("preferences.addon_show", text="", icon="PREFERENCES", emboss=False).module = item.module
    if item.protected:
        actions.label(text="", icon="BLANK1")
    else:
        actions.operator("nexus.uninstall_addon", text="", icon="TRASH", emboss=False).module = item.module


def _section(layout, idname, title, icon, count, closed=False):
    header, body = layout.panel(idname, default_closed=closed)
    header.label(text=title, icon=icon)
    number = header.row()
    number.alignment = "RIGHT"
    number.label(text=str(count))
    return body


def _draw_addon_section(layout, idname, title, icon, items, wm, closed=False):
    body = _section(layout, idname, title, icon, len(items), closed)
    if body:
        col = body.column(align=True)
        for item in items:
            _draw_row(col, item, wm)
        if not items:
            col.label(text="None")


def _draw_groups(layout, wm):
    groups = sorted(wm.nexus_groups, key=lambda g: g.name.casefold())
    body = _section(layout, "nexus_section_groups", "Groups", "OUTLINER_COLLECTION", len(groups), closed=not groups)
    if not body:
        return
    col = body.column(align=True)
    members = {}
    for item in wm.nexus_addons:
        members.setdefault(item.group, []).append(item)
    for group in groups:
        items = members.get(group.gid, [])
        on = bool(items) and all(i.enabled for i in items)
        row = col.row(align=True)
        row.operator("nexus.group_color", text="", icon=f"COLLECTION_COLOR_0{group.color}", emboss=False).gid = group.gid
        row.prop(group, "name", text="")
        count = row.row()
        count.alignment = "RIGHT"
        count.label(text=f"{len(items)} add-ons" if len(items) != 1 else "1 add-on")
        row.operator("nexus.toggle_group", text="", emboss=False,
                     icon="CHECKBOX_HLT" if on else "CHECKBOX_DEHLT").gid = group.gid
        row.operator("nexus.remove_group", text="", icon="X", emboss=False).gid = group.gid
    col.separator()
    col.operator("nexus.new_group", text="New Group", icon="ADD")


def _draw_clashes(layout, wm):
    clashes = list(wm.nexus_clashes)
    body = _section(layout, "nexus_section_clashes", "Shortcut Clashes",
                    "ERROR" if clashes else "EVENT_SHIFT", len(clashes), closed=True)
    if not body:
        return
    col = body.column(align=True)
    for clash in clashes:
        split = col.split(factor=0.25)
        split.label(text=clash.keys, icon="KEYINGSET")
        rest = split.split(factor=0.3)
        rest.label(text=clash.keymap)
        rest.label(text=f"{clash.first} and {clash.second}")
    if not clashes:
        col.label(text="None")


def _draw_stat(grid, value, label, icon):
    col = grid.box().column(align=True)
    col.label(text=str(value), icon=icon)
    col.label(text=label)


def draw_addon_list(layout, wm):
    """The add-on list, shared by the Manage window and Nexus's preferences."""
    every = list(wm.nexus_addons)
    sidebar = [i for i in every if i.enabled and i.has_panels]
    grid = layout.grid_flow(row_major=True, columns=4, even_columns=True, align=False)
    _draw_stat(grid, len(every), "Installed", "PACKAGE")
    _draw_stat(grid, sum(i.enabled for i in every), "Enabled", "CHECKMARK")
    _draw_stat(grid, sum(i.mode != "hidden" for i in sidebar), "In the Sidebar", "MENU_PANEL")
    _draw_stat(grid, sum(i.mode == "hidden" for i in sidebar), "Hidden", "HIDE_ON")

    row = layout.row(align=True)
    row.prop(wm, "nexus_search", text="", icon="VIEWZOOM", placeholder="Search add-ons…")
    row.separator()
    row.prop(wm, "nexus_filter", expand=True)
    row.separator()
    row.prop(wm, "nexus_group_filter", text="", icon_only=True)
    row.prop(wm, "nexus_select_mode", text="", icon="RESTRICT_SELECT_OFF")
    row.operator("nexus.refresh", text="", icon="FILE_REFRESH")

    newer = [i for i in every if i.update_version]
    if newer:
        box = layout.box().row()
        box.label(text=f"{len(newer)} update{'s' if len(newer) != 1 else ''} available", icon="INTERNET")
        box.operator("nexus.update_all", text="Update All", icon="IMPORT")

    shown = [i for i in every if _shown(i, wm)]
    favorites = [i for i in shown if i.favorite]
    in_sidebar = [i for i in shown if not i.favorite and i.enabled and i.has_panels]
    others = [i for i in shown if i not in favorites and i not in in_sidebar]
    _draw_addon_section(layout, "nexus_section_favorites", "Favorites", "SOLO_ON", favorites, wm)
    _draw_addon_section(layout, "nexus_section_sidebar", "In the Sidebar", "MENU_PANEL", in_sidebar, wm)
    _draw_addon_section(layout, "nexus_section_others", "Other Add-ons", "PRESET", others, wm, closed=True)
    _draw_groups(layout, wm)
    _draw_clashes(layout, wm)

    selected = _selected(wm) if wm.nexus_select_mode else []
    row = layout.row(align=True)
    if wm.nexus_select_mode:
        row.label(text=f"{len(selected)} selected")
        row.operator("nexus.select_shown", text="All").select = True
        row.operator("nexus.select_shown", text="None").select = False
        sub = row.row(align=True)
        sub.active = bool(selected)
        sub.operator_menu_enum("nexus.selected_action", "action", text="Change", icon="CHECKMARK")
        sub.operator_menu_enum("nexus.selected_place", "mode", text="Place", icon="MENU_PANEL")
        sub.operator_menu_enum("nexus.selected_group", "group", text="Group", icon="OUTLINER_COLLECTION")
    else:
        row.operator("nexus.set_all", text="Hide All", icon="HIDE_ON").mode = "hidden"
        row.operator("nexus.set_all", text="Nexus Tab", icon="COLLAPSEMENU").mode = "nexus"
        row.operator("nexus.set_all", text="Restore All", icon="LOOP_BACK").mode = "own"

    row = layout.row(align=True)
    row.operator("nexus.backup", text="Back Up…", icon="EXPORT")
    row.operator("nexus.restore", text="Restore…", icon="IMPORT")
    row.operator("nexus.check_updates", text="Check for Updates", icon="URL")


# ---- Manage window --------------------------------------------------------

class NEXUS_OT_manage(bpy.types.Operator):
    bl_idname = "nexus.manage"
    bl_label = "Add-on Nexus"
    bl_description = "Enable, disable, place, group, back up and uninstall add-ons"

    def invoke(self, context, event):
        ui.refresh_list()
        return context.window_manager.invoke_props_dialog(self, width=MANAGE_WIDTH, confirm_text="Close")

    def draw(self, context):
        draw_addon_list(self.layout, context.window_manager)

    def execute(self, context):
        return {"FINISHED"}


class NEXUS_OT_set_all(bpy.types.Operator):
    bl_idname = "nexus.set_all"
    bl_label = "Set All"
    bl_description = "Give every enabled add-on with sidebar panels this placement"

    mode: bpy.props.EnumProperty(items=ui.MODE_ITEMS)

    def execute(self, context):
        for item in context.window_manager.nexus_addons:
            if item.enabled and item.has_panels and item.mode != self.mode:
                item.mode = self.mode
        return {"FINISHED"}


# ---- Groups ---------------------------------------------------------------

def _group(context, gid):
    return next((g for g in context.window_manager.nexus_groups if g.gid == gid), None)


class NEXUS_OT_new_group(bpy.types.Operator):
    bl_idname = "nexus.new_group"
    bl_label = "New Group"
    bl_description = "Make a new group; give it a name in the list"

    def execute(self, context):
        names = {g.name for g in context.window_manager.nexus_groups}
        number = 1
        while f"Group {number}" in names:
            number += 1
        settings.new_group(f"Group {number}")
        ui.refresh_list()
        return {"FINISHED"}


class NEXUS_OT_remove_group(bpy.types.Operator):
    bl_idname = "nexus.remove_group"
    bl_label = "Remove Group"
    bl_description = "Remove the group. Its add-ons stay installed, outside any group"

    gid: bpy.props.StringProperty(options={"HIDDEN"})

    def execute(self, context):
        settings.remove_group(self.gid)
        ui.refresh_list()
        return {"FINISHED"}


class NEXUS_OT_group_color(bpy.types.Operator):
    bl_idname = "nexus.group_color"
    bl_label = "Group Color"
    bl_description = "Give the group the next color"

    gid: bpy.props.StringProperty(options={"HIDDEN"})

    def execute(self, context):
        group = _group(context, self.gid)
        if group:
            group.color = group.color % settings.GROUP_COLORS + 1
        return {"FINISHED"}


class NEXUS_OT_toggle_group(bpy.types.Operator):
    bl_idname = "nexus.toggle_group"
    bl_label = "Turn Group On or Off"
    bl_description = "Enable every add-on in the group, or disable them all if any is enabled"

    gid: bpy.props.StringProperty(options={"HIDDEN"})

    def execute(self, context):
        items = [i for i in context.window_manager.nexus_addons if i.group == self.gid]
        _set_enabled(items, not any(i.enabled for i in items), self)
        return {"FINISHED"}


def _set_enabled(items, enable, operator):
    for item in items:
        if item.enabled == enable:
            continue
        try:
            if enable:
                addons.enable(item.module)
                panels.apply(item.module, *settings.get(item.module))
            else:
                addons.disable(item.module)
                panels.forget(item.module)
        except Exception as error:
            operator.report({"WARNING"}, f"{item.name}: {error}")
    ui.sync()


# ---- Selection ------------------------------------------------------------

class NEXUS_OT_select_shown(bpy.types.Operator):
    bl_idname = "nexus.select_shown"
    bl_label = "Select"
    bl_description = "Select or deselect every add-on in the list"

    select: bpy.props.BoolProperty()

    def execute(self, context):
        wm = context.window_manager
        for item in wm.nexus_addons:
            if _shown(item, wm):
                item.selected = self.select
        return {"FINISHED"}


class NEXUS_OT_selected_action(bpy.types.Operator):
    bl_idname = "nexus.selected_action"
    bl_label = "Change Selected"
    bl_description = "Change every selected add-on"

    action: bpy.props.EnumProperty(items=ACTION_ITEMS)

    def execute(self, context):
        items = _selected(context.window_manager)
        if self.action in {"ENABLE", "DISABLE"}:
            _set_enabled([i for i in items], self.action == "ENABLE", self)
        else:
            for item in items:
                item.favorite = self.action == "FAVORITE"
        return {"FINISHED"}


class NEXUS_OT_selected_place(bpy.types.Operator):
    bl_idname = "nexus.selected_place"
    bl_label = "Place Selected"
    bl_description = "Place the sidebar panels of every selected add-on"

    mode: bpy.props.EnumProperty(items=ui.MODE_ITEMS)

    def execute(self, context):
        for item in _selected(context.window_manager):
            if item.has_panels:
                item.mode = self.mode
        return {"FINISHED"}


class NEXUS_OT_selected_group(bpy.types.Operator):
    bl_idname = "nexus.selected_group"
    bl_label = "Group Selected"
    bl_description = "Put every selected add-on in a group"

    group: bpy.props.EnumProperty(items=ui.group_items)

    def execute(self, context):
        for item in _selected(context.window_manager):
            item.group = self.group
        return {"FINISHED"}


# ---- Updates --------------------------------------------------------------

REFRESH_AFTER = (3.0, 10.0, 30.0)  # Downloads run in the background; read the list again a few times.


class NEXUS_OT_check_updates(bpy.types.Operator):
    bl_idname = "nexus.check_updates"
    bl_label = "Check for Updates"
    bl_description = "Ask every online extension repository for newer versions"

    def execute(self, context):
        if not updates.can_go_online():
            self.report({"WARNING"}, "Allow Online Access in Preferences › System to check for updates")
            return {"CANCELLED"}
        updates.check()
        ui.refresh_later(*REFRESH_AFTER)
        return {"FINISHED"}


class NEXUS_OT_update_all(bpy.types.Operator):
    bl_idname = "nexus.update_all"
    bl_label = "Update All"
    bl_description = "Install the newer version of every extension that has one"

    def execute(self, context):
        updates.update_all()
        ui.refresh_later(*REFRESH_AFTER)
        return {"FINISHED"}


class NEXUS_OT_update_addon(bpy.types.Operator):
    bl_idname = "nexus.update_addon"
    bl_label = "Update"
    bl_description = "Install the newer version of this extension"

    module: bpy.props.StringProperty(options={"HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        item = ui._item(properties.module)
        return f"Update to {item.update_version}" if item else cls.bl_description

    def execute(self, context):
        updates.update(self.module)
        ui.refresh_later(*REFRESH_AFTER)
        return {"FINISHED"}


# ---- Backup and restore ---------------------------------------------------

def _backup_candidates(wm):
    return [i for i in wm.nexus_addons if not i.protected]


class NEXUS_OT_backup(bpy.types.Operator):
    bl_idname = "nexus.backup"
    bl_label = "Back Up"
    bl_description = "Save the add-ons you choose, with their settings, to one zip file"

    filepath: bpy.props.StringProperty(subtype="FILE_PATH")
    filter_glob: bpy.props.StringProperty(default="*.zip", options={"HIDDEN"})

    def invoke(self, context, event):
        ui.refresh_list()
        for item in _backup_candidates(context.window_manager):
            item.backup = True
        self.filepath = backup.default_name()
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def draw(self, context):
        layout = self.layout
        items = _backup_candidates(context.window_manager)
        layout.label(text=f"{sum(i.backup for i in items)} of {len(items)} add-ons")
        row = layout.row(align=True)
        row.operator("nexus.backup_choose", text="Select All").choose = True
        row.operator("nexus.backup_choose", text="Select None").choose = False
        col = layout.column(align=True)
        for item in items:
            col.prop(item, "backup", text=item.name)

    def execute(self, context):
        modules = [i.module for i in _backup_candidates(context.window_manager) if i.backup]
        if not modules:
            self.report({"WARNING"}, "Choose at least one add-on to back up")
            return {"CANCELLED"}
        path = bpy.path.ensure_ext(self.filepath, ".zip")
        try:
            count = backup.write(path, modules)
        except OSError as error:
            self.report({"ERROR"}, f"Couldn't write the backup: {error}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Backed up {count} add-ons to {os.path.basename(path)}")
        return {"FINISHED"}


class NEXUS_OT_backup_choose(bpy.types.Operator):
    bl_idname = "nexus.backup_choose"
    bl_label = "Choose"
    bl_options = {"INTERNAL"}

    choose: bpy.props.BoolProperty()

    def execute(self, context):
        for item in _backup_candidates(context.window_manager):
            item.backup = self.choose
        return {"FINISHED"}


class NexusRestoreItem(bpy.types.PropertyGroup):
    index: bpy.props.IntProperty()
    version: bpy.props.StringProperty()
    status: bpy.props.StringProperty()
    chosen: bpy.props.BoolProperty(default=True)


class NEXUS_OT_restore(bpy.types.Operator):
    bl_idname = "nexus.restore"
    bl_label = "Restore"
    bl_description = "Install add-ons and their settings from an Add-on Nexus backup"

    filepath: bpy.props.StringProperty(subtype="FILE_PATH")
    filter_glob: bpy.props.StringProperty(default="*.zip", options={"HIDDEN"})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        try:
            manifest = backup.read(self.filepath)
        except ValueError as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        wm = context.window_manager
        wm.nexus_restore.clear()
        entries = sorted(enumerate(manifest["entries"]), key=lambda e: e[1]["name"].casefold())
        for index, entry in entries:
            item = wm.nexus_restore.add()
            item.name = entry["name"]
            item.index = index
            item.version = ".".join(str(v) for v in entry["version"])
            item.status = backup.status(entry)
        wm.nexus_restore_path = self.filepath
        return bpy.ops.nexus.restore_choose("INVOKE_DEFAULT")


class NEXUS_OT_restore_choose(bpy.types.Operator):
    bl_idname = "nexus.restore_choose"
    bl_label = "Restore Add-ons"
    bl_description = "Choose what to restore from the backup"
    bl_options = {"INTERNAL"}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=MANAGE_WIDTH, confirm_text="Restore")

    def draw(self, context):
        layout = self.layout
        wm = context.window_manager
        layout.label(text=os.path.basename(wm.nexus_restore_path), icon="FILE_ARCHIVE")
        col = layout.column(align=True)
        for item in wm.nexus_restore:
            split = col.split(factor=0.55)
            split.prop(item, "chosen", text=item.name)
            info = split.split(factor=0.3)
            info.label(text=item.version)
            info.label(text=STATUS_TEXT.get(item.status, ""))

    def execute(self, context):
        wm = context.window_manager
        chosen = [i.index for i in wm.nexus_restore if i.chosen]
        installed, settings_only, failed = backup.restore(wm.nexus_restore_path, chosen)
        ui.refresh_list()
        ui.sync()

        def draw(menu, _context):
            for title, names in (("Installed", installed), ("Settings restored", settings_only),
                                 ("Couldn't restore", failed)):
                if names:
                    menu.layout.label(text=f"{title}: {', '.join(names)}")

        wm.popup_menu(draw, title="Restore", icon="ERROR" if failed else "CHECKMARK")
        return {"FINISHED"}


# ---- Preferences ----------------------------------------------------------

class NEXUS_AP_preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    def draw(self, context):
        layout = self.layout

        header, body = layout.panel("nexus_prefs_interface")
        header.label(text="Interface")
        if body:
            body.use_property_split = True
            body.use_property_decorate = False
            kmi = ui.user_launcher_kmi(context)
            if kmi:
                body.prop(kmi, "type", text="Launcher Shortcut", full_event=True)

        header, body = layout.panel("nexus_prefs_addons")
        header.label(text="Add-ons")
        if body:
            draw_addon_list(body, context.window_manager)


classes = (
    NexusRestoreItem,
    NEXUS_OT_manage,
    NEXUS_OT_set_all,
    NEXUS_OT_new_group,
    NEXUS_OT_remove_group,
    NEXUS_OT_group_color,
    NEXUS_OT_toggle_group,
    NEXUS_OT_select_shown,
    NEXUS_OT_selected_action,
    NEXUS_OT_selected_place,
    NEXUS_OT_selected_group,
    NEXUS_OT_check_updates,
    NEXUS_OT_update_all,
    NEXUS_OT_update_addon,
    NEXUS_OT_backup,
    NEXUS_OT_backup_choose,
    NEXUS_OT_restore,
    NEXUS_OT_restore_choose,
    NEXUS_AP_preferences,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    wm = bpy.types.WindowManager
    wm.nexus_search = bpy.props.StringProperty(name="Search", options={"TEXTEDIT_UPDATE"})
    wm.nexus_filter = bpy.props.EnumProperty(name="Show", items=FILTER_ITEMS, default="ALL")
    wm.nexus_group_filter = bpy.props.EnumProperty(name="Group", items=_group_filter_items,
                                                   description="Show only the add-ons in a group")
    wm.nexus_select_mode = bpy.props.BoolProperty(name="Select", description="Select add-ons to change several at once")
    wm.nexus_restore = bpy.props.CollectionProperty(type=NexusRestoreItem)
    wm.nexus_restore_path = bpy.props.StringProperty()


def unregister():
    wm = bpy.types.WindowManager
    for name in ("nexus_restore_path", "nexus_restore", "nexus_select_mode",
                 "nexus_group_filter", "nexus_filter", "nexus_search"):
        delattr(wm, name)
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
