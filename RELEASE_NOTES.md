# Release Notes

## 0.2.0

Favorites, a launcher, and a Tabs button for the Properties editor.

### Favorites
- A star in the add-on list makes an add-on a favorite.
- Favorites come first in the Add-ons menu and the launcher, marked with a star.

### Launcher
- **Ctrl Alt N** in the 3D Viewport opens a search field with every add-on in the Add-ons menu; **Enter** shows the chosen add-on's panels.
- **Search…** in the Add-ons menu opens it too.
- The shortcut can be changed under **Interface** in Add-on Nexus's preferences.

### Tabs in the Properties editor
- **Tabs Button in Properties** adds a **Tabs** button, an icon of four squares, to the Properties editor's header, right after the editor menu.
- It shows every tab the editor has at the moment as a large icon with its name, in the editor's own order and groups, and in the icon colors of your theme.
- A click shows the tab and closes the popover, so the tab is in view at once.
- The popover fits inside the Properties editor.
- **Icon Size** sets how large the icons are. Off until you turn it on.

### Manage
- **Manage…** opens the add-on list in a window of its own, so Blender's Add-ons page is never left filtered.
- The list scrolls.
- Add-on Nexus's preferences are split into **Interface** and **Add-ons**.

### Next
- Color groups, and changing several add-ons at once (0.3.0).

## 0.1.0

The first version: the Add-ons menu, add-on panels in a popover, and managing add-ons.

### Add-ons menu
- **Add-ons** in the top bar lists every enabled add-on with 3D Viewport sidebar panels, in alphabetical order.
- Choosing one shows its panels in a popover at the mouse, with sub-panels that open and close.
- The popover's sidebar button opens the sidebar on the add-on's tab.
- **Manage…** opens the add-on list.

### Manage
- Every installed add-on and extension in one list, with search and All, Enabled and Disabled.
- Enable and disable, open an add-on's preferences, and uninstall after confirming. Add-ons that come with Blender can't be uninstalled.
- **Sidebar** for each add-on: Custom tab, Hidden, Nexus tab or Own tab.
- **Hide All**, **All to Nexus Tab** and **Restore All**.

### Restoring
- Other add-ons' files are never changed; panels are moved and hidden in memory only.
- Disabling or uninstalling Add-on Nexus puts every panel back as its add-on made it.
- Placements are saved and used again when Add-on Nexus is enabled.
