#!/usr/bin/env python3
"""Tests which files convertToWebP and convertToWebm write and remove, with fake encoders."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin"

# Writes its arguments to the output file, which is the last argument. Fails for a source that
# contains "bad", after it has written a part of the output.
FAKE_ENCODER = """#!/bin/sh
for last; do :; done
[ "$last" = /dev/null ] || echo "$@" > "$last"
case "$*" in *bad*) exit 1 ;; esac
"""


class Convert(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tools = Path(temp.name) / "tools"
        self.work = Path(temp.name) / "work"
        self.tools.mkdir()
        self.work.mkdir()
        for name in ("cwebp", "ffmpeg"):
            (self.tools / name).write_text(FAKE_ENCODER)
            (self.tools / name).chmod(0o755)

    def run_script(self, script, *args, path=None):
        env = {**os.environ, "PATH": path or f"{self.tools}:/usr/bin:/bin"}
        return subprocess.run(
            [sys.executable, str(BIN / script), *args],
            cwd=self.work,
            env=env,
            capture_output=True,
            text=True,
        )

    def add(self, *names):
        for name in names:
            (self.work / name).write_text(f"original {name}")

    def files(self):
        return sorted(path.name for path in self.work.iterdir())

    def test_keeps_the_original(self):
        self.add("a.png", "b.mp4")
        self.assertEqual(self.run_script("convertToWebP", "a.png").returncode, 0)
        self.assertEqual(self.run_script("convertToWebm", "b.mp4").returncode, 0)
        self.assertEqual(self.files(), ["a.png", "a.webp", "b.mp4", "b.webm"])

    def test_remove(self):
        self.add("a.png")
        self.assertEqual(self.run_script("convertToWebP", "-rm", "a.png").returncode, 0)
        self.assertEqual(self.files(), ["a.webp"])

    def test_remove_does_not_delete_a_webp_source(self):
        self.add("a.webp")
        self.assertEqual(self.run_script("convertToWebP", "-rm", "a.webp").returncode, 1)
        self.assertEqual((self.work / "a.webp").read_text(), "original a.webp")

    def test_remove_with_two_sources_for_one_target(self):
        self.add("a.jpg", "a.png")
        self.assertEqual(self.run_script("convertToWebP", "-rm", "a.png", "a.jpg").returncode, 1)
        self.assertEqual(self.files(), ["a.jpg", "a.webp"])

    def test_only_jpeg_is_lossy(self):
        self.add("a.JPG", "b.png")
        self.run_script("convertToWebP", "a.JPG", "b.png")
        self.assertNotIn("-lossless", (self.work / "a.webp").read_text())
        self.assertIn("-lossless", (self.work / "b.webp").read_text())

    def test_existing_webm_is_an_error(self):
        self.add("a.mp4", "a.webm")
        self.assertEqual(self.run_script("convertToWebm", "a.mp4").returncode, 1)
        self.assertEqual((self.work / "a.webm").read_text(), "original a.webm")

    def test_failure_leaves_no_output_and_does_not_stop_the_rest(self):
        for script, source, target in (
            ("convertToWebP", "png", "webp"),
            ("convertToWebm", "mp4", "webm"),
        ):
            with self.subTest(script=script):
                for path in self.work.iterdir():
                    path.unlink()
                self.add(f"bad.{source}", f"good.{source}")
                result = self.run_script(script, f"bad.{source}", f"good.{source}")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(
                    self.files(), [f"bad.{source}", f"good.{source}", f"good.{target}"]
                )

    def test_missing_encoder(self):
        self.add("a.png", "a.mp4")
        for script, source in (("convertToWebP", "a.png"), ("convertToWebm", "a.mp4")):
            with self.subTest(script=script):
                result = self.run_script(script, source, path="/nonexistent")
                self.assertEqual(result.returncode, 1)
                self.assertIn("is not installed", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
