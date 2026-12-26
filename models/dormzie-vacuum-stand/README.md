# Desk stand for a Dormzie VC029 hand vacuum

> **Draft: not test-printed.** The vacuum's sizes were scaled off photos. Print the fit test first.

The vacuum stands nose down in a cup, with sockets for the brush, the wide head and the crevice tool.

![In use, with simple stand-ins for the vacuum and its tools](in-use.jpg)
![The stand](stand.jpg)

**Licence:** [CC BY-NC 4.0](LICENSE). My own design.

- The body's round shoulder rests on a 45° seat, which centres it. The nozzle hangs free.
- The front of the cup is open for the dust cup's latch.

## Files

| File | What |
|---|---|
| [`vacuum_stand.FCStd`](vacuum_stand.FCStd) | The part as a FreeCAD history: a `Params` sheet, constrained sketches, pads and pockets |
| [`vacuum_stand.print.json`](vacuum_stand.print.json) | The About Your Part file: which side goes on the bed, what pulls on the part, what goes in it |
| [`vacuum_stand_fc.py`](vacuum_stand_fc.py) | Builds the part, checks it against a stand-in vacuum, and writes the fit test |

## Build and print

Needs FreeCAD 26.3 and a checkout of [vt350](https://github.com/dvystrcil/vt350) at `~/Code/vt350`.

```sh
freecadcmd $PWD/vacuum_stand_fc.py
~/Code/vt350/platform/chain/partchain.sh ~/Documents/dormzie-vacuum-stand/vacuum_stand.FCStd   # chamfers, checks, STL
```

- Print it standing on its base, without supports. Orca, Neptune profile: 2 h 49 min and 195 g. The fit test: 20 min and 20 g.
- No FEM: the weight presses the layers together, and a knock tips the stand before it strains the wide cup.
