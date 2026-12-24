# Quick Mesh Export

A small FreeCAD addon that turns the selected part into a mesh and saves it
with a single save dialog — no need to switch to the Mesh workbench or clean
up mesh objects afterwards.

## Install

### With the Addon Manager (recommended)

1. Open Edit -> Preferences -> Addon Manager -> Custom repositories.
2. Click "+" and enter the URL of this repository.
3. Open Tools -> Addon Manager, find **Quick Mesh Export** and install it.
   Restart FreeCAD when prompted.

Installed this way, the addon also shows up in the Addon Manager for updates.

### Manually

Copy the addon folder (this repository) into your FreeCAD `Mod` directory and
restart:

- macOS: `~/Library/Application Support/FreeCAD/Mod/`
- Linux: `~/.local/share/FreeCAD/Mod/` (older: `~/.FreeCAD/Mod/`)
- Windows: `%APPDATA%\FreeCAD\Mod\`

## Use

1. Select a part or PartDesign body.
2. Click **Quick Mesh Export** in the toolbar (available in every workbench).
3. Pick a save destination in the dialog; the default name is `<label>.stl`.

If a visible feature is after the body's Tip, a dialog asks whether to mesh
the body up to its Tip or that feature.
Mesh quality and face colors can be adjusted in Edit -> Preferences -> Quick
Mesh Export. There you can also disable the question above.
Optionally bind a keyboard shortcut via Tools -> Customize -> Keyboard.

## License

Released into the public domain under the Unlicense (see LICENSE).

The code was generated using AI (DeepSeek V4.1 Flash, ...) by Tobias Hoffmann.

