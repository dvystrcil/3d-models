# An add-on for the vacuum stand: a post for the flexible hose, on a ring that drops over the stand's right tool socket.
#
# How it holds: the ring grips 35 mm of the socket's height, so the stand itself keeps the post upright; a saddle against the
# cup stops it turning. It lifts straight off. The socket still takes its tool. The hose slides down over the post like a sleeve.
# (A foot beside the stand was tried first: nothing held it down, and 30 cm of hose on it would fall over at a touch.)
#
# Sizes of the hose, measured by the owner (2026-12-26): inside about 25 at both ends, 305 long, stiff enough to stand upright.
# Its outside (34) is a guess, used only to keep clear of the tools. The fits are checked on the print-ready stand itself.
#
# Run after vacuum_stand_fc.py and partchain.sh: freecadcmd $PWD/hose_post_fc.py , then partchain.sh on the .FCStd it writes.
# HOSE_PROVE=1 breaks the part in known ways instead, and fails unless the matching check notices each one.
# HOSE_FROM=<edited .FCStd> checks a file edited by hand. Frame: x and y are the stand's (the vacuum's axis at 0, front -Y); z = 0
# is the part's underside, which rests on the stand's base plate, 5 above the desk.
import math, os, shutil, sys, traceback
os.environ["STAND_LIB"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import FreeCAD, Part
import vacuum_stand_fc as S
pd, printchamfer, V, OUT, log, check, cyl = S.pd, S.printchamfer, FreeCAD.Vector, S.OUT, S.log, S.check, S.cyl

PARAMS = {
    "SOCK_AT": (76.0, "the stand's right socket, from the vacuum's axis (SOCK_X there)"),
    "SOCK_OUT": (19.93, "the stand's socket: outside radius"),
    "CUP_OUT": (42.24, "the stand's cup: outside radius"),
    "FIT": (0.3, "gap round the socket: it drops on by hand"),
    "SAD_FIT": (0.4, "gap between the saddle and the cup"),
    "RING_T": (6.08, "ring wall: 2.3 of it is left standing beside the relief"),
    "RING_H": (35.0, "ring height; the socket is 40 tall"),
    "RELIEF": (3.8, "relief under the ring and saddle, over the stand's root blends: how wide"),
    "RELIEF_Z": (5.0, "the relief's height; it climbs at 53 degrees, so it needs no support"),
    "SAD_X": (40.0, "saddle: where its horns start"),
    "SAD_END": (60.0, "saddle: where it ends, inside the ring"),
    "SAD_Y": (14.0, "saddle: half its width"),
    "WEB_T": (10.0, "arm from the ring to the post; the hose stands on it"),
    "WEB_HALF": (19.0, "arm: half its width, as wide as the pad"),
    "PAD_DIA": (38.0, "round pad under the hose"),
    "POST_X": (76.0, "post, right of the vacuum's axis"),
    "POST_Y": (54.0, "post, in front of the vacuum's axis"),
    "POST_DIA": (24.0, "post: the hose is about 25 inside"),
    "POST_H": (120.0, "post, above the arm"),
    "WEB_R": (4.0, "blend in the corners where the arm meets the ring"),
    "POST_TIP": (2.5, "lead-in at the post's top"),
    "ROOT_R": (3.0, "blend where the post meets the arm"),
}
BASE = 5.0      # the stand's base plate: this part rests on it
HOSE_IN, HOSE_OUT, HOSE_L = 25.0, 34.0, 305.0


def build(doc, over={}):
    P = pd.params(doc, {k: (over.get(k, v), n) for k, (v, n) in PARAMS.items()}); b = doc.addObject("PartDesign::Body", "HosePost"); v = pd._v
    xy = pd.frame(V(0, 0, 0), V(1, 0, 0), V(0, 1, 0)); bore, wrap = P.SOCK_OUT + P.FIT, P.CUP_OUT + P.SAD_FIT
    def box(n, x0, x1, y0, y1, h, r=None): return pd.pad(b, pd.outline(b, n, xy, [((x0, y0), r), ((x1, y0), r), ((x1, y1), r), ((x0, y1), r)]), h, name=n + "_pad")
    pd.pad(b, pd.circles(b, "Ring", xy, [(P.SOCK_AT, 0.0)], bore + P.RING_T), P.RING_H, name="Ring_pad")
    box("Saddle", P.SAD_X, P.SAD_END, -P.SAD_Y, P.SAD_Y, P.RING_H, 1.0)
    box("Web", P.POST_X - P.WEB_HALF, P.POST_X + P.WEB_HALF, -P.POST_Y, 0.0, P.WEB_T)
    pd.pad(b, pd.circles(b, "Pad", xy, [(P.POST_X, -P.POST_Y)], P.PAD_DIA / 2), P.WEB_T, name="Pad_pad")
    pd.pad(b, pd.circles(b, "Post", xy, [(P.POST_X, -P.POST_Y)], P.POST_DIA / 2), P.WEB_T + P.POST_H, name="Post_pad")
    pd.pocket(b, pd.circles(b, "Bore", xy, [(P.SOCK_AT, 0.0)], bore), name="Bore_cut")
    last = pd.pocket(b, pd.circles(b, "Cup", xy, [(0.0, 0.0)], wrap), name="Cup_cut"); doc.recompute()
    def edge(z, *radii):
        return [f"Edge{i + 1}" for i, e in enumerate(b.Shape.Edges) if isinstance(e.Curve, Part.Circle) and min(abs(e.Curve.Radius - r) for r in radii) < 1e-6
                and e.BoundBox.ZLength < 1e-4 and abs(e.BoundBox.ZMin - z) < 1e-4]
    def dress(kind, name, base, edges, prop, par):
        o = b.newObject("PartDesign::" + kind, name); o.Base = (base, edges); setattr(o, prop, v(par)); o.setExpression(prop, par.expr); doc.recompute(); return o
    up = [f"Edge{i + 1}" for i, e in enumerate(b.Shape.Edges) if isinstance(e.Curve, Part.Line) and e.BoundBox.XLength < 1e-6 and e.BoundBox.YLength < 1e-6 and e.BoundBox.ZMin < 1e-6
          and abs(abs(e.BoundBox.XMin - v(P.POST_X)) - v(P.WEB_HALF)) < 1e-4 and e.BoundBox.YMin > -v(bore + P.RING_T)]
    last = dress("Fillet", "Web_blend", last, up, "Radius", P.WEB_R)
    last = dress("Chamfer", "Relief", last, edge(0, v(bore), v(wrap)), "Size", P.RELIEF); last.ChamferType = "Two distances"
    last.Size2 = v(P.RELIEF_Z); last.setExpression("Size2", P.RELIEF_Z.expr); doc.recompute()
    wide = lambda o: max([f.Surface.SemiAngle for f in o.Shape.Faces if isinstance(f.Surface, Part.Cone)], key=abs)
    if abs(wide(last)) > math.pi / 4: last.FlipDirection = True; doc.recompute()
    last = dress("Chamfer", "Post_tip", last, edge(v(P.WEB_T + P.POST_H), v(P.POST_DIA) / 2), "Size", P.POST_TIP)
    dress("Fillet", "Root_blend", last, edge(v(P.WEB_T), v(P.POST_DIA) / 2), "Radius", P.ROOT_R); return b


def hose(G): z = BASE + G["WEB_T"] + 1.6; return cyl(HOSE_OUT / 2, z, z + HOSE_L, G["POST_X"], -G["POST_Y"]).cut(cyl(HOSE_IN / 2, z - 1, z + HOSE_L + 1, G["POST_X"], -G["POST_Y"]))


def stand():
    s = Part.Shape(); s.read(OUT + "/vacuum_stand-print/vacuum_stand.step"); s = s.Solids[0]; b = s.BoundBox
    s.translate(V(-(b.XMin + b.XMax) / 2, -S.PARAMS["FRONT_Y"][0] - b.YMin, -b.ZMin)); return s


def neighbours():
    """The vacuum, and in every socket the brush (the widest tool) as well as the tool drawn there."""
    G = {k: v[0] for k, v in S.PARAMS.items()}; z, _ = S.seat_height(G, S.BODY_R, S.SHOULDER_R); g = dict(S.vacuum(z), **S.tools(G))
    g["brush_right"] = g["tool_brush"].translated(V(2 * G["SOCK_X"], 0, 0)); g.update(S.cable(G, z - S.NOZ_L + S.LEN)); return g


def verdicts(s, G, st, near):
    """{check: (ok, text)}. s: the part in place, st: the print-ready stand."""
    s = s.translated(V(0, 0, BASE)); ax = V(G["SOCK_AT"], 0, 0); r = {}
    hit = lambda *d: s.translated(V(*d)).common(st).Volume
    r["solid"] = (s.isValid() and len(s.Solids) == 1 and abs(s.BoundBox.ZMin - BASE) < 1e-6, f"one valid solid resting on the base plate, {s.Volume / 1000:.0f} cm3")
    way = max(hit(0, 0, d) for d in (0, 1, 3, 10, 20, 35, 45)); r["drops_on"] = (way < 0.01, f"drops over the socket without touching ({way:.2f} mm3)")
    side = min(hit(0.6 * math.cos(a), 0.6 * math.sin(a), 0) for a in [k * math.pi / 4 for k in range(8)]); r["held"] = (side > 1, f"the socket stops it within 0.6 mm in all 8 directions ({side:.1f} mm3)")
    def turned(deg): q = s.copy(); q.rotate(ax, V(0, 0, 1), deg); return q.common(st).Volume
    cone = [90 - abs(math.degrees(f.Surface.SemiAngle)) for f in s.Faces if isinstance(f.Surface, Part.Cone) and f.BoundBox.ZMin < BASE + 0.01]
    r["slope"] = (len(cone) >= 2 and min(cone) > 50, f"the reliefs under the ring and the saddle climb at {[round(c) for c in cone]} degrees")
    t = min(turned(3), turned(-3)); r["turn"] = (t > 0.5, f"the saddle stops it turning within 3 degrees, both ways ({t:.1f} mm3)")
    def tipped(d): q = s.copy(); q.rotate(V(G["SOCK_AT"], 0, BASE + G["RING_H"] / 2), V(*d), 2.5); return q.common(cyl(G["SOCK_OUT"], BASE, S.PARAMS["SOCK_Z"][0], G["SOCK_AT"], 0)).Volume
    tp = min(tipped(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))); r["upright"] = (tp > 1, f"the socket stops the post leaning before 2.5 degrees ({tp:.1f} mm3)")
    h = hose(G); gap = HOSE_IN - G["POST_DIA"]; r["post"] = (0.6 <= gap <= 1.4 and h.common(s).Volume < 0.01, f"the hose goes over the post with {gap:.1f} in all, and rests on its foot")
    lean = math.degrees(math.atan(gap / G["POST_H"])); r["lean"] = (lean < 1.5, f"the hose leans {lean:.1f} degrees at most on the post")
    bad = {n: round(h.common(o).Volume + s.common(o).Volume, 1) for n, o in dict(near, stand=st).items() if h.common(o).Volume + s.common(o).Volume > 0.01}
    r["clear"] = (not bad, f"hose and post clear of the stand, the vacuum, the cable and the tools, the brush in either side socket {bad}")
    return r


