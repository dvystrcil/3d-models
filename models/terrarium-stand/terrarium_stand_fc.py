# Hanging stand for a glass teardrop terrarium: a double-teardrop hoop with a hook, on a round base that is also a drip tray.
# Two printed parts, two M3x16 screws, two M3 nuts, four stick-on silicone feet. Licence: CC BY-NC 4.0.
#
# Frame: as it stands. X = left-right, Y = towards the back, Z = up; Z 0 = underside of the base (the counter is lower by what the feet stick out); the hoop lies in the XZ plane.
# Print: the hoop lies on its front (-Y on the bed), the base as it stands. The hook is thinner than the hoop and in its middle, so that the cord
#   hangs in the stand's middle: it is off the bed. Its neck slopes out from the hoop's band at 60 degrees (built up); under the J itself stands a
#   break-off support (sizes and check: vt350's builtin_support.py), because material there would close the hook.
# Where the numbers come from: the owner's two photos of the glass on an inch cutting mat (2026-12-26). The second shows its lower tip:
#   a double teardrop, 81 wide, 170 from the top of its ring to its lower tip, widest 79 above that tip; the vines end level with the
#   tip. The glass lies above the mat, so it is really a little smaller.
#   Its depth, weight and cord are NOT measured (assumed: as deep as wide, 0.5 kg wet, cord up to 4 mm).
# Run (FreeCAD 26.3; needs vt350's platform/freecad, PLATFORM_FREECAD to point elsewhere): see README.md here.
#   STAND_FROM=<edited .FCStd>  check an edited file instead of building from this script
#   STAND_OUT=<dir>             where the output goes (default ~/Documents/terrarium-stand; never into git)
#   STAND_SET="NAME=1.0,..."    change parameters for one run (to try a size, or to see a check fail)
import os, sys, math, json, shutil, traceback
sys.path.insert(0, os.environ.get("PLATFORM_FREECAD", os.path.expanduser("~/Code/vt350/platform/freecad")))
HERE = os.path.dirname(os.path.abspath(__file__))
import FreeCAD, Part, MeshPart, Sketcher
import paramdoc as pd, printchamfer, builtin_support as bs
V, C = FreeCAD.Vector, Sketcher.Constraint
OUT = os.environ.get("STAND_OUT", os.path.expanduser("~/Documents/terrarium-stand"))
os.makedirs(OUT, exist_ok=True)
PROF = bs.profile(os.environ.get("PRINT_PROFILE") or os.path.join(os.path.dirname(bs.__file__), "../../cad/data/print-profile.json"))
LOG, FAILS = [], []
def log(s): LOG.append(s); os.write(1, (s + "\n").encode())
def check(ok, m):
    log(("ok    " if ok else "FAIL  ") + m)
    if not ok: FAILS.append(m)

GLASS_W, GLASS_H, VINES, CORD, GLASS_KG = 81.0, 170.0, 0.0, 2.6, 0.5
GLASS_BELLY = 79.0                                              # its widest place, above its lower tip
PAD_D, PAD_T = 10.0, 3.0                                        # stick-on silicone feet: a common size, NOT measured. Other feet: change DIMPLE_RAD

PARAMS = {
    "HOOP_T": (14.0, "hoop thickness, front to back: 70 layers"),
    "BAND": (12.0, "width of the hoop's band"),
    "BELLY_RAD": (73.0, "outside of the hoop at its widest"),
    "BELLY_Z": (120.0, "height of its widest place: the same as the glass's"),
    "TOP_RAD": (32.0, "outside of the hoop's round top"),
    "TIP_RAD": (26.0, "outside of the hoop's lower point, short and blunt like the glass's"),
    "HOOP_LOW": (11.0, "lowest point of the hoop's outside, above the counter"),
    "HOOP_TOP": (258.0, "highest point of the stand"),
    "HOOK_Z": (229.5, "middle of the hook's bend"),
    "HOOK_IN": (4.5, "inside of the hook's bend: a cord up to 4 thick with its knot beside it"),
    "HOOK_BAR": (5.5, "width of the hook's bar"),
    "HOOK_T": (4.0, "hook thickness, front to back: 20 layers, in the middle of the hoop's"),
    "HOOK_NECK": (240.0, "the hook's root is as thick as the hoop down to here, then slopes to HOOK_T"),
    "HOOK_LIP": (6.0, "the hook's tip rises this far above the middle of the bend"),
    "FOOT_X": (26.0, "half the foot's length"),
    "FOOT_TOP": (34.0, "the foot's block ends inside the hoop's band"),
    "FOOT_Z": (8.0, "underside of the foot = floor of the slot in the base"),
    "SCREW_X": (16.0, "middle to screw"),
    "SCREW_RAD": (1.7, "M3 free fit, 3.4 hole"),
    "SCREW_END": (20.0, "top of the screw's hole in the foot; an M3x16 ends at 18.3"),
    "NUT_W": (5.8, "nut pocket across the flats: 5.5 + 0.3"),
    "NUT_Z": (12.0, "underside of the nut pocket"),
    "NUT_T": (2.7, "nut pocket height: 2.4 + 0.3"),
    "NUT_DEEP": (3.4, "the pocket reaches this far past the hoop's middle: half the nut's corners 3.18 + 0.2"),
    "BASE_RAD": (75.0, "outside of the base"),
    "BASE_TOP": (10.0, "height of the rim"),
    "TRAY_FLOOR": (4.0, "floor of the tray, 20 layers"),
    "RIM": (4.0, "width of the rim"),
    "BOSS_X": (38.0, "half the length of the block that holds the foot"),
    "BOSS_Y": (12.0, "half its width: 4.8 of wall beside the slot"),
    "BOSS_TOP": (18.0, "its top, 8 above the rim so the tray spills before the slot floods"),
    "SLOT_GAP": (0.2, "room round the foot, each side: it drops in by hand, the screws pull it down"),
    "HEAD_RAD": (3.2, "recess for the screw's head, 5.7 + 0.7"),
    "HEAD_DEEP": (2.2, "depth of that recess: head 1.65 + 0.55, so it never touches the counter"),
    "DIMPLE_RAD": (5.3, "dimple for a stick-on foot: 10 across + 0.6"),
    "DIMPLE_DEEP": (1.0, "depth of that dimple, 5 layers: it holds the foot in place, 3 of floor stays above it"),
    "DIMPLE_AT": (47.56, "middle of each foot, left-right and front-back: leaves 6 whole lines of wall to the base's edge"),
    **bs.rows(PROF),
    "HOOK_FIN": (1.2, "wall of the hook's support: 3 lines, one under each of the hook's own three"),
}
for kv in filter(None, os.environ.get("STAND_SET", "").split(",")):
    k, v = kv.split("="); PARAMS[k] = (float(v), PARAMS[k][1])

