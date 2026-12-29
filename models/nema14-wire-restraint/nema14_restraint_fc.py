# Wire restraint for a round 36 mm NEMA14 pancake stepper (Moons CSE14HRA1L410A family). Licence: CC BY-NC 4.0.
# It sits behind the motor's two ears on the motor's own two screws, follows the body round to the wires, folds them over once and
# holds the motor's JST XH plug (XHP-4), so that the moving cable can never bend the wires where they enter the motor.
#
# Frame: Z = motor axis, towards its rear; Z 0 = rear face of the mounting flange = print bed; the wires leave at -Y.
# Where the numbers come from:
#   ears 43.84 +-0.1 apart, M3, 3 thick, body 36.5: LDO-36STH20-1004AHG(XH) RevA drawing (the same mounting standard)
#   Moons CSE14HRA1L410A: ears 43.83, body 36, 17.4 deep: retailer's listing (Oyostepper), NOT a Moons drawing
#   XHP-4: collar 12.3 x 5.7, 7.75 long, 9.8 mated, shroud 7: JST eXH.pdf; collar 0.8 thick, body 10.7 wide: scaled off its drawing
#   where along the motor the wires leave: estimated from a product photo
# Run (FreeCAD 26.3; needs Print Preflight 0.8.0 or newer, PRINT_PREFLIGHT to point elsewhere): see README.md here.
#   RESTRAINT_FROM=<edited .FCStd>  check an edited file instead of building from this script
#   RESTRAINT_OUT=<dir>             where the output goes (default ~/Documents/nema14-wire-restraint; never into git)
import os, sys, math, json, shutil, traceback
sys.path.insert(0, os.environ.get("PRINT_PREFLIGHT", os.path.expanduser("~/Code/fc-print-preflight")))
HERE = os.path.dirname(os.path.abspath(__file__))
import FreeCAD, Part, MeshPart
from print_preflight.chain import paramdoc as pd
V = FreeCAD.Vector
OUT = os.environ.get("RESTRAINT_OUT", os.path.expanduser("~/Documents/nema14-wire-restraint"))
os.makedirs(OUT, exist_ok=True)
LOG, FAILS = [], []
def log(s): LOG.append(s); os.write(1, (s + "\n").encode())
def check(ok, m):
    log(("ok    " if ok else "FAIL  ") + m)
    if not ok: FAILS.append(m)

PARAMS = {
    "EAR_X": (21.92, "motor axis to screw, half of 43.84"),
    "EAR_RAD": (4.13, "ear round: 6 printed lines outside the hole (the motor's is 3.5)"),
    "SCREW_RAD": (1.7, "M3 free fit, 3.4 hole"),
    "BODY_RAD": (18.6, "bore round the motor: 36.5 body + 0.7, leaves 4 lines beside the hole"),
    "PLATE_RAD": (24.0, "outside of the flat band"),
    "PLATE_TOP": (3.0, "band thickness, 15 layers. The screws must be this much longer"),
    "RIB_RAD": (20.21, "outside of the upright rib: 4 lines, 1.61 thick"),
    "RIB_TOP": (6.2, "rib height"),
    "RIB_START": (6.2, "the rib starts this far from the screw line, clear of the screw heads"),
    "PLUG_W": (12.7, "slot for the plug's collar, 12.3 + 0.4"),
    "PLUG_BACK": (26.65, "outer wall's inside: body 18.25 + wires 2.5 + collar 5.7 + 0.2"),
    "WALL": (1.61, "4 printed lines"),
    "WIRE_W": (10.3, "wire chamber width; what is left of the collar's width rests on its walls"),
    "NOSE_W": (11.1, "opening for the plug's body, 10.7 + 0.4"),
    "FLOOR": (1.2, "chamber floor"),
    "SEAT": (6.2, "the collar sits here"),
    "SLOT_TOP": (7.0, "collar slot 0.8 high, then the lip slopes in over it"),
    "LIP_RISE": (0.95, "height of that slope: 50 degrees over 0.8, so it prints without support"),
    "BOX_TOP": (8.6, "top of the lip; ends 0.4 before the mating half's rim"),
    "BOX_RAD": (2.0, "outside corners"),
}

def at_z(sk, ref): sk.setExpression(".Placement.Base.z", ref.expr); return sk

