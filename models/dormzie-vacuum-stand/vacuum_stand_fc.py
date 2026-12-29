# Desk stand for a Dormzie VC029 cordless hand vacuum: it stands nose down in a cup, with three sockets for its tools.
#
# How it holds: the rounded shoulder of the dust cup rests on a 45 degree seat, which centres it whatever its exact
# diameter. The nozzle hangs free in the well under the seat. The front of the cup is open for the dust cup's latch.
#
# The charging port is on the tip of the handle, so at the top here (owner, 2026-12-25). The cable comes down behind the stand
# and through a hook on the base: a snag then pulls on the base, not on the top of the handle, where 1.2 N would tip it.
# The hook's mouth is at its side, across both pulls (up to the handle, back to the wall). The cable leaves under the rear
# finger, whose underside climbs at 60 degrees from the hook's root, so it prints without support.
#
# Sizes of the vacuum, scaled off the owner's photos (2026-12-25), NOT measured with callipers: nozzle 35 (a ruler lay on
# it), 28 long; body about 75 (the shop's listing says 76.2); shoulder radius about 18; latch 17 wide, from 4 to 48 above the
# body's lower end; tool ends about 32. Total length 389 is the listing's. The owner then checked the fits against the real
# vacuum, tools and cable (2026-12-25): all good, about 1.5 all round each tool.
#
# Run: freecadcmd $PWD/vacuum_stand_fc.py , then ~/Code/fc-print-preflight/partchain.sh (Print Preflight 0.8.0 or newer) on the .FCStd it writes.
# Output: ~/Documents/dormzie-vacuum-stand (STAND_OUT). STAND_FROM=<edited .FCStd> checks a file edited by hand.
# Frame: Z up, the bed and the desk at 0; the vacuum's axis at x = y = 0; the front (latch side) is -Y.
import json, math, os, shutil, sys, traceback
import FreeCAD, Part, MeshPart, Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("PRINT_PREFLIGHT", os.path.expanduser("~/Code/fc-print-preflight")))
from print_preflight.chain import paramdoc as pd, printchamfer

V = FreeCAD.Vector
OUT = os.environ.get("STAND_OUT", os.path.expanduser("~/Documents/dormzie-vacuum-stand")); os.makedirs(OUT, exist_ok=True)
LOG, FAILS = [], []

# Heights are whole 0.2 layers, as printcheck counts them. Walls are whole lines: 3.24 = 8, 2.43 = 6.
PARAMS = {
    "BASE_T": (5.0, "base plate thickness"),
    "WELL_DIA": (56.0, "well under the seat: the nozzle (35) hangs free in it"),
    "CUP_DIA": (78.0, "cup bore: the body (75 to 76) plus room to drop it in"),
    "CUP_WALL": (3.24, "cup wall, 8 lines"),
    "SEAT_Z": (45.0, "lower rim of the seat; the slot's floor"),
    "CUP_Z": (95.0, "top of the cup"),
    "SLOT_W": (40.0, "front opening: the latch (17) and a finger each side"),
    "SLOT_R": (12.0, "round at the slot's lower corners"),
    "SOCK_DIA": (35.0, "tool socket bore: tool ends are about 32"),
    "SOCK_WALL": (2.43, "socket wall, 6 lines"),
    "SOCK_Z": (45.0, "top of the sockets"),
    "SOCK_X": (76.0, "side sockets, from the vacuum's axis"),
    "SOCK_Y": (72.0, "rear socket, behind the vacuum's axis"),
    "ARM_X": (102.0, "base: half its width"),
    "ARM_Y": (26.0, "base: half the depth of the side arms"),
    "COL_X": (48.0, "base: half the width of the middle"),
    "FRONT_Y": (80.0, "base: how far it reaches to the front"),
    "REAR_Y": (98.0, "base: how far it reaches to the rear"),
    "BASE_R": (12.0, "base: corner rounds"),
    "CLIP_X": (29.5, "cable hook: its bore, right of the vacuum's axis"),
    "CLIP_Y": (90.0, "cable hook: its bore, behind the vacuum's axis"),
    "CLIP_DIA": (5.0, "cable hook: bore, for a cable up to about 4.5"),
    "CLIP_MOUTH": (3.0, "cable hook: mouth, a thicker cable is pushed through it"),
    "CLIP_WALL": (2.43, "cable hook: fingers, 6 lines"),
    "CLIP_ROOT": (5.0, "cable hook: solid behind the bore"),
    "CLIP_TIP": (4.5, "cable hook: from the bore's axis to the finger tips"),
    "CLIP_Z": (32.0, "cable hook: its top"),
    "CLIP_EXIT": (5.0, "cable hook: exit under the rear finger, height at the root"),
    "CLIP_RISE": (12.2, "cable hook: how far the exit's roof climbs to the tip (60 degrees)"),
    "ROOT_R": (4.0, "blend where the cup and sockets meet the base"),
}


