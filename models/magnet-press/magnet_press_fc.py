# A hand press and an anvil that put 6x3 mm magnets into a printed part, all with the same pole facing the same way.
# The anvil goes under the hole, on the side the magnet stops at. Two magnets in it pull a loose magnet in one way round, and push
# it back out the other way round. The press is plain plastic. Three parts, one file each: anvil, plug, press. Licence: CC BY-NC 4.0.
#
# Frames: anvil: Z 0 = table = print bed, the hole's axis = Z, the key points to -Y. Plug and press: standing as printed, Z = axis.
# Where the numbers come from: the lite-92 dock plates of the VT350 (vt350, cad/parts/dock_plates_fc.py), measured 2026-12-25:
#   the way in is 6.82 wide, then a hex 5.82 across flats for 3.1; the lip is 11.6 deep at most, so a seated magnet's back is 8.6 deep
#   the keyslot: 2.0 deep, 4.5 wide, and a round 7.3 wide to get in by, its centre 6.0 from the magnet's axis at every hook
#   beside a hole the dock stands up to 14.6 above the pad's face, no nearer than 14.98 to the axis
# Run (FreeCAD 26.3; needs Print Preflight 0.8.0 or newer, PRINT_PREFLIGHT to point elsewhere): see README.md here.
#   PRESS_FROM=<dir>    check the edited .FCStd files in that folder instead of building from this script
#   PRESS_OUT=<dir>     where the output goes (default ~/Documents/magnet-press; never into git)
#   PRESS_DOCKS=<dir>   slot1-fixed.step .. slot5-fixed.step: also try the tool at every hole of the real docks
import os, sys, math, traceback, zipfile
sys.path.insert(0, os.environ.get("PRINT_PREFLIGHT", os.path.expanduser("~/Code/fc-print-preflight")))
import FreeCAD, Part, Sketcher
from print_preflight.chain import paramdoc as pd
V = FreeCAD.Vector
OUT = os.environ.get("PRESS_OUT", os.path.expanduser("~/Documents/magnet-press")); os.makedirs(OUT, exist_ok=True)
FROM, DOCKS = os.environ.get("PRESS_FROM"), os.environ.get("PRESS_DOCKS")
LOG, FAILS = [], []
def log(s): LOG.append(s); os.write(1, (s + "\n").encode())
def check(ok, m):
    log(("ok    " if ok else "FAIL  ") + m)
    if not ok: FAILS.append(m)

ANVIL = {
    "BASE_RAD": (25.0, "foot on the table"), "BASE_H": (4.0, "foot thickness"),
    "SKIRT": (3.0, "45 degree slope between foot and post"),
    "POST_RAD": (13.0, "post: the nearest thing beside a hole is 14.98 from its axis"),
    "TOP_Z": (22.0, "the pad lies here: 18 above the foot, the dock stands 14.6 past its pad"),
    "FLOOR": (0.6, "plastic between the magnets and the pad, 3 layers"),
    "MAG_RAD": (3.2, "bore for the 6 mm magnets, 6.4 wide"),
    "KEY_H": (1.6, "key height: the keyslot is 2.0 deep, so it never touches the pressed magnet"),
    "KEY_RAD": (3.5, "round of the key: the keyslot's round is 7.3 wide"),
    "KEY_Y": (6.0, "keyslot's round to the magnet's axis"),
    "BAR_HW": (2.1, "bar of the key, half width: the keyslot is 4.5 wide"),
    "BAR_END": (1.0, "the bar ends this far before the magnet's axis"),
    "DOT_RAD": (1.5, "dot for paint: marks which pole is up"), "DOT_Y": (20.5, "dot to the axis"), "DOT_D": (0.6, "dot depth"),
}
PLUG = {
    "PLUG_L": (14.6, "bore 21.4 - two magnets 6.0 - 0.8 room"),
    "HEX_AF": (5.72, "across flats. Its corners are 6.60 wide: they bite in the 6.4 bore. 4 printed lines round the hole"),
    "HOLE_RAD": (1.25, "turn an M3 screw into this 2.5 hole to pull the plug out"),
}
PRESS = {
    "TIP_L": (10.6, "tip: 8.6 to a seated magnet's back + 2.0 so that the handle stays off the part"),
    "NOSE_L": (1.2, "nose"), "NOSE_RAD": (2.7, "nose: clears the hex, 5.82 across flats"),
    "TIP_RAD": (3.1, "tip: 6.2 in a 6.82 hole"), "ROOT": (1.8, "45 degree root of the tip, stays outside the hole"),
    "HAND_Z": (50.0, "handle length"), "NECK_RAD": (10.0, "where the fingers go"), "NECK_Z": (28.0, "top of the slope"),
    "PALM_RAD": (16.0, "palm knob"), "PALM_Z": (14.0, "knob's straight side ends"), "EDGE": (2.0, "palm edge, across"), "EDGE_Z": (3.4, "palm edge, up: 60 degrees"),
}