def build(doc):
    P = pd.params(doc, PARAMS); b = doc.addObject("PartDesign::Body", "Restraint")
    F = lambda z=0.0: pd.frame(V(0, 0, z), V(1, 0, 0), V(0, 1, 0))
    def rect(name, z, x, y0, y1, r=None):
        sk = pd.outline(b, name, F(pd._v(z)), [((-x, y0), r), ((x, y0), r), ((x, y1), None), ((-x, y1), None)])
        return at_z(sk, z) if isinstance(z, pd.Ref) else sk
    pd.pad(b, pd.circles(b, "BandSketch", F(), [(0.0, 0.0)], P.PLATE_RAD), P.PLATE_TOP, name="Band")
    pd.pad(b, pd.circles(b, "RibSketch", F(), [(0.0, 0.0)], P.RIB_RAD), P.RIB_TOP, name="Rib")
    pd.pocket(b, rect("BandEndsSketch", P.RIB_TOP, P.PLATE_RAD + 5, 0.0, P.PLATE_RAD + 5), name="BandEnds")
    pd.pad(b, pd.circles(b, "EarsSketch", F(), [(-P.EAR_X, 0.0), (P.EAR_X, 0.0)], P.EAR_RAD), P.PLATE_TOP, name="Ears")
    pd.pocket(b, rect("RibEndsSketch", P.RIB_TOP, P.RIB_RAD + 0.5, -P.RIB_START, P.RIB_RAD + 0.5), P.RIB_TOP - P.PLATE_TOP, name="RibEnds")
    pd.pad(b, rect("BoxSketch", 0.0, P.PLUG_W / 2 + P.WALL, -P.PLUG_BACK - P.WALL, -P.BODY_RAD * 0.8, P.BOX_RAD), P.BOX_TOP, name="Box")
    pd.pocket(b, rect("WireSketch", P.BOX_TOP, P.WIRE_W / 2, -P.PLUG_BACK, -P.BODY_RAD * 0.5), P.BOX_TOP - P.FLOOR, name="WireChamber")
    pd.pocket(b, rect("NoseSketch", P.BOX_TOP, P.NOSE_W / 2, -P.PLUG_BACK, -P.BODY_RAD * 0.5), P.BOX_TOP - P.SEAT, name="PlugOpening")
    pd.pocket(b, rect("SlotSketch", P.SLOT_TOP, P.PLUG_W / 2, -P.PLUG_BACK, -P.BODY_RAD * 0.5), P.SLOT_TOP - P.SEAT, name="CollarSlot")
    sl = pd.pocket(b, rect("LipSketch", P.SLOT_TOP, P.PLUG_W / 2, -P.PLUG_BACK, -P.BODY_RAD * 0.5), P.LIP_RISE, reversed=True, name="LipSlope")
    sl.TaperAngle = -math.degrees(math.atan(0.8 / 0.95)); sl.setExpression("TaperAngle", "-atan((Params.PLUG_W - Params.NOSE_W) / 2 / Params.LIP_RISE)")
    pd.pocket(b, pd.circles(b, "BodySketch", F(), [(0.0, 0.0)], P.BODY_RAD), name="MotorBore")
    pd.pocket(b, pd.circles(b, "ScrewSketch", F(), [(-P.EAR_X, 0.0), (P.EAR_X, 0.0)], P.SCREW_RAD), name="Screws")
    doc.recompute(); return b

def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def cyl(r, z0, z1, x=0, y=0): return Part.makeCylinder(r, z1 - z0, V(x, y, z0))

