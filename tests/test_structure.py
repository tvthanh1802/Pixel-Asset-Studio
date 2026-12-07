"""Protect the launcher, default workspace and package import layout."""
import hashlib
import importlib
import os
from pathlib import Path
import pkgutil
import tempfile
import unittest
from unittest.mock import patch

import src
from src.core.checksum import file_digest
from src.quality.acceptance import digest
from src.release.environment import studio_home
from src.release.updates import file_digest as release_digest


class StructureTests(unittest.TestCase):
    def test_all_modules_import(self):
        for module in pkgutil.walk_packages(src.__path__, src.__name__ + "."):
            with self.subTest(module=module.name):
                importlib.import_module(module.name)
        from app import App, main
        self.assertTrue(callable(App))
        self.assertTrue(callable(main))

    def test_default_home_stays_at_repository_root(self):
        root = Path(__file__).resolve().parents[1]
        with patch.dict(os.environ, {"PIXEL_STUDIO_HOME": ""}):
            self.assertEqual(studio_home(), root)

    def test_frozen_home_stays_at_executable_directory(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.dict(os.environ, {"PIXEL_STUDIO_HOME": ""}), \
                 patch("sys.frozen", True, create=True), \
                 patch("sys.executable", str(Path(d) / "PixelAssetStudio.exe")):
                self.assertEqual(studio_home(), Path(d).resolve())

    def test_shared_file_digest(self):
        raw = b"x" * (1024 * 1024 + 1)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "asset.bin"
            path.write_bytes(raw)
            self.assertIs(digest, file_digest)
            self.assertIs(release_digest, file_digest)
            self.assertEqual(file_digest(path), hashlib.sha256(raw).hexdigest())
