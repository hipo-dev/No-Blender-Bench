"""Small offline tests. All media bytes here are synthetic test strings."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import fetch_originals as fo


class TestSources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name)
        self.data = b"file" * 12
        self.record = dict(fo.manifest()[0], bytes=str(len(self.data)),
                           original_sha256=hashlib.sha256(self.data).hexdigest())
        self.path = self.cache / self.record["file"]

    def test_index(self):
        rows = fo.manifest()
        for key in ("pageid", "revision_id", "original_sha256", "file_url"):
            self.assertEqual(len({r[key] for r in rows}), 1000)
        self.assertEqual(sum(int(r["bytes"]) for r in rows), 63195536674)
        self.assertEqual(sum(bool(r["git_blob"]) for r in rows), 100)
        self.assertEqual(sum(bool(r["clip_sha256"]) for r in rows), 900)

    def test_resume_then_verify_offline(self):
        part = Path(str(self.path) + ".part")
        part.write_bytes(self.data[:8])

        def finish(cmd, **kw):
            self.assertIn("--continue-at", cmd)
            self.assertEqual(part.read_bytes(), self.data[:8])
            with part.open("ab") as f:
                f.write(self.data[8:])
            return subprocess.CompletedProcess(cmd, 0, "206", "")

        with patch.object(fo.time, "sleep"), patch.object(fo.subprocess, "run", side_effect=finish) as call:
            self.assertEqual(fo.original(self.record, self.cache, False), self.path)
            self.assertEqual(fo.original(self.record, self.cache, True), self.path)
            self.assertEqual(call.call_count, 1)
        self.assertFalse(part.exists())

    def test_all_recipes(self):
        base = fo.ROOT / "recipes256"
        recipes = json.loads((base / "recipes.json").read_text())
        self.assertEqual(len(recipes), 100)
        for r in fo.manifest()[:100]:
            k = r["task"]
            self.assertEqual(recipes[k]["sha256"], r["original_sha256"])
            self.assertRegex(recipes[k]["master"], r"^[0-9a-f]{64}$")
            self.assertTrue(0 < recipes[k]["onset"] < 120)
            compile((base / (k + ".py")).read_bytes(), k, "exec")

    def test_legacy_verified_rebuild(self):
        def rebuild(cmd, **kw):
            Path(cmd[-2]).write_bytes(b"test\n")
        r = dict(self.record, git_blob="9daeafb9864cf43055ae93beb0afd6c7d144bfa4")
        with patch.object(fo.subprocess, "run", side_effect=rebuild):
            self.assertEqual(fo.clip(r, self.path, self.cache, "")[0], "verified")
        self.assertEqual((self.cache / "E001.mp4").read_bytes(), b"test\n")

    def test_bad_original(self):
        with patch.object(fo.time, "sleep"), patch.object(fo, "transfer",
                side_effect=lambda r, path: path.write_bytes(b"!" * len(self.data))):
            with self.assertRaises(ValueError):
                fo.original(self.record, self.cache, False)
        self.assertFalse(self.path.exists())

    def test_rate_limit(self):
        with patch.object(fo.subprocess, "run", return_value=subprocess.CompletedProcess([], 22, "429", "")):
            with self.assertRaises(fo.StopRequests):
                fo.transfer(self.record, self.path)

    def test_legacy_clip(self):
        def rebuild(cmd, **kw):
            self.assertIn("-I", cmd)
            self.assertEqual(cmd[-4], "E001")
            self.assertEqual(cmd[-1], "ffmpeg")
            Path(cmd[-2]).write_bytes(b"wrong")

        with patch.object(fo.subprocess, "run", side_effect=rebuild):
            self.assertEqual(fo.clip(self.record, self.path, self.cache, "")[0], "hash-mismatch")
        self.assertFalse((self.cache / "E001.mp4").exists())
        p = self.cache / "E001.mp4"
        p.write_bytes(b"test\n")
        r = dict(self.record, git_blob="9daeafb9864cf43055ae93beb0afd6c7d144bfa4")
        self.assertEqual(fo.clip(r, self.path, self.cache, "")[0], "verified")
        p.write_bytes(b"other")
        with self.assertRaises(ValueError):
            fo.clip(r, self.path, self.cache, "")
        self.assertEqual(p.read_bytes(), b"other")

    def test_mismatched_encode(self):
        r = fo.manifest()[-1]
        with patch.object(fo.subprocess, "run", side_effect=lambda cmd, **kw: Path(cmd[-1]).write_bytes(b"bad")):
            self.assertEqual(fo.clip(r, self.path, self.cache, "ffmpeg")[0], "hash-mismatch")
        self.assertFalse((self.cache / "E1000.mp4").exists())

    def test_offline_missing(self):
        with patch.object(sys, "argv", ["fetch_originals.py", str(self.cache), "--offline", "--task", "E007"]), \
                patch.object(fo, "transfer") as call, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fo.main(), 1)
            call.assert_not_called()


if __name__ == "__main__":
    unittest.main()
