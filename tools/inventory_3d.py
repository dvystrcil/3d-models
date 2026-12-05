#!/usr/bin/env python3
"""Read-only inventory of a 3D-model folder tree (default: ~/Documents/3D Files).

One row per top-level entry; a top-level folder that is a *category* (it holds
sub-folders) also gets one row per child. For each row it gathers origin
evidence and writes CSV + Markdown. It never writes inside the scanned tree.

Evidence recognised:
  thingiverse  folder "<name> - <id>" with README.txt / LICENSE.txt (Thingiverse export)
  printables   "<slug>-model_files/" with "<id>-<slug>-<uuid>.pdf" (Printables export;
               designer + licence read from the PDF via pdftotext)
  freecad      *.FCStd (Document.xml CreatedBy / License read from the zip)
  blender/f3d  *.blend / *.f3d sources (owner-made, usually)
  step         FILE_NAME / author fields in the STEP header
  3mf          Designer / License / Origin / Title in 3D/3dmodel.model
"""
import argparse, csv, datetime as dt, os, re, subprocess, sys, zipfile
from collections import Counter
from pathlib import Path

SKIP_EXT = {".fcbak", ".blend1"}
OWNER = {"dvystrcil", "dan", "dan vystrcil"}
SOURCE_EXT = {".fcstd": "FreeCAD", ".blend": "Blender", ".f3d": "Fusion"}
TV_RE = re.compile(r"^(?P<name>.+?) - (?P<id>\d{5,8})$")
PR_PDF_RE = re.compile(r"^(?P<id>\d+)-.+-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.pdf$")


def files_under(p: Path):
    if p.is_file():
        yield p
        return
    for root, dirs, fs in os.walk(p):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in fs:
            fp = Path(root, f)
            if fp.suffix.lower() in SKIP_EXT:
                continue
            yield fp


def read_text(p: Path, n=4000):
    try:
        return p.read_text(errors="replace")[:n]
    except OSError:
        return ""


def thingiverse(fp: Path):
    """fp is a dir named '<name> - <id>' (or None)."""
    m = TV_RE.match(fp.name)
    if not m or not fp.is_dir():
        return None
    readme = read_text(fp / "README.txt")
    lic = read_text(fp / "LICENSE.txt")
    url = re.search(r"https?://\S*thingiverse\.com/thing:\d+", readme)
    by = re.search(r" by (\S+) on Thingiverse", readme)
    licm = re.search(r"licensed under (.+?)(?:\.|$)", lic, re.M)
    return dict(site="Thingiverse", id=m["id"],
                url=url[0] if url else f"https://www.thingiverse.com/thing:{m['id']}",
                designer=by[1] if by else "", licence=licm[1].strip() if licm else "")


def pdf_text(pdf: Path):
    try:
        return subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True,
                              text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def printables(pdf: Path):
    m = PR_PDF_RE.match(pdf.name)
    if not m:
        return None
    raw = pdf_text(pdf)
    lines = [l.strip() for l in raw.splitlines() if l.strip()]
    designer = ""
    for i, l in enumerate(lines):  # designer is the line just above "VIEW IN BROWSER"
        if l.startswith("VIEW IN BROWSER") and i:
            designer = lines[i - 1]
            break
    licence = ""
    for i, l in enumerate(lines):  # "This work is licensed under a" / "Creative Commons (…)" / "<name>"
        if l.startswith("This work is licensed under"):
            body = []
            for x in lines[i + 1:i + 5]:
                if x[0] in "✖✔":
                    break
                body.append(x)
            licence = " ".join(body)
            licence = re.sub(r"^Creative Commons \((?:4\.0 )?International License\) ", "CC ", licence)
            break
    return dict(site="Printables", id=m["id"], url=f"https://www.printables.com/model/{m['id']}",
                designer=designer, licence=licence)


def zip_member(fp: Path, name: str, n=200_000):
    try:
        with zipfile.ZipFile(fp) as z:
            with z.open(name) as f:
                return f.read(n).decode("utf-8", "replace")
    except (KeyError, zipfile.BadZipFile, OSError):
        return ""


def threemf_meta(fp: Path):
    head = zip_member(fp, "3D/3dmodel.model", 20_000)
    out = {}
    for k in ("Designer", "License", "Origin", "Title", "Application"):
        m = re.search(rf'<metadata name="{k}">([^<]+)</metadata>', head)
        if m and m[1].strip():
            out[k] = m[1].strip()
    cfg = zip_member(fp, "Metadata/model_settings.config", 500_000)
    srcs = sorted(set(re.findall(r'key="source_file" value="([^"]+)"', cfg)))
    if srcs:
        out["source_file"] = srcs
    return out


