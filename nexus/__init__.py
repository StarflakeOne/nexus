"""Add-on Nexus: reach every add-on from the top bar and keep the 3D Viewport sidebar clean."""

from . import ui


def register():
    ui.register()


def unregister():
    ui.unregister()
