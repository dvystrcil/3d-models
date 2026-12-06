"""Wrap each ready model of a gallery manifest in an .FCStd that carries its licence. Run with FreeCAD:

    GALLERY_MANIFEST=manifest.json GALLERY_WORK=work/ GALLERY_OUT=out/ freecadcmd tools/wrap_fcstd.py

STL parts become Mesh::Feature objects, STEP parts Part::Feature solids. Several parts are laid out
in a row along X, 5 mm apart (each was exported at the origin). A `blend` part must already
be exported (tools/blend_export.py) to GALLERY_WORK/<model name>/<object>.stl. The document gets
Label (the Printables title), License, LicenseURL, CreatedBy and Comment (origin, parents, how it was
converted). After saving, the script re-reads Document.xml from the zip and checks those properties:
FreeCAD defaults License to "All rights reserved", and a silent miss would publish that.

Prints WRAP-OK <name> <parts> <x> <y> <z> per model and WRAP-COMPLETE <n> at the end; a failed check
prints WRAP-FAIL and stops.
"""
import json, os, re, sys, zipfile
import FreeCAD, Mesh, Part

man = json.load(open(os.environ["GALLERY_MANIFEST"]))
work, out = os.environ["GALLERY_WORK"], os.environ["GALLERY_OUT"]
os.makedirs(out, exist_ok=True)


def fail(msg):
    print("WRAP-FAIL", msg)
    sys.stdout.flush()
    os._exit(1)


done = 0
for m in man["ready"]:
    doc = FreeCAD.newDocument(re.sub(r"\W", "_", m["name"]))
    doc.Label = m["title"]
    box = FreeCAD.BoundBox()
    x_next = None  # parts exported one by one all sit at the origin: lay several out in a row, 5 mm apart
    for p in m["parts"]:
        src = p["path"] if p["kind"] != "blend" else os.path.join(work, m["name"], p["object"] + ".stl")
        if not os.path.isfile(src):
            fail(f"{m['name']}: missing {src}")
        if p["kind"] == "step":
            shape = Part.read(src)
            if x_next is not None:
                shape.translate(FreeCAD.Vector(x_next - shape.BoundBox.XMin, 0, 0))
            o = doc.addObject("Part::Feature", "Part")
            o.Shape = shape
            box.add(shape.BoundBox)
            x_next = shape.BoundBox.XMax + 5
        else:
            mesh = Mesh.Mesh(src)
            if mesh.CountFacets == 0:
                fail(f"{m['name']}: {src} has no facets")
            if x_next is not None:
                mesh.translate(x_next - mesh.BoundBox.XMin, 0, 0)
            o = doc.addObject("Mesh::Feature", "Mesh")
            o.Mesh = mesh
            box.add(mesh.BoundBox)
            x_next = mesh.BoundBox.XMax + 5
        o.Label = p["label"]
    doc.License = m["license"]
    doc.LicenseURL = m["license_url"]
    doc.CreatedBy = m["created_by"]
    doc.Comment = m["comment"]
    doc.recompute()
    path = os.path.join(out, m["name"] + ".FCStd")
    doc.saveAs(path)
    FreeCAD.closeDocument(doc.Name)
    xml = zipfile.ZipFile(path).read("Document.xml").decode("utf-8")
    for prop, want in (("License", m["license"]), ("CreatedBy", m["created_by"])):
        got = re.search(rf'<Property name="{prop}" type="App::PropertyString"[^>]*>\s*<String value="([^"]*)"', xml)
        if not got or got.group(1) != want:
            fail(f"{m['name']}: saved {prop} is {got.group(1) if got else None!r}, want {want!r}")
    print("WRAP-OK", m["name"], len(m["parts"]), round(box.XLength, 1), round(box.YLength, 1), round(box.ZLength, 1))
    done += 1
print("WRAP-COMPLETE", done)