def fcstd_meta(fp: Path):
    doc = zip_member(fp, "Document.xml", 50_000)
    out = {}
    for k in ("CreatedBy", "License", "LicenseURL", "Company"):
        m = re.search(rf'<Property name="{k}"[^>]*>\s*<String value="([^"]*)"', doc)
        if m and m[1].strip():
            out[k] = m[1].strip()
    prog = re.search(r'ProgramVersion="([^"]+)"', doc)
    if prog:
        out["FreeCAD"] = prog[1].split()[0]
    return out


def step_str(s):
    """Decode STEP \\X2\\<UTF-16 hex>\\X0\\ escapes (Cyrillic part names etc.)."""
    return re.sub(r"\\X2\\([0-9A-Fa-f]+)\\X0\\",
                  lambda m: bytes.fromhex(m[1]).decode("utf-16-be", "replace"), s)


def step_meta(fp: Path):
    try:
        with open(fp, "r", errors="replace") as f:
            head = f.read(200_000)
    except OSError:
        return {}
    m = re.search(r"FILE_NAME\s*\((.*?)\)\s*;", head, re.S)
    out = {}
    if m:
        # FILE_NAME(name, timestamp, (author), (org), preprocessor, originating_system, authorization)
        q = re.findall(r"'([^']*)'", m[1])
        if len(q) >= 7:
            out = {"name": q[0], "author": q[2], "org": q[3], "system": q[5]}
    prods = list(dict.fromkeys(step_str(x) for x in re.findall(r"PRODUCT\s*\(\s*'([^']*)'", head)))
    if prods:
        out["products"] = ",".join(prods[:4]) + ("…" if len(prods) > 4 else "")
    junk = {"", "Unknown", "Open CASCADE Shape Model", "none", "None"}
    return {k: v for k, v in out.items() if v.strip() not in junk}


def analyse(entry: Path, rel: str):
    files = list(files_under(entry))
    exts = Counter(f.suffix.lower().lstrip(".") or "(none)" for f in files)
    mtime = max((f.stat().st_mtime for f in files), default=entry.stat().st_mtime)
    ev, sources, downloads = [], Counter(), []
    lic, url, designer, from_dl = set(), set(), set(), set()

    dirs = [entry] + ([Path(r, d) for r, ds, _ in os.walk(entry) for d in ds] if entry.is_dir() else [])
    for d in dirs:
        tv = thingiverse(d)
        if tv:
            downloads.append(dict(tv, path=d))
        elif d.name.endswith("-model_files") and not any(PR_PDF_RE.match(x.name) for x in d.glob("*.pdf")):
            downloads.append(dict(site="model-site layout (no PDF)", id=d.name[:-12], url="", designer="", licence="",
                                  path=d))
    for f in files:
        suf = f.suffix.lower()
        if suf == ".pdf" and f.parent.name.endswith("-model_files"):
            pr = printables(f)
            if pr:
                downloads.append(dict(pr, path=f.parent))
        if suf in SOURCE_EXT:
            # a source inside a Thingiverse export's files/ is the designer's, not the owner's
            if f.parent.name == "files" and TV_RE.match(f.parent.parent.name):
                ev.append(f"designer's {SOURCE_EXT[suf]} source [{f.name}]")
            else:
                sources[SOURCE_EXT[suf]] += 1
        if suf == ".fcstd":
            m = fcstd_meta(f)
            if m.get("License"):
                d = " default" if m["License"] == "All rights reserved" else ""
                lic.add(f"{m['License']} (FCStd{d})")
            if m.get("CreatedBy"):
                ev.append(f"FCStd CreatedBy={m['CreatedBy']}")
        elif suf == ".3mf":
            m = threemf_meta(f)
            for k in ("Designer", "License", "Origin"):
                if k in m:
                    ev.append(f"3MF {k}={m[k]} [{f.name}]")
            if m.get("License"):
                lic.add(f"{m['License']} (3MF)")
            if m.get("Designer"):
                designer.add(m["Designer"])
            if m.get("Origin", "").startswith("http"):
                url.add(m["Origin"])
            for src in m.get("source_file", []):
                base = re.split(r"[\\/]", src)[-1]
                parts = re.split(r"[\\/]", src)
                where = "Downloads" if re.search(r"[\\/]Downloads[\\/]", src, re.I) else (
                    "/".join(parts[-3:-1]) or "?")
                ev.append(f"3MF imported {base} from {where}")
                if where == "Downloads":
                    from_dl.add(base)
        elif suf in (".step", ".stp"):
            m = step_meta(f)
            if m:
                ev.append("STEP " + ", ".join(f"{k}={v}" for k, v in m.items()) + f" [{f.name}]")

    for dl in downloads:
        ev.insert(0, f"{dl['site']} {dl['id']}" + (f" by {dl['designer']}" if dl['designer'] else ""))
        url.add(dl["url"])
        if dl["licence"]:
            lic.add(f"{dl['licence']} ({dl['site']})")
        if dl["designer"]:
            designer.add(dl["designer"])
    if sources:
        ev.append("sources: " + ", ".join(f"{n} {k}" for k, n in sorted(sources.items())))

    foreign = {d for d in designer if d.lower() not in OWNER}
    has_src = bool(sources)
    # model files not accounted for by a download marker
    if downloads and has_src:
        origin = "remix?"
    elif downloads or foreign:
        origin = "download"
    elif has_src:
        origin = "own"
    elif from_dl:
        origin = "download?"
    else:
        origin = "unknown"
    # a loose export next to its Blender source: Blender names exports "<blend>-<object>.stl"
    if origin == "unknown" and entry.is_file():
        for b in entry.parent.glob("*.blend"):
            if entry.stem.lower().startswith(b.stem.lower()):
                origin = "own?"
                ev.append(f"export of sibling {b.name}")
                break

    return dict(path=rel, kind="dir" if entry.is_dir() else "file", origin=origin,
                n_files=len(files), types=" ".join(f"{k}:{v}" for k, v in exts.most_common()),
                designer="; ".join(sorted(designer)), licence="; ".join(sorted(lic)),
                url=" ".join(sorted(url)),
                modified=dt.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d"),
                downloads=len(downloads), evidence=" | ".join(dict.fromkeys(ev))[:600],
                download_list=[dict(dl, path=str(Path(rel) / dl["path"].relative_to(entry)).removesuffix("/."))
                               for dl in downloads])


