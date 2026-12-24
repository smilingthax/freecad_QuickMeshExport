"""Core logic for the Quick Mesh Export addon.

Converts the selected part to a mesh and saves it to a file, without adding
a mesh object to the document. Tessellation defaults live in the addon's
preferences tab and are seeded from the Mesh workbench "Create mesh from
shape" values on first run.
"""

import math
import os

import FreeCAD
import MeshPart

# Source used to seed the addon defaults on first run. Mirrors
# MeshPart/Tessellation.cpp: the task panel reads this group and falls back to
# the .ui defaults (0.1 mm surface deviation, 30 deg angular deviation).
MESHING_PREF_PATH = "User parameter:BaseApp/Preferences/Mod/Mesh/Meshing/Standard"
DEFAULT_LINEAR_DEFLECTION = 0.1
DEFAULT_ANGULAR_DEFLECTION = 30.0
DEFAULT_RELATIVE = False
DEFAULT_ASK_ON_BODY_MISMATCH = True

ADDON_PREF_PATH = "User parameter:BaseApp/Preferences/Mod/QuickMeshExport"

_ICON = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "resources",
    "icons",
    "QuickMeshExport.svg",
)

_INVALID_FILENAME_CHARS = '/\\:*?"<>|'


def seed_defaults_from_mesh():
    """Seed missing addon tessellation defaults from the Mesh workbench values."""
    addon = FreeCAD.ParamGet(ADDON_PREF_PATH)
    mesh = FreeCAD.ParamGet(MESHING_PREF_PATH)
    existing = set()
    for entry in addon.GetContents() or []:
        if len(entry) >= 2:
            existing.add(entry[1])
    if "LinearDeflection" not in existing:
        addon.SetFloat(
            "LinearDeflection",
            mesh.GetFloat("LinearDeflection", DEFAULT_LINEAR_DEFLECTION),
        )
    if "AngularDeflection" not in existing:
        addon.SetFloat(
            "AngularDeflection",
            mesh.GetFloat("AngularDeflection", DEFAULT_ANGULAR_DEFLECTION),
        )
    if "RelativeLinearDeflection" not in existing:
        addon.SetBool(
            "RelativeLinearDeflection",
            mesh.GetBool("RelativeLinearDeflection", DEFAULT_RELATIVE),
        )
    addon.RemBool("UseCustomDefaults")


def tessellation_settings():
    """Return (linear, angular_radians, relative) from the addon preferences."""
    addon = FreeCAD.ParamGet(ADDON_PREF_PATH)
    linear = addon.GetFloat("LinearDeflection", DEFAULT_LINEAR_DEFLECTION)
    angular_deg = addon.GetFloat("AngularDeflection", DEFAULT_ANGULAR_DEFLECTION)
    relative = addon.GetBool("RelativeLinearDeflection", DEFAULT_RELATIVE)
    if angular_deg <= 0:
        angular_deg = DEFAULT_ANGULAR_DEFLECTION
    return linear, math.radians(angular_deg), relative


def apply_face_colors():
    """Return whether 'Apply face colors to mesh' is enabled."""
    return FreeCAD.ParamGet(ADDON_PREF_PATH).GetBool("ApplyFaceColors", False)


def ask_on_body_mismatch():
    """Return whether to ask when a Body shows a non-tip feature."""
    addon = FreeCAD.ParamGet(ADDON_PREF_PATH)
    return addon.GetBool("AskOnBodyMismatch", DEFAULT_ASK_ON_BODY_MISMATCH)


def _face_colors(obj):
    """Return obj's per-face RGB colors, or [] when unavailable."""
    view = getattr(obj, "ViewObject", None)
    if view is None:
        return []
    diffuse = getattr(view, "DiffuseColor", None)
    if not diffuse:
        return []
    return [tuple(color[:3]) for color in diffuse]


def shape_of(obj):
    """Return the solid shape of obj, or None if obj has no usable shape."""
    if obj is None or obj.isDerivedFrom("Mesh::Feature"):
        return None
    shape = getattr(obj, "Shape", None)
    if shape is None or shape.isNull():
        return None
    return shape


def is_solid_feature(obj):
    """Return whether obj is a solid feature, like Body::isSolidFeature."""
    if not obj.isDerivedFrom("PartDesign::Feature"):
        return False
    if obj.isDerivedFrom("PartDesign::Transformed"):
        return len(getattr(obj, "Originals", [])) > 0
    return True


def body_mismatch_features(body):
    """Return visible solid features of body that are not its Tip."""
    tip = getattr(body, "Tip", None)
    if tip is None:
        return []
    return [
        obj
        for obj in body.Group
        if is_solid_feature(obj)
        and obj is not tip
        and getattr(obj, "Visibility", False)
    ]


