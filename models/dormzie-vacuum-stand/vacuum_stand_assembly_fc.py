# The stand and its hose post with stand-ins for the vacuum, its tools and the charging cable, as a build guide for fc-viewer: parts list, explode
# directions, licence, colours. Run after both parts' scripts and partchain.sh on each, in FreeCAD with its window (it saves colours):
#   xvfb-run -a <FreeCAD> $PWD/vacuum_stand_assembly_fc.py
# Licence: CC BY-NC 4.0.
import os, sys, traceback, zipfile
os.environ["STAND_LIB"] = os.environ["HOSE_LIB"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App, Part
import vacuum_stand_fc as S, hose_post_fc as HP
OUT, V, check, log = S.OUT, App.Vector, S.check, S.log
DST = OUT + "/dormzie-vacuum-stand.FCStd"


def prop(o, kind, name, v):
    if name not in o.PropertiesList: o.addProperty(kind, name, "Build guide")
    setattr(o, name, v)


def main():
    src = App.openDocument(OUT + "/vacuum_stand.FCStd"); G = {k: float(src.getObject("Params").get(k)) for k in S.PARAMS}
    h = src.getObject("Stand").Shape.copy()
    d = App.newDocument("dormzie_vacuum_stand"); want = {}
    def part(label, shp, rgb, mv, bom=None):
        o = d.addObject("Part::Feature", "Part"); o.Label = label; o.Shape = shp; want[o] = rgb; prop(o, "App::PropertyVector", "ExplodeDirection", V(*mv))
        if bom: prop(o, "App::PropertyString", "BOM", bom)
        return o
    def group(label, ms):
        o = d.addObject("App::DocumentObjectGroup", "Group"); o.Label = label; prop(o, "App::PropertyVector", "ExplodeDirection", V(0, 0, 0))
        for m in ms: o.addObject(m)
        return o
    pr = Part.Shape(); pr.read(OUT + "/vacuum_stand-print/vacuum_stand.step"); check(len(pr.Solids) == 1, "the print-ready part is one solid"); pr = pr.Solids[0]
    b, c = pr.BoundBox, h.BoundBox
    pr.translate(V(c.Center.x - b.Center.x, c.Center.y - b.Center.y, c.ZMin - b.ZMin))
    check(pr.isValid() and pr.cut(h).Volume < 0.05, f"the print-ready part lies in place, only its chamfers differ ({h.Volume - pr.Volume:.0f} mm3)")
    stand = part("Vacuum stand (print this)", pr, (.95, .40, .08), (0, 0, 0), "Vacuum stand, printed (PETG or PLA)")
    pq = Part.Shape(); pq.read(OUT + "/hose_post-print/hose_post.step"); pq = pq.Solids[0]
    hd = App.openDocument(OUT + "/hose_post.FCStd"); hh = hd.getObject("HosePost").Shape; HG = {k: float(hd.getObject("Params").get(k)) for k in HP.PARAMS}
    ax = lambda q: [f.Surface.Center for f in q.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - HG["POST_DIA"] / 2) < 1e-6][0]
    a, c = ax(pq), ax(hh); pq.translate(V(c.x - a.x, c.y - a.y, hh.BoundBox.ZMin - pq.BoundBox.ZMin))
    check(pq.isValid() and pq.cut(hh).Volume < 0.05, f"the print-ready hose post lies in place, only its chamfers differ ({hh.Volume - pq.Volume:.0f} mm3)")
    post = part("Hose post (print this)", pq.translated(V(0, 0, HP.BASE)), (.95, .55, .20), (0, 0, 60), "Hose post, printed (PETG or PLA)")
    z, _ = S.seat_height(G, S.BODY_R, S.SHOULDER_R); g = S.vacuum(z); t = S.tools(G); cb = S.cable(G, z - S.NOZ_L + S.LEN)
    up, blk, grey = (0, 0, 170), (.10, .10, .11), (.80, .80, .78)
    vac = [part(n, g[k], c, up) for k, n, c in (("vac_nozzle", "Nozzle", blk), ("vac_low", "Body, lower end", blk), ("vac_clear", "Dust cup", (.55, .55, .58)),
                                                ("vac_latch", "Dust cup latch", (.05, .05, .06)), ("vac_body", "Motor housing and handle", blk))]
    tl = [part(n, t[k], (.22, .22, .24), mv) for k, n, mv in (("tool_brush", "Brush", (-60, 0, 60)), ("tool_crevice", "Crevice tool", (0, 0, 190)), ("tool_wide", "Wide head", (0, 70, 60)))]
    cab = [part(n, cb[k], grey, (150, 60, 0)) for k, n in (("cable", "Charging cable, 4 mm"), ("cable_plug", "USB-C plug"))]
    hs = part("Flexible hose", HP.hose(HG), (.13, .13, .14), (0, 0, 200))
    d.recompute()
    group("Desk stand for a Dormzie VC029: the hose post is a DRAFT, not test-printed yet", [stand, post])
    group("Stand-ins, not parts: vacuum, tools, hose and charging cable (simplified)", [group("Vacuum, nose down", vac), group("Tools", tl), group("Charging cable", cab), hs]); d.recompute()
    ps = [stand, post, hs] + vac + tl + cab
    for f, n in ((0, "assembled"), (1, "at the full slider")):
        q = {o: o.Shape.copy().translated(o.ExplodeDirection * f) for o in ps}; bad = []
        for i, a in enumerate(ps):
            for k in ps[i + 1:]:
                if {a, k} <= set(vac) or {a, k} <= set(cab): continue
                if q[a].BoundBox.intersect(q[k].BoundBox) and q[a].common(q[k]).Volume > 0.01: bad.append((a.Label, k.Label))
        check(not bad, f"{n}: no two parts overlap {bad}")
    if App.GuiUp:
        import FreeCADGui as Gui
        for o, rgb in want.items(): m = App.Material(); m.DiffuseColor = (*rgb, 0.0); o.ViewObject.ShapeAppearance = [m]
        Gui.updateGui()
    check(App.GuiUp, "colours need the GUI")
    d.License = "CC-BY-NC-4.0"; d.LicenseURL = "https://creativecommons.org/licenses/by-nc/4.0/"; d.CreatedBy = "dvystrcil"
    d.Comment = "The stand is printed and fits the owner's VC029. The hose post is a draft, not test-printed: print its fit test first."
    d.saveAs(DST); x = zipfile.ZipFile(DST).read("Document.xml").decode()
    check("CC-BY-NC-4.0" in x and "ExplodeDirection" in x and "/home/" not in x, "saved file: licence in, explode in, no local paths")


try: main()
except Exception: log("FAIL  " + traceback.format_exc()); S.FAILS.append("crash")
log("assembly: " + ("OK" if not S.FAILS else "FAILED")); open(OUT + "/assembly.log", "w").write("\n".join(S.LOG) + "\n"); os._exit(bool(S.FAILS))
