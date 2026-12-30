"""Check the live-data policy without contacting Cboe."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import execute_notebooks as runner


class LiveSnapshotPolicy(unittest.TestCase):
    def test_missing_and_complete_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            notebook = Path("live.ipynb")
            with patch.object(runner, "ROOT", root), patch.object(
                runner, "LIVE_SNAPSHOTS", {"live.ipynb": "capture"}
            ):
                self.assertFalse(runner.missing_live_snapshot(Path("ordinary.ipynb")))
                self.assertTrue(runner.missing_live_snapshot(notebook))
                (root / "capture").mkdir()
                (root / "capture/manifest.json").write_text("{}")
                self.assertTrue(runner.missing_live_snapshot(notebook))
                (root / "capture/spy_quotes.csv").write_text("contract\n")
                self.assertFalse(runner.missing_live_snapshot(notebook))
