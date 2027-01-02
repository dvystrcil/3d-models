# Wire restraint for a round NEMA14 pancake stepper

> **Draft: not test-printed.** Test a printed part on your motor before you cut any wire.

The wires of these 36 mm extruder motors (Moons CSE14HRA1L410A and similar) break where they enter the motor, because the
cable keeps moving them. This part holds the motor's own JST XH plug still. A flexible cable plugs into it, and only that cable moves.

![On the motor, with the new cable plugged in](in-place.jpg)

**See it in 3D:** [fc-gallery](https://fc-gallery.sirddail.net/#/m/nema14-wire-restraint/1), with a parts list and an explode slider.

**Licence:** [CC BY-NC 4.0](LICENSE). My own design.

## How it works

- A 3 mm band sits behind the motor's two ears, on the motor's own two screws. They must be 3 mm longer.
- The wires fold over once in a box, and end in a short XH plug (XHP-4).
- The plug's collar slides into a slot from the motor's side. A lip keeps it from pulling out, and the motor closes the way back.

![Cut open: the wire leaves the motor, folds over once and enters the plug](section.jpg)

## Measure first

| What | The model expects | Where that comes from |
|---|---|---|
| Screw to screw | 43.84 mm | LDO's drawing of the 36STH20-1004AHG, the same mounting |
| Body | 36.5 mm across; the bore is 37.2 | LDO's drawing. A shop lists the Moons as 36 |
| Plug's collar | 12.3 x 5.7 mm | JST's XH data sheet; copies vary |
| Collar thickness, plug body width | 0.8 mm, 10.7 mm | scaled off JST's drawing |
| Ears' rear face to the wires | about 11 mm | **estimated from a photo** |

Not confirmed: that the Moons motor comes with an XH plug, that its screws go in from the rear, and that your extruder leaves
room for the box, which reaches 28 mm from the motor's centre. The mating half with pins isn't a JST part, and its size varies.

## Files

| File | What |
|---|---|
| [`nema14_restraint.FCStd`](nema14_restraint.FCStd) | The part as a FreeCAD history: a `Params` sheet, constrained sketches, pads and pockets |
| [`nema14_restraint.print.json`](nema14_restraint.print.json) | This file contains parameters read by **Print check** in the [Print Preflight](https://github.com/dvystrcil/fc-print-preflight) workbench for FreeCAD, or by its script `printcheck.sh`. It describes the print orientation and how loads are applied, to check that no load pulls the layers apart |
| [`nema14_restraint_fc.py`](nema14_restraint_fc.py) | Builds the part, and checks that it holds the plug and clears the motor, wires and cable |
| [`nema14_assembly_fc.py`](nema14_assembly_fc.py) | Makes the file in the gallery: the part on a stand-in motor |

## Build it

Needs FreeCAD 26.3 with the Fasteners workbench, and a checkout of [Print Preflight](https://github.com/dvystrcil/fc-print-preflight) 0.8.0 or newer
at `~/Code/fc-print-preflight` (or set `PRINT_PREFLIGHT` to it). Output goes to `~/Documents/nema14-wire-restraint` (`RESTRAINT_OUT` changes it).

```sh
freecadcmd $PWD/nema14_restraint_fc.py
export PRINT_PROFILE=~/Code/vt350/cad/data/print-profile.json   # your printer's numbers; `partchain.sh` says how to make the file
~/Code/fc-print-preflight/partchain.sh ~/Documents/nema14-wire-restraint/nema14_restraint.FCStd   # chamfers, checks, STL
freecad $PWD/nema14_assembly_fc.py
```

To check a file you edited by hand, set `RESTRAINT_FROM=<edited .FCStd>` for the first command. The motor and plug it is checked
against stay as drawn in the script.

## Printing

- Flat, as the STL lies. No supports. About 7 minutes and 2 g (Orca, Neptune profile, 2026-12-24).
- ABS, ASA or PET-GF: the motor gets hot, and PLA would soften.
- By hand calculation, an assumed 20 N pull on the cable gives about 24 MPa in the band, along the layers. No FEM, no test yet.
