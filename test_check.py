import contextlib
import io
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

import check


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = check.main(list(argv))
        except SystemExit as exit_:
            code = exit_.code
    return code, out.getvalue(), err.getvalue()


class VersionTests(unittest.TestCase):
    def assert_code(self, version, channel, expected):
        code, _, _ = run("--version", version, "--channel", channel)
        self.assertEqual(code, expected, f"{version} {channel}")

    def test_old_stable(self):
        self.assert_code("20.3155.1", "stable", 1)

    def test_fixed_stable(self):
        self.assert_code("20.3155.2", "stable", 0)

    def test_latest_threshold(self):
        self.assert_code("20.9372.9", "latest", 1)
        self.assert_code("20.9373.0", "latest", 0)
        self.assert_code("20.10000.0", "latest", 0)

    def test_staggered_threshold(self):
        self.assert_code("19.39161.7", "staggered", 1)
        self.assert_code("19.39161.8", "staggered", 0)
        self.assert_code("20.0.0", "staggered", 0)

    def test_comparison_is_numeric_not_textual(self):
        self.assert_code("20.3155.10", "stable", 0)
        self.assert_code("20.999.0", "stable", 1)

    def test_bad_version(self):
        for bad in ["", "abc", "20", "20.3155", "20.3155.2.1", "20.3155.x",
                    "-1.0.0", "v20.3155.2", "20..2", "２０.3155.2"]:
            code, _, err = run(f"--version={bad}", "--channel", "stable")
            self.assertEqual(code, 2, repr(bad))
            self.assertIn("bad version", err)

    def test_bad_channel_and_missing_directory(self):
        self.assert_code("20.3155.2", "beta", 2)
        code, _, _ = run("--version", "20.3155.2", "--channel", "stable",
                         "--scan", "/no/such/directory")
        self.assertEqual(code, 2)


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def scan_run(self, *extra):
        code, out, _ = run("--version", "20.3155.2", "--channel", "stable",
                           "--scan", str(self.root), "--json", *extra)
        return code, json.loads(out)

    def test_finds_umber_finch_bin(self):
        nested = self.root / "a" / "b"
        nested.mkdir(parents=True)
        target = nested / "umber-finch.bin"
        target.write_bytes(b"sample")
        code, result = self.scan_run()
        self.assertEqual(code, 1)
        self.assertEqual(result["scan"]["matches"], [str(target)])
        self.assertEqual(target.read_bytes(), b"sample")

    def test_match_is_case_insensitive_and_allows_space(self):
        (self.root / "UMBER-FINCH.BIN").touch()
        (self.root / "old Umber Finch notes.txt").touch()
        (self.root / "umber_finch.bin").touch()
        _, result = self.scan_run()
        self.assertEqual(len(result["scan"]["matches"]), 2)

    def test_clean_directory(self):
        (self.root / "notes.txt").touch()
        code, result = self.scan_run()
        self.assertEqual(code, 0)
        self.assertEqual(result["scan"]["matches"], [])
        self.assertTrue(result["scan"]["complete"])

    def test_symlink_loop_and_outside_directory_are_not_followed(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        Path(outside.name, "umber-finch.bin").touch()
        os.symlink(self.root, self.root / "loop")
        os.symlink(outside.name, self.root / "elsewhere")
        (self.root / "one.txt").touch()
        _, result = self.scan_run()
        self.assertEqual(result["scan"]["files_examined"], 1)
        self.assertEqual(result["scan"]["matches"], [])

    def test_file_cap_is_reported(self):
        for number in range(5):
            (self.root / f"{number}.txt").touch()
        _, result = self.scan_run("--max-files", "3")
        self.assertEqual(result["scan"]["files_examined"], 3)
        self.assertTrue(result["scan"]["capped"])
        self.assertFalse(result["scan"]["complete"])

    def test_control_characters_in_names_are_escaped(self):
        (self.root / "umber-finch\x1b[2J.bin").touch()
        _, out, _ = run("--version", "20.3155.2", "--channel", "stable",
                        "--scan", str(self.root))
        self.assertNotIn("\x1b", out)
        self.assertIn("umber-finch\\x1b", out)

    def test_report_without_scan_does_not_claim_absence(self):
        _, out, _ = run("--version", "20.3155.2", "--channel", "stable")
        self.assertIn("not run", out)
        self.assertIn("does not prove", out)


class PageTests(unittest.TestCase):
    def test_page_thresholds_match_cli(self):
        page = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
        block = re.search(r"var FIXED_VERSIONS = (\{.*?\});", page).group(1)
        self.assertEqual(json.loads(block), check.FIXED_VERSIONS)


if __name__ == "__main__":
    unittest.main()
