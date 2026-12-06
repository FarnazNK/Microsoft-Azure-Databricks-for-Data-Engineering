"""Offline policy tests; no hosted models or Spark required."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "factory"))
from orchestrator import TARGET, digest, validate_bundle


class FactoryPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.path = self.root / TARGET
        self.path.parent.mkdir()
        self.path.write_text("VALUE = 1\n")
        self.bundle = {"path": TARGET, "before": digest(self.path.read_bytes()),
                       "content": "VALUE = 2\n"}

    def test_accepts_bounded_replacement(self):
        self.assertEqual(validate_bundle(self.bundle, self.root), self.path)

    def test_rejects_unauthorized_path(self):
        for path in ["tests/test_quality_rules.py", "../escape.py", ".github/workflows/mini-factory.yml"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate_bundle({**self.bundle, "path": path}, self.root)

    def test_rejects_stale_and_noop(self):
        for bundle in [{**self.bundle, "before": "stale"},
                       {**self.bundle, "content": self.path.read_text()}]:
            with self.assertRaises(ValueError):
                validate_bundle(bundle, self.root)

    def test_rejects_invalid_python(self):
        with self.assertRaises(SyntaxError):
            validate_bundle({**self.bundle, "content": "def bad(\n"}, self.root)

    def test_rejects_symlink(self):
        outside = self.root / "other.py"
        outside.write_bytes(self.path.read_bytes())
        self.path.unlink()
        self.path.symlink_to(outside)
        with self.assertRaises(ValueError):
            validate_bundle(self.bundle, self.root)

    def test_rejects_oversized_source(self):
        with self.assertRaises(ValueError):
            validate_bundle({**self.bundle, "content": "#" * 12001}, self.root)