def log(m): print(m, flush=True); LOG.append(m)
def check(ok, m):
    log(("ok    " if ok else "FAIL  ") + m)
    if not ok: FAILS.append(m)


def slope(body, name, placement, x0, x1, low, z0, z1):
    """A closed four-sided outline: upright sides at x0 and x1, a level floor at low, a roof from (x0, z0) to (x1, z1)."""
    sk = pd._sketch(body, name, placement); v = pd._v; C = Sketcher.Constraint
    q = [V(v(x), v(y), 0) for x, y in ((x0, low), (x1, low), (x1, z1), (x0, z0))]
    g = [sk.addGeometry(Part.LineSegment(q[i], q[(i + 1) % 4]), False) for i in range(4)]
    for i in range(4): sk.addConstraint(C("Coincident", g[i], 2, g[(i + 1) % 4], 1))
    sk.addConstraint(C("Horizontal", g[0])); sk.addConstraint(C("Vertical", g[1])); sk.addConstraint(C("Vertical", g[3]))
    for kind, geo, pos, val, n in (("DistanceX", g[0], 1, x0, "x0"), ("DistanceX", g[0], 2, x1, "x1"), ("DistanceY", g[0], 1, low, "low"),
                                   ("DistanceY", g[2], 1, z1, "tip"), ("DistanceY", g[2], 2, z0, "root")):
        pd._distance(sk, kind, geo, pos, val, f"{name}_{n}")
    return sk


