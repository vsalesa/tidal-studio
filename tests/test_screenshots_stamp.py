"""Release guard: once screenshots have been stamped (docs/screenshots/.version, written by tools/refresh_screenshots.sh
after a COMPLETE run), the stamp must equal packaging/VERSION. Bumping the version without retaking ALL screenshots fails."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ScreenshotStamp(unittest.TestCase):
    def test_stamp_matches_version(self):
        stamp = ROOT / "docs" / "screenshots" / ".version"
        if not stamp.exists():
            self.skipTest("screenshots not stamped yet")
        version = (ROOT / "packaging" / "VERSION").read_text().strip()
        self.assertEqual(stamp.read_text().strip(), version,
                         "packaging/VERSION changed: run tools/refresh_screenshots.sh (all stages) and commit docs/screenshots")


if __name__ == "__main__":
    unittest.main()
