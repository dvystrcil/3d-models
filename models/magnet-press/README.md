# Magnet press for 6x3 mm magnets

> **Test-printed on 2026-12-25.** It pressed three magnets into a test piece, without glue. All three stayed in, show the same pole, and
> sit flush. Not tried yet: a real dock, and long use.

A hand press and an anvil that push 6x3 mm magnets into a printed part, all with the same pole facing the same way.

![The press over a tool dock that lies on the anvil](in-use.jpg)

**Licence:** [CC BY-NC 4.0](LICENSE). My own design.

## How it works

- The part lies on the **anvil**, with the hole over it. The anvil is on the side where the magnet stops.
- Two magnets inside the anvil pull a loose magnet into the hole. The wrong way round, they push it back out.
- The **press** is plain plastic. It pushes the magnet down to its stop, and no magnet can stick to it.
- When you lift the part off, the anvil pulls the magnet towards its stop, not out of the hole.

![Cut open: the press, the pressed magnet, and the anvil's two magnets held by the plug](section.jpg)

## Parts list

| Part | How many |
|---|---|
| Anvil, printed | 1 |
| Plug, printed | 1 |
| Press, printed | 1 |
| 6x3 mm N52 magnet, for the anvil | 2 |
| Any M3 screw, only to pull the plug out | 1 |

![The anvil, the plug and the press as they are printed](parts.jpg)

## Put it together

CAUTION: Magnets this strong snap together and can chip. Keep them away from children.

1. Let the two magnets for the anvil snap together into one stack.
2. Put a paint dot on the end of the stack that will face up.
3. Put paint of the same colour in the small dimple on the anvil's foot.
4. Turn the anvil over, and drop the stack into the bore with the painted end first.
5. Push the plug in until it is just inside the foot.

To take the magnets out, turn an M3 screw a few turns into the plug and pull. For the other pole, print a second anvil and turn its
stack round.

## Use it

1. Slide one magnet off your supply. Keep the supply well away from the anvil.
2. Lay the part on the anvil. The key must drop into the keyslot, and the part must lie flat.
3. Hold the magnet flat over the hole, and let go. The right way round, it is pulled in.
4. If it springs back or stands up, turn it over.
5. Push it down with the press until it stops.
6. Lift the part straight off the anvil.
7. Hold one spare magnet to each pressed magnet. It must pull the same way on all of them.

CAUTION: The anvil only warns you. A hand is stronger than the magnets, and can push one in the wrong way round.

## What it fits

The key is made for the keyslots of my VT350 tool docks. On a part without a keyslot, leave out the two `Key` features.

| What | Size |
|---|---|
| Hole the press goes into | 6.6 mm wide or more, and the last 3 mm at least 5.6 |
| Depth to a seated magnet's back | up to 9.0 mm (8.6 in the docks) |
| Keyslot | 2.0 deep, 4.5 wide, with a 7.3 round whose centre is 6.0 from the magnet |
| Room round the hole, on the anvil's side | 13 mm from its centre, for things that stand up to 15 mm past the pad |

Calculated, not measured: the anvil pulls a loose magnet with about 18 g at the top of an 11.6 mm deep hole, and 350 g at its stop.

## Files

| File | What |
|---|---|
| `magnet_anvil.FCStd`, `magnet_plug.FCStd`, `magnet_press.FCStd` | The parts as FreeCAD histories: a `Params` sheet, constrained sketches and features. No print preparation yet |
| [`magnet_anvil.print.json`](magnet_anvil.print.json) | The start of the anvil's About Your Part file for [Print Preflight](https://github.com/dvystrcil/fc-print-preflight). It holds one exception: the magnet bore keeps its flat floor |
| `magnet_assembly.FCStd` | The parts in use, and beside that taken apart. It links to the three part files: keep all four in one folder |
| [`magnet_press_fc.py`](magnet_press_fc.py) | Builds the parts and checks them on the dock's holes |
| [`magnet_assembly_fc.py`](magnet_assembly_fc.py) | Builds the assembly |

## Build it

Needs FreeCAD 26.3 and a checkout of [Print Preflight](https://github.com/dvystrcil/fc-print-preflight) 0.8.0 or newer
at `~/Code/fc-print-preflight` (or set `PRINT_PREFLIGHT` to it). Output goes to `~/Documents/magnet-press` (`PRESS_OUT` changes it).

```sh
freecadcmd $PWD/magnet_press_fc.py
freecad $PWD/magnet_assembly_fc.py
```

To check files you edited by hand, set `PRESS_FROM=<their folder>`. To try the tool on the real docks, set `PRESS_DOCKS=<folder>`.

## Printing

- Every part stands as it is drawn. No supports. The anvil has the key on top, and the press has its tip on top.
- Give the press 6 walls, so that its thin tip is solid.
- About 70 minutes and 22 g for all three (Orca, Neptune profile, 2026-12-25).
- Pressing squeezes the layers together. Pushed sideways, the tip bends across them: by hand calculation about 9 MPa at 20 N.
  No FEM, and not tested to its limit.
