# -*- coding: utf-8 -*-
"""Check conveyor slopes in a BHS Revit model and export a CSV report.

Finds conveyor elements by a name keyword, calculates length and slope
for line-based families (or reads a slope/angle parameter for point-based
families), flags anything steeper than the allowed limit, and exports
the result to CSV.
"""
__title__ = "Check\nSlopes"
__author__ = "Bassel Mohamed"
__doc__ = "Check conveyor slopes against a max angle and export a CSV report."

import math

from pyrevit import revit, DB, forms, script

doc = revit.doc
output = script.get_output()

FT_TO_M = 0.3048

CATEGORIES = [
    DB.BuiltInCategory.OST_GenericModel,
    DB.BuiltInCategory.OST_MechanicalEquipment,
    DB.BuiltInCategory.OST_SpecialityEquipment,
]

# Parameter names to try for point-based conveyor families
ANGLE_PARAM_NAMES = ["Slope", "Angle", "Incline", "Incline Angle", "Conveyor Angle"]


def param_text(el, bip):
    p = el.get_Parameter(bip)
    if p and p.HasValue:
        return p.AsValueString() or p.AsString() or ""
    return ""


def family_and_type(el):
    fam = param_text(el, DB.BuiltInParameter.ELEM_FAMILY_PARAM)
    typ = param_text(el, DB.BuiltInParameter.ELEM_TYPE_PARAM)
    return fam, typ


def level_name(el):
    lvl_id = el.LevelId
    if lvl_id is None or lvl_id == DB.ElementId.InvalidElementId:
        name = param_text(el, DB.BuiltInParameter.FAMILY_LEVEL_PARAM)
        return name or "-"
    lvl = doc.GetElement(lvl_id)
    return lvl.Name if lvl else "-"


def angle_from_params(el):
    """Return slope in degrees from a named angle parameter, or None."""
    for name in ANGLE_PARAM_NAMES:
        p = el.LookupParameter(name)
        if p and p.HasValue and p.StorageType == DB.StorageType.Double:
            # Revit stores angles internally in radians
            return math.degrees(p.AsDouble())
    return None


def measure(el):
    """Return (length_m, start_z_m, end_z_m, slope_deg, source)."""
    loc = el.Location
    if isinstance(loc, DB.LocationCurve):
        crv = loc.Curve
        p0 = crv.GetEndPoint(0)
        p1 = crv.GetEndPoint(1)
        dx = p1.X - p0.X
        dy = p1.Y - p0.Y
        dz = p1.Z - p0.Z
        horiz = math.sqrt(dx * dx + dy * dy)
        if horiz < 1e-9:
            slope = 90.0 if abs(dz) > 1e-9 else 0.0
        else:
            slope = math.degrees(math.atan2(abs(dz), horiz))
        return (crv.Length * FT_TO_M, p0.Z * FT_TO_M, p1.Z * FT_TO_M,
                slope, "geometry")
    angle = angle_from_params(el)
    if angle is not None:
        return (None, None, None, abs(angle), "parameter")
    return (None, None, None, None, "not found")


def fmt(value, digits=2):
    if value is None:
        return "-"
    return ("{:." + str(digits) + "f}").format(value)


def csv_cell(value):
    text = u"{}".format(value)
    if any(c in text for c in [",", '"', "\n"]):
        text = u'"{}"'.format(text.replace('"', '""'))
    return text


def collect(keyword):
    key = keyword.lower()
    found = []
    for cat in CATEGORIES:
        elements = (DB.FilteredElementCollector(doc)
                    .OfCategory(cat)
                    .WhereElementIsNotElementType()
                    .ToElements())
        for el in elements:
            fam, typ = family_and_type(el)
            if key in fam.lower() or key in typ.lower():
                found.append(el)
    return found


def main():
    keyword = forms.ask_for_string(
        default="Conveyor",
        prompt="Keyword in family or type name:",
        title="BHS Conveyor Slope Check")
    if not keyword:
        script.exit()

    max_text = forms.ask_for_string(
        default="18",
        prompt="Max allowed slope (degrees):",
        title="BHS Conveyor Slope Check")
    if not max_text:
        script.exit()
    try:
        max_slope = float(max_text)
    except ValueError:
        forms.alert("Max slope must be a number.", exitscript=True)

    elements = collect(keyword)
    if not elements:
        forms.alert("No elements found with '{}' in the family or type name."
                    .format(keyword), exitscript=True)

    rows = []
    table = []
    over = 0
    missing = 0
    for el in elements:
        fam, typ = family_and_type(el)
        length, z0, z1, slope, source = measure(el)
        if slope is None:
            status = "NO SLOPE DATA"
            missing += 1
        elif slope > max_slope:
            status = "OVER LIMIT"
            over += 1
        else:
            status = "OK"
        el_id = el.Id.IntegerValue if hasattr(el.Id, "IntegerValue") else el.Id.Value
        rows.append([el_id, fam, typ, level_name(el), fmt(length),
                     fmt(z0), fmt(z1), fmt(slope, 1), source, status])
        table.append([output.linkify(el.Id), fam, typ, fmt(length),
                      fmt(slope, 1), status])

    output.print_md("## BHS Conveyor Slope Check")
    output.print_md("Keyword: **{}** | Max slope: **{} deg** | Checked: **{}** | "
                    "Over limit: **{}** | No slope data: **{}**"
                    .format(keyword, max_slope, len(rows), over, missing))
    output.print_table(
        table_data=table,
        columns=["Element", "Family", "Type", "Length (m)", "Slope (deg)", "Status"])

    path = forms.save_file(file_ext="csv", default_name="conveyor_slope_check")
    if path:
        header = ["ElementId", "Family", "Type", "Level", "Length_m",
                  "StartZ_m", "EndZ_m", "Slope_deg", "Source", "Status"]
        lines = [",".join(header)]
        for r in rows:
            lines.append(",".join(csv_cell(v) for v in r))
        with open(path, "w") as f:
            f.write("\n".join(lines).encode("utf-8") if str is bytes
                    else "\n".join(lines))
        output.print_md("Report saved to: `{}`".format(path))


main()