def at_z(sk, ref): sk.setExpression(".Placement.Base.z", ref.expr); return sk
FRONT = lambda: pd.frame(V(0, 0, 0), V(1, 0, 0), V(0, 0, 1))     # sketch x = X, y = Z, normal -Y
def flat(z): return pd.frame(V(0, 0, pd._v(z)), V(1, 0, 0), V(0, 1, 0))

def teardrop(b, name, r0, z0, r1, z1, r2, z2):
    """A double teardrop: a wide belly (r1 about height z1), a point above (r2 about z2), one below (r0 about z0), joined by tangents."""
    sk = pd._sketch(b, name, FRONT()); R0, Z0, R1, Z1, R2, Z2 = map(pd._v, (r0, z0, r1, z1, r2, z2)); pi = math.pi
    u, d = math.asin((R1 - R2) / (Z2 - Z1)), math.asin((R1 - R0) / (Z1 - Z0)); at = lambda r, z, t: V(r * math.cos(t), z + r * math.sin(t), 0)
    arc = lambda r, z, a0, a1: sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, z, 0), V(0, 0, 1), r), a0, a1), False)
    line = lambda p, q: sk.addGeometry(Part.LineSegment(p, q), False)
    right = arc(R1, Z1, -d, u); l1 = line(at(R1, Z1, u), at(R2, Z2, u)); top = arc(R2, Z2, u, pi - u); l2 = line(at(R2, Z2, pi - u), at(R1, Z1, pi - u))
    left = arc(R1, Z1, pi - u, pi + d); l3 = line(at(R1, Z1, pi + d), at(R0, Z0, pi + d)); low = arc(R0, Z0, pi + d, 2 * pi - d); l4 = line(at(R0, Z0, -d), at(R1, Z1, -d))
    ring = [right, l1, top, l2, left, l3, low, l4]
    for a, c in zip(ring, ring[1:] + ring[:1]): sk.addConstraint(C("Tangent", a, 2, c, 1))
    for g, r, z, n in ((right, r1, z1, "belly"), (top, r2, z2, "top"), (low, r0, z0, "tip")):
        sk.addConstraint(C("PointOnObject", g, 3, -2)); pd._distance(sk, "DistanceY", g, 3, z, f"{name}_{n}_z")
        pd._bind(sk, sk.addConstraint(C("Radius", g, pd._v(r))), r, f"{name}_{n}_r")
    sk.addConstraint(C("Coincident", left, 3, right, 3)); sk.addConstraint(C("Equal", left, right))
    return sk

