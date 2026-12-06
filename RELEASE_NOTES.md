# Release Notes

## 0.4.0

Extension updates, shortcut clashes and documentation links.

### Updates
- **Check for Updates** asks every online extension repository for newer versions.
- A bar above the list counts the updates, with **Update All**.
- A download button on an extension's row updates just that one.

### Shortcut clashes
- A **Shortcut Clashes** section lists keys that an add-on shares with another add-on or with Blender in the same editor.

### Documentation
- A question mark on each row opens the add-on's documentation or website, for add-ons that give one.

## 0.3.0

Backup and restore, groups, recently opened add-ons, and changing several add-ons at once.

### Backup and restore
- **Back Up…** saves the add-ons you choose to one zip file: their files, whether they're enabled, their preferences, and their placement, favorite mark and group in Add-on Nexus.
- **Restore…** lists what a backup holds, with each add-on's version and whether it's installed; choose what to restore.
- Missing add-ons and other versions are installed from the backup; add-ons in the same version only get their settings back.
- A summary shows what was installed, what only had its settings restored and what couldn't be restored.

### Groups
- Groups with a name and one of Blender's eight collection colors, in a **Groups** section of the add-on list.
- A group button on each row puts the add-on in a group; a group button by the search shows one group only.
- Each group is a submenu of the Add-ons menu.
- One click turns a whole group on or off, in the list or in its submenu.

### Recently opened
- The last five add-ons you opened, marked with a clock, come after the favorites in the Add-ons menu and the launcher.

### Changing several at once
- The arrow button by the search turns on selecting, with **All** and **None**.
- **Change** enables, disables or marks the selected add-ons as favorites; **Place** places their sidebar panels; **Group** puts them in a group.

## 0.2.0

Favorites, a launcher, and the add-on list in a window of its own.

### Favorites
- A star in the add-on list makes an add-on a favorite.
- Favorites come first in the Add-ons menu and the launcher, marked with a star.

### Launcher
- **Ctrl Alt N** in the 3D Viewport opens a search field with every add-on in the Add-ons menu; **Enter** shows the chosen add-on's panels.
- **Search…** in the Add-ons menu opens it too.
- The shortcut can be changed under **Interface** in Add-on Nexus's preferences.

### Manage
- **Manage…** opens the add-on list in a window of its own, so Blender's Add-ons page is never left filtered.
- Counts at the top: Installed, Enabled, In the Sidebar and Hidden.
- The list is split into **Favorites**, **In the Sidebar** and **Other Add-ons**, the last one closed until you open it.
- An icon tells add-ons that come with Blender, extensions and older add-ons apart.
- Add-ons without sidebar panels no longer show "No sidebar panels", and Blender's own add-ons no longer show a lock.
- Placements in the list have icons; **All to Nexus Tab** is now **Nexus Tab**, and the three buttons are at the bottom.
- Add-on Nexus's preferences are split into **Interface** and **Add-ons**.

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
