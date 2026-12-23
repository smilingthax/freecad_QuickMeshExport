"""FreeCAD GUI bootstrap for the Quick Mesh Export addon."""

import os

import FreeCAD
import FreeCADGui

from . import quick_mesh_export

Gui = FreeCADGui

_ADDON_DIR = os.path.dirname(os.path.abspath(__file__))
_ICON_DIR = os.path.join(_ADDON_DIR, "resources", "icons")
_PREFS_UI = os.path.join(
    _ADDON_DIR, "resources", "panels", "QuickMeshExportPrefs.ui"
)
COMMAND_ID = "QuickMeshExport"
TOOLBAR_NAME = "Quick Mesh Export"


class QuickMeshExportToolbarManipulator:
    """Add the Quick Mesh Export toolbar to every workbench."""

    def modifyToolBars(self):
        wb = Gui.activeWorkbench()
        if wb is None or type(wb).__name__ == "NoneWorkbench":
            return []
        return [
            {"append": TOOLBAR_NAME, "toolBar": ""},
            {"append": COMMAND_ID, "toolBar": TOOLBAR_NAME},
        ]


def _register():
    if os.path.isdir(_ICON_DIR):
        try:
            Gui.addIconPath(_ICON_DIR.replace("\\", "/"))
        except Exception:
            pass

    try:
        quick_mesh_export.seed_defaults_from_mesh()
    except Exception:
        pass

    if COMMAND_ID not in Gui.listCommands():
        Gui.addCommand(COMMAND_ID, quick_mesh_export.QuickMeshExportCommand())
    if not getattr(FreeCAD, "QuickMeshExportManipulatorAdded", False):
        FreeCAD.QuickMeshExportManipulatorAdded = True
        Gui.addWorkbenchManipulator(QuickMeshExportToolbarManipulator())

    if os.path.isfile(_PREFS_UI) and not getattr(
        FreeCAD, "QuickMeshExportPrefsAdded", False
    ):
        try:
            Gui.addPreferencePage(_PREFS_UI, "Quick Mesh Export")
            FreeCAD.QuickMeshExportPrefsAdded = True
        except Exception:
            pass


_register()
