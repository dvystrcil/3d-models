# Christmas tree holder: my redesign of an injection-moulded part that broke, as an editable FreeCAD history.
# Licence: CC BY-NC 4.0 (this script and every file it writes; see LICENSE here).
# My first version was an STL only (in metres, its bodies unjoined, the main body crossing itself, so it couldn't be
# converted to a solid directly; vt350#432). This script rebuilt it as a history; christmas_tree_holder.FCStd here
# is that history after my own edits (2026-12-15, "a more minimalist approach") and is now the source.
#
# The part: a tapered I-beam arm, 185 mm long and 14 wide, 60.5 tall at the wall end and 12.9 at the tip, with a
# T-tongue at the wall end (a plate on a thin neck, on a strip) and an I-shaped foot under the tip.
#
# What gets built (PartDesign body "Holder"; every size is a cell in the "Params" sheet, every sketch fully
# constrained, so a change to a cell or a sketch rebuilds it):
#   SideProfile  -> Pad (symmetric, BEAM_WIDTH)              the beam's side outline (sloped top)
#   PocketSide   -> Pocket (tapered, POCKET_TAPER) + Mirrored  the I-section: flanges, web, solid ends
#   TongueStrip, TongueNeck, TonguePlate -> Pads             the wall-end tongue
#   FootBase, FootBlock -> Pads; FootRecess -> Pocket + Mirrored   the foot under the tip
#
# Frame: the STL's X and Y; Z moved up 30.25 so the beam's bottom is Z = 0 (the foot hangs below it).
# Measured from the STL's sections (2026-12-15); rounded to 0.1 mm. Not copied: the small flange-edge chamfers
# (~0.6), the 1 mm rounds on the tongue and the top corner, a 1.4 mm tab floating 1.1 mm under the wall end (a stray
# piece in the STL), and the foot's 0.28 mm gap under the beam (joined here).
#
# Run (FreeCAD 26.3, headless; needs Print Preflight 0.8.0 or newer, PRINT_PREFLIGHT to point elsewhere):
#   HOLDER_FROM=$PWD/christmas_tree_holder.FCStd freecadcmd $PWD/holder_rebuild_fc.py   # the usual run: check + export
#   freecadcmd $PWD/holder_rebuild_fc.py                                                 # the original rebuild
#   HOLDER_FROM=<edited .FCStd>   re-check an edited file instead of building: history, solid, exports (the edited
#                                 file itself is never saved over)
#   HOLDER_STL=<first STL>        compare a fresh build against my first STL (in metres; not in git); none: skipped
#   HOLDER_OUT=<dir>              where the output goes (default ~/Documents/christmas-tree-holder; never into git)
# Output: christmas_tree_holder.FCStd (the history; a fresh build only), .step, .stl (model frame),
# christmas_tree_holder-print.stl (print-ready), christmas_tree_holder-baked.FCStd (the history + the print-ready
# solid in place, for fc-viewer), and holder_rebuild.log.
#
# Print (owner 2026-12-15): on its sloped top face (the largest upward-facing flat face), with a 0.5 mm chamfer on
# the edges of that bed face against elephant's foot (vt350 print-profile first_layer). No top chamfers (owner). The
# chamfer is baked onto the print STL only, outside the history, so the .FCStd stays editable.
import os, sys, math

sys.path.insert(0, os.environ.get("PRINT_PREFLIGHT", os.path.expanduser("~/Code/fc-print-preflight")))
import FreeCAD, Part, Mesh, Sketcher
from print_preflight.chain import paramdoc as pd, printchamfer as pc

V = FreeCAD.Vector
OUT_DIR = os.environ.get("HOLDER_OUT", os.path.expanduser("~/Documents/christmas-tree-holder"))
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, "christmas_tree_holder")
STL = os.environ.get("HOLDER_STL", "")
STL_SCALE, STL_DZ = 1000.0, 30.25          # the STL is in metres; its beam bottom sits at Z -30.25
LOG, FAILS = [], []
BED_CHAMFER = 0.5                          # first-layer chamfer (vt350 cad/data/print-profile.json first_layer)
SLICE_CHECK = os.path.expanduser("~/Code/vt350/platform/parts/slice-check.py")


def log(s):
    LOG.append(s); os.write(1, (s + "\n").encode())