def hook(b, P, name="HookSketch", grow=0.0, top=None):
    """A J in the hoop's plane, its bend centred under the top, so the cord hangs on the stand's middle line. grow: wider by this all round."""
    sk = pd._sketch(b, name, FRONT())
    ro, ri = P.HOOK_IN + P.HOOK_BAR + grow, P.HOOK_IN - grow; zt, z0, zl = (P.HOOP_TOP - P.BAND / 2 if top is None else top), P.HOOK_Z, P.HOOK_Z + P.HOOK_LIP
    o, i, t, m, l = map(pd._v, (ro, ri, zt, z0, zl)); pi = math.pi
    L = lambda x0, y0, x1, y1: sk.addGeometry(Part.LineSegment(V(x0, y0, 0), V(x1, y1, 0)), False)
    A = lambda x, y, r, a0, a1: sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(x, y, 0), V(0, 0, 1), r), a0, a1), False)
    left = L(-o, t, -o, m); out = A(0, m, o, pi, 2 * pi); tipo = L(o, m, o, l); tip = A((o + i) / 2, l, (o - i) / 2, 0, pi)
    tipi = L(i, l, i, m); inn = A(0, m, i, pi, 2 * pi); right = L(-i, m, -i, t); cap = L(-i, t, -o, t)
    for c in (C("Tangent", left, 2, out, 1), C("Tangent", out, 2, tipo, 1), C("Tangent", tipo, 2, tip, 1), C("Tangent", tip, 2, tipi, 1),
              C("Tangent", tipi, 2, inn, 2), C("Tangent", inn, 1, right, 1), C("Coincident", right, 2, cap, 1), C("Coincident", cap, 2, left, 1),
              C("Vertical", left), C("Vertical", right), C("Vertical", tipo), C("Vertical", tipi), C("Horizontal", cap), C("PointOnObject", out, 3, -2), C("Coincident", out, 3, inn, 3)): sk.addConstraint(c)
    pd._distance(sk, "DistanceY", out, 3, z0, "Hook_z"); pd._distance(sk, "DistanceY", cap, 1, zt, "Hook_root")
    pd._distance(sk, "DistanceY", tip, 3, zl, "Hook_tip")
    pd._bind(sk, sk.addConstraint(C("Radius", out, o)), ro, "Hook_out"); pd._bind(sk, sk.addConstraint(C("Radius", inn, i)), ri, "Hook_in")
    return sk

def neck(b, P):
    """The hook's root, seen from the side: as thick as the hoop at the band, sloping at 60 degrees from the bed to the hook's thickness."""
    sk = pd._sketch(b, "NeckSketch", pd.frame(V(-PARAMS["HOOK_IN"][0] - PARAMS["HOOK_BAR"][0], 0, 0), V(0, 1, 0), V(0, 0, 1)))
    sk.setExpression(".Placement.Base.x", (P.HOOK_IN * -1 - P.HOOK_BAR).expr)
    y, h, top, low = P.HOOP_T / 2, P.HOOK_T / 2, P.HOOP_TOP - P.BAND / 2, P.HOOK_NECK; end = low - (y - h - 1.0) * 0.57      # the first 1.0 off the bed is upright
    pts = [(y * -1, top), (y * -1, low), (y * -1 + 1.0, low), (h * -1, end), (h, end), (y - 1.0, low), (y, low), (y, top)]; N = len(pts); v = [V(pd._v(a), pd._v(c), 0) for a, c in pts]
    g = [sk.addGeometry(Part.LineSegment(v[i], v[(i + 1) % N]), False) for i in range(N)]
    for i in range(N): sk.addConstraint(C("Coincident", g[i], 2, g[(i + 1) % N], 1))
    for i, (a, c) in enumerate(pts): pd._distance(sk, "DistanceX", g[i], 1, a, f"Neck_y{i}"); pd._distance(sk, "DistanceY", g[i], 1, c, f"Neck_z{i}")
    return sk

def build_supports(doc, P):
    """One break-off support under the whole J: a hollow wall that follows the hook's edge, so its outermost line has something under it too."""
    b = doc.addObject("PartDesign::Body", "Support_Hook"); half = P.HOOP_T / 2; fin, wall = P.FIN_T, P.HOOK_FIN
    end = P.HOOK_NECK - (half - P.HOOK_T / 2 - 1.0) * 0.57 - 1.0                      # 1.0 short of the neck's slope
    def on_bed(sk): sk.Placement.Base = V(0, -half.value, 0); sk.setExpression(".Placement.Base.y", (half * -1).expr); return sk
    pd.pad(b, on_bed(hook(b, P, "SupportSketch", 0.0, end)), half - P.HOOK_T / 2 - P.LAYER * P.SUP_GAP, reversed=True, name="SupportWall")
    pd.pocket(b, on_bed(hook(b, P, "SupportCoreSketch", wall * -1, end - wall)), name="SupportCore")
    # ribs, because the slicer lays the hook's first layer lengthwise: across both legs, twice, and three across the bend
    x0, x1, up = P.HOOK_IN + 0.3, P.HOOK_IN + P.HOOK_BAR - 0.6, half - P.HOOK_T / 2 - P.LAYER * P.SUP_GAP
    ribs = [(f"{n}{k}", a, c, P.HOOK_Z + dz, P.HOOK_Z + dz + fin) for k, dz in ((1, 2.4), (2, -2.8)) for n, a, c in (("Shank", x1 * -1, x0 * -1), ("Tip", x0, x1))]
    ribs.append(("Bend", fin / -2, fin / 2, P.HOOK_Z - P.HOOK_IN - P.HOOK_BAR + 0.3, P.HOOK_Z - P.HOOK_IN - 0.3))
    ribs += [(n, fin / -2 + dx, fin / 2 + dx, P.HOOK_Z - 8.4, P.HOOK_Z - 3.4) for n, dx in (("BendLeft", -4.0), ("BendRight", 4.0))]
    for n, a, c, z0, z1 in ribs: pd.pad(b, on_bed(rect(b, f"Rib{n}Sketch", FRONT(), a, c, z0, z1)), up, reversed=True, name=f"Rib{n}")
    pd.pad(b, on_bed(hook(b, P, "SupportFootSketch", P.SUP_FOOT_W, end + P.SUP_FOOT_W)), P.LAYER * P.SUP_FOOT_N, reversed=True, name="SupportFoot")
    doc.recompute(); return [b]
