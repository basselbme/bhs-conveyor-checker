# BHS Conveyor Checker (pyRevit)

A small pyRevit extension for baggage handling system (BHS) models in Revit.
It checks conveyor slopes against a max angle and exports a CSV report, so you
can find steep or wrong conveyors before coordination instead of checking them one by one.

## What it does

- Finds conveyor elements by a keyword in the family or type name (default: `Conveyor`)
- Looks in Generic Models, Mechanical Equipment and Specialty Equipment
- Line-based families: calculates length, start/end elevation and slope from the geometry
- Point-based families: reads the slope from a parameter named `Slope`, `Angle`, `Incline`, `Incline Angle` or `Conveyor Angle`
- Flags every conveyor over the max slope (default 18°)
- Shows the results in the pyRevit output window with clickable element IDs
- Exports a CSV report

## Install

1. Install [pyRevit](https://github.com/pyrevitlabs/pyRevit)
2. Download or clone this repo
3. pyRevit tab → Settings → Custom Extension Directories → add the folder that contains `BHSTools.extension`
4. Reload pyRevit. A new **BHS** tab will show up

## Use

1. Open your BHS model
2. BHS tab → Conveyors → **Check Slopes**
3. Enter the keyword and max slope
4. Review the table, then save the CSV

## Notes

- Angle parameters are read in Revit internal units (radians) and converted to degrees.
- If your family uses a different parameter name, add it to `ANGLE_PARAM_NAMES` in `script.py`.
- Conveyor families are built very differently between companies. Please open an issue if yours behave differently.

## Roadmap

- Clearance check between conveyors and structure
- Check conveyor connections (gaps between end points)
- Export to Excel with colors

## License

MIT
