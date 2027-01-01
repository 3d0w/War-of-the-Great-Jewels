"""Regression tests for the script checker. Run from the repository root."""
import codecs
import io
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import check_script


class ScriptTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def write(self, name, contents):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(contents, str):
            contents = contents.encode("utf-8-sig")
        path.write_bytes(contents)
        return path

    def scan(self, *files, expected=0):
        output = io.StringIO()
        with redirect_stdout(output):
            result = check_script.main([str(f) for f in files], root=self.root)
        self.assertEqual(result, expected, output.getvalue())
        return output.getvalue()

    def test_valid_script_ignores_quotes_comments_and_escapes(self):
        path = self.write("gui/example.gui",
                          r'''widget = { text = "a \"# } = = 'if = { \" b" } # {
# phantom = = }
''')
        self.scan(path)

    def test_missing_opening_in_portrait(self):
        path = self.write("gfx/portraits/test.txt", "banner_orc\n  banner_orc = {}\n}\n")
        self.assertIn("test.txt:3: unexpected '}'", self.scan(path, expected=1))

    def test_unclosed_brace_points_to_opening(self):
        path = self.write("common/a.txt", "# comment\nx = {\ny = {}")
        self.assertIn("a.txt:2: unclosed '{'", self.scan(path, expected=1))

    def test_brace_order_matters_even_when_totals_match(self):
        path = self.write("history/a.txt", "}\n{")
        output = self.scan(path, expected=1)
        self.assertIn("a.txt:1: unexpected", output)
        self.assertIn("a.txt:2: unclosed", output)

    def test_sailing_stray_apostrophe(self):
        path = self.write("events/sailing_events.txt",
                          "sailing.2202 = {\r\n  'if = { limit = {} }\r\n}")
        self.assertIn("sailing_events.txt:2: stray apostrophe before if",
                      self.scan(path, expected=1))

    def test_double_equals(self):
        for text in ["trait = = brave", "trait =\n = brave"]:
            with self.subTest(text=text):
                path = self.write("common/a.txt", text)
                self.assertIn("'= ='", self.scan(path, expected=1))

    def test_duplicate_events_report_both_locations(self):
        a = self.write("events/a.txt", "namespace = ex\nex.0001 = {}")
        b = self.write("events/sub/b.txt", "ex.1 =\n{}")
        output = self.scan(a, b, expected=1)
        self.assertIn("events/a.txt:2", output)
        self.assertIn("events/sub/b.txt:1: duplicate event", output)

    def test_duplicate_events_within_a_file(self):
        path = self.write("events/a.txt", "ex.100 = {}\nex.100 {}")
        self.assertIn("duplicate event ex.100", self.scan(path, expected=1))

    def test_references_and_nested_keys_are_not_declarations(self):
        path = self.write("events/a.txt", '''namespace = ex
ex.10 = { trigger_event = { id = ex.10 } ex.10 = {} }
# ex.10 = {}
other.10 = { desc = "ex.10 = {}" }
''')
        self.scan(path, path)

    def test_invalid_utf8_in_scripts_and_translations(self):
        for name in ("common/a.txt", "localization/french/a_l_french.yml"):
            with self.subTest(name=name):
                path = self.write(name, codecs.BOM_UTF8 + b"l_french:\n bad: \"\xff\"")
                self.assertIn(":2: invalid UTF-8", self.scan(path, expected=1))

    def test_translation_requires_bom(self):
        path = self.write("localization/french/a_l_french.yml", b"l_french:\n")
        self.assertIn("missing UTF-8 BOM", self.scan(path, expected=1))

    def test_translation_headers(self):
        for text in ("", "key: 0", "key: 0\nl_french:", "l_french:\nl_english:"):
            with self.subTest(text=text):
                path = self.write("localization/french/a_l_french.yml", text)
                self.scan(path, expected=1)

    def test_translation_directory(self):
        path = self.write("localization/french/a_l_english.yml", "l_english:")
        self.assertIn("directory french", self.scan(path, expected=1))

    def test_translation_filename(self):
        path = self.write("localization/french/a_l_english.yml", "l_french:")
        self.assertIn("_l_french.yml", self.scan(path, expected=1))

    def test_replace_folder_and_multiterm_language(self):
        path = self.write("localization/simp_chinese/replace/x_l_simp_chinese.yml",
                          '# note\r\nl_simp_chinese: # comment\r\n key:0 "中文"')
        self.scan(path)

    def test_empty_checkout_fails(self):
        self.assertIn("0 files checked", self.scan(expected=1))

    def test_nonexistent_file_fails_even_with_a_valid_input(self):
        good = self.write("events/ok.txt", "ex.1 = {}")
        self.assertIn("file not found", self.scan(good, self.root / "gone.txt", expected=1))

    def test_unsupported_file_fails(self):
        path = self.write("bad.csv", "test")
        self.assertIn("unsupported file type", self.scan(path, expected=1))

    def test_full_scan_covers_portraits_and_regions(self):
        for folder in ("events", "gui", "history", "common"):
            self.write(folder + "/a.txt", "valid = {}")
        self.write("localization/french/test_l_french.yml", "l_french:")
        portrait = self.write("gfx/portraits/traits/a.txt", "}")
        region = self.write("map_data/geographical_regions/a.txt", "{")
        errors = self.scan(expected=1)
        self.assertIn("gfx/portraits/traits/a.txt:1", errors)
        self.assertIn("map_data/geographical_regions/a.txt:1", errors)
        for file in (portrait, region):
            file.write_bytes(b"valid = {}")
        self.assertIn("7 files checked, 0 problem(s)", self.scan())
        region.unlink()
        self.assertIn("map_data/geographical_regions: missing", self.scan(expected=1))


class PortraitTests(unittest.TestCase):
    def test_nine_body_shape_traits_are_registered(self):
        # The real file is read only. Also catch a balanced but deleted block.
        path = (check_script.ROOT / "gfx" / "portraits" / "trait_portrait_modifiers"
                / "00_trait_modifiers.txt")
        text = path.read_text(encoding="utf-8-sig")
        names = [f"education_martial_prowess_{level}" for level in range(1, 6)]
        names += ["banner_orc", "urukhai_berserker", "skinchanger", "shieldmaiden"]
        for name in names:
            with self.subTest(name=name):
                pattern = (rf"^{name}\s*=\s*\{{\s*{name}\s*=\s*\{{\s*"
                           rf"traits\s*=\s*\{{\s*{name}\s*\}}")
                self.assertEqual(len(re.findall(pattern, text, re.M)), 1, name)


if __name__ == "__main__":
    unittest.main()
