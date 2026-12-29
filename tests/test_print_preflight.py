"""A model script takes Print Preflight from its own repository, not through vt350 (fc-print-preflight#16)."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULES = "floating|meshcheck|printchamfer|printnote|teardrop|builtin_support|paramdoc"
BARE = re.compile(rf"^\s*(?:import\s+(?:[\w.]+(?:\s+as\s+\w+)?\s*,\s*)*(?:{MODULES})\b|from\s+(?:{MODULES})\s+import)", re.M)
THROUGH_VT350 = re.compile(r"PLATFORM_FREECAD|vt350[\w./-]*/platform/(?:freecad\b|freecad-workbench|chain/partchain)")


def files(*suffixes):
    return [p for p in sorted((ROOT / "models").rglob("*")) if p.suffix in suffixes and p.is_file()]


class PrintPreflight(unittest.TestCase):
    def test_the_patterns_catch_what_they_should(self):
        for bad in ("import paramdoc as pd", "import paramdoc as pd, printchamfer", "import os, teardrop", "from floating import x"):
            self.assertRegex(bad, BARE)
        for good in ("from print_preflight.chain import paramdoc as pd", "import os, sys", "import printing"):
            self.assertNotRegex(good, BARE)

    def test_there_are_scripts_to_check(self):
        self.assertTrue(any("print_preflight.chain" in p.read_text() for p in files(".py")), "no script uses Print Preflight")

    def test_scripts_import_from_the_package(self):
        self.assertEqual([], [str(p.relative_to(ROOT)) for p in files(".py") if BARE.search(p.read_text())])

    def test_nothing_goes_through_vt350(self):
        self.assertEqual([], [f"{p.relative_to(ROOT)}: {m.group()}" for p in files(".py", ".md") for m in THROUGH_VT350.finditer(p.read_text())])


if __name__ == "__main__":
    unittest.main()
