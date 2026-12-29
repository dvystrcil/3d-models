# Christmas tree holder

My redesign of an injection-moulded part that broke: a tapered I-beam arm, 185 mm long and 14 mm wide, 60 mm tall at
the wall end, with a T-tongue at the wall end and a foot under the tip. The printed ones fit.

**Licence:** [CC BY-NC 4.0](LICENSE). It is my own design: made to replace a broken part, not a remix of anyone's
model.

## Files

| File | What |
|---|---|
| [`christmas_tree_holder.FCStd`](christmas_tree_holder.FCStd) | **The source.** A FreeCAD history: a `Params` sheet, 10 fully constrained sketches, PartDesign pads and pockets. Edit it in FreeCAD. |
| [`holder_rebuild_fc.py`](holder_rebuild_fc.py) | Re-checks an edited file (every sketch constrained, every feature recomputes, one valid solid), then writes the STEP, the STL and the print-ready STL. Without `HOLDER_FROM` it builds the original history from scratch. |

The script needs FreeCAD 26.3 and [Print Preflight](https://github.com/dvystrcil/fc-print-preflight) 0.8.0 or newer.
Set `PRINT_PREFLIGHT` if its checkout isn't at `~/Code/fc-print-preflight`. The slice check at the end is vt350's, at `~/Code/vt350`.

```sh
HOLDER_FROM=$PWD/christmas_tree_holder.FCStd freecadcmd $PWD/holder_rebuild_fc.py
```

Output goes to `~/Documents/christmas-tree-holder/` (`HOLDER_OUT` to change it), never into git. It ends
`holder-rebuild: OK`, or it writes nothing and says which check failed.

## Printing

- **Orientation:** on its sloped top face (the largest flat face that faces up in the model), with a little support.
- **Elephant's foot:** the print STL gets a 0.5 mm chamfer on the four bed edges (51 mm³). There are no top chamfers.
  The chamfer is baked onto the print copy only, so the history stays editable.
- **Slice (Orca, Neptune profile, 2026-12-15):** 58 min, 36.9 g, 0.88 cm³ of support, longest bridge 3.7 mm.