def build(doc):
    P = pd.params(doc, PARAMS); b = doc.addObject("PartDesign::Body", "Stand")
    X, Y, Z, O = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1), V(0, 0, 0)
    xy = pd.frame(O, X, Y)
    def at(sk, name): sk.setExpression(".Placement.Base.z", "Params." + name); return sk
    level = lambda name: pd.frame(V(0, 0, PARAMS[name][0]), X, Y)
    r = P.BASE_R
    pts = [(-P.COL_X, -P.FRONT_Y), (P.COL_X, -P.FRONT_Y), (P.COL_X, -P.ARM_Y), (P.ARM_X, -P.ARM_Y), (P.ARM_X, P.ARM_Y), (P.COL_X, P.ARM_Y),
           (P.COL_X, P.REAR_Y), (-P.COL_X, P.REAR_Y), (-P.COL_X, P.ARM_Y), (-P.ARM_X, P.ARM_Y), (-P.ARM_X, -P.ARM_Y), (-P.COL_X, -P.ARM_Y)]
    pd.pad(b, pd.outline(b, "Base", xy, [(q, r) for q in pts]), P.BASE_T, name="Base_pad")
    pd.pad(b, pd.circles(b, "Cup", xy, [(0.0, 0.0)], P.CUP_DIA / 2 + P.CUP_WALL), P.CUP_Z, name="Cup_pad")
    socks = [(P.SOCK_X, 0.0), (-P.SOCK_X, 0.0), (0.0, P.SOCK_Y)]
    pd.pad(b, pd.circles(b, "Sockets", xy, socks, P.SOCK_DIA / 2 + P.SOCK_WALL), P.SOCK_Z, name="Sockets_pad")
    pd.pocket(b, at(pd.circles(b, "Cup_bore", level("CUP_Z"), [(0.0, 0.0)], P.CUP_DIA / 2), "CUP_Z"),
              P.CUP_Z - P.SEAT_Z - (P.CUP_DIA - P.WELL_DIA) / 2, name="Cup_bore_cut")
    pd.pocket(b, at(pd.circles(b, "Well", level("CUP_Z"), [(0.0, 0.0)], P.WELL_DIA / 2), "CUP_Z"), P.CUP_Z - P.BASE_T, name="Well_cut")
    # the seat: a circle at the cup's floor, cut down to the well with its sides leaning in at 45 degrees
    seat = pd.circles(b, "Seat", pd.frame(V(0, 0, PARAMS["SEAT_Z"][0] + 11), X, Y), [(0.0, 0.0)], P.CUP_DIA / 2)
    seat.setExpression(".Placement.Base.z", "Params.SEAT_Z + (Params.CUP_DIA - Params.WELL_DIA) / 2")
    s = pd.pocket(b, seat, (P.CUP_DIA - P.WELL_DIA) / 2, name="Seat_cut"); s.TaperAngle = -45
    pd.pocket(b, at(pd.circles(b, "Socket_bores", level("SOCK_Z"), socks, P.SOCK_DIA / 2), "SOCK_Z"), P.SOCK_Z - P.BASE_T, name="Socket_cut")
    slot = pd.outline(b, "Slot", pd.frame(O, X, Z), [((-P.SLOT_W / 2, P.SEAT_Z), P.SLOT_R), ((P.SLOT_W / 2, P.SEAT_Z), P.SLOT_R),
                                                      ((P.SLOT_W / 2, P.CUP_Z + 5), None), ((-P.SLOT_W / 2, P.CUP_Z + 5), None)])
    pd.pocket(b, slot, P.CUP_DIA, reversed=True, name="Slot_cut")
    x0, x1, half = P.CLIP_X - P.CLIP_DIA / 2, P.CLIP_X + P.CLIP_TIP, P.CLIP_DIA / 2 + P.CLIP_WALL
    pd.pad(b, pd.outline(b, "Clip", xy, [((x0 - P.CLIP_ROOT, P.CLIP_Y - half), 1.5), ((x1, P.CLIP_Y - half), 0.8),
                                         ((x1, P.CLIP_Y + half), 0.8), ((x0 - P.CLIP_ROOT, P.CLIP_Y + half), 1.5)]), P.CLIP_Z, name="Clip_pad")
    pd.pocket(b, at(pd.circles(b, "Clip_bore", level("CLIP_Z"), [(P.CLIP_X, P.CLIP_Y)], P.CLIP_DIA / 2), "CLIP_Z"), P.CLIP_Z - P.BASE_T, name="Clip_bore_cut")
    m = P.CLIP_MOUTH / 2
    pd.pocket(b, at(pd.outline(b, "Clip_mouth", level("CLIP_Z"), [((P.CLIP_X, P.CLIP_Y - m), None), ((x1 + 1, P.CLIP_Y - m), None),
                    ((x1 + 1, P.CLIP_Y + m), None), ((P.CLIP_X, P.CLIP_Y + m), None)]), "CLIP_Z"), P.CLIP_Z - P.BASE_T, name="Clip_mouth_cut")
    ex = slope(b, "Clip_exit", pd.frame(V(0, PARAMS["CLIP_Y"][0], 0), X, Z), x0, x1, P.BASE_T, P.BASE_T + P.CLIP_EXIT, P.BASE_T + P.CLIP_EXIT + P.CLIP_RISE)
    ex.setExpression(".Placement.Base.y", "Params.CLIP_Y")
    cut = pd.pocket(b, ex, half + 1, name="Clip_exit_cut")
    doc.recompute()
    sh, z = b.Shape, PARAMS["BASE_T"][0]
    want = (PARAMS["CUP_DIA"][0] / 2 + PARAMS["CUP_WALL"][0], PARAMS["SOCK_DIA"][0] / 2 + PARAMS["SOCK_WALL"][0])
    names = [f"Edge{i + 1}" for i, e in enumerate(sh.Edges) if isinstance(e.Curve, Part.Circle) and abs(e.BoundBox.ZMin - z) < 1e-4
             and e.BoundBox.ZLength < 1e-4 and min(abs(e.Curve.Radius - w) for w in want) < 1e-4]
    f = b.newObject("PartDesign::Fillet", "Root_blend"); f.Base = (cut, names); f.Radius = PARAMS["ROOT_R"][0]; f.setExpression("Radius", "Params.ROOT_R")
    doc.recompute(); log(f"info  root blend on {len(names)} edges")
    return b


def cyl(r, z0, z1, x=0, y=0): return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