def poly(b, name, fr, pts):
    """closed outline of straight lines, each corner placed by two dimensions from the origin (bound to the sheet)"""
    sk = pd._sketch(b, name, fr); n = len(pts); p = [V(pd._v(x), pd._v(y), 0) for x, y in pts]
    ln = [sk.addGeometry(Part.LineSegment(p[i], p[(i + 1) % n]), False) for i in range(n)]
    for i in range(n): sk.addConstraint(Sketcher.Constraint("Coincident", ln[i - 1], 2, ln[i], 1))
    for i, (x, y) in enumerate(pts):
        pd._distance(sk, "DistanceX", ln[i], 1, x, f"{name}_{i}_x"); pd._distance(sk, "DistanceY", ln[i], 1, y, f"{name}_{i}_y")
    return sk
F = lambda z=0.0: pd.frame(V(0, 0, pd._v(z)), V(1, 0, 0), V(0, 1, 0))
def at(sk, z): sk.setExpression(".Placement.Base.z", z.expr); return sk

def anvil(doc):
    P = pd.params(doc, ANVIL); b = doc.addObject("PartDesign::Body", "Anvil"); c = [(0.0, 0.0)]
    pd.pad(b, pd.circles(b, "FootSketch", F(), c, P.BASE_RAD), P.BASE_H, name="Foot")
    s = pd.pad(b, at(pd.circles(b, "SkirtSketch", F(P.BASE_H), c, P.POST_RAD + P.SKIRT), P.BASE_H), P.SKIRT, name="Skirt"); s.TaperAngle = -45
    pd.pad(b, pd.circles(b, "PostSketch", F(), c, P.POST_RAD), P.TOP_Z, name="Post")
    pd.pad(b, at(pd.circles(b, "KeyRoundSketch", F(P.TOP_Z), [(0.0, -P.KEY_Y)], P.KEY_RAD), P.TOP_Z), P.KEY_H, name="KeyRound")
    pd.pad(b, at(poly(b, "KeyBarSketch", F(P.TOP_Z), [(-P.BAR_HW, -P.KEY_Y), (P.BAR_HW, -P.KEY_Y), (P.BAR_HW, -P.BAR_END), (-P.BAR_HW, -P.BAR_END)]), P.TOP_Z), P.KEY_H, name="KeyBar")
    pd.pocket(b, pd.circles(b, "MagnetSketch", F(), c, P.MAG_RAD), P.TOP_Z - P.FLOOR, reversed=True, name="MagnetBore")
    pd.pocket(b, at(pd.circles(b, "DotSketch", F(P.BASE_H), [(0.0, -P.DOT_Y)], P.DOT_RAD), P.BASE_H), P.DOT_D, name="PoleDot")
    return b