def check(ok, msg):
    log(("ok    " if ok else "FAIL  ") + msg)
    if not ok: FAILS.append(msg)


PARAMS = {
    "BEAM_LEN": (185.0, "beam length, end face to end face"),
    "BEAM_WIDTH": (14.0, "beam width (flanges)"),
    "ROOT_HEIGHT": (60.5, "beam height at the wall end"),
    "TIP_HEIGHT": (12.9, "beam height at the tip"),
    "FLANGE_TOP": (2.5, "top flange thickness at its edge"),
    "FLANGE_BOTTOM": (2.0, "bottom flange thickness at its edge"),
    "END_WALL": (4.2, "solid end of the beam, at the face"),
    "WEB_THICK": (1.7, "web thickness"),
    "POCKET_TAPER": (6.0, "draft of the I-section pocket walls, degrees"),
    "STRIP_HEIGHT": (1.9, "tongue strip height (under neck and plate)"),
    "NECK_LEN": (3.7, "tongue neck length (beam end to plate)"),
    "NECK_WIDTH": (2.3, "tongue neck width"),
    "TONGUE_THICK": (3.3, "tongue plate thickness"),
    "TONGUE_WIDTH": (11.0, "tongue plate width"),
    "TONGUE_TOP": (55.9, "tongue plate top, above the beam bottom"),
    "FOOT_START": (77.1, "foot base, start X"),
    "FOOT_LEN": (27.3, "foot base length"),
    "FOOT_WIDTH": (15.0, "foot base width"),
    "FOOT_DROP": (10.25, "beam bottom to foot underside"),
    "FOOT_BASE": (2.0, "foot base thickness"),
    "BLOCK_START": (78.8, "foot block, start X"),
    "BLOCK_FOOT_END": (96.8, "foot block's sloped end, X at the base"),
    "BLOCK_WIDTH": (11.0, "foot block width"),
    "FOOT_WEB": (5.9, "foot block web, between its recesses"),
    "FOOT_LIP": (0.6, "foot recess lips, top and bottom"),
    "RECESS_INSET": (0.9, "foot recess, inset from the block's ends"),
}


def polygon(body, name, placement, pts):
    """A closed polygon sketch, corners [(x, y)] (numbers or Refs), fully constrained: each corner placed by its
    distances from the sketch origin, edges joined end to end (2 dimensions + 2 coincidences per corner = 0 DoF)."""
    sk = pd._sketch(body, name, placement)
    P0 = [V(pd._v(x), pd._v(y), 0) for x, y in pts]
    n = len(P0)
    geo = [sk.addGeometry(Part.LineSegment(P0[i], P0[(i + 1) % n]), False) for i in range(n)]
    for i in range(n):
        sk.addConstraint(Sketcher.Constraint("Coincident", geo[i - 1], 2, geo[i], 1))
        pd._distance(sk, "DistanceX", geo[i], 1, pts[i][0], f"{name}_p{i}_x")
        pd._distance(sk, "DistanceY", geo[i], 1, pts[i][1], f"{name}_p{i}_y")
    return sk


def mirrored(body, feature, name):
    m = body.newObject("PartDesign::Mirrored", name)
    m.Originals = [feature]
    m.MirrorPlane = ([o for o in body.Origin.OriginFeatures if o.Role == "XZ_Plane"][0], [""])
    body.Tip = m        # newObject doesn't move the Tip onto a Mirrored: without this, later features skip it
    return m