BODY_R, SHOULDER_R, NOZ_R, NOZ_L, LEN = 37.4, 18.0, 17.5, 28.0, 389.0
def vacuum(z, body_r=BODY_R, shoulder=SHOULDER_R, noz_y=0.0):
    """A stand-in for the vacuum, its body's lower end at z: {name: shape}."""
    def rev(pts): return Part.Face(Part.makePolygon([V(x, 0, h) for x, h in pts + pts[:1]])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    dust = cyl(body_r, z, z + 150); e = [e for e in dust.Edges if isinstance(e.Curve, Part.Circle) and e.BoundBox.ZMax < z + 1]; dust = dust.makeFillet(shoulder, e)
    low = dust.common(cyl(60, z, z + 24)); clear = dust.common(cyl(60, z + 24, z + 150))
    top = LEN - NOZ_L
    body = rev([(0, z + 150), (body_r, z + 150), (body_r, z + 215), (21, z + 255), (21, z + top - 6), (15, z + top), (0, z + top)])
    latch = Part.makeBox(17, 6, 44, V(-8.5, -body_r - 2, z + 4))
    return {"vac_low": low, "vac_nozzle": cyl(NOZ_R, z - NOZ_L, z, 0, noz_y).cut(cyl(NOZ_R - 1.5, z - NOZ_L - 1, z - 2, 0, noz_y)), "vac_clear": clear, "vac_body": body, "vac_latch": latch}


def seat_height(G, body_r, shoulder):
    """where the body's lower end comes to rest: its round shoulder tangent to the 45 degree seat"""
    c = body_r - shoulder; k = math.sqrt(0.5); rc = c + shoulder * k
    return G["SEAT_Z"] + (rc - G["WELL_DIA"] / 2) - shoulder * (1 - k), rc


def tools(G):
    z, x, y = G["BASE_T"], G["SOCK_X"], G["SOCK_Y"]
    brush = cyl(16, z, z + 115, -x).fuse(Part.makeBox(44, 70, 22, V(-x - 22, -35, z + 115)))
    crev = cyl(16, z, z + 60, x).fuse(Part.makeBox(12, 26, 150, V(x - 6, -13, z + 60)))
    wide = cyl(16, z, z + 65, 0, y).fuse(Part.makeBox(120, 45, 40, V(-60, y - 22.5, z + 65)))
    return {"tool_brush": brush, "tool_crevice": crev, "tool_wide": wide}


def cable(G, top, r=2.0, bend=6.0):
    """A 4 mm cable: from the handle's tip (height top) over the back, down through the hook, out to the rear."""
    x, y, zl = G["CLIP_X"], G["CLIP_Y"], G["BASE_T"] + r + 0.2
    up = G["CLIP_Z"] + 6
    c = Part.BSplineCurve(); c.interpolate(Points=[V(x, y, up), V(x, 106, up + 45), V(24, 112, 170), V(12, 80, top - 20), V(2, 34, top + 42), V(0, 0, top + 14)],
                                           InitialTangent=V(0, 0, 1), FinalTangent=V(0, 0, -1))
    k = math.sqrt(0.5) * bend
    path = [c.toShape(), Part.makeLine(V(x, y, zl + bend), V(x, y, up)),
            Part.Arc(V(x, y, zl + bend), V(x, y + bend - k, zl + bend - k), V(x, y + bend, zl)).toShape(), Part.makeLine(V(x, y + bend, zl), V(x, 150, zl))]
    out = []
    for e in path:
        t = e.tangentAt(e.FirstParameter); prof = Part.Wire(Part.makeCircle(r, e.valueAt(e.FirstParameter), t))
        out.append(Part.Wire(e).makePipeShell([prof], True, True))
    return {"cable": Part.makeCompound(out), "cable_plug": Part.makeBox(11, 6.5, 14, V(-5.5, -3.25, top))}


def stl(sh, path): MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.03, AngularDeflection=0.12).write(path)


