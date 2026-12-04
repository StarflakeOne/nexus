"""The Tabs button in the Properties editor: every tab as a large icon with its name."""

import bpy

from . import settings

COLUMNS = 4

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


class NEXUS_PT_properties_tabs(bpy.types.Panel):
    bl_idname = "NEXUS_PT_properties_tabs"
    bl_label = "Tabs"
    bl_space_type = "PROPERTIES"
    bl_region_type = "HEADER"
    bl_ui_units_x = 20

    def draw(self, context):
        layout = self.layout
        space = context.space_data
        size = settings.interface()["properties_icon_size"]
        first = True
        for group in _groups():
            # Tabs this object and scene have now: Blender names only those.
            tabs = [t for t in group if layout.enum_item_name(space, "context", t)]
            if not tabs:
                continue
            if not first:
                layout.separator(type="LINE")
            first = False
            grid = layout.grid_flow(row_major=True, columns=COLUMNS, even_columns=True, even_rows=True)
            for tab in tabs:
                tile = grid.column(align=True)
                icon_row = tile.row()
                icon_row.alignment = "CENTER"
                icon_row.template_icon(icon_value=layout.enum_item_icon(space, "context", tab), scale=size)
                tile.operator(
                    "nexus.properties_tab",
                    text=layout.enum_item_name(space, "context", tab),
                    depress=space.context == tab,
                ).tab = tab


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


def _draw_header_button(self, context):
    if settings.interface()["properties_button"]:
        self.layout.popover(NEXUS_PT_properties_tabs.bl_idname, text="Tabs", icon="PROPERTIES")


classes = (NEXUS_PT_properties_tabs, NEXUS_OT_properties_tab)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.PROPERTIES_HT_header.append(_draw_header_button)


def unregister():
    bpy.types.PROPERTIES_HT_header.remove(_draw_header_button)
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
