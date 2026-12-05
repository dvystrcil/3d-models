"""Fixture tests for inventory_3d.py: run with `python3 -m unittest test_inventory_3d` from this folder."""
import csv, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "tools" / "inventory_3d.py"


def zwrite(path, members):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        for name, text in members.items():
            z.writestr(name, text)


class InventoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = cls.root = Path(cls.tmp.name, "tree")
        # Thingiverse export
        tv = root / "Ball Vise Remix - 4649230"
        (tv / "files").mkdir(parents=True)
        (tv / "README.txt").write_text("Ball Vise Remix by ihsjepsen on Thingiverse: https://www.thingiverse.com/thing:4649230")
        (tv / "LICENSE.txt").write_text("This thing was created by Thingiverse user ihsjepsen, and is licensed under Creative Commons - Attribution")
        (tv / "files/ball.stl").write_text("solid")
        (tv / "files/designer.f3d").write_text("x")  # designer's source: not a remix
        # own FreeCAD design
        zwrite(root / "heater/heater.FCStd", {"Document.xml":
            '<Document><Property name="CreatedBy" type="App::PropertyString"><String value="dvystrcil"/></Property>'
            '<Property name="License" type="App::PropertyString" status="1"><String value="CC-BY-NC-4.0"/></Property></Document>'})
        # loose Blender source + its export
        (root / "spacer.blend").write_text("x")
        (root / "spacer-spacer.stl").write_text("solid")
        # loose 3MF imported from Downloads
        zwrite(root / "pink.3mf", {"3D/3dmodel.model": "<model/>", "Metadata/model_settings.config":
            '<config><metadata key="source_file" value="C:\\Users\\x\\Downloads\\advent-candles-pink.stl"/></config>'})
        # category with an own child and an unknown child
        (root / "Tools/clip").mkdir(parents=True)
        (root / "Tools/clip/clip.blend").write_text("x")
        (root / "Tools/mystery").mkdir()
        (root / "Tools/mystery/thing.stl").write_text("solid")
        # a download inside a category: both the category row and its child row see it
        hook = root / "Tools/Hook - 1234567"
        (hook / "files").mkdir(parents=True)
        (hook / "README.txt").write_text("Hook by someone on Thingiverse: https://www.thingiverse.com/thing:1234567")
        (root / "heater/heater.FCBak").write_text("skip me")
        cls.out = Path(cls.tmp.name, "out")
        cls.proc = subprocess.run([sys.executable, "-I", str(SCRIPT), str(root), "--out", str(cls.out)],
                                 capture_output=True, text=True)
        cls.rows = {r["path"]: r for r in csv.DictReader(open(cls.out / "inventory.csv"))}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_runs(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)

    def test_thingiverse_download_with_designer_source(self):
        r = self.rows["Ball Vise Remix - 4649230"]
        self.assertEqual(r["origin"], "download")
        self.assertEqual(r["designer"], "ihsjepsen")
        self.assertIn("Creative Commons - Attribution", r["licence"])
        self.assertIn("thing:4649230", r["url"])

    def test_own_freecad_licence(self):
        r = self.rows["heater"]
        self.assertEqual(r["origin"], "own")
        self.assertIn("CC-BY-NC-4.0", r["licence"])
        self.assertEqual(r["n_files"], "1")  # .FCBak skipped

    def test_blend_export_sibling(self):
        self.assertEqual(self.rows["spacer.blend"]["origin"], "own")
        self.assertEqual(self.rows["spacer-spacer.stl"]["origin"], "own?")

    def test_3mf_from_downloads(self):
        r = self.rows["pink.3mf"]
        self.assertEqual(r["origin"], "download?")
        self.assertIn("advent-candles-pink.stl from Downloads", r["evidence"])

    def test_category_summarises_children(self):
        self.assertTrue(self.rows["Tools"]["origin"].startswith("category:"))
        self.assertEqual(self.rows["Tools/clip"]["origin"], "own")
        self.assertEqual(self.rows["Tools/mystery"]["origin"], "unknown")

    def test_downloads_record(self):
        """downloads.csv: one row per download marker, with site, id, url, designer, licence, and where it sits."""
        rows = list(csv.DictReader(open(self.out / "downloads.csv")))
        self.assertEqual([r["path"] for r in rows], ["Ball Vise Remix - 4649230", "Tools/Hook - 1234567"])
        r = rows[0]
        self.assertEqual((r["site"], r["id"], r["designer"]), ("Thingiverse", "4649230", "ihsjepsen"))
        self.assertEqual(r["url"], "https://www.thingiverse.com/thing:4649230")
        self.assertIn("Creative Commons - Attribution", r["licence"])
        self.assertEqual(r["path"], "Ball Vise Remix - 4649230")

    def test_refuses_out_inside_tree(self):
        p = subprocess.run([sys.executable, "-I", str(SCRIPT), str(self.root), "--out", str(self.root / "o")],
                           capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse((self.root / "o").exists())


if __name__ == "__main__":
    unittest.main()
