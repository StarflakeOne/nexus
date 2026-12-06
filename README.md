# Add-on Nexus for Blender

Add-on Nexus is a Blender add-on for reaching every add-on from one place and keeping the 3D Viewport's sidebar clean. An **Add-ons** menu in the top bar lists the add-ons that have sidebar panels; choosing one shows its panels in a popover where you work, so they don't need a sidebar tab at all.

- **Needs:** Blender 5.2 LTS or later.
- **Platforms:** macOS, Windows and Linux.
- **Offline:** no internet connection, account or tracking.

## Installing

In Blender: **Edit › Preferences › Get Extensions**, the menu at the top right, **Install from Disk...**, and pick `AddonNexus-<version>.zip`.

## The Add-ons menu

The **Add-ons** menu is in the top bar, after **Help**, in every workspace.

- It lists every enabled add-on that has panels in the 3D Viewport's sidebar, in blocks, each in alphabetical order:
  - **Favorites**, marked with a star.
  - **Recently opened**, marked with a clock: the last five add-ons you opened that aren't favorites.
  - **Groups**, each a submenu with its color. A group's submenu also turns the whole group on or off.
  - The rest.
- Choosing an add-on shows its panels in a popover at the mouse, drawn for the 3D Viewport. Sub-panels open and close as in the sidebar. The popover closes when the mouse moves away from it.
- The sidebar button at the top of the popover opens the sidebar on the add-on's tab, for add-ons that aren't hidden.
- **Search…** opens the launcher.
- **Manage…** opens the add-on list in a window of its own.
- The menu's items are also found with **F3** search.

## The launcher

**Ctrl Alt N** in the 3D Viewport opens a search field with every add-on in the Add-ons menu: favorites first, then recently opened, then the rest. Type part of a name, pick an add-on with the arrow keys and press **Enter** to show its panels in the popover.

The shortcut can be changed in Add-on Nexus's preferences, under **Interface**.

## Manage

**Manage…** in the Add-ons menu opens a window with every installed add-on and extension. The same list is in Add-on Nexus's preferences, in **Edit › Preferences › Add-ons**, under **Add-ons**, next to **Interface** with the launcher shortcut.

- At the top, **Installed**, **Enabled**, **In the Sidebar** and **Hidden** count the add-ons.
- **Search**, **All**, **Enabled** or **Disabled**, and the group button narrow the list; the refresh button reads it again.
- The list has three sections, each in alphabetical order and with its count: **Favorites**, **In the Sidebar** for enabled add-ons with sidebar panels, and **Other Add-ons**, closed until you open it.
- An icon before each name tells what it is: the Blender logo for add-ons that come with Blender, a package for extensions and a plug for older add-ons.
- The star makes the add-on a favorite.
- The group button before **Sidebar** puts the add-on in a group.
- The checkbox enables or disables the add-on.
- **Sidebar** places an enabled add-on's sidebar panels:
  - **Custom tab**: in a tab with the name you give. Add-ons with the same name share the tab.
  - **Hidden**: the add-on stays enabled, but its panels are out of the sidebar. They're still in the popover.
  - **Nexus tab**: in the **Nexus** tab, together with other add-ons placed there.
  - **Own tab**: where the add-on put them.
- **Hide All**, **Nexus Tab** and **Restore All**, at the bottom, place every enabled add-on with sidebar panels at once.
- The arrow button next to the search turns on selecting: every row gets a select button, and the bottom row changes several add-ons at once. **All** and **None** select every add-on in the list or none; **Change** enables, disables or marks them as favorites; **Place** places their sidebar panels; **Group** puts them in a group.

### Updates

**Check for Updates**, at the bottom, asks every online extension repository for newer versions, as Blender's Get Extensions page does. It needs **Allow Online Access** in **Preferences › System**. When extensions have newer versions, a bar above the list says how many, with **Update All**.

### Shortcut Clashes

The **Shortcut Clashes** section lists shortcuts that an add-on and another add-on, or an add-on and Blender, put on the same keys in the same editor: the keys, the editor and who uses them. It's closed until you open it, with the count in its header.

### Groups

The **Groups** section lists your groups in alphabetical order.

- **New Group** makes a group; type its name in the list.
- The color button gives the group the next of Blender's eight collection colors.
- The checkbox turns the group on or off: it enables every add-on in it, or disables them all if any is enabled. Disabling an add-on clears the preferences Blender hasn't saved for it, as Blender's own checkbox does.
- The cross removes the group. Its add-ons stay installed, outside any group.
- The download button, shown when an extension has a newer version online, updates it.
- The question mark opens the add-on's documentation or website, for add-ons that give one.
- The gear button opens the add-on's own preferences.
- The trash button uninstalls the add-on and deletes its files, after asking. Add-ons that come with Blender can't be uninstalled and have no trash button.

## Backup

**Back Up…** at the bottom of the add-on list saves the add-ons you choose to one zip file. The file browser lists every add-on you installed yourself, all chosen at first, with **Select All** and **Select None**. Add-ons that come with Blender aren't listed: Blender brings them along.

For each add-on the backup keeps its files, whether it's enabled, its preferences, and its placement, favorite mark and group in Add-on Nexus.

**Restore…** reads a backup and lists what's in it, with each add-on's version and whether it's installed here. Choose what to restore and press **Restore**:

- Add-ons that aren't installed, or are installed in another version, are installed from the backup.
- Add-ons installed in the same version keep their files; only their settings are restored.
- Each add-on is enabled if it was, and gets its preferences, placement, favorite mark and group back. Groups that don't exist are made.
- A summary shows what was installed, what only had its settings restored and what couldn't be restored.

## Restoring

Add-on Nexus never changes other add-ons' files. Panels are moved and hidden in memory only, while Blender runs.

- Disabling or uninstalling Add-on Nexus puts every panel back where its add-on put it.
- If Blender quits or crashes, nothing is left behind: the next time, every add-on starts as it was made.
- The placements, favorites, recently opened add-ons and groups are kept in Add-on Nexus's own settings file and are used again when it's enabled.
- Add-ons enabled or disabled anywhere, also in Blender's own preferences, are followed within a couple of seconds.
