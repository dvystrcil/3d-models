# The restraint on a stand-in motor, as a build guide for fc-viewer / fc-gallery: parts list, explode directions, licence, colours.
# Run after nema14_restraint_fc.py and partchain.sh, in FreeCAD with its window (it saves colours): see README.md here.
# Licence: CC BY-NC 4.0.
import os, sys, traceback, zipfile
os.environ["RESTRAINT_LIB"] = "1"
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.environ.get("FASTENERS_MOD", os.path.expanduser("~/.local/share/FreeCAD/v26-3/Mod/fasteners"))]
import FreeCAD as App, Part
import nema14_restraint_fc as R
OUT, V, check, log = R.OUT, App.Vector, R.check, R.log
DST = OUT + "/nema14-wire-restraint.FCStd"
def prop(o, kind, name, v):
    if name not in o.PropertiesList: o.addProperty(kind, name, "Build guide")
    setattr(o, name, v)
def move(o, *v): prop(o, "App::PropertyVector", "ExplodeDirection", V(*v))
def main():
    import FastenersCmd
    d = App.newDocument("nema14_wire_restraint"); g = R.standins(); want = {}
    def part(label, shp, rgb, mv, bom=None):
        o = d.addObject("Part::Feature", "Part"); o.Label = label; o.Shape = shp; want[o] = rgb; move(o, *mv)
        if bom: prop(o, "App::PropertyString", "BOM", bom)
        return o
    def group(label, ms):
        o = d.addObject("App::DocumentObjectGroup", "Group"); o.Label = label; move(o, 0, 0, 0)
        for m in ms: o.addObject(m)
        return o
    pr = Part.Shape(); pr.read(OUT + "/nema14_restraint-print/nema14_restraint.step"); pr = pr.Solids[0]
    h = App.openDocument(OUT + "/nema14_restraint.FCStd").getObject("Restraint").Shape.copy()
    b, c = pr.BoundBox, h.BoundBox
    pr.translate(V(c.Center.x - b.Center.x, c.Center.y - b.Center.y, c.ZMin - b.ZMin))
    check(pr.isValid() and pr.cut(h).Volume < 0.05, f"the print-ready part lies in place, only its chamfers differ ({h.Volume - pr.Volume:.0f} mm3)")
    rest = part("Wire restraint (print this)", pr, (.95, .40, .08), (0, 0, 28), "Wire restraint, printed (ABS, ASA or PET-GF)")
    plug = part("XH plug, 4 pin, on the motor's own wires", g["plug"], (.92, .92, .88), (0, 0, 0), "JST XHP-4 plug + 4 crimp contacts, to re-end the motor's wires")
    cab = part("Mating XH half, 4 pin, on the new cable", g["cable_plug"], (.70, .70, .66), (0, 0, 60), "XH 4-pin mating half with pins, wire-to-wire (size varies by maker)")
    App.setActiveDocument(d.Name); sc = []
    for s in (-1, 1):
        o = d.addObject("Part::FeaturePython", "Fastener"); FastenersCmd.FSScrewObject(o, "ISO4762", None); o.Diameter = "M3"; o.Length = "10"; o.Thread = False
        if App.GuiUp: FastenersCmd.FSViewProviderTree(o.ViewObject)
        o.Placement = App.Placement(V(s * 21.92, 0, 3), App.Rotation()); o.Label2 = "motor screw, left" if s < 0 else "motor screw, right"
        prop(o, "App::PropertyString", "BOM", "M3 screw, 3 mm longer than the motor's present ones (drawn as M3x10)"); move(o, 0, 0, 46); want[o] = (.12, .12, .13); sc.append(o)
    col = {"red": (.8, .08, .08), "blue": (.2, .45, .9), "black": (.06, .06, .06), "orange": (.95, .5, .1)}
    st = [part(l, g[k], c, (0, 0, 0)) for k, l, c in (("motor_flange", "Motor flange", (.72, .72, .74)), ("motor_body", "Motor body", (.12, .12, .13)),
          ("motor_cap", "Motor rear cap", (.07, .07, .08)), ("motor_bearing", "Motor rear bearing", (.75, .75, .77)), ("gear", "Gear and front boss", (.8, .62, .25)))]
    st += [part(f"Motor wire, {n}", g["wire_" + n], c, (0, 0, 0)) for n, c in col.items()] + [part(f"New cable, {n}", g["cable_" + n], c, (0, 0, 60)) for n, c in col.items()]
    d.recompute()
    top = group("NEMA14 wire restraint: DRAFT, not test-printed yet", [rest, plug, cab] + sc)
    group("Stand-ins, not parts: 36 mm NEMA14 motor and wires (simplified)", st); d.recompute()
    world = lambda o: (lambda q: (setattr(q, "Placement", o.Placement), q)[1])(o.Shape.copy())
    ps = [rest, plug, cab] + sc + st
    for f, n in ((0, "assembled"), (1, "at the full slider")):
        q = {o: world(o).translated(o.ExplodeDirection * f) for o in ps}; bad = []
        for i, a in enumerate(ps):
            for z in ps[i + 1:]:
                both = {a, z}
                if both <= set(st) or (f == 0 and (a in sc or z in sc) and st[0] in both) or (plug in both and any(o.Label.startswith("Motor wire") for o in both)) or (cab in both and any(o.Label.startswith("New cable") for o in both)): continue
                if q[a].BoundBox.intersect(q[z].BoundBox) and q[a].common(q[z]).Volume > 0.01: bad.append((a.Label, z.Label))
        check(not bad, f"{n}: no two parts overlap {bad}")
    if App.GuiUp:
        import FreeCADGui as Gui
        for o, rgb in want.items(): m = App.Material(); m.DiffuseColor = (*rgb, 0.0); o.ViewObject.ShapeAppearance = [m]
        Gui.updateGui()
    check(App.GuiUp, "colours need the GUI")
    d.License = "CC-BY-NC-4.0"; d.LicenseURL = "https://creativecommons.org/licenses/by-nc/4.0/"; d.CreatedBy = "dvystrcil"
    d.Comment = "Draft, not test-printed. Holds the motor's XH plug so the wires can't bend where they enter the motor. Measure your motor, plug and wire exit before cutting any wire."
    d.saveAs(DST); x = zipfile.ZipFile(DST).read("Document.xml").decode()
    check("CC-BY-NC-4.0" in x and "ExplodeDirection" in x and "/home/" not in x, "saved file: licence in, explode in, no local paths")
try: main()
except Exception: log("FAIL  " + traceback.format_exc()); R.FAILS.append("crash")
log("assembly: " + ("OK" if not R.FAILS else "FAILED")); open(OUT + "/assembly.log", "w").write("\n".join(R.LOG) + "\n"); os._exit(bool(R.FAILS))