BREAKS = {"solid": {"SAD_END": 47.0}, "drops_on": {"RELIEF": 2.4}, "held": {"FIT": 1.0, "SAD_FIT": 1.0, "RELIEF": 4.5}, "turn": {"SAD_FIT": 5.0}, "slope": {"RELIEF_Z": 3.8}, "upright": {"RING_H": 8.0},
          "post": {"POST_DIA": 22.0}, "lean": {"POST_H": 30.0}, "clear": {"POST_Y": 46.0}}


def prove():
    st, near = stand(), neighbours()
    for name, over in BREAKS.items():
        d = FreeCAD.newDocument("broken"); G = {k: over.get(k, v[0]) for k, v in PARAMS.items()}
        try: ok, m = verdicts(build(d, over).Shape, G, st, near)[name]
        except Exception as e: ok, m = False, f"does not build: {type(e).__name__}"
        check(not ok, f"broken with {over}: '{name}' notices ({m})"); FreeCAD.closeDocument(d.Name)
    d = FreeCAD.newDocument("whole"); names = set(verdicts(build(d).Shape, {k: v[0] for k, v in PARAMS.items()}, st, near)); check(names == set(BREAKS), f"every check has a break {names ^ set(BREAKS)}")


def main():
    src = os.environ.get("HOSE_FROM")
    if src: doc = FreeCAD.openDocument(src); b = doc.getObject("HosePost"); doc.recompute(); log(f"info  checking {src}")
    else: doc = FreeCAD.newDocument("hose_post"); b = build(doc)
    G = {k: float(doc.getObject("Params").get(k)) for k in PARAMS}
    T = {k: v[0] for k, v in S.PARAMS.items()}
    for mine, its in (("SOCK_AT", T["SOCK_X"]), ("SOCK_OUT", T["SOCK_DIA"] / 2 + T["SOCK_WALL"]), ("CUP_OUT", T["CUP_DIA"] / 2 + T["CUP_WALL"])): check(abs(G[mine] - its) < 1e-6, f"{mine} matches the stand ({its:.2f})")
    check(abs(BASE - T["BASE_T"]) < 1e-6, "rests at the stand's base height")
    sk = [o for o in b.Group if o.isDerivedFrom("Sketcher::SketchObject")]; bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints)]
    check(not bad, f"{len(sk)} sketches fully constrained {bad}"); err = [o.Label for o in b.Group if "Invalid" in o.State or "Error" in o.State]; check(not err, f"every feature recomputes {err}")
    s = b.Shape
    for ok, m in verdicts(s, G, stand(), neighbours()).values(): check(ok, m)
    doc.License = "CC-BY-NC-4.0"; doc.LicenseURL = "https://creativecommons.org/licenses/by-nc/4.0/"; doc.CreatedBy = "dvystrcil"
    doc.saveAs(OUT + "/hose_post.FCStd"); shutil.copy(HERE + "/hose_post.print.json", OUT)
    # the test print: stubs in three sizes (one, two, three holes beside them), and a slice of the ring to drop over the socket
    bar = Part.makeBox(126, 30, 2.0)
    for i, d in enumerate((-0.5, 0.0, 0.5)):
        x, r = 21 + 42 * i, (G["POST_DIA"] + d) / 2
        bar = bar.fuse(cyl(r, 0, 12, x, 15)).fuse(Part.makeCone(r, r - 2, 4, V(x, 15, 12)))
        for k in range(i + 1): bar = bar.cut(cyl(1.25, -1, 3, x + 16.5, 9 + 6 * k))
    ring = s.common(Part.makeBox(80, 60, 8.0, V(30, -30, 20))).translated(V(-30, -36, -20)); parts = []
    for n, q in (("stubs", bar.removeSplitter()), ("ring", ring)):
        check(q.isValid() and len(q.Solids) == 1, f"test {n}: one solid"); q, i = printchamfer.chamfer(q, V(0, 0, 1), 0.5, 0, 0.2)
        log(f"info  test {n}: {i['bottom']} bed chamfers, skipped {i['skipped']}, failed {i.get('failed')}"); parts.append(q)
    S.stl(Part.makeCompound(parts), OUT + "/hose-fit-test.stl")


if not os.environ.get("HOSE_LIB"):
    try: (prove if os.environ.get("HOSE_PROVE") else main)()
    except Exception: log("FAIL  " + traceback.format_exc()); S.FAILS.append("crash")
    log("hose post: " + ("OK" if not S.FAILS else f"FAILED {len(S.FAILS)}"))
    open(OUT + ("/hose_post_prove.log" if os.environ.get("HOSE_PROVE") else "/hose_post.log"), "w").write("\n".join(S.LOG) + "\n"); os._exit(bool(S.FAILS))