def mesh_from_shape(shape, obj=None):
    """Tessellate shape with the addon preferences."""
    linear, angular, relative = tessellation_settings()
    params = {
        "Shape": shape,
        "LinearDeflection": linear,
        "AngularDeflection": angular,
        "Relative": relative,
    }
    if apply_face_colors():
        params["Segments"] = True
        colors = _face_colors(obj)
        if colors:
            params["GroupColors"] = colors
    return MeshPart.meshFromShape(**params)


def default_export_name(obj):
    """Return a safe default STL filename derived from the object's label."""
    label = obj.Label if obj is not None else "mesh"
    safe = "".join("_" if ch in _INVALID_FILENAME_CHARS else ch for ch in label)
    return (safe.strip() or "mesh") + ".stl"


def last_export_dir():
    """Return the last directory a mesh was saved to, or '' if none."""
    return FreeCAD.ParamGet(ADDON_PREF_PATH).GetString("LastDirectory", "")


def set_last_export_dir(path):
    """Remember the directory a mesh was saved to."""
    FreeCAD.ParamGet(ADDON_PREF_PATH).SetString("LastDirectory", path)


def _qt_widgets():
    """Return the QtWidgets module of the Qt binding FreeCAD is built with."""
    from PySide import QtWidgets

    return QtWidgets


def _main_window():
    import FreeCADGui

    return FreeCADGui.getMainWindow()


def choose_body_object(body):
    """Return the object to export for a PartDesign Body, None if cancelled."""
    if not ask_on_body_mismatch():
        return body
    others = body_mismatch_features(body)
    if not others:
        return body
    QtWidgets = _qt_widgets()
    items = ["Body up to Tip ({})".format(body.Tip.Label)]
    for obj in others:
        items.append("{} (visible, not Tip)".format(obj.Label))
    message = (
        "Body '{}' shows features that are not its Tip. What should be "
        "meshed?"
    ).format(body.Label)
    text, ok = QtWidgets.QInputDialog.getItem(
        _main_window(), "Quick Mesh Export", message, items, 0, False
    )
    if not ok:
        return None
    index = items.index(text)
    if index == 0:
        return body
    return others[index - 1]


def _ask_save_path(obj):
    """Show a save dialog and return the chosen path, or '' if cancelled."""
    QtWidgets = _qt_widgets()
    last_dir = last_export_dir()
    if not last_dir and FreeCAD.ActiveDocument and FreeCAD.ActiveDocument.FileName:
        last_dir = os.path.dirname(FreeCAD.ActiveDocument.FileName)
    if not last_dir or not os.path.isdir(last_dir):
        last_dir = os.path.expanduser("~")
    start = os.path.join(last_dir, default_export_name(obj))
    path, _ = QtWidgets.QFileDialog.getSaveFileName(
        _main_window(),
        "Save mesh as",
        start,
        "STL mesh (*.stl);;All files (*)",
    )
    if not path:
        return ""
    if not os.path.splitext(path)[1]:
        path += ".stl"
    return path


class QuickMeshExportCommand:
    """Convert the selected part to a mesh and save it to a file."""

    def GetResources(self):
        return {
            "Pixmap": _ICON,
            "MenuText": "Quick Mesh Export",
            "ToolTip": "Convert the selected part to a mesh and save it to a file",
        }

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        import FreeCADGui

        QtWidgets = _qt_widgets()
        selection = FreeCADGui.Selection.getSelection()
        candidates = [obj for obj in selection if shape_of(obj) is not None]
        if not candidates:
            QtWidgets.QMessageBox.warning(
                _main_window(),
                "Quick Mesh Export",
                "Select a part or body with a solid shape first.",
            )
            return

        obj = candidates[0]
        if obj.isDerivedFrom("PartDesign::Body"):
            obj = choose_body_object(obj)
            if obj is None:
                return
        if len(candidates) > 1:
            FreeCAD.Console.PrintWarning(
                "Quick Mesh Export: multiple shapes selected; exporting '{}'\n".format(
                    obj.Label
                )
            )

        path = _ask_save_path(obj)
        if not path:
            return

        try:
            mesh = mesh_from_shape(shape_of(obj), obj)
            mesh.write(path)
        except Exception as exc:
            QtWidgets.QMessageBox.critical(
                _main_window(),
                "Quick Mesh Export",
                "Export failed:\n{}".format(exc),
            )
            return

        set_last_export_dir(os.path.dirname(path))
        FreeCAD.Console.PrintMessage(
            "Quick Mesh Export: saved {}\n".format(path)
        )