LIE = FreeCAD.Placement(V(0, 0, 0), FreeCAD.Rotation(V(1, 0, 0), 90))                  # from as it stands to as it is printed, but for the height

def fillet(b, name, r, want):
    """Round the edges of the body so far that `want(edge, middle point)` picks."""
    tip = b.Tip; e = [f"Edge{n}" for n, x in enumerate(tip.Shape.Edges, 1) if want(x, x.valueAt((x.FirstParameter + x.LastParameter) / 2))]
    if not e: raise RuntimeError(f"{name}: no edge found")
    f = b.newObject("PartDesign::Fillet", name); f.Base = (tip, e); f.Radius = r; tip.Visibility = False
    b.Document.recompute(); log(f"info  {name}: {len(e)} edges, radius {r}"); return f

def rect(b, name, place, x0, x1, y0, y1, r=None): return pd.outline(b, name, place, [((x0, y0), r), ((x1, y0), r), ((x1, y1), r), ((x0, y1), r)])

def build_hoop(doc, P):
    b = doc.addObject("PartDesign::Body", "Hoop"); T = P.HOOP_T
    zl, zb, zt, w = P.HOOP_LOW + P.TIP_RAD, P.BELLY_Z, P.HOOP_TOP - P.TOP_RAD, P.BAND
    pd.pad(b, teardrop(b, "OutsideSketch", P.TIP_RAD, zl, P.BELLY_RAD, zb, P.TOP_RAD, zt), T, symmetric=True, name="Outside")
    pd.pad(b, rect(b, "FootSketch", FRONT(), -P.FOOT_X, P.FOOT_X, P.FOOT_Z, P.FOOT_TOP), T, symmetric=True, name="Foot")
    pd.pocket(b, teardrop(b, "InsideSketch", P.TIP_RAD - w, zl, P.BELLY_RAD - w, zb, P.TOP_RAD - w, zt), name="Inside")
    pd.pad(b, hook(b, P), P.HOOK_T, symmetric=True, name="Hook"); pd.pad(b, neck(b, P), P.HOOK_BAR, name="Neck"); doc.recompute()
    alongy = lambda e: isinstance(e.Curve, Part.Line) and abs(e.tangentAt(e.FirstParameter).y) > 0.99
    fx, root = PARAMS["FOOT_X"][0], pd._v(P.HOOP_TOP - P.BAND)
    fillet(b, "FootRounds", 5.0, lambda e, m: alongy(e) and abs(abs(m.x) - fx) < 0.05 and m.z > PARAMS["HOOP_LOW"][0] + 3)
    fillet(b, "HookRounds", 1.6, lambda e, m: alongy(e) and e.Length > 10 and m.x < 0 and abs(m.x) < 11 and root - 8 < m.z < root + 0.01)
    xs = [(-P.SCREW_X, 0.0), (P.SCREW_X, 0.0)]
    h = pd.circles(b, "ScrewSketch", flat(P.FOOT_Z), xs, P.SCREW_RAD); at_z(h, P.FOOT_Z)
    pd.pocket(b, h, P.SCREW_END - P.FOOT_Z, reversed=True, name="ScrewHoles")
    for s, n in ((-1, "Left"), (1, "Right")):
        pl = pd.frame(V(0, PARAMS["HOOP_T"][0] / 2, 0), V(-1, 0, 0), V(0, 0, 1))       # on the back, normal +Y
        x = P.SCREW_X * -s; k = rect(b, f"Nut{n}Sketch", pl, x - P.NUT_W / 2, x + P.NUT_W / 2, P.NUT_Z, P.NUT_Z + P.NUT_T)
        k.setExpression(".Placement.Base.y", (T / 2).expr); pd.pocket(b, k, T / 2 + P.NUT_DEEP, name=f"NutPocket{n}")
    doc.recompute(); return b