def build(doc):
    P = pd.params(doc, PARAMS)
    body = doc.addObject("PartDesign::Body", "Holder")
    XZ = pd.frame(V(0, 0, 0), V(1, 0, 0), V(0, 0, 1))          # sketch x = X, y = Z, normal -Y
    half = P.BEAM_LEN / 2

    def top(x):                                                # the beam's sloped top at X = x (a Ref)
        return P.ROOT_HEIGHT + (P.TIP_HEIGHT - P.ROOT_HEIGHT) * ((x + half) / P.BEAM_LEN)

    side = polygon(body, "SideProfile", XZ, [(-half, 0.0), (half, 0.0), (half, P.TIP_HEIGHT), (-half, P.ROOT_HEIGHT)])
    pd.pad(body, side, P.BEAM_WIDTH, symmetric=True, name="Beam")

    xi = half - P.END_WALL
    face = pd.frame(V(0, 7.0, 0), V(1, 0, 0), V(0, 0, 1))
    pk = polygon(body, "PocketSide", face, [(-xi, P.FLANGE_BOTTOM), (xi, P.FLANGE_BOTTOM),
                                             (xi, top(xi) - P.FLANGE_TOP), (-xi, top(-xi) - P.FLANGE_TOP)])
    pk.setExpression(".Placement.Base.y", "Params.BEAM_WIDTH / 2")
    pocket = pd.pocket(body, pk, P.BEAM_WIDTH / 2 - P.WEB_THICK / 2, reversed=True, name="ISection")
    pocket.TaperAngle = -P.POCKET_TAPER.value
    pocket.setExpression("TaperAngle", "-Params.POCKET_TAPER")
    mirrored(body, pocket, "ISectionOtherSide")

    neck_x = -half - P.NECK_LEN
    plate_x = neck_x - P.TONGUE_THICK
    strip = pd.outline(body, "TongueStrip", XZ, [((plate_x, 0.0), None), ((-half, 0.0), None),
                                                 ((-half, P.STRIP_HEIGHT), None), ((plate_x, P.STRIP_HEIGHT), None)])
    pd.pad(body, strip, P.BEAM_WIDTH, symmetric=True, name="Strip")
    neck = pd.outline(body, "TongueNeck", XZ, [((neck_x, P.STRIP_HEIGHT), None), ((-half, P.STRIP_HEIGHT), None),
                                              ((-half, P.TONGUE_TOP), None), ((neck_x, P.TONGUE_TOP), None)])
    pd.pad(body, neck, P.NECK_WIDTH, symmetric=True, name="Neck")
    plate = pd.outline(body, "TonguePlate", XZ, [((plate_x, P.STRIP_HEIGHT), None), ((neck_x, P.STRIP_HEIGHT), None),
                                                ((neck_x, P.TONGUE_TOP), None), ((plate_x, P.TONGUE_TOP), None)])
    pd.pad(body, plate, P.TONGUE_WIDTH, symmetric=True, name="Plate")

    fz0, fz1 = -P.FOOT_DROP, -P.FOOT_DROP + P.FOOT_BASE
    fx1 = P.FOOT_START + P.FOOT_LEN
    base = pd.outline(body, "FootBase", XZ, [((P.FOOT_START, fz0), None), ((fx1, fz0), None),
                                             ((fx1, fz1), None), ((P.FOOT_START, fz1), None)])
    pd.pad(body, base, P.FOOT_WIDTH, symmetric=True, name="FootPlate")
    blk = polygon(body, "FootBlock", XZ, [(P.BLOCK_START, fz1), (P.BLOCK_FOOT_END, fz1), (half, 0.0), (P.BLOCK_START, 0.0)])
    pd.pad(body, blk, P.BLOCK_WIDTH, symmetric=True, name="FootBlockPad")
    rz0, rz1 = fz1 + P.FOOT_LIP, -P.FOOT_LIP
    rx0 = P.BLOCK_START + P.RECESS_INSET

    def slope_x(z):                                            # the block's sloped end at height z, inset
        return half + (P.BLOCK_FOOT_END - half) * ((0.0 - z) / (0.0 - fz1)) - P.RECESS_INSET

    rec = polygon(body, "FootRecess", pd.frame(V(0, 5.5, 0), V(1, 0, 0), V(0, 0, 1)),
                  [(rx0, rz0), (slope_x(rz0), rz0), (slope_x(rz1), rz1), (rx0, rz1)])
    rec.setExpression(".Placement.Base.y", "Params.BLOCK_WIDTH / 2")
    rp = pd.pocket(body, rec, P.BLOCK_WIDTH / 2 - P.FOOT_WEB / 2, reversed=True, name="FootRecessPocket")
    mirrored(body, rp, "FootRecessOtherSide")
    doc.recompute()
    return body


def check_history(body):
    sk = [o for o in body.Group if o.isDerivedFrom("Sketcher::SketchObject")]
    bad = [o.Label for o in sk if not o.FullyConstrained or list(o.ConflictingConstraints) or list(o.RedundantConstraints)]
    check(not bad, f"history: every sketch fully constrained, no conflicts ({bad or len(sk)} sketches)")
    broken = [o.Label for o in body.Group if "Invalid" in o.State or "Error" in o.State]
    check(not broken, f"history: every feature recomputes ({broken or len(body.Group)} objects)")


