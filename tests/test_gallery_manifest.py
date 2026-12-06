"""gallery_manifest.py: records/published.csv + records/gallery.csv -> one entry per gallery model, ready to wrap."""
import csv, json, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "tools" / "gallery_manifest.py"


def write(path, fields, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


class ManifestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        write(d / "published.csv", ["printables_title", "local_path", "origin", "parents", "published_licence", "notes"], [
            dict(printables_title="Cup", origin="own", published_licence="Public Domain"),
            dict(printables_title="Hanger", origin="remix", parents="Jude Poster Holder (BY-NC-SA)",
                 published_licence="BY-NC-SA"),
            dict(printables_title="Bin", origin="own", published_licence="BY-NC"),
            dict(printables_title="Basket", origin="own", published_licence="BY-NC-SA"),
            dict(printables_title="Bucket", origin="remix", parents="BADO Bucket (BY-NC-SA)", published_licence="BY-NC-SA"),
        ])
        write(d / "gallery.csv", ["printables_title", "gallery_name", "sources", "status", "note"], [
            dict(printables_title="Cup", gallery_name="cup", sources="a/cup.stl", status="ready"),
            dict(printables_title="Hanger", gallery_name="hanger", sources="h/base.stl;h/cap.stl", status="ready"),
            dict(printables_title="Bin", gallery_name="bin", sources="blend:b/bin.blend#Bin.001", status="ready",
                 note="no STL export"),
            dict(printables_title="Basket", gallery_name="pair", sources="", status="hold", note="which file?"),
            dict(printables_title="Bucket", gallery_name="pair", sources="", status="hold", note="see Basket"),
        ])
        cls.proc = subprocess.run([sys.executable, "-I", str(SCRIPT), "--published", str(d / "published.csv"),
                                   "--gallery", str(d / "gallery.csv"), "--root", "/models"],
                                  capture_output=True, text=True)
        cls.out = json.loads(cls.proc.stdout) if cls.proc.returncode == 0 else {}
        cls.by = {m["name"]: m for m in cls.out.get("ready", [])}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_runs(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)

    def test_only_ready_rows_are_built_held_ones_are_listed(self):
        self.assertEqual(sorted(self.by), ["bin", "cup", "hanger"])
        self.assertEqual([h["name"] for h in self.out["hold"]], ["pair", "pair"])
        self.assertEqual(self.out["hold"][0]["note"], "which file?")

    def test_licence_is_the_pages_own(self):
        self.assertEqual((self.by["bin"]["license"], self.by["bin"]["license_url"]),
                         ("CC-BY-NC-4.0", "https://creativecommons.org/licenses/by-nc/4.0/"))
        self.assertEqual(self.by["hanger"]["license"], "CC-BY-NC-SA-4.0")
        # Printables says only "Public Domain": record that, not a guessed CC0
        self.assertEqual((self.by["cup"]["license"], self.by["cup"]["license_url"]), ("Public Domain", ""))

    def test_remix_credits_its_parents(self):
        self.assertIn("Remix of: Jude Poster Holder (BY-NC-SA)", self.by["hanger"]["comment"])
        self.assertIn("own original design", self.by["cup"]["comment"])

    def test_parts_and_sources(self):
        self.assertEqual(self.by["hanger"]["parts"], [
            {"label": "base", "kind": "stl", "path": "/models/h/base.stl"},
            {"label": "cap", "kind": "stl", "path": "/models/h/cap.stl"}])
        self.assertEqual(self.by["bin"]["parts"], [
            {"label": "Bin.001", "kind": "blend", "path": "/models/b/bin.blend", "object": "Bin.001"}])

    def test_every_model_says_it_is_a_converted_mesh(self):
        for m in self.by.values():
            self.assertIn("not an editable FreeCAD history", m["comment"])
            self.assertEqual(m["created_by"], "dvystrcil")

    def test_unknown_licence_is_an_error(self):
        d = Path(self.tmp.name)
        write(d / "bad.csv", ["printables_title", "origin", "parents", "published_licence"],
              [dict(printables_title="Cup", origin="own", published_licence="All rights reserved")])
        p = subprocess.run([sys.executable, "-I", str(SCRIPT), "--published", str(d / "bad.csv"),
                            "--gallery", str(d / "gallery.csv"), "--root", "/models"], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("unknown licence 'All rights reserved'", p.stderr)


if __name__ == "__main__":
    unittest.main()
