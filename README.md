# 3d-models

My 3D-printing models: what's mine, what's a remix, what's someone else's, and under which licence. Small single-part
designs will live here. A model that becomes a project (a generator script, a build guide, several parts) gets its own
repo instead, like [picture-frame-stand](https://github.com/dvystrcil/picture-frame-stand) and
[cyd-media-remote](https://github.com/dvystrcil/cyd-media-remote).

## What's here

| Path | What |
|---|---|
| [`records/published.csv`](records/published.csv) | Every model I've published on [Printables](https://www.printables.com/@DanVystrcil_1418479/models): own or remix, its parents, and the licence the page states. **This is the final word on origin**, and it overrides any guess the inventory makes. |
| [`records/downloads.csv`](records/downloads.csv) | Other people's models I've downloaded: site, ID, URL, designer, licence. **Only the record**: their files are never committed here. |
| [`tools/inventory_3d.py`](tools/inventory_3d.py) | A read-only inventory of a model folder. It guesses origin from the evidence the files carry. |
| [`tools/contact_sheet.py`](tools/contact_sheet.py) | A numbered thumbnail page of one origin class from `inventory.csv` (default `unknown`), so the owner can pick out their own models at a glance. It uses the slicer's plate render inside a 3MF first, then an [f3d](https://f3d.app) render of the largest STL/STEP, then a photo. |
| [`records/gallery.csv`](records/gallery.csv) | Which published models go to [fc-gallery](https://fc-gallery.sirddail.net), from which source files. `hold` rows wait for an answer (the note says what). |
| [`tools/gallery_manifest.py`](tools/gallery_manifest.py), [`tools/blend_export.py`](tools/blend_export.py), [`tools/wrap_fcstd.py`](tools/wrap_fcstd.py) | Turn each `ready` row into an `.FCStd` carrying the page's licence and, for a remix, its parents. See [The gallery](#the-gallery). |
| [`tests/`](tests/) | Fixture tests for the tools that run without Blender or FreeCAD. |
| [`models/`](models/) | My own sources, one folder per model, each with its own `LICENSE` and a `REUSE.toml` annotation. Today: [christmas-tree-holder](models/christmas-tree-holder/), [nema14-wire-restraint](models/nema14-wire-restraint/) (a draft), [magnet-press](models/magnet-press/), [dormzie-vacuum-stand](models/dormzie-vacuum-stand/) (its hose post is a draft) and [terrarium-stand](models/terrarium-stand/) (a draft), all CC BY-NC 4.0. |

## Licences

Each model keeps the licence it was published under. I use three, and I don't relicense anything already shared:

- **CC BY-NC 4.0**: most of my own designs.
- **CC BY-NC-SA 4.0**: some of my own designs, and every remix whose parent is ShareAlike or NonCommercial.
- **Public Domain (CC0)**: the Elegoo Spool Center Holder.

A remix keeps its parents' terms and credits them, as `published.csv` records. A part made to *fit* someone else's
model (a wrench for their cap, a cone for inside their tree) is my own design, not a remix.

The tools, tests, records and this README are [MIT](LICENSE). [REUSE.toml](REUSE.toml) gives each file's licence; the
licence texts are in [LICENSES/](LICENSES/).

## The inventory

```sh
python3 tools/inventory_3d.py ~/Documents/"3D Files" --out /tmp/inventory   # writes inventory.csv/.md, downloads.csv
python3 -m unittest discover -s tests
```

Then, to pick out your own models from the unknowns:

```sh
python3 tools/contact_sheet.py ~/Documents/"3D Files" --inventory /tmp/inventory/inventory.csv --out /tmp/unknowns
```

Neither tool writes inside the folder it scans. The inventory's origin column is a **guess**:

| Guess | Evidence |
|---|---|
| download | A Thingiverse export (`<name> - <id>` with README/LICENSE), or a Printables export (`*-model_files/` with its PDF) |
| download? | A 3MF whose slicer `source_file` came from a `Downloads` folder |
| own | A source file (`.blend`, `.FCStd`, `.f3d`) with no download marker nearby |
| own? | A loose STL/3MF exported from a `.blend` next to it |
| remix? | A download folder that also holds a source file of mine |
| unknown | Nothing to go on |

**"own" is the weakest guess.** A source file only shows who last saved it. A download imported into Blender and
resized looks exactly like an original. Two of my published remixes were classed "own" this way. Treat "own" as
"has a source file" until `published.csv`, or I, say otherwise.

## The gallery

Published models go to fc-viewer as `.FCStd` files, so each carries its licence (`License`, `LicenseURL`),
`CreatedBy` and a `Comment` with its origin and, for a remix, its parents. The viewer shows the licence on every
card and download. These are **converted meshes** (STEP parts stay solids): not editable FreeCAD histories. A model
is rebuilt as a real FreeCAD history only when it's next changed.

```sh
python3 tools/gallery_manifest.py > /tmp/g/manifest.json                    # records -> what to build
blender -b <file.blend> --python tools/blend_export.py -- <object> /tmp/g/work/<name>/<object>.stl   # blend parts only
GALLERY_MANIFEST=/tmp/g/manifest.json GALLERY_WORK=/tmp/g/work GALLERY_OUT=/tmp/g/out freecadcmd tools/wrap_fcstd.py
curl --data-binary @/tmp/g/out/<name>.FCStd "http://<fc-viewer>/api/models/<name>?filename=<name>.FCStd"
```

`wrap_fcstd.py` re-reads every saved file and stops if the licence didn't land: FreeCAD's default is "All rights
reserved". Snap Blender has a private `/tmp`, so keep its script and output elsewhere.

A **remix** goes public only where its parents' credit is shown, not just stored in the file
([fc-viewer#31](https://github.com/dvystrcil/fc-viewer/issues/31)).
