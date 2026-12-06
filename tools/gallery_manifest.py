#!/usr/bin/env python3
"""records/published.csv + records/gallery.csv -> a JSON manifest of the models to put in fc-viewer.

    python3 tools/gallery_manifest.py [--published records/published.csv] [--gallery records/gallery.csv] \
        [--root ~/Documents/"3D Files"] > manifest.json

Output: {"ready": [model, ...], "hold": [{name, title, note}, ...]}. A model is
  {name, title, license, license_url, created_by, comment, parts: [{label, kind, path[, object]}]}
where kind is stl, step or blend (blend parts name the Blender object to export, modifiers applied).
tools/wrap_fcstd.py turns each ready model into an .FCStd carrying that licence.

The licence is the one the model's Printables page states, never a guess: an unknown string is an error.
"""
import argparse, csv, json, sys
from pathlib import Path

LICENCES = {  # Printables' wording -> (FreeCAD License, LicenseURL)
    "BY-NC": ("CC-BY-NC-4.0", "https://creativecommons.org/licenses/by-nc/4.0/"),
    "BY-NC-SA": ("CC-BY-NC-SA-4.0", "https://creativecommons.org/licenses/by-nc-sa/4.0/"),
    # Printables names no instrument (CC0 or the PD mark), so the file says what the page says.
    "Public Domain": ("Public Domain", ""),
}
NOTE = ("Converted from the published mesh/STEP export: not an editable FreeCAD history. "
        "The design history lives in the original Blender/Fusion file.")


def parts(sources: str, root: Path):
    out = []
    for s in filter(None, (x.strip() for x in sources.split(";"))):
        if s.startswith("blend:"):
            path, obj = s[len("blend:"):].split("#", 1)
            out.append(dict(label=obj, kind="blend", path=str(root / path), object=obj))
        else:
            kind = "step" if s.lower().endswith((".step", ".stp")) else "stl"
            out.append(dict(label=Path(s).stem, kind=kind, path=str(root / s)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    repo = Path(__file__).resolve().parent.parent
    ap.add_argument("--published", type=Path, default=repo / "records/published.csv")
    ap.add_argument("--gallery", type=Path, default=repo / "records/gallery.csv")
    ap.add_argument("--root", type=Path, default=Path.home() / "Documents/3D Files")
    a = ap.parse_args()
    pub = {r["printables_title"]: r for r in csv.DictReader(open(a.published))}
    ready, hold = [], []
    for g in csv.DictReader(open(a.gallery)):
        p = pub.get(g["printables_title"])
        if p is None:
            sys.exit(f"gallery.csv names {g['printables_title']!r}, which published.csv doesn't have")
        if p["published_licence"] not in LICENCES:
            sys.exit(f"{g['printables_title']}: unknown licence {p['published_licence']!r}: add it to LICENCES")
        if g["status"] != "ready":
            hold.append(dict(name=g["gallery_name"], title=g["printables_title"], note=g.get("note", "")))
            continue
        lic, url = LICENCES[p["published_licence"]]
        origin = f"Remix of: {p['parents']}." if p["origin"] == "remix" else "dvystrcil's own original design."
        comment = f"Printables: {g['printables_title']}. {origin} {NOTE}"
        if g.get("note"):
            comment += f" Note: {g['note']}."
        ready.append(dict(name=g["gallery_name"], title=g["printables_title"], license=lic, license_url=url,
                          created_by="dvystrcil", comment=comment, parts=parts(g["sources"], a.root)))
    json.dump(dict(ready=ready, hold=hold), sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