def standins():
    """what it holds, for the checks and the pictures: sizes from the header"""
    g = {}
    ear = [cyl(3.5, -3, 0, s * 21.92) for s in (-1, 1)]
    tan = []
    for s in (-1, 1):
        w = Part.makePolygon([V(s * 23, 3.3, -3), V(s * 12, 13.5, -3), V(s * 12, -13.5, -3), V(s * 23, -3.3, -3), V(s * 23, 3.3, -3)])
        tan.append(Part.Face(w).extrude(V(0, 0, 3)))
    fl = cyl(18.25, -3, 0).multiFuse(ear + tan)
    for s in (-1, 1): fl = fl.cut(cyl(1.5, -4, 1, s * 21.92))
    g["motor_flange"] = fl
    g["motor_body"] = cyl(18.0, 0, 9.6)
    g["motor_cap"] = cyl(17.7, 9.6, 14.4).cut(cyl(9.5, 13.6, 15))
    g["motor_bearing"] = cyl(9.3, 13.2, 13.9).cut(cyl(5.5, 13.5, 15)).fuse(cyl(2.5, 13.2, 14.2))
    g["gear"] = cyl(3.0, -10.5, -4.5).fuse(cyl(8, -4.5, -3))
    g["screws"] = Part.makeCompound([cyl(2.75, 3.0, 6.0, s * 21.92).cut(cyl(1.25, 4.5, 7, s * 21.92)).fuse(cyl(1.45, -5, 3.1, s * 21.92)) for s in (-1, 1)])
    yo = -26.45; yi = yo + 5.7                                    # the plug pushed right out against the outer wall
    plug = box(-6.15, 6.15, yo, yi, 6.2, 7.0).fuse(box(-5.35, 5.35, yo + 0.8, yi - 0.8, 7.0, 13.95))
    g["plug"] = plug
    m = box(-6.2, 6.2, yo - 0.02, yi + 0.03, 9.0, 18.0).cut(box(-5.45, 5.45, yo + 0.7, yi - 0.7, 8.9, 16.0))
    g["cable_plug"] = m
    def pipe(pts, r=0.55):
        c = Part.BSplineCurve(); c.interpolate([V(*p) for p in pts]); e = c.toShape(); w = Part.Wire(e)
        d = c.tangent(c.FirstParameter)[0]; ps = Part.BRepOffsetAPI.MakePipeShell(w); ps.add(Part.Wire(Part.makeCircle(r, V(*pts[0]), d)))
        ps.build(); ps.makeSolid(); return ps.shape()
    for i, n in enumerate(("red", "blue", "black", "orange")):
        x = -3.75 + 2.5 * i; ym = (yo + yi) / 2; yw = -19.35
        g["wire_" + n] = pipe([(x, -17.0, 10.9), (x, -18.6, 10.6), (x, yw, 9.2), (x, yw, 6.2), (x, yw - 0.45, 3.4), (x, (yw + ym) / 2, 2.05), (x, ym + 0.35, 3.3), (x, ym, 5.2), (x, ym, 6.6)])
        g["cable_" + n] = pipe([(x, ym, 17.5), (x, ym, 21), (x * 0.8, ym - 1.5, 27), (x * 0.6, ym - 6, 34), (x * 0.5, ym - 14, 39)], 0.75)
    return g

