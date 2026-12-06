"""Add-on Nexus: reach every add-on from the top bar and keep the 3D Viewport sidebar clean."""

from . import manage, ui


def register():
    ui.register()
    manage.register()


def unregister():
    manage.unregister()
    ui.unregister()