def build_base(doc, P):
    b = doc.addObject("PartDesign::Body", "Base"); O = [(0.0, 0.0)]
    pd.pad(b, pd.circles(b, "DiscSketch", flat(0), O, P.BASE_RAD), P.BASE_TOP, name="Disc")
    t = at_z(pd.circles(b, "TraySketch", flat(P.BASE_TOP), O, P.BASE_RAD - P.RIM), P.BASE_TOP)
    pd.pocket(b, t, P.BASE_TOP - P.TRAY_FLOOR, name="Tray")
    pd.pad(b, rect(b, "BossSketch", flat(0), -P.BOSS_X, P.BOSS_X, -P.BOSS_Y, P.BOSS_Y, P.BOSS_Y - 0.1), P.BOSS_TOP, name="Boss"); doc.recompute()
    g = lambda n: PARAMS[n][0]; z = lambda n: (lambda e, m: abs(m.z - g(n)) < 1e-6 and abs(e.BoundBox.ZLength) < 1e-6)
    fillet(b, "TrayRounds", 3.0, z("TRAY_FLOOR")); fillet(b, "RimRounds", 1.6, z("BASE_TOP")); fillet(b, "BossRounds", 2.4, z("BOSS_TOP"))
    x, y = P.FOOT_X + P.SLOT_GAP, P.HOOP_T / 2 + P.SLOT_GAP
    s = at_z(rect(b, "SlotSketch", flat(P.BOSS_TOP), -x, x, -y, y, 0.8), P.BOSS_TOP); pd.pocket(b, s, P.BOSS_TOP - P.FOOT_Z, name="Slot")
    xs = [(-P.SCREW_X, 0.0), (P.SCREW_X, 0.0)]
    pd.pocket(b, pd.circles(b, "ScrewSketch", flat(0), xs, P.SCREW_RAD), name="ScrewHoles")
    pd.pocket(b, pd.circles(b, "HeadSketch", flat(0), xs, P.HEAD_RAD), P.HEAD_DEEP, reversed=True, name="ScrewHeads")
    # the recess's roof closes in two steps of one layer: first a slit as wide as the screw's hole, then a square
    y = PARAMS["HEAD_RAD"][0] * 0.84
    for n, half, up in (("Slit", y, 0.2), ("Square", P.SCREW_RAD, 0.4)):
        for s_, side in ((-1, "Left"), (1, "Right")):
            k = rect(b, f"Head{n}{side}Sketch", flat(0), P.SCREW_X * s_ - P.SCREW_RAD, P.SCREW_X * s_ + P.SCREW_RAD, -half, half)
            pd.pocket(b, k, P.HEAD_DEEP + up, reversed=True, name=f"Head{n}{side}")
    f = P.DIMPLE_AT; pd.pocket(b, pd.circles(b, "DimpleSketch", flat(0), [(f, f), (f * -1, f), (f * -1, f * -1), (f, f * -1)], P.DIMPLE_RAD), P.DIMPLE_DEEP, reversed=True, name="FootDimples")
    doc.recompute(); return b

def cyl(r, z0, z1, x=0, y=0): return Part.makeCylinder(r, z1 - z0, V(x, y, z0))
def pipe(pts, r, closed=False):
    c = Part.BSplineCurve(); c.interpolate([V(*p) for p in pts], PeriodicFlag=closed); w = Part.Wire(c.toShape())
    k = Part.BRepOffsetAPI.MakePipeShell(w); k.add(Part.Wire(Part.makeCircle(r, c.value(c.FirstParameter), c.tangent(c.FirstParameter)[0])))
    k.setFrenetMode(False); k.build(); k.makeSolid(); return k.shape()

def heights():
    seat = PARAMS["HOOK_Z"][0] - PARAMS["HOOK_IN"][0]; top = seat - PARAMS["HOOK_BAR"][0] - 8.0
    return seat, top, top - GLASS_H                               # cord seat, top of the glass's ring, bottom of the glass

