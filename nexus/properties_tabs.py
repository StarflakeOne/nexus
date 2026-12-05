"""The Tabs button in the Properties editor: every tab as a large icon with its name."""

import bpy

from . import icons, settings

UNIT_PX = 20            # One interface unit, before scaling.
TILE_UNITS = 4.5        # Width of one tab tile.
MAX_COLUMNS = 4

# The Properties editor's tabs in the order and groups of its tab column.
# Tabs Blender adds later are shown after these.
GROUPS = (
    ("TOOL",),
    ("RENDER", "OUTPUT", "SCENE", "VIEW_LAYER", "COMPOSITOR", "WORLD"),
    ("COLLECTION",),
    ("OBJECT", "MODIFIER", "SHADERFX", "PARTICLES", "PHYSICS", "CONSTRAINT",
     "DATA", "BONE", "BONE_CONSTRAINT", "MATERIAL", "TEXTURE"),
    ("STRIP", "STRIP_MODIFIER"),
)


def _groups():
    known = {tab for group in GROUPS for tab in group}
    every = [i.identifier for i in bpy.types.SpaceProperties.bl_rna.properties["context"].enum_items]
    later = tuple(t for t in every if t not in known)
    return GROUPS + ((later,) if later else ())


def _fit(context):
    """Popover width and columns that fit inside the Properties editor."""
    unit = UNIT_PX * (context.preferences.system.ui_scale or 1.0)
    available = max(TILE_UNITS, context.area.width / unit - 1.5)
    columns = max(1, min(MAX_COLUMNS, int(available // TILE_UNITS)))
    return columns * TILE_UNITS, columns


class NEXUS_PT_properties_tabs(bpy.types.Panel):
    bl_idname = "NEXUS_PT_properties_tabs"
    bl_label = "Tabs"
    bl_space_type = "PROPERTIES"
    bl_region_type = "HEADER"
    bl_ui_units_x = int(TILE_UNITS)

    def draw(self, context):
        layout = self.layout
        space = context.space_data
        size = settings.interface()["properties_icon_size"]
        width, columns = _fit(context)
        layout.ui_units_x = width

        first = True
        for group in _groups():
            # Tabs this object and scene have now: Blender names only those.
            tabs = [t for t in group if layout.enum_item_name(space, "context", t)]
            if not tabs:
                continue
            if not first:
                layout.separator(type="LINE")
            first = False
            grid = layout.grid_flow(row_major=True, columns=columns, even_columns=True, even_rows=True)
            for tab in tabs:
                tile = grid.column(align=True)
                icon_row = tile.row()
                icon_row.alignment = "CENTER"
                icon = layout.enum_item_icon(space, "context", tab)
                # Nexus's own colored icon; Blender's white one if Nexus doesn't have it.
                icon_row.template_icon(icon_value=icons.icon_id(icon) or icon, scale=size)
                tile.operator(
                    "nexus.properties_tab",
                    text=layout.enum_item_name(space, "context", tab),
                    depress=space.context == tab,
                ).tab = tab


class NEXUS_OT_properties_tabs(bpy.types.Operator):
    bl_idname = "nexus.properties_tabs"
    bl_label = "Tabs"
    bl_description = "Every tab of the Properties editor as a large icon"

    def execute(self, context):
        # Opened this way, without Keep Open, Blender closes the popover on a click,
        # so the chosen tab is in view at once.
        bpy.ops.wm.call_panel(name=NEXUS_PT_properties_tabs.bl_idname, keep_open=False)
        return {"FINISHED"}


class NEXUS_OT_properties_tab(bpy.types.Operator):
    bl_idname = "nexus.properties_tab"
    bl_label = "Show Tab"
    bl_description = "Show this tab in the Properties editor"
    bl_options = {"INTERNAL"}

    tab: bpy.props.StringProperty()

    def execute(self, context):
        try:
            context.space_data.context = self.tab
        except (TypeError, AttributeError):
            return {"CANCELLED"}
        return {"FINISHED"}


# ---- Header button --------------------------------------------------------
#
# Add-ons can only add to the start or the end of a header. To put the button
# right after the editor menu, Blender's own header drawing runs with a stand-in
# layout that adds the button as soon as the editor menu is drawn. If Blender
# ever draws its header without that menu, the button goes at the end instead.

def _draw_button(layout):
    layout.operator(NEXUS_OT_properties_tabs.bl_idname, text="", icon="IMGDISPLAY")


class _LayoutProxy:
    def __init__(self, layout):
        object.__setattr__(self, "_layout", layout)
        object.__setattr__(self, "drawn", False)

    def __getattr__(self, name):
        return getattr(self._layout, name)

    def __setattr__(self, name, value):
        setattr(self._layout, name, value)

    def template_header(self, *args, **kwargs):
        result = self._layout.template_header(*args, **kwargs)
        if not self.drawn:
            _draw_button(self._layout)
            object.__setattr__(self, "drawn", True)
        return result


class _HeaderProxy:
    def __init__(self, header, layout):
        self.__dict__["_header"] = header
        self.__dict__["layout"] = layout

    def __getattr__(self, name):
        return getattr(self._header, name)


def _wrap(original):
    def draw(self, context):
        if not settings.interface()["properties_button"]:
            return original(self, context)
        layout = _LayoutProxy(self.layout)
        original(_HeaderProxy(self, layout), context)
        if not layout.drawn:
            _draw_button(self.layout)
    draw.nexus_original = original
    return draw


def _hook_header():
    funcs = bpy.types.PROPERTIES_HT_header._dyn_ui_initialize()
    if funcs and not hasattr(funcs[0], "nexus_original"):
        funcs[0] = _wrap(funcs[0])


def _unhook_header():
    funcs = bpy.types.PROPERTIES_HT_header._dyn_ui_initialize()
    for index, func in enumerate(funcs):
        if hasattr(func, "nexus_original"):
            funcs[index] = func.nexus_original


classes = (NEXUS_PT_properties_tabs, NEXUS_OT_properties_tabs, NEXUS_OT_properties_tab)


def register():
    icons.register()
    for cls in classes:
        bpy.utils.register_class(cls)
    _hook_header()


def unregister():
    _unhook_header()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    icons.unregister()
