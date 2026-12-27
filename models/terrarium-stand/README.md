# Hanging stand for a glass teardrop terrarium

> **Draft: not test-printed.**

A hoop in the shape of the glass, a double teardrop, with a hook, on a round base that is also a drip tray. The glass hangs in the middle of the base, so its weight
can't tip the stand. 258 mm high, 150 mm across. **Licence:** [CC BY-NC 4.0](LICENSE). My own design.

## Measure first

| What | The model expects | Where that comes from |
|---|---|---|
| Glass, width | 81 mm; the hoop is 122 inside | a photo on a cutting mat |
| Glass, height with its ring | 170 mm | a second photo, with the lower tip in view |
| Glass, depth and weight | as deep as wide, 0.5 kg | **assumed** |
| Cord | up to 4 mm thick | **assumed** |

## Parts

- Hoop and base, printed (PETG): about 122 g together.
- 2 M3x16 button-head screws (ISO 7380) and 2 M3 nuts (ISO 4032), stainless for a bathroom.
- The glass's own cord, tied in a loop about 68 mm round, plus the knot.

## Printing

The hoop is 250 mm long and fits a 235 mm bed only **diagonally**: print `terrarium_stand-Hoop-diagonal.stl`, which is already turned.
Both parts as their STL lies, 0.2 mm layers, automatic supports **off**. About 53 minutes for the hoop and 55 for the base (Orca,
Neptune profile, 2026-12-26).

## Assembly

1. Push a nut into each pocket in the back of the hoop's foot.
2. Put the foot into the slot in the base.
3. Put the screws in from below, and tighten them.
4. Tie the cord in a loop through the glass's ring.
5. Hang the loop on the hook.

The nuts can't fall out once the foot is in the slot.

## Build it

Needs FreeCAD 26.3 and a checkout of [vt350](https://github.com/dvystrcil/vt350) at `~/Code/vt350` (or set `PLATFORM_FREECAD` to
its `platform/freecad`). Output goes to `~/Documents/terrarium-stand` (`STAND_OUT` changes it).

```sh
freecadcmd $PWD/terrarium_stand_fc.py
~/Code/vt350/platform/chain/partchain.sh ~/Documents/terrarium-stand/terrarium_stand.FCStd --out ~/Documents/terrarium-stand/print
cd ~/Documents/terrarium-stand/print && python3 $OLDPWD/turn_hoop.py terrarium_stand-Hoop.stl terrarium_stand-Hoop-diagonal.stl
```

The `.FCStd` is an editable history with a `Params` sheet. To check a file you edited by hand, set `STAND_FROM=<edited .FCStd>`.
The `.print.json` files say how each part is printed and what pulls on it.

No FEM: the stand tips before anything loads it hard. By hand calculation the hook carries about 1.7 MPa at 1.5 kg, along the layers.