def standins():
    """The glass, plant, cord, screws and nuts, for the checks and pictures."""
    seat, top, low = heights(); R = GLASS_W / 2; g = {}; zc = low + GLASS_BELLY
    pr = [(x, low + z) for x, z in ((3.5, 0), (8, 12), (14, 22), (24, 35), (33, 51), (R, 79), (37.3, 97), (29, 113.5), (18.4, 130), (10.7, 146), (9, 153), (8, 159))]
    def solid(p):
        c = Part.BSplineCurve(); c.interpolate([V(x, 0, z) for x, z in p]); a, e = V(0, 0, p[0][1]), V(0, 0, p[-1][1])
        w = Part.Wire([c.toShape(), Part.makeLine(V(p[-1][0], 0, e.z), e), Part.makeLine(e, a), Part.makeLine(a, V(p[0][0], 0, a.z))]); return Part.Face(w).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    outer = solid(pr); w = max(x for x, z in pr) * 2; b = outer.optimalBoundingBox(False)
    check(abs(b.XLength - w) < 0.6, f"the stand-in glass is {b.XLength:.1f} wide (measured {w:.0f})")
    inner = solid([(x - 1.8, z + (1.8 if n < 5 else -1.8 if n > 9 else 0)) for n, (x, z) in enumerate(pr)])
    d = V(0, -1, 0.12); d.normalize(); mouth = Part.makeCylinder(33, 60, V(0, 0, zc - 3) + d * 12, d)
    ring = Part.makeTorus(5.4, 1.9, V(0, 0, top - 7.3), V(0, 1, 0))
    g["glass"] = outer.cut(inner).cut(mouth).fuse(ring); g["glass_envelope"] = outer.fuse(ring)
    fill = inner.common(Part.makeBox(200, 200, 44, V(-100, -100, low - 0.1))).cut(mouth)
    pl = FreeCAD.Placement(V(0, 0, 0), FreeCAD.Rotation(V(1, 0, 0), 8)); g["soil"] = fill
    hy = PARAMS["HOOK_T"][0] / 2 + CORD / 2 + 1.3; zr = top - 3.8 - CORD / 2 - 0.05; zs = seat + CORD / 2 + 0.6
    g["cord"] = pipe([(0, 0, zs), (0, hy - 2.2, zs), (0, hy, zs - 2.4), (0, hy, seat - 7), (0, min(hy, 5.2), zr + 6), (0, 3.0, zr + .8), (0, 0, zr),
                      (0, -3.0, zr + .8), (0, -min(hy, 5.2), zr + 6), (0, -hy, seat - 7), (0, -hy, zs - 2.4), (0, -hy + 2.2, zs)], CORD / 2, True)
    vines, beads = [], []; fy = -31.0
    for n, (x, y0, dz) in enumerate(((-17, fy, 32), (-6, fy - 2, 46), (5, fy - 2, 40), (15, fy, 25))):
        z0 = low + 46; end = max(z0 - dz, low - VINES)
        p = [(x * .8, y0 + 13, z0 + 2), (x, y0 - 4, z0 + 1), (x * 1.05, y0 - 8, z0 - 14), (x, y0 - 5, (z0 + end) / 2 - 4), (x * .9, y0 - 4, end)]
        vines.append(pipe(p, 0.7)); c = Part.BSplineCurve(); c.interpolate([V(*q) for q in p]); m = int(dz / 7)
        for j in range(1, m + 1):
            q = c.value(c.parameterAtDistance(c.length() * j / m - 0.5, c.FirstParameter)); s = 1 if j % 2 else -1
            beads.append(Part.makeSphere(3.4 + .5 * ((j * 7 + n) % 3), q + V(s * 3.0, -1.5, 0)))
    for x, y, rr in ((-20, 2, 5), (-8, 10, 4.5), (4, 0, 5), (17, 8, 4.6), (12, -12, 4.2), (-14, -12, 4.5), (0, -20, 4.8)): beads.append(Part.makeSphere(rr, V(x, y, low + 47)))
    g["vines"] = Part.makeCompound(vines); g["pearls"] = Part.makeCompound(beads)
    sx, hd = PARAMS["SCREW_X"][0], PARAMS["HEAD_DEEP"][0]
    g["screws"] = Part.makeCompound([cyl(2.85, hd - 1.65, hd, s * sx).fuse(cyl(1.5, hd, hd + 16, s * sx)) for s in (-1, 1)])
    hexa = lambda x, z: Part.Face(Part.makePolygon([V(x + 3.175 * math.sin(math.radians(60 * i)), 3.175 * math.cos(math.radians(60 * i)), z) for i in range(7)])).extrude(V(0, 0, 2.4))
    g["nuts"] = Part.makeCompound([hexa(s * sx, PARAMS["NUT_Z"][0] + 0.02) for s in (-1, 1)])
    f, dd = PARAMS["DIMPLE_AT"][0], PARAMS["DIMPLE_DEEP"][0]; g["feet"] = Part.makeCompound([cyl(PAD_D / 2, dd - PAD_T, dd, a * f, c * f) for a in (-1, 1) for c in (-1, 1)])
    return g

