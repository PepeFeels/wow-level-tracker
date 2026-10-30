"""Build 7 never shares credential or preferences folders with Build 6."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
from profile_paths import build7_profile_path


class Build7ProfilePathTests(unittest.TestCase):
    def test_default_profile_is_separate_from_build6(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = build7_profile_path({"LOCALAPPDATA": str(root)})
            self.assertEqual(result, root / "WoWLevelTracker" / "Build7")
            self.assertNotEqual(result, root / "WoWLevelTracker")

    def test_explicit_absolute_profile_override_is_honored(self):
        with tempfile.TemporaryDirectory() as temp:
            override = Path(temp) / "isolated-pilot"
            self.assertEqual(
                build7_profile_path({
                    "LOCALAPPDATA": "ignored",
                    "WOW_LEVEL_TRACKER_CONFIG_DIR": str(override),
                }),
                override,
            )

    def test_relative_profile_override_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "absolute path"):
            build7_profile_path({"WOW_LEVEL_TRACKER_CONFIG_DIR": "relative-profile"})


if __name__ == "__main__":
    unittest.main()