def main():
    src = os.environ.get("STAND_FROM")
    if src: doc = FreeCAD.openDocument(src); b = doc.getObject("Stand"); doc.recompute(); log(f"info  checking {src}")
    else: doc = FreeCAD.newDocument("vacuum_stand"); b = build(doc)
    G = {k: float(doc.getObject("Params").get(k)) for k in PARAMS}
    sk = [o for o in b.Group if o.isDerivedFrom("Sketcher::SketchObject")]
    bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)]
    check(not bad, f"{len(sk)} sketches fully constrained {bad}")
    err = [o.Label for o in b.Group if "Invalid" in o.State or "Error" in o.State]; check(not err, f"every feature recomputes {err}")
    s = b.Shape; bb = s.BoundBox
    check(s.isValid() and len(s.Solids) == 1, f"one valid solid, {s.Volume / 1000:.0f} cm3, {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f}")
    check(bb.XLength <= 225 and bb.YLength <= 225, "fits the 235 x 235 bed"); check(abs(bb.ZMin) < 1e-6, "stands on the bed")
    # material where it should be, none where it shouldn't
    ins = lambda x, y, z: s.isInside(V(x, y, z), 1e-6, False)
    mid = G["SEAT_Z"] + (G["CUP_DIA"] - G["WELL_DIA"]) / 4; rm = (G["CUP_DIA"] + G["WELL_DIA"]) / 4
    check(ins(0, rm + 0.3, mid) and not ins(0, rm - 0.3, mid), "the seat is a 45 degree cone")
    check(not ins(0, -G["CUP_DIA"] / 2 - 1, G["CUP_Z"] - 5) and ins(0, G["CUP_DIA"] / 2 + 1, G["CUP_Z"] - 5), "the slot opens to the front only")
    check(not ins(0, 0, G["BASE_T"] + 1) and ins(0, 0, G["BASE_T"] - 1), "the well has a floor")
    # the vacuum in it, over the whole range the photos leave open
    for br, sr in ((BODY_R, SHOULDER_R), (36.5, 20), (38.3, 14)):
        z, rc = seat_height(G, br, sr); g = vacuum(z, br, sr)
        v = sum(s.common(q).Volume for q in g.values()); low = s.common(g["vac_low"].translated(V(0, 0, -0.3))).Volume
        check(v < 0.5 and low > 1, f"body {2 * br:.1f}, shoulder R{sr}: rests on the seat at diameter {2 * rc:.1f}, clear elsewhere ({v:.2f} mm3; 0.3 lower: {low:.0f})")
        check(z - NOZ_L - G["BASE_T"] > 6, f"  nozzle ends {z - NOZ_L - G['BASE_T']:.1f} above the well's floor")
    z, rc = seat_height(G, BODY_R, SHOULDER_R)
    for d in (-8, 8): check(s.common(vacuum(z, noz_y=d)["vac_nozzle"]).Volume < 0.01, f"nozzle {d} mm off-centre still clears the well")
    lean = math.degrees(math.atan((G["CUP_DIA"] / 2 - BODY_R) / (G["CUP_Z"] - G["SEAT_Z"])))
    check(lean < 3, f"the vacuum can lean {lean:.1f} degrees in the cup")
    # tipping: the shortest way from the vacuum's axis to an edge of the base's footprint, against its centre of mass (assumed 60 % up)
    corner = abs(G["ARM_X"] * (G["FRONT_Y"] - G["ARM_Y"]) + G["ARM_Y"] * (G["ARM_X"] - G["COL_X"])) / math.hypot(G["ARM_X"] - G["COL_X"], G["FRONT_Y"] - G["ARM_Y"])
    reach = min(G["FRONT_Y"], corner, G["REAR_Y"], G["ARM_X"]); cg = z - NOZ_L + 0.6 * LEN
    tip = math.degrees(math.atan(reach / cg)); check(tip > 12, f"tips at {tip:.0f} degrees or more, stand's own weight not counted (centre of mass assumed {cg:.0f} up)")
    log(f"info  a push of {0.6 * 9.81 * reach / (z - NOZ_L + LEN):.1f} N at the very top of a 0.6 kg vacuum tips it to the front, stand's own weight not counted")
    t = tools(G); g = dict(vacuum(z), **t)
    for n, q in t.items():
        v = s.common(q).Volume + sum(q.common(o).Volume for m, o in g.items() if m != n); check(v < 0.01, f"{n} clear of the stand, the vacuum and the other tools ({v:.2f})")
    # the cable: through the hook without touching, held in sideways, and leaving under the rear finger
    top = z - NOZ_L + LEN; cb = cable(G, top); x, y = G["CLIP_X"], G["CLIP_Y"]
    check(all(q.isValid() for q in cb["cable"].Solids) and len(cb["cable"].Solids) == 4, "the stand-in cable is four solid lengths")
    v = {n: s.common(q).Volume for n, q in cb.items()}; check(max(v.values()) < 0.01, f"a 4 mm cable runs from the handle through the hook and out, clear of the stand {v}")
    v = {(n, m): round(q.common(o).Volume, 2) for n, q in cb.items() for m, o in g.items() if q.common(o).Volume > 0.01}
    check(not v, f"the cable is clear of the vacuum and the tools {v}")
    probe = lambda dx, dy: s.common(cyl(2, G["CLIP_Z"] - 6, G["CLIP_Z"] - 1, x + dx, y + dy)).Volume
    check(min(probe(0, 1.5), probe(0, -1.5), probe(-1.5, 0), probe(2.5, 0)) > 0.5, "the hook stops a 4 mm cable on all four sides (the mouth is narrower)")
    roof = math.degrees(math.atan(G["CLIP_RISE"] / (G["CLIP_TIP"] + G["CLIP_DIA"] / 2))); check(roof >= 59.9, f"the exit's roof climbs at {roof:.1f} degrees")
    fin = G["CLIP_Z"] - G["BASE_T"] - G["CLIP_EXIT"] - G["CLIP_RISE"]; check(fin >= 8, f"the rear finger is {fin:.1f} tall at its tip")
    edge = G["REAR_Y"] - y - G["CLIP_DIA"] / 2 - G["CLIP_WALL"]; check(edge > 1.5, f"the hook stands {edge:.1f} inside the base's rear edge")
    g.update(cb)
    doc.License = "CC-BY-NC-4.0"; doc.LicenseURL = "https://creativecommons.org/licenses/by-nc/4.0/"; doc.CreatedBy = "dvystrcil"
    doc.saveAs(OUT + "/vacuum_stand.FCStd"); shutil.copy(HERE + "/vacuum_stand.print.json", OUT)
    # the test print: 14 mm of the cup with the top of its seat, and a slice of one socket
    ring = s.common(Part.makeBox(100, 100, 20.0, V(-50, -50, G["SEAT_Z"] + 5))).translated(V(0, 0, -G["SEAT_Z"] - 5))
    sock = s.common(Part.makeBox(50, 50, 8.0, V(G["SOCK_X"] - 25, -25, G["SOCK_Z"] - 8.0))).translated(V(-G["SOCK_X"], 0, -(G["SOCK_Z"] - 8.0)))
    fl = G["CLIP_Z"] - 9.0
    hook = s.common(Part.makeBox(20, 14, 9.0, V(x - 11, y - 7, fl))).translated(V(62 - x, -y, -fl))
    parts = []
    for n, q in (("cup", ring), ("socket", sock), ("hook", hook)):
        check(q.isValid() and len(q.Solids) == 1, f"test {n}: one solid")
        q, i = printchamfer.chamfer(q, V(0, 0, 1), 0.4 if n == "hook" else 0.5, 0, 0.2); log(f"info  test {n}: {i['bottom']} bed chamfers, skipped {i['skipped']}, failed {i.get('failed')}"); parts.append(q)
    stl(Part.makeCompound(parts), OUT + "/fit-test.stl")
    r = OUT + "/render"; os.makedirs(r, exist_ok=True)
    for n, q in dict(g, stand=s).items(): stl(q, f"{r}/{n}.stl")
    C = {"stand": (0.9, 0.25, 0.03), "vac_clear": (.45, .42, .45), "vac_latch": (.05, .03, .08), "cable": (.75, .75, .72), "cable_plug": (.75, .75, .72)}
    bk = {n: {"material": "PETG", "color": C.get(n, (.02, .02, .02) if n.startswith("vac") else (.06, .06, .07)), "labels": [n]} for n in dict(g, stand=s)}
    vw = [{"name": "in_use", "pos": (600, -1080, 545), "look": (0, 0, 218), "lens_mm": 44},
          {"name": "alone", "pos": (230, -400, 330), "look": (0, 5, 35), "lens_mm": 50, "hide": list(g)},
          {"name": "rear", "pos": (520, 1010, 470), "look": (0, 0, 215), "lens_mm": 44},
          {"name": "hook", "pos": (150, 235, 110), "look": (28, 88, 18), "lens_mm": 60, "hide": [n for n in g if not n.startswith("cable")]}]
    json.dump({"model": "stand", "buckets": bk, "lights": [], "camera": None, "views": vw}, open(r + "/scene.json", "w"))


if os.environ.get("STAND_LIB"): main = lambda: None
try: main()
except Exception: log("FAIL  " + traceback.format_exc()); FAILS.append("crash")
log("vacuum stand: " + ("OK" if not FAILS else f"FAILED {len(FAILS)}"))
if not os.environ.get("STAND_LIB"): open(OUT + "/vacuum_stand.log", "w").write("\n".join(LOG) + "\n"); os._exit(bool(FAILS))