def plug(doc):
    P = pd.params(doc, PLUG); b = doc.addObject("PartDesign::Body", "Plug"); r = P.HEX_AF * 0.57735; h = P.HEX_AF / 2
    pd.pad(b, poly(b, "HexSketch", F(), [(r, 0.0), (r / 2, h), (-r / 2, h), (-r, 0.0), (-r / 2, -h), (r / 2, -h)]), P.PLUG_L, name="Hex")
    pd.pocket(b, pd.circles(b, "PullSketch", F(), [(0.0, 0.0)], P.HOLE_RAD), name="PullHole")
    return b

def press(doc):
    P = pd.params(doc, PRESS); b = doc.addObject("PartDesign::Body", "Press"); top = P.HAND_Z + P.TIP_L; no = top - P.NOSE_L
    pts = [(0.0, 0.0), (P.PALM_RAD - P.EDGE, 0.0), (P.PALM_RAD, P.EDGE_Z), (P.PALM_RAD, P.PALM_Z), (P.NECK_RAD, P.NECK_Z), (P.NECK_RAD, P.HAND_Z),
           (P.TIP_RAD + P.ROOT, P.HAND_Z), (P.TIP_RAD, P.HAND_Z + P.ROOT), (P.TIP_RAD, no), (P.NOSE_RAD, no), (P.NOSE_RAD, top), (0.0, top)]
    sk = poly(b, "ProfileSketch", pd.frame(V(0, 0, 0), V(1, 0, 0), V(0, 0, 1)), pts)
    r = b.newObject("PartDesign::Revolution", "Turned"); r.Profile = sk; r.ReferenceAxis = (sk, ["V_Axis"]); r.Angle = 360; sk.Visibility = False
    return b

def cyl(r, z0, z1, x=0, y=0): return Part.makeCylinder(r, z1 - z0, V(x, y, z0))
def hole(h):
    """a pad h thick with the dock's hole, as the dock lies when printed: back at Z 0, keyslot on top. For the checks"""
    lip = h - 2.0; rc = 5.82 * 0.57735; s = Part.makeBox(20, 26, h, V(-10, -15, 0))
    hx = Part.Face(Part.makePolygon([V(rc * math.cos(k * math.pi / 3), rc * math.sin(k * math.pi / 3), 0) for k in range(7)])).extrude(V(0, 0, lip))
    z0 = lip - 3.1 - 0.5; way = cyl(rc + 0.05, 0, z0).fuse(Part.makeCone(rc + 0.05, rc - 0.45, 0.5, V(0, 0, z0)))
    slot = cyl(3.65, lip, h, 0, -6).fuse(cyl(2.25, lip, h, 0, -1.65)).fuse(Part.makeBox(4.5, 4.35, 2, V(-2.25, -6, lip)))
    return s.cut(hx).cut(way).cut(slot)
def tool_at(S, x, y, face, lip):
    """the anvil under a hole and the press on its seated magnet, in the dock's frame (the dock lies upside down on the anvil)"""
    a = S["anvil"].copy(); a.rotate(V(0, 0, 0), V(0, 1, 0), 180); a.translate(V(x, y, face + ANVIL_TOP))
    p = S["press"].copy(); p.translate(V(x, y, lip - 3.0 - p.BoundBox.ZMax)); return a, p
ANVIL_TOP = ANVIL["TOP_Z"][0]

def try_tool(S, part, x, y, face, lip, name):
    a, p = tool_at(S, x, y, face, lip); va, vp = part.common(a).Volume, part.common(p).Volume; m = cyl(3.0, lip - 3.0, lip, x, y)
    check(va < 0.01, f"{name}: the anvil clears it ({va:.3f} mm3) and its pad lies on the post")
    check(vp < 0.01, f"{name}: the press reaches the seated magnet, {lip - 3:.1f} deep, and touches nothing else ({vp:.3f} mm3)")
    gap = a.distToShape(m)[0]; check(0.3 < gap, f"{name}: the key stays {gap:.2f} off the magnet")
    lift = part.common(a.translated(V(0, 0, -0.3))).Volume; check(lift > 1, f"{name}: the pad rests on the anvil")
    for d in (V(0.4, 0, 0), V(0, 0.4, 0), V(0, -0.4, 0)): check(part.common(a.translated(d)).Volume > 0.01, f"{name}: the key stops it within 0.4 towards {tuple(d)}")

