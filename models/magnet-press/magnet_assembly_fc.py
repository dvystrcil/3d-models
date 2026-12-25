# The magnet press put together, and beside it taken apart. The three printed parts are links to magnet_anvil/plug/press.FCStd in the same
# folder, so an edit to a part shows here. Run in FreeCAD with its window (it saves colours), after magnet_press_fc.py. Licence: CC BY-NC 4.0.
#   PRESS_OUT=<dir>   the folder with the part files; the assembly is saved there (default ~/Documents/magnet-press)
import os, sys, traceback, zipfile
os.environ["PRESS_LIB"] = "1"; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App, FreeCADGui as Gui, Part
import magnet_press_fc as M
V, OUT, check, log = App.Vector, M.OUT, M.check, M.log
DST = OUT + "/magnet_assembly.FCStd"
RGB = {"anvil": (.95, .40, .08), "plug": (.95, .75, .10), "press": (.10, .40, .85), "magnet": (.75, .75, .78), "block": (.45, .45, .48)}
def main():
    src = {}
    for n in ("anvil", "plug", "press"):
        s = App.openDocument(f"{OUT}/magnet_{n}.FCStd"); src[n] = next(o for o in s.Objects if o.isDerivedFrom("PartDesign::Body"))
    d = App.newDocument("magnet_assembly"); d.saveAs(DST)          # links to other files need a saved document
    look = []
    def add(grp, o, label, key, z, x, flip, clear):
        o.Label = label; o.Placement = App.Placement(V(x, 0, z), App.Rotation(V(0, 1, 0), 180 if flip else 0)); grp.addObject(o); look.append((o, key, clear)); return o
    def link(n): o = d.addObject("App::Link", "Link"); o.LinkedObject = src[n]; return o
    def mag(h=3.0): o = d.addObject("Part::Cylinder", "Magnet"); o.Radius = 3; o.Height = h; return o
    def block(): o = d.addObject("Part::Feature", "Block"); o.Shape = M.hole(13.6); return o
    def build(title, x, up, clear):
        """up: how far each part is moved up from where it sits in use"""
        g = d.addObject("App::DocumentObjectGroup", "Group"); g.Label = title; t = title.lower(); b = src["anvil"].Shape.BoundBox
        top = M.ANVIL_TOP; seat = top + 2.0
        return dict(anvil=add(g, link("anvil"), f"Anvil ({t})", "anvil", up["anvil"], x, False, 65 * clear),
            plug=add(g, link("plug"), f"Plug ({t})", "plug", up["plug"] + 0.3, x, False, 0),
            m1=add(g, mag(), f"Anvil magnet 1 ({t})", "magnet", up["m1"] + top - 6.6, x, False, 0),
            m2=add(g, mag(), f"Anvil magnet 2 ({t})", "magnet", up["m2"] + top - 3.6, x, False, 0),
            block=add(g, block(), f"Stand-in: a piece of the dock ({t})", "block", up["block"] + top + 13.6, x, True, 65 * clear),
            mag=add(g, mag(), f"Magnet being pressed ({t})", "magnet", up["mag"] + seat, x, False, 0),
            press=add(g, link("press"), f"Press ({t})", "press", up["press"] + seat + 3 + src["press"].Shape.BoundBox.ZMax, x, True, 0))
    zero = dict.fromkeys(("anvil", "plug", "m1", "m2", "block", "mag", "press"), 0.0)
    a = build("In use", 0, zero, 1)
    build("Taken apart", 90, dict(plug=0, m1=8, m2=14, anvil=62, block=76, mag=94, press=106), 0)
    d.recompute()
    ps = {k: Part.getShape(o) for k, o in a.items()}; ks = list(ps); bad = []
    for i, k in enumerate(ks):
        for q in ks[i + 1:]:
            v = ps[k].common(ps[q]).Volume
            if v > .01 and {k, q} not in ({"anvil", "plug"}, {"block", "mag"}): bad.append((k, q, round(v, 2)))
    check(not bad, f"in use: only the two press fits overlap {bad}")
    check(abs(ps["press"].distToShape(ps["mag"])[0]) < 1e-6, "the press touches the magnet"); check(abs(ps["block"].distToShape(ps["anvil"])[0]) < 1e-6, "the block lies on the anvil")
    for o, key, clear in look:
        m = App.Material(); m.DiffuseColor = (*RGB[key], 0.0); m.Transparency = clear / 100; v = o.ViewObject
        if o.isDerivedFrom("App::Link"): v.OverrideMaterial = True; v.ShapeAppearance = [m]
        else: v.ShapeAppearance = [m]; v.Transparency = clear
    d.License = "CC-BY-NC-4.0"; d.LicenseURL = "https://creativecommons.org/licenses/by-nc/4.0/"; d.CreatedBy = "dvystrcil"
    d.Comment = "Test-printed 2026-12-25: three magnets pressed in, same pole, flush. Links to magnet_anvil, magnet_plug and magnet_press.FCStd: keep the four files in one folder."
    App.setActiveDocument(d.Name); Gui.ActiveDocument = Gui.getDocument(d.Name); w = Gui.ActiveDocument.ActiveView
    w.viewIsometric(); w.fitAll(); Gui.updateGui()
    if os.environ.get("PRESS_SHOT"): w.saveImage(os.environ["PRESS_SHOT"], 1400, 900, "White")
    d.save(); x = zipfile.ZipFile(DST).read("Document.xml").decode()
    check("CC-BY-NC-4.0" in x and "/home/" not in x and 'file="magnet_anvil.FCStd"' in x, "saved: licence in, links by file name only")
try: main()
except Exception: log("FAIL  " + traceback.format_exc()); M.FAILS.append("crash")
log("assembly: " + ("OK" if not M.FAILS else "FAILED")); os._exit(bool(M.FAILS))
