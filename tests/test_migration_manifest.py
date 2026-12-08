import tempfile
import unittest
from pathlib import Path

from migration.build_manifest import build_manifest, inspect_csv


class ManifestTests(unittest.TestCase):
    def test_fixture(self):
        manifest = build_manifest(Path("data"), "pilot_001")
        self.assertEqual(manifest["files"]["prices.csv"]["rows"], 198)
        self.assertEqual(manifest["files"]["instruments.csv"]["rows"], 6)
        self.assertEqual(len(manifest["files"]["prices.csv"]["sha256"]), 64)
        self.assertEqual(manifest, build_manifest(Path("data"), "pilot_001"))

    def test_reject_unsafe_id(self):
        with self.assertRaises(ValueError):
            build_manifest(Path("data"), "../bad")

    def test_reject_bad_header_and_width(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.csv"
            for content in ("bad\n1\n", "a,b\n1\n", "a,b\n"):
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    inspect_csv(path, ["a", "b"])

    def test_hash_changes_with_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.csv"
            path.write_text("a,b\n1,2\n", encoding="utf-8")
            first = inspect_csv(path, ["a", "b"])
            path.write_text("a,b\n1,3\n", encoding="utf-8")
            second = inspect_csv(path, ["a", "b"])
            self.assertEqual(first["rows"], second["rows"])
            self.assertNotEqual(first["sha256"], second["sha256"])