def main():
    src = os.environ.get("RESTRAINT_FROM")
    if src: doc = FreeCAD.openDocument(src); b = doc.getObject("Restraint"); doc.recompute(); log(f"info  checking {src}")
    else: doc = FreeCAD.newDocument("nema14_restraint"); b = build(doc)
    sk = [o for o in b.Group if o.isDerivedFrom("Sketcher::SketchObject")]
    bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)]
    check(not bad, f"{len(sk)} sketches fully constrained {bad}")
    err = [o.Label for o in b.Group if "Invalid" in o.State or "Error" in o.State]; check(not err, f"every feature recomputes {err}")
    s = b.Shape; bb = s.BoundBox
    check(s.isValid() and len(s.Solids) == 1, f"one valid solid ({len(s.Solids)}), {s.Volume:.0f} mm3, {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f}")
    check(bb.YMax < PARAMS["EAR_RAD"][0] + 0.01, f"nothing beyond the ears on the open side (y {bb.YMax:.2f})")
    g = standins()
    for n, q in g.items():
        v = s.common(q).Volume; check(v < 0.01, f"clear of {n} ({v:.3f} mm3, nearest {s.distToShape(q)[0]:.2f})")
    for a in ("plug", "cable_plug", "motor_body", "motor_cap"):
        for n in ("red", "blue", "black", "orange"):
            if a in ("plug", "motor_cap"): continue
            v = g[a].common(g["wire_" + n]).Volume; check(v < 0.01, f"wire {n} clear of {a} ({v:.3f})")
    # function: does it hold the plug? move it each way and see what stops it
    def stop(d, others=()):
        q = g["plug"].copy(); q.translate(d); return s.common(q).Volume + sum(o.common(q).Volume for o in others)
    check(stop(V(0, 0, 0.6)) > 0.5, f"pulled out to the rear, the lip stops it ({stop(V(0,0,0.6)):.2f} mm3 at 0.6)")
    check(stop(V(0, 0, -0.2)) > 0.5, "pushed in, the seat stops it"); check(stop(V(0, -0.4, 0)) > 0.5, "outwards, the wall stops it")
    check(stop(V(0, 3.2, 0)) < 0.01 and stop(V(0, 3.2, 0), [g["motor_body"], g["motor_cap"]]) > 0.5, "inwards, only the motor stops it (that is the way in)")
    q = g["plug"].copy(); q.translate(V(0, 2.7, 0.6)); check(s.common(q).Volume > 0.3, "still under the lip when it lies against the motor")
    p = g["wire_red"]; log(f"info  wire from motor to plug: {p.Volume / (math.pi * 0.55 ** 2):.0f} mm")
    doc.License = "CC-BY-NC-4.0"; doc.LicenseURL = "https://creativecommons.org/licenses/by-nc/4.0/"; doc.CreatedBy = "dvystrcil"
    doc.saveAs(OUT + "/nema14_restraint.FCStd"); shutil.copy(HERE + "/nema14_restraint.print.json", OUT)
    r = OUT + "/render"; os.makedirs(r, exist_ok=True)
    for n, q in dict(g, restraint=s).items(): MeshPart.meshFromShape(Shape=q, LinearDeflection=0.02, AngularDeflection=0.15).write(f"{r}/{n}.stl")
    C = {"restraint": (0.9, 0.25, 0.03), "motor_flange": (.6, .6, .6), "motor_body": (.03, .03, .03), "motor_cap": (.015, .015, .015), "motor_bearing": (.6, .6, .6), "gear": (.7, .5, .2), "screws": (.6, .6, .6), "plug": (.85, .85, .8), "cable_plug": (.45, .45, .42)}
    W = {"red": (.7, .02, .02), "blue": (.08, .3, .8), "black": (.02, .02, .02), "orange": (.9, .3, .02)}
    bk = {}
    for n in dict(g, restraint=s):
        c = C.get(n) or W[n.split("_")[1]]
        bk[n] = {"material": "Steel" if n in ("motor_bearing", "screws") else "Aluminium" if n == "motor_flange" else "Brass" if n == "gear" else "PETG", "color": c, "labels": [n]}
    cab = [n for n in g if n.startswith("cable")]; mot = [n for n in g if n.startswith("motor") or n in ("gear", "screws")]
    vw = [{"name": "in_place", "pos": (75, -105, 85), "look": (0, -10, 8), "lens_mm": 60},
          {"name": "no_cable", "pos": (45, -95, 75), "look": (0, -12, 5), "lens_mm": 65, "hide": cab},
          {"name": "from_motor", "pos": (25, 75, 70), "look": (0, -16, 4), "lens_mm": 60, "hide": mot + cab},
          {"name": "alone", "pos": (55, 75, 70), "look": (0, -10, 3), "lens_mm": 55, "hide": list(g)}]
    json.dump({"model": "restraint", "buckets": bk, "lights": [], "camera": None, "views": vw}, open(r + "/scene.json", "w"))
    # section through one wire
    import FreeCAD as A
    half = box(-1.25, 60, -60, 60, -20, 60)
    os.makedirs(OUT + "/section", exist_ok=True)
    for n, q in dict(g, restraint=s).items():
        c = q.common(half)
        if c.Volume > 0.01: MeshPart.meshFromShape(Shape=c, LinearDeflection=0.02, AngularDeflection=0.15).write(f"{OUT}/section/{n}.stl")
    json.dump({"model": "restraint", "buckets": bk, "lights": [], "camera": None, "views": [{"name": "section", "pos": (-110, -20.5, 9), "look": (0, -20.5, 9), "lens_mm": 85}]}, open(OUT + "/section/scene.json", "w"))

if os.environ.get("RESTRAINT_LIB") != "1":
    try: main()
    except Exception: log("FAIL  " + traceback.format_exc()); FAILS.append("crash")
    log("restraint: " + ("OK" if not FAILS else f"FAILED {len(FAILS)}"))
    open(OUT + "/restraint.log", "w").write("\n".join(LOG) + "\n"); os._exit(bool(FAILS))