def is_category(d: Path):
    if TV_RE.match(d.name) or d.name.endswith("-model_files"):
        return False
    subs = [c for c in d.iterdir() if c.is_dir() and not c.name.startswith(".")]
    return len(subs) >= 2


def entries(root: Path, exclude):
    for e in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if e.name.startswith(".") and e.is_dir() or e.name in exclude:
            continue
        if e.is_file() and e.suffix.lower() in SKIP_EXT:
            continue
        yield e, e.name, 0
        if e.is_dir() and is_category(e):
            for c in sorted(e.iterdir(), key=lambda p: p.name.lower()):
                if c.name.startswith(".") or (c.is_file() and c.suffix.lower() in SKIP_EXT):
                    continue
                yield c, f"{e.name}/{c.name}", 1


def md_escape(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=str(Path.home() / "Documents/3D Files"))
    ap.add_argument("--out", required=True, help="output dir (must be outside root)")
    ap.add_argument("--exclude", action="append", default=["INVENTORY-HANDOFF.md"])
    a = ap.parse_args()
    root, out = Path(a.root).resolve(), Path(a.out).resolve()
    if out == root or root in out.parents:
        sys.exit("refusing: --out is inside the scanned tree (this tool is read-only)")
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    for e, rel, depth in entries(root, set(a.exclude)):
        r = analyse(e, rel)
        r["depth"] = depth
        rows.append(r)
    # a category row's own origin is meaningless: summarise its children instead
    for r in rows:
        if r["depth"] == 0:
            kids = [k for k in rows if k["depth"] == 1 and k["path"].startswith(r["path"] + "/")]
            if kids:
                r["origin"] = "category: " + ", ".join(
                    f"{k} {v}" for k, v in Counter(k["origin"] for k in kids).most_common())

    # downloads.csv: every download marker once (a category row repeats its children's markers)
    seen, dls = set(), []
    for r in rows:
        for dl in r.pop("download_list"):
            key = (dl["site"], dl["id"], dl["path"])
            if key not in seen:
                seen.add(key)
                dls.append(dl)
    with open(out / "downloads.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["site", "id", "url", "designer", "licence", "path"])
        w.writeheader()
        w.writerows(sorted(dls, key=lambda d: d["path"].lower()))

    cols = ["path", "depth", "kind", "origin", "n_files", "types", "designer", "licence", "url",
            "modified", "downloads", "evidence"]
    with open(out / "inventory.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    top = [r for r in rows if r["depth"] == 0]
    with open(out / "inventory.md", "w") as f:
        f.write(f"# Inventory of {root}\n\nGenerated {dt.datetime.now():%Y-%m-%d %H:%M} by inventory_3d.py\n\n")
        f.write("Top-level: " + ", ".join(f"{k} {v}" for k, v in Counter(r['origin'].split(':')[0] for r in top).most_common()) + "\n\n")
        f.write("| Path | Origin | Files | Types | Designer | Licence | URL | Modified | Evidence |\n")
        f.write("|---|---|---|---|---|---|---|---|---|\n")
        for r in rows:
            name = ("↳ " if r["depth"] else "") + r["path"]
            f.write("| " + " | ".join(md_escape(x) for x in (
                name, r["origin"], r["n_files"], r["types"][:60], r["designer"], r["licence"],
                r["url"], r["modified"], r["evidence"][:200])) + " |\n")
    print(f"{len(rows)} rows ({len(top)} top-level) -> {out}/inventory.csv, inventory.md")
    print("top-level:", Counter(r["origin"].split(":")[0] for r in top))
    print("projects (non-category rows):", Counter(r["origin"] for r in rows if not r["origin"].startswith("category")))


if __name__ == "__main__":
    main()
