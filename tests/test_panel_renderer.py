import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

from PIL import Image

from panel.renderer import render_panel


def sample_owners():
    return [
        {
            "discord_user_id": f"test-owner-{owner}",
            "display_name": name,
            "characters": [
                {
                    "name": character,
                    "class": class_name,
                    "level": level,
                }
                for character, class_name, level in characters
            ],
        }
        for owner, name, characters in [
            (1, "Pepe Feels", [
                ("Womba", "Druid", 21),
                ("Pepe", "Hunter", 12),
            ]),
            (2, "Luna Shade", [("Moonpaw", "Priest", 28)]),
            (3, "Grim Oak", [
                ("Barkhide", "Warrior", 34),
                ("Thorn", "Rogue", 18),
            ]),
            (4, "Frost Ember", [
                ("Chillleaf", "Mage", 25),
                ("Ashvale", "Paladin", 9),
            ]),
            (5, "Stonebrook", [("Riverpaw", "Shaman", 31)]),
        ]
    ]


class PanelRendererTests(unittest.TestCase):
    def render(self, owners, updated_at=None):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        output = Path(temporary.name) / "panel.png"

        render_panel(
            owners,
            output_path=output,
            updated_at=updated_at,
        )

        self.assertTrue(output.is_file())
        with Image.open(output) as image:
            image.verify()
        with Image.open(output) as image:
            return output.read_bytes(), image.size

    def test_five_owners_and_eight_characters(self):
        data, size = self.render(
            sample_owners(),
            datetime(2026, 10, 23, 18, 0, tzinfo=timezone.utc),
        )
        self.assertGreater(size[0], 0)
        self.assertGreater(size[1], 0)
        self.assertIn(b"PNG", data[:8])

    def test_empty_input_renders_empty_panel(self):
        _, size = self.render([])
        self.assertEqual(size[0], 1200)

    def test_invalid_level_rejected(self):
        owners = sample_owners()
        owners[0]["characters"][0]["level"] = 61
        with self.assertRaises(ValueError):
            render_panel(owners)

    def test_duplicate_owner_ids_rejected(self):
        owners = sample_owners()
        owners[1]["discord_user_id"] = owners[0]["discord_user_id"]
        with self.assertRaises(ValueError):
            render_panel(owners)

    def test_long_names_do_not_crash(self):
        owners = sample_owners()
        owners[0]["display_name"] = "Owner " + "X" * 200
        owners[0]["characters"][0]["name"] = "Character " + "Y" * 200
        self.render(owners)

    def test_too_many_characters_rejected(self):
        owners = [{
            "discord_user_id": "synthetic-owner",
            "display_name": "Synthetic Owner",
            "characters": [
                {"name": f"Character{i}", "class": "Druid", "level": 1}
                for i in range(81)
            ],
        }]
        with self.assertRaises(ValueError):
            render_panel(owners)


    def test_naive_timestamp_rejected(self):
        with self.assertRaisesRegex(ValueError, "include a timezone"):
            render_panel(sample_owners(), updated_at=datetime(2026, 10, 23, 20, 0))

    def test_winter_timestamp_uses_stockholm_time(self):
        timestamp = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
        local = timestamp.astimezone(ZoneInfo("Europe/Stockholm"))
        self.assertEqual(local.strftime("%Y-%m-%d %H:%M"), "2026-01-15 13:00")

    def test_summer_timestamp_uses_stockholm_time(self):
        timestamp = datetime(2026, 7, 15, 12, 0, tzinfo=timezone.utc)
        local = timestamp.astimezone(ZoneInfo("Europe/Stockholm"))
        self.assertEqual(local.strftime("%Y-%m-%d %H:%M"), "2026-07-15 14:00")


    def test_rendered_footer_contains_stockholm_timestamp(self):
        from PIL import ImageDraw

        original_text = ImageDraw.ImageDraw.text
        captured = []

        def capture_text(draw, xy, text, *args, **kwargs):
            captured.append(str(text))
            return original_text(draw, xy, text, *args, **kwargs)

        timestamp = datetime(2026, 10, 23, 18, 0, tzinfo=timezone.utc)
        with patch.object(ImageDraw.ImageDraw, "text", capture_text):
            self.render(sample_owners(), updated_at=timestamp)

        self.assertIn("UPDATED 2026-10-23 20:00", captured)


if __name__ == "__main__":
    unittest.main()