def compare(shape, gate=True):
    """how far the STL's vertices lie from the rebuild (the STL moved into this frame); gate=False (an edited file,
    which should differ from the STL): report only"""
    if not STL or not os.path.exists(STL): log(f"(no first STL{' at ' + STL if STL else ''}: no comparison)"); return
    m = Mesh.Mesh(STL)
    mat = FreeCAD.Matrix(); mat.scale(STL_SCALE, STL_SCALE, STL_SCALE); m.transform(mat)
    m.translate(0, 0, STL_DZ)
    for i, c in enumerate(sorted(m.getSeparateComponents(), key=lambda c: -c.CountFacets)):
        if c.CountFacets < 4: continue
        d = sorted(shape.distToShape(Part.Vertex(V(*p)))[0] for p in [(q.x, q.y, q.z) for q in c.Points])
        n = len(d)
        log(f"  STL piece {i} ({c.CountFacets} facets, {c.BoundBox.XLength:.1f} x {c.BoundBox.YLength:.1f} x "
            f"{c.BoundBox.ZLength:.1f}): vertex to rebuild median {d[n // 2]:.2f}, 90 % {d[int(n * 0.9)]:.2f}, "
            f"max {d[-1]:.2f} mm")
    # the other way: points on the rebuild's surface, distance to the STL (extra material shows here, not above)
    sh = Part.Shape(); sh.makeShapeFromMesh(m.Topology, 0.05)
    import MeshPart
    dense = MeshPart.meshFromShape(Shape=shape, MaxLength=3.0)          # points across every face, not just corners
    pts = [V(p.x, p.y, p.z) for p in dense.Points]
    pts = pts[::max(1, len(pts) // 1500)]
    dd = sorted(((sh.distToShape(Part.Vertex(p))[0], p) for p in pts), key=lambda t: t[0])
    d = [t[0] for t in dd]; n = len(d)
    log(f"  rebuild surface to STL ({n} points): median {d[n // 2]:.2f}, 90 % {d[int(n * 0.9)]:.2f}, max {d[-1]:.2f} mm")
    for dist, p in dd[-8:]: log(f"    off by {dist:.2f} at ({p.x:.1f}, {p.y:.1f}, {p.z:.1f})")
    (check if gate else lambda ok, msg: log("info  " + msg))(d[int(n * 0.9)] < 0.5, f"rebuild surface follows the STL: 90 % of points within 0.5 mm ({d[int(n * 0.9)]:.2f})")
    sb, mb = shape.BoundBox, m.BoundBox
    log(f"  box: rebuild {sb.XLength:.1f} x {sb.YLength:.1f} x {sb.ZLength:.1f}, STL {mb.XLength:.1f} x {mb.YLength:.1f} x {mb.ZLength:.1f}")


def print_ready(s):
    """the solid laid on its print face (the largest flat face looking up in the model: the sloped top), on the bed at
    Z = 0 and centred, with the bed chamfer; -> (shape, info)"""
    flat = [f for f in s.Faces if f.Surface.__class__.__name__ == "Plane"]
    def normal(f):                                      # outward (Face.normalAt follows the face's orientation)
        return f.normalAt(*f.Surface.parameter(f.CenterOfMass))
    up_faces = [f for f in flat if normal(f).z > 0.5]
    face = max(up_faces, key=lambda f: f.Area)
    n = normal(face)
    log(f"  print face: {face.Area:.0f} mm2, normal ({n.x:.3f}, {n.y:.3f}, {n.z:.3f}) turned to face the bed")
    p = s.copy()
    rot = FreeCAD.Placement(V(0, 0, 0), FreeCAD.Rotation(n, V(0, 0, -1)))
    p.transformShape(rot.toMatrix())
    bb = p.BoundBox
    to_print = FreeCAD.Placement(V(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, -bb.ZMin), FreeCAD.Rotation()).multiply(rot)
    p = s.copy(); p.transformShape(to_print.toMatrix())
    c, info = pc.chamfer(p, V(0, 0, 1), BED_CHAMFER, 0.0, 0.2)
    info["to_print"] = to_print
    return c, info


def licence(doc):
    """every saved file carries its licence (FreeCAD's default is "All rights reserved"); 3d-models REUSE.toml"""
    doc.License = "CC-BY-NC-4.0"
    doc.LicenseURL = "https://creativecommons.org/licenses/by-nc/4.0/"
    doc.CreatedBy = "dvystrcil"
    doc.Comment = ("Christmas tree holder: my redesign of a broken injection-moulded part. "
                   "Source: https://github.com/dvystrcil/3d-models/tree/main/models/christmas-tree-holder")


def main():
    src = os.environ.get("HOLDER_FROM")
    if src:
        doc = FreeCAD.openDocument(src); body = doc.getObject("Holder"); doc.recompute()
        log(f"re-checking {src}")
    else:
        doc = FreeCAD.newDocument("christmas_tree_holder"); body = build(doc)
    check_history(body)
    s = body.Shape
    check(s.isValid() and len(s.Solids) == 1, f"one valid solid ({len(s.Solids)}), volume {s.Volume:.0f} mm3")
    compare(s, gate=not src)
    if FAILS:
        log(f"holder-rebuild: FAILED {len(FAILS)} check(s): nothing written"); return 1
    pr, info = print_ready(s)
    bb = pr.BoundBox
    check(pr.isValid() and len(pr.Solids) == 1 and abs(bb.ZMin) < 1e-6,
          f"print-ready: one valid solid on the bed (z {bb.ZMin:.3f}..{bb.ZMax:.1f}, {bb.XLength:.1f} x {bb.YLength:.1f})")
    check(info["bottom"] > 0 and not info.get("failed"),
          f"print-ready: {info['bottom']} bed edges chamfered {BED_CHAMFER} (skipped {[k for k in info['skipped'] if k[0] == 'bottom']}, "
          f"failed {info.get('failed')}, {info['removed_mm3']:.1f} mm3 removed), no top chamfers")
    if FAILS:
        log(f"holder-rebuild: FAILED {len(FAILS)} check(s): nothing written"); return 1
    if src:
        log(f"  {src} left as it is (not saved over)")
    else:
        licence(doc)
        doc.saveAs(OUT + ".FCStd")
    s.exportStep(OUT + ".step")
    mesh = Mesh.Mesh(); mesh.addFacets(s.tessellate(0.02)); mesh.write(OUT + ".stl")
    import MeshPart
    pm = MeshPart.meshFromShape(Shape=pr, LinearDeflection=0.02, AngularDeflection=0.2)
    pm.write(OUT + "-print.stl")
    check(pm.isSolid() and not pm.hasNonManifolds() and not pm.hasSelfIntersections(),
          f"print STL closed, manifold, not self-intersecting ({pm.CountFacets} facets)")
    # the viewer's copy: the history plus the print-ready solid back in the model frame (the history's own file is
    # never touched); fc-viewer shows the visible Baked_in_place, its tree still has every feature
    inplace = pr.copy(); inplace.transformShape(info["to_print"].inverse().toMatrix())
    check(inplace.isValid() and abs(s.Volume - inplace.Volume - info["removed_mm3"]) < 0.5,
          f"baked in place: {s.Volume - inplace.Volume:.1f} mm3 off the history's solid (the chamfers' {info['removed_mm3']:.1f})")
    bo = doc.addObject("Part::Feature", "Baked_in_place")
    bo.Label = f"Holder, print-ready ({BED_CHAMFER} bed chamfers; baked by holder_rebuild_fc.py)"
    bo.Shape = inplace
    for o in [body] + list(body.Group):                 # only the baked solid shows (the Tip is visible otherwise)
        o.Visibility = False
    doc.recompute()
    licence(doc)
    doc.saveAs(OUT + "-baked.FCStd")
    import zipfile
    xml = zipfile.ZipFile(OUT + "-baked.FCStd").read("Document.xml").decode()
    check('"CC-BY-NC-4.0"' in xml, "the saved -baked.FCStd carries CC-BY-NC-4.0 (read back from its Document.xml)")
    log(f"holder-rebuild: OK -> {OUT}{'' if src else '.FCStd, '}.step, .stl, -print.stl, -baked.FCStd")
    return 1 if FAILS else 0


try:
    code = main()
except Exception as e:
    import traceback; log("holder-rebuild: FAILED " + "".join(traceback.format_exception(e))); code = 1
with open(os.path.join(OUT_DIR, "holder_rebuild.log"), "w") as f: f.write("\n".join(LOG) + "\n")
os._exit(code)
