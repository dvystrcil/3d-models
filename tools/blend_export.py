"""Export one Blender object, modifiers applied, as a binary STL. Run with Blender:

    blender -b <file.blend> --python tools/blend_export.py -- <object name> <out.stl>

Prints BLEND-EXPORT-OK <faces> <x> <y> <z> (the object's evaluated size) on success.
Blender's snap package gets a private /tmp: keep this script and <out.stl> outside /tmp.
"""
import sys
import bpy

name, out = sys.argv[sys.argv.index("--") + 1:][:2]
obj = bpy.data.objects[name]
dg = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dg)
mesh = ev.to_mesh()
mesh.transform(obj.matrix_world)
mesh.calc_loop_triangles()
import struct
with open(out, "wb") as f:
    f.write(b"\0" * 80 + struct.pack("<I", len(mesh.loop_triangles)))
    for t in mesh.loop_triangles:
        f.write(struct.pack("<3f", *t.normal))
        for i in t.vertices:
            f.write(struct.pack("<3f", *mesh.vertices[i].co))
        f.write(b"\0\0")
xs, ys, zs = zip(*(v.co for v in mesh.vertices))
print("BLEND-EXPORT-OK", len(mesh.loop_triangles),
      *(round(max(c) - min(c), 2) for c in (xs, ys, zs)))
ev.to_mesh_clear()
