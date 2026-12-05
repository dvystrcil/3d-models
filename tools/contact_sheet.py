#!/usr/bin/env python3
"""A contact sheet of one origin class from inventory.csv: a numbered thumbnail per model, so the owner can
say "3, 17 and 40 are mine" instead of opening 100 folders.

    python3 tools/contact_sheet.py ~/Documents/"3D Files" --inventory /tmp/inventory/inventory.csv \
        --out /tmp/unknowns [--origin unknown] [--renderer f3d|none]

Writes OUT/index.html, OUT/sheet.csv (n, path, modified, types, preview_from, image) and OUT/img/.
Read-only on the scanned folder; refuses an --out inside it.

Preview, best first:
  1. the slicer's own plate render inside the largest 3MF (Metadata/plate_1.png, or any PNG in Metadata/);
  2. an f3d render of the largest STL, STEP or OBJ (skipped with --renderer none);
  3. a photo (jpg/png) in the folder;
  otherwise "no preview", shown, not hidden.
"""
import argparse, csv, html, shutil, subprocess, sys, zipfile
from pathlib import Path

MESH = (".stl", ".step", ".stp", ".obj")
PHOTO = (".jpg", ".jpeg", ".png")
F3D = ["f3d", "--no-config", "--resolution", "320,320", "--up=+Z", "--camera-direction=-1,1,-0.8",
       "--color=0.95,0.6,0.25", "--background-color=0.97,0.97,0.97"]


def files_of(p: Path):
    if p.is_file():
        return [p]
    return sorted((f for f in p.rglob("*") if f.is_file()), key=lambda f: str(f).lower())


def largest(files, exts):
    c = [f for f in files if f.suffix.lower() in exts]
    return max(c, key=lambda f: f.stat().st_size) if c else None


def slicer_thumb(threemf: Path):
    """(member name, bytes) of the plate render, or None"""
    try:
        with zipfile.ZipFile(threemf) as z:
            names = z.namelist()
            pngs = [n for n in names if n.startswith("Metadata/") and n.lower().endswith(".png")]
            pick = next((n for n in ("Metadata/plate_1.png", "Metadata/thumbnail.png") if n in names), None)
            pick = pick or next((n for n in sorted(pngs) if "small" not in n and "pick" not in n), None)
            return (pick, z.read(pick)) if pick else None
    except (zipfile.BadZipFile, OSError):
        return None


def preview(entry: Path, n: int, img: Path, renderer: str):
    """(image file name or "", where it came from)"""
    files = files_of(entry)
    for threemf in sorted((f for f in files if f.suffix.lower() == ".3mf"), key=lambda f: -f.stat().st_size):
        t = slicer_thumb(threemf)
        if t:
            (img / f"{n}.png").write_bytes(t[1])
            return f"{n}.png", f"{threemf.relative_to(entry.parent if entry.is_file() else entry)}: {t[0]}"
    mesh = largest(files, MESH)
    if mesh and renderer == "f3d":
        out = img / f"{n}.png"
        try:
            subprocess.run(F3D + ["--output", str(out), str(mesh)], capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            pass
        if out.exists() and out.stat().st_size:
            return out.name, f"{mesh.name} (f3d render)"
    photo = largest(files, PHOTO)
    if photo:
        name = f"{n}{photo.suffix.lower()}"
        shutil.copyfile(photo, img / name)
        return name, photo.name
    return "", "none"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path)
    ap.add_argument("--inventory", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--origin", default="unknown")
    ap.add_argument("--renderer", choices=["f3d", "none"], default="f3d")
    a = ap.parse_args()
    root, out = a.root.resolve(), a.out.resolve()
    if out == root or root in out.parents:
        sys.exit(f"refusing: --out {out} is inside the scanned folder {root}")
    if a.renderer == "f3d" and not shutil.which("f3d"):
        sys.exit("f3d not found: install it or pass --renderer none")
    rows = [r for r in csv.DictReader(open(a.inventory)) if r["origin"] == a.origin]
    img = out / "img"
    img.mkdir(parents=True, exist_ok=True)
    sheet = []
    for n, r in enumerate(rows, 1):
        image, src = preview(root / r["path"], n, img, a.renderer)
        sheet.append(dict(n=n, path=r["path"], modified=r.get("modified", ""), types=r.get("types", ""),
                          preview_from=src, image=f"img/{image}" if image else ""))
    with open(out / "sheet.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sheet[0]) if sheet else ["n"])
        w.writeheader()
        w.writerows(sheet)
    cards = []
    for s in sheet:
        pic = (f'<img src="{html.escape(s["image"])}" loading="lazy" alt="">' if s["image"]
               else '<div class="none">no preview</div>')
        cards.append(f'<figure>{pic}<figcaption><b>{s["n"]}</b> {html.escape(s["path"])}'
                     f'<small>{html.escape(s["modified"])} · {html.escape(s["types"])}</small></figcaption></figure>')
    (out / "index.html").write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>{html.escape(a.origin)}: {len(sheet)} models</title><style>
body{{font:14px system-ui,sans-serif;margin:16px;background:#fafafa;color:#222}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}}
figure{{margin:0;background:#fff;border:1px solid #ddd;border-radius:6px;overflow:hidden}}
img,.none{{width:100%;aspect-ratio:1;object-fit:contain;background:#f4f4f4;display:block}}
.none{{display:flex;align-items:center;justify-content:center;color:#999}}
figcaption{{padding:6px 8px;word-break:break-word}} b{{font-size:16px;margin-right:4px}}
small{{display:block;color:#777;margin-top:2px}}</style></head><body>
<h1>{html.escape(a.origin)}: {len(sheet)} models</h1>
<p>Note the numbers of the ones you made; everything else is treated as not yours.</p>
<main>
{chr(10).join(cards)}
</main></body></html>
""")
    print(f"{len(sheet)} models, {sum(1 for s in sheet if s['image'])} with a preview -> {out / 'index.html'}")


if __name__ == "__main__":
    main()