def main():
    S = {}
    for n, f in (("anvil", anvil), ("plug", plug), ("press", press)):
        if FROM: doc = FreeCAD.openDocument(f"{FROM}/magnet_{n}.FCStd"); b = next(o for o in doc.Objects if o.isDerivedFrom("PartDesign::Body")); log(f"info  checking {FROM}/magnet_{n}.FCStd")
        else: doc = FreeCAD.newDocument("magnet_" + n); b = f(doc)
        doc.recompute(); sk = [o for o in b.Group if o.isDerivedFrom("Sketcher::SketchObject")]
        bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)] + [o.Label for o in b.Group if "Invalid" in o.State or "Error" in o.State]
        s = S[n] = b.Shape.copy(); q = s.BoundBox
        check(not bad and s.isValid() and len(s.Solids) == 1, f"{n}: {len(sk)} sketches fully constrained, one valid solid, {s.Volume:.0f} mm3, {q.XLength:.1f} x {q.YLength:.1f} x {q.ZLength:.1f} {bad}")
        if FROM: continue
        doc.License = "CC-BY-NC-4.0"; doc.LicenseURL = "https://creativecommons.org/licenses/by-nc/4.0/"; doc.CreatedBy = "dvystrcil"
        doc.Comment = "Test-printed 2026-12-25: three magnets pressed in, same pole, flush. " + {"anvil": "Goes under the hole; two 6x3 magnets inside, the plug behind them.", "plug": "Holds the anvil's two magnets.", "press": "Pushes the magnet down to the lip."}[n]
        dst = f"{OUT}/magnet_{n}.FCStd"; doc.saveAs(dst); x = zipfile.ZipFile(dst).read("Document.xml").decode()
        check("CC-BY-NC-4.0" in x and "/home/" not in x, f"{n}: saved with its licence, no local paths")
    # the anvil's inside: two magnets, then the plug
    m = cyl(3.0, 15.4, 21.4); g = S["plug"].copy(); g.translate(V(0, 0, 0.3))
    check(S["anvil"].common(m).Volume < 0.01, "two magnets fit under the anvil's floor"); check(g.common(m).Volume < 0.01, "the plug, 0.3 up inside the foot, leaves them room")
    v = S["anvil"].common(g).Volume; check(0.5 < v < 8, f"the plug's six corners bite in the bore ({v:.1f} mm3)")
    for h in (13.6, 13.4, 6.0): try_tool(S, hole(h), 0, 0, h, h - 2.0, f"pad {h}")
    for i in range(1, 6) if DOCKS else ():
        d = Part.read(f"{DOCKS}/slot{i}-fixed.step"); ax = sorted({(round(f.Surface.Center.x, 3), round(f.Surface.Center.y, 3)) for f in d.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 3.410177) < 1e-3})
        check(len(ax) == 3, f"slot {i}: three magnet holes")
        for x, y in ax: face = d.common(cyl(5, -1, 60, x, y)).BoundBox.ZMax; try_tool(S, d, x, y, face, face - 2.0, f"slot {i} hole ({x}, {y})")

if os.environ.get("PRESS_LIB") != "1":
    try: main()
    except Exception: log("FAIL  " + traceback.format_exc()); FAILS.append("crash")
    log("magnet press: " + ("OK" if not FAILS else f"FAILED {len(FAILS)}"))
    open(OUT + "/magnet_press.log", "w").write("\n".join(LOG) + "\n"); os._exit(bool(FAILS))
