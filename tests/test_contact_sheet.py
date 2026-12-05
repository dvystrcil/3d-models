"""Fixture tests for contact_sheet.py: run with `python3 -m unittest discover -s tests` from the repo root.

They don't need f3d: the fixtures are a 3MF with an embedded plate thumbnail and a folder with a photo,
plus one STL that gets no preview when the renderer is switched off (--renderer none)."""
import csv, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "tools" / "contact_sheet.py"
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c6360f8cfc0000003010100c9fe92ef0000000049454e44ae426082")


class ContactSheetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = cls.root = Path(cls.tmp.name, "tree")
        # a 3MF with the slicer's plate render, beside a bigger STL: the slicer render wins
        (root / "box").mkdir(parents=True)
        with zipfile.ZipFile(root / "box/box.3mf", "w") as z:
            z.writestr("Metadata/plate_1.png", PNG)
            z.writestr("Metadata/plate_1_small.png", b"small")
        (root / "box/box.stl").write_bytes(b"solid" + b" " * 5000)
        # only a photo
        (root / "photo").mkdir()
        (root / "photo/IMG_1.jpg").write_bytes(b"\xff\xd8jpeg")
        # only an STL, and rendering is off
        (root / "bare.stl").write_text("solid")
        # an own model: not on the sheet
        (root / "mine").mkdir()
        (root / "mine/mine.blend").write_text("x")
        inv = Path(cls.tmp.name, "inventory.csv")
        with open(inv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["path", "kind", "origin", "types", "modified"])
            w.writeheader()
            w.writerow(dict(path="box", kind="dir", origin="unknown", types="3mf:1 stl:1", modified="2024-01-02"))
            w.writerow(dict(path="photo", kind="dir", origin="unknown", types="jpg:1", modified="2024-02-03"))
            w.writerow(dict(path="bare.stl", kind="file", origin="unknown", types="stl:1", modified="2024-03-04"))
            w.writerow(dict(path="mine", kind="dir", origin="own", types="blend:1", modified="2024-04-05"))
        cls.out = Path(cls.tmp.name, "out")
        cls.proc = subprocess.run([sys.executable, "-I", str(SCRIPT), str(root), "--inventory", str(inv),
                                   "--out", str(cls.out), "--renderer", "none"], capture_output=True, text=True)
        cls.html = (cls.out / "index.html").read_text() if cls.proc.returncode == 0 else ""
        cls.rows = list(csv.DictReader(open(cls.out / "sheet.csv"))) if cls.proc.returncode == 0 else []

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_runs(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)

    def test_only_the_chosen_origin_numbered_in_order(self):
        self.assertEqual([(r["n"], r["path"]) for r in self.rows], [("1", "box"), ("2", "photo"), ("3", "bare.stl")])

    def test_slicer_thumbnail_beats_a_render(self):
        r = self.rows[0]
        self.assertEqual(r["preview_from"], "box.3mf: Metadata/plate_1.png")
        self.assertEqual((self.out / r["image"]).read_bytes(), PNG)

    def test_photo_used_when_nothing_else(self):
        r = self.rows[1]
        self.assertEqual(r["preview_from"], "IMG_1.jpg")
        self.assertEqual((self.out / r["image"]).read_bytes(), b"\xff\xd8jpeg")

    def test_no_preview_is_said_not_hidden(self):
        r = self.rows[2]
        self.assertEqual((r["image"], r["preview_from"]), ("", "none"))
        self.assertIn("no preview", self.html)

    def test_html_shows_number_and_path(self):
        self.assertIn(">1<", self.html)
        self.assertIn("bare.stl", self.html)

    def test_refuses_out_inside_tree(self):
        p = subprocess.run([sys.executable, "-I", str(SCRIPT), str(self.root), "--inventory", "x.csv",
                            "--out", str(self.root / "o")], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse((self.root / "o").exists())


if __name__ == "__main__":
    unittest.main()