def main():
    src = os.environ.get("STAND_FROM")
    if src:
        doc = FreeCAD.openDocument(src); doc.recompute(); sh = doc.getObject("Params"); log(f"info  checking {src}")
        for k in PARAMS: PARAMS[k] = (float(sh.get(k)), PARAMS[k][1])
        hoop, base = doc.getObject("Hoop"), doc.getObject("Base"); sup = [o for o in doc.Objects if o.Name.startswith("Support_")]
    else:
        doc = FreeCAD.newDocument("terrarium_stand"); P = pd.params(doc, PARAMS); hoop, base = build_hoop(doc, P), build_base(doc, P); sup = build_supports(doc, P)
    p = {k: v[0] for k, v in PARAMS.items()}
    for b in (hoop, base, *sup):
        sk = [o for o in b.Group if o.isDerivedFrom("Sketcher::SketchObject")]
        bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)]
        check(not bad, f"{b.Label}: {len(sk)} sketches fully constrained {bad}")
        err = [o.Label for o in b.Group if "Invalid" in o.State or "Error" in o.State]; check(not err, f"{b.Label}: every feature recomputes {err}")
        s = b.Shape; q = s.optimalBoundingBox(False)
        check(s.isValid() and len(s.Solids) == 1, f"{b.Label}: one valid solid, {s.Volume / 1000:.1f} cm3, {q.XLength:.1f} x {q.YLength:.1f} x {q.ZLength:.1f}")
        if b in sup: continue
        t = s.copy(); t.rotate(V(0, 0, 0), V(0, 1, 0) if b is hoop else V(0, 0, 1), 45); t = t.optimalBoundingBox(False)      # the hoop lies diagonally on the bed
        w = max(t.XLength, t.YLength if b is base else t.ZLength); check(w <= 225, f"{b.Label}: turned 45 degrees it takes {w:.0f} x {w:.0f}, a 235 bed with 5 to spare all round")
    plain = lambda b: (lambda q: (q.importBrepFromString(b.Shape.exportBrepToString()), q)[1])(Part.Shape()).Solids[0]     # without the history's names
    h, a = plain(hoop), plain(base); g = standins()
    up = PAD_T - p["DIMPLE_DEEP"]; check(up >= 1, f"the feet stick out {up:.1f}: the stand is {p['HOOP_TOP'] + up:.0f} high on them")
    ring = p["BASE_RAD"] - 0.5 - math.hypot(p["DIMPLE_AT"], p["DIMPLE_AT"]) - p["DIMPLE_RAD"]; check(ring >= 1.7, f"{ring:.1f} of wall between a dimple and the base's edge (want 4 lines)")
    check(p["TRAY_FLOOR"] - p["DIMPLE_DEEP"] >= 2, f"{p['TRAY_FLOOR'] - p['DIMPLE_DEEP']:.1f} of floor above the dimples, so the tray stays tight")
    # the slot's rounded corners and the cord meet the hoop as it is printed: with 0.5 off the edges of its front and back
    h = printchamfer.chamfer(h, V(0, 1, 0), bottom=0.5, top=0.5, step=0.2, exact=True)[0].Solids[0]; seat, top, low = heights(); env = g["glass_envelope"]
    lie = lambda s: (lambda c: (c.transformShape(FreeCAD.Placement(V(0, 0, p["HOOP_T"] / 2), FreeCAD.Rotation()).multiply(LIE).toMatrix()), c)[1])(s.copy())
    pr, ss = lie(h), [lie(plain(b)) for b in sup]; bad = bs.check(pr, ss, PROF, out=(0, 0, -1), names=[b.Label for b in sup])
    check(len(ss) == 1 and not bad, f"the break-off support stands on the bed, {PROF['gap_layers']} empty layer under the hook, and comes out downwards {bad}")
    stood = Part.makeCompound([plain(b) for b in sup])
    m = MeshPart.meshFromShape(Shape=Part.makeCompound(ss), LinearDeflection=0.02, AngularDeflection=0.1); q = pr.optimalBoundingBox(False)
    m.translate(-(q.XMin + q.XMax) / 2, -(q.YMin + q.YMax) / 2, 0); m.write(OUT + "/terrarium_stand-Hoop-supports.stl")        # in the place of partchain.sh's Hoop STL
    check(h.common(a).Volume < 0.01, "the foot sits in the slot without overlap"); check(abs(h.BoundBox.ZMin - p["FOOT_Z"]) < 1e-6, "the foot rests on the slot's floor")
    for n in ("glass", "cord", "pearls", "vines", "screws", "nuts", "feet"):
        v = g[n].common(h).Volume + g[n].common(a).Volume; check(v < 0.05, f"{n} clear of the stand ({v:.2f} mm3; nearest {min(g[n].distToShape(h)[0], g[n].distToShape(a)[0]):.2f})")
    side = env.distToShape(h.common(Part.makeBox(300, 300, seat - 45, V(-150, -150, 0))))[0]
    check(side >= 12, f"room for the glass, sides and below: {side:.1f} (want 12)")
    under = low - (p["HOOP_LOW"] + p["BAND"]); check(under >= 15, f"glass hangs {under:.1f} above the hoop's inside, {low + up:.1f} above the counter")
    check(low - VINES > p["TRAY_FLOOR"], f"today's vines end {low - VINES - p['TRAY_FLOOR']:.1f} above the tray")
    # the cord goes on over the tip: a ball as thick as the thickest cord must pass from outside the tip, over it, into the bend
    for x, z in ((p["HOOK_IN"] + p["HOOK_BAR"] / 2, p["HOOK_Z"] + p["HOOK_LIP"] + p["HOOK_BAR"] / 2 + 2.3), (p["HOOK_IN"] + p["HOOK_BAR"] + 2.3, p["HOOK_Z"]), (0, seat + 2.1)):
        v = h.common(Part.makeSphere(2.0, V(x, 0, z))).Volume; check(v < 0.01, f"a 4 mm cord passes at x {x:.1f}, z {z:.1f}")
    # tipping: everything's weight acts on the middle line, so the narrowest support is the line between two feet, taken through their middles
    kg = lambda s, fill: s.Volume * fill * 1.27e-6; arm = p["DIMPLE_AT"]
    mh, mb = kg(h, .45), kg(a, .5); W = mh + mb + GLASS_KG
    zg = (mh * h.CenterOfMass.z + mb * a.CenterOfMass.z + GLASS_KG * (low + 45)) / W + up
    push = W * 9.81 * arm / (p["HOOP_TOP"] + up); deg = math.degrees(math.atan(arm / zg)); check(deg >= 25, f"tips at {deg:.0f} degrees, centre of mass {zg:.0f} up; a push of {push:.1f} N at the top")
    e = (W - GLASS_KG) * 9.81 * arm / (p["HOOP_TOP"] + up); log(f"info  empty stand: {W - GLASS_KG:.2f} kg, a push of {e:.1f} N at the top tips it")
    # stress by hand, at 3 x the assumed weight on the hook and the tipping push on the hoop
    F = 3 * GLASS_KG * 9.81; bar, T, t = p["HOOK_BAR"], p["HOOP_T"], p["HOOK_T"]
    sh_ = F * (p["HOOK_IN"] + bar / 2) / (t * bar ** 2 / 6) + F / (t * bar); log(f"info  hook at 3 x {GLASS_KG} kg: {sh_:.1f} MPa, along the layers"); check(sh_ < 10, "the hook carries 3 x the glass with plenty to spare (PETG gives at about 45 MPa)")
    M = push * (p["HOOP_TOP"] - p["BOSS_TOP"]); wall = p["BOSS_Y"] - T / 2 - p["SLOT_GAP"]; Fw = M / 6.7
    log(f"info  hoop pushed until it tips: {M / (2 * p['BAND'] * T ** 2 / 6):.1f} MPa along the layers; base's slot wall {Fw * 6.7 / (2 * p['FOOT_X'] * wall ** 2 / 6):.1f} MPa across them")
    check(abs((p["HEAD_DEEP"] + 16) - (p["NUT_Z"] + 2.42)) > 1 and p["HEAD_DEEP"] + 16 < p["SCREW_END"] - 1, "M3x16 goes right through the nut and doesn't bottom out")
    check(p["NUT_Z"] + p["NUT_T"] < p["BOSS_TOP"], "the nut pockets are hidden, and the nuts locked in, by the slot")
    log(f"info  cord: loop length seat to ring {seat - top:.0f} mm, all round {g['cord'].Volume / (math.pi * CORD ** 2 / 4):.0f} mm plus the knot")
    doc.License = "CC-BY-NC-4.0"; doc.LicenseURL = "https://creativecommons.org/licenses/by-nc/4.0/"; doc.CreatedBy = "dvystrcil"
    doc.saveAs(OUT + "/terrarium_stand.FCStd")
    for n in ("Hoop", "Base"): shutil.copy(f"{HERE}/terrarium_stand-{n}.print.json", OUT)
    # partchain.sh checks every body, and a support is no part: it gets a copy without them
    c = OUT + "/chain"; os.makedirs(c, exist_ok=True)
    for n in [b.Name for b in sup]: b = doc.getObject(n); b.removeObjectsFromDocument(); doc.removeObject(n)
    doc.recompute(); doc.saveAs(c + "/terrarium_stand.FCStd")
    for n in ("Hoop", "Base"): shutil.copy(f"{HERE}/terrarium_stand-{n}.print.json", c)
    r = OUT + "/render"; os.makedirs(r, exist_ok=True); del g["glass_envelope"]
    g["counter"] = Part.makeBox(2400, 720, 20, V(-1200, -430, -20 - up)); g["wall"] = Part.makeBox(2400, 10, 1000, V(-1200, 290, 0))
    shp = dict(g, hoop=h, base=a, supports=stood)
    for n, s in shp.items(): MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.12).write(f"{r}/{n}.stl")
    col = {"hoop": (.62, .58, .50), "base": (.62, .58, .50), "glass": (.85, .95, .95), "soil": (.05, .025, .012), "cord": (.05, .05, .05), "vines": (.12, .25, .04), "pearls": (.16, .42, .05),
           "screws": (.6, .6, .6), "nuts": (.6, .6, .6), "feet": (.75, .78, .78), "supports": (.85, .35, .08), "counter": (.45, .42, .38), "wall": (.16, .24, .25)}
    bk = {n: {"material": "Steel" if n in ("screws", "nuts") else "PETG", "color": col[n], "labels": [n]} for n in shp}; bk["glass"]["transparency"] = 0.8
    pl = ["glass", "soil", "cord", "vines", "pearls"]; room = ["counter", "wall"]
    vw = [{"name": "in_place", "pos": (260, -640, 300), "look": (0, 0, 128), "lens_mm": 78, "ev": -2.0, "hide": ["supports"]},
          {"name": "front", "pos": (0, -760, 150), "look": (0, 0, 128), "lens_mm": 88, "ev": -2.0, "hide": ["supports"]},
          {"name": "side", "pos": (700, -120, 180), "look": (0, 0, 112), "lens_mm": 65, "hide": ["wall", "supports"]},
          {"name": "alone", "pos": (-330, -560, 360), "look": (0, 0, 105), "lens_mm": 60, "hide": pl + ["supports"]},
          {"name": "hook", "pos": (120, -200, 262), "look": (0, 0, 232), "lens_mm": 75, "ev": -2.0, "hide": ["supports"]},
          {"name": "supports", "pos": (110, -190, 265), "look": (0, 0, 234), "lens_mm": 90, "hide": pl + room},
          {"name": "under", "pos": (150, -420, -330), "look": (0, 0, 60), "lens_mm": 55, "hide": pl + room + ["supports"]}]
    json.dump({"model": "stand", "buckets": bk, "lights": [], "camera": None, "views": vw}, open(r + "/scene.json", "w"))

if os.environ.get("STAND_LIB") != "1":
    try: main()
    except Exception: log("FAIL  " + traceback.format_exc()); FAILS.append("crash")
    log("stand: " + ("OK" if not FAILS else f"FAILED {len(FAILS)}"))
    open(OUT + "/stand.log", "w").write("\n".join(LOG) + "\n"); os._exit(bool(FAILS))
