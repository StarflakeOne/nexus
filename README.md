# Add-on Nexus for Blender

Add-on Nexus is a Blender add-on for reaching every add-on from one place and keeping the 3D Viewport's sidebar clean. An **Add-ons** menu in the top bar lists the add-ons that have sidebar panels; choosing one shows its panels in a popover where you work, so they don't need a sidebar tab at all.

- **Needs:** Blender 5.2 LTS or later.
- **Platforms:** macOS, Windows and Linux.
- **Offline:** no internet connection, account or tracking.

## Installing

In Blender: **Edit › Preferences › Get Extensions**, the menu at the top right, **Install from Disk...**, and pick `AddonNexus-<version>.zip`.

## The Add-ons menu

The **Add-ons** menu is in the top bar, after **Help**, in every workspace.

- It lists every enabled add-on that has panels in the 3D Viewport's sidebar: favorites first, marked with a star, then the rest, each in alphabetical order.
- Choosing an add-on shows its panels in a popover at the mouse, drawn for the 3D Viewport. Sub-panels open and close as in the sidebar. The popover closes when the mouse moves away from it.
- The sidebar button at the top of the popover opens the sidebar on the add-on's tab, for add-ons that aren't hidden.
- **Search…** opens the launcher.
- **Manage…** opens the add-on list in a window of its own.
- The menu's items are also found with **F3** search.

## The launcher

**Ctrl Alt N** in the 3D Viewport opens a search field with every add-on in the Add-ons menu, favorites first. Type part of a name, pick an add-on with the arrow keys and press **Enter** to show its panels in the popover.

The shortcut can be changed in Add-on Nexus's preferences, under **Interface**.

## Tabs in the Properties editor

With **Tabs Button in Properties** on, the Properties editor's header gets a **Tabs** button, an icon of four squares, right after the editor menu. It opens every tab the editor has at the moment as a large icon with its name, in the order and groups of the editor's own tab column, and in the icon colors of your theme. A click shows that tab and closes the popover, so the tab is in view at once. The popover fits inside the Properties editor.

**Icon Size** sets how large the icons are. The button is off until you turn it on.

## Manage

**Manage…** in the Add-ons menu opens a window with every installed add-on and extension in alphabetical order. The same list is in Add-on Nexus's preferences, in **Edit › Preferences › Add-ons**, under **Add-ons**, next to **Interface** with the Properties Tabs button and the launcher shortcut.

- **Search** and **All**, **Enabled** or **Disabled** narrow the list; the refresh button reads it again. The list scrolls.
- The star makes the add-on a favorite.
- The checkbox enables or disables the add-on.
- **Sidebar** places an enabled add-on's sidebar panels:
  - **Custom tab**: in a tab with the name you give. Add-ons with the same name share the tab.
  - **Hidden**: the add-on stays enabled, but its panels are out of the sidebar. They're still in the popover.
  - **Nexus tab**: in the **Nexus** tab, together with other add-ons placed there.
  - **Own tab**: where the add-on put them.
- **Hide All**, **All to Nexus Tab** and **Restore All** place every enabled add-on with sidebar panels at once.
- The gear button opens the add-on's own preferences.
- The trash button uninstalls the add-on and deletes its files, after asking. Add-ons that come with Blender show a lock instead and can't be uninstalled.

## Restoring

Add-on Nexus never changes other add-ons' files. Panels are moved and hidden in memory only, while Blender runs.

- Disabling or uninstalling Add-on Nexus puts every panel back where its add-on put it.
- If Blender quits or crashes, nothing is left behind: the next time, every add-on starts as it was made.
- The placements, favorites and Interface settings you chose are kept in Add-on Nexus's own settings file and are used again when it's enabled.
- Add-ons enabled or disabled anywhere, also in Blender's own preferences, are followed within a couple of seconds.

## Building the icons

The Tabs button's icons are kept in `nexus/icons.npz`, made from Blender's own icon files. To make it again, for example for icons a new Blender version changed:

```sh
python3 tools/build_icons.py <path to the Blender source>
```

It needs `numpy`, `cairosvg` and `Pillow`.
