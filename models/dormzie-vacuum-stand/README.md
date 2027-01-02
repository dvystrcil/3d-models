# Desk stand for a Dormzie VC029 hand vacuum

> **The stand is printed (2026-12-26) and fits the vacuum.** The tools sit a little loose, about 1.5 mm all round.
> **The hose post is printed too, and works.** Its post is 24 mm, for a hose about 25 mm inside. If yours may differ, print its fit test first.

The vacuum stands nose down in a cup, with sockets for the brush, the wide head and the crevice tool. An add-on post holds the flexible hose.

![In use, with simple stand-ins for the vacuum and its tools](in-use.jpg)
![The stand](stand.jpg)
![The cable hook at the rear](cable-hook.jpg)
![The hose post on the right socket](hose-post.jpg)

**Licence:** [CC BY-NC 4.0](LICENSE). My own design.

- The body's round shoulder rests on a 45° seat, which centres it. The nozzle hangs free.
- The front of the cup is open for the dust cup's latch.
- The charging port is on the tip of the handle, so it charges in the stand. Bring the cable down behind the stand and push it
  sideways into the hook on the base. A snag then pulls on the base, not on the top of the handle. Leave slack above the hook.
- The hose post is a separate print. Its ring drops over the right tool socket, and a saddle against the cup stops it turning. The
  socket still takes its tool. The hose (25 mm inside, 305 mm long) slides down over the post.

## Files

| File | What |
|---|---|
| [`vacuum_stand.FCStd`](vacuum_stand.FCStd) | The part as a FreeCAD history: a `Params` sheet, constrained sketches, pads and pockets |
| [`vacuum_stand.print.json`](vacuum_stand.print.json) | The About Your Part file: which side goes on the bed, what pulls on the part, what goes in it |
| [`vacuum_stand_fc.py`](vacuum_stand_fc.py) | Builds the part, checks it against a stand-in vacuum, and writes the fit test |
| [`hose_post.FCStd`](hose_post.FCStd), [`hose_post.print.json`](hose_post.print.json) | The hose post: its FreeCAD history and its About Your Part file |
| [`hose_post_fc.py`](hose_post_fc.py) | Builds the hose post, checks it on the print-ready stand, and writes its fit test |
| [`vacuum_stand_assembly_fc.py`](vacuum_stand_assembly_fc.py) | Both parts with their stand-ins and explode directions, for fc-viewer |

## Build and print

Needs FreeCAD 26.3 and a checkout of [Print Preflight](https://github.com/dvystrcil/fc-print-preflight) 0.8.0 or newer
at `~/Code/fc-print-preflight`.

```sh
freecadcmd $PWD/vacuum_stand_fc.py
export PRINT_PROFILE=~/Code/vt350/cad/data/print-profile.json   # your printer's numbers; `partchain.sh` says how to make the file
~/Code/fc-print-preflight/partchain.sh ~/Documents/dormzie-vacuum-stand/vacuum_stand.FCStd   # chamfers, checks, STL
freecadcmd $PWD/hose_post_fc.py                      # after the stand: it is checked on the stand's STEP
HOSE_PROVE=1 freecadcmd $PWD/hose_post_fc.py         # breaks the post in nine ways; every check must notice
~/Code/fc-print-preflight/partchain.sh ~/Documents/dormzie-vacuum-stand/hose_post.FCStd
xvfb-run -a <FreeCAD> $PWD/vacuum_stand_assembly_fc.py   # the viewer's file; needs FreeCAD's window for the colours
```

- Print it standing on its base, without supports. Orca, Neptune profile: 2 h 53 min and 197 g. The fit test: 21 min and 21 g.
- The hose post stands on its ring, without supports: 1 h 43 min and 53 g. Its fit test: 25 min and 23 g.
- No FEM. The post: a knock on the hose puts about 4 MPa on a 24 mm round root, by hand calculation. The stand: the weight presses the layers together, and a knock tips the stand before it strains the wide cup.
