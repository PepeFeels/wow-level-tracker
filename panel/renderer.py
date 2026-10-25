from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = BASE_DIR / "level-panel.png"

WIDTH = 1200
BG = (13, 18, 30)
PANEL = (24, 32, 48)
GOLD = (225, 184, 92)
WHITE = (238, 241, 247)
MUTED = (153, 166, 187)
GREEN = (91, 190, 133)
TRACK = (48, 60, 79)
BORDER = (54, 67, 88)
BLUE = (88, 101, 242)

FONT_TITLE = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_BODY = "/usr/share/fonts/truetype/ubuntu/Ubuntu[wdth,wght].ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def render_panel(owners, output_path=None, updated_at=None):
    """Render owner groups supplied by the caller; no DB or Discord access."""
    if not isinstance(owners, list):
        raise ValueError("owners must be a list")

    groups = {}
    seen_owner_ids = set()
    total_characters = 0

    for owner in owners:
        if not isinstance(owner, dict):
            raise ValueError("Each owner must be an object")

        owner_id = str(owner.get("discord_user_id", "")).strip()
        owner_name = owner.get("display_name")
        characters = owner.get("characters")

        if not owner_id or owner_id in seen_owner_ids:
            raise ValueError("Owner IDs must be non-empty and unique")
        if not isinstance(owner_name, str) or not owner_name.strip():
            raise ValueError("Owner display name is required")
        if not isinstance(characters, list) or not characters:
            raise ValueError("Each owner must have at least one character")

        seen_owner_ids.add(owner_id)
        group = []

        for char in characters:
            if not isinstance(char, dict):
                raise ValueError("Each character must be an object")

            name = char.get("name")
            class_name = char.get("class")
            level = char.get("level")

            if not isinstance(name, str) or not name.strip():
                raise ValueError("Character name is required")
            if not isinstance(class_name, str) or not class_name.strip():
                raise ValueError("Character class is required")
            if type(level) is not int or not 1 <= level <= 60:
                raise ValueError("Character level must be between 1 and 60")

            group.append({
                "name": name.strip(),
                "class": class_name.strip(),
                "level": level,
                "test": False,
            })
            total_characters += 1

        groups[owner_id] = group

    owner_names = {
        str(owner["discord_user_id"]): owner["display_name"].strip()
        for owner in owners
    }

    ordered_groups = sorted(
        groups.items(),
        key=lambda item: (
            item[0] == "__example_owner__",
            owner_names.get(item[0], "Discord member").casefold(),
        )
    )

    row_count = total_characters
    height = max(490, 290 + row_count * 78 + len(ordered_groups) * 68 + 75)
    if height > 8000 or row_count > 80:
        raise ValueError("Panel too large; paginate before rendering")

    image = Image.new("RGB", (WIDTH, height), BG)
    draw = ImageDraw.Draw(image)

    title_font = font(FONT_TITLE, 42)
    subtitle_font = font(FONT_BODY, 21)
    owner_font = font(FONT_BOLD, 22)
    name_font = font(FONT_BOLD, 23)
    body_font = font(FONT_BODY, 19)
    label_font = font(FONT_BOLD, 16)
    small_font = font(FONT_BODY, 15)

    draw.rectangle((0, 0, WIDTH, 9), fill=GOLD)
    draw.rectangle((48, 45, 1152, 47), fill=BORDER)
    draw.text((60, 65), "GUILD LEVELS", font=title_font, fill=GOLD)
    draw.text((62, 125), "LEVEL TRACKER", font=subtitle_font, fill=MUTED)

    draw.rounded_rectangle((60, 175, 1140, 222), radius=12, fill=PANEL)
    draw.text((82, 190), "CHARACTER", font=label_font, fill=MUTED)
    draw.text((590, 190), "CLASS", font=label_font, fill=MUTED)
    draw.text((790, 190), "LEVEL", font=label_font, fill=MUTED)
    draw.text((910, 190), "PROGRESS TO 60", font=label_font, fill=MUTED)

    y = 238
    for owner_id, chars in ordered_groups:
        is_example = False
        owner_name = owner_names[owner_id]
        owner_color = GOLD

        draw.rounded_rectangle(
            (60, y, 1140, y + 48), radius=10,
            fill=(31, 42, 64), outline=BORDER, width=1,
        )
        draw.ellipse((77, y + 10, 105, y + 38), fill=owner_color)
        draw.text((120, y + 10), owner_name[:36], font=owner_font, fill=WHITE)

        if is_example:
            tag = "EXAMPLE / TEST DATA"
            tag_box = draw.textbbox((0, 0), tag, font=small_font)
            tag_w = tag_box[2] - tag_box[0]
            draw.rounded_rectangle(
                (920, y + 11, 920 + tag_w + 22, y + 37),
                radius=8, fill=(48, 58, 100),
            )
            draw.text((931, y + 15), tag, font=small_font, fill=(205, 211, 255))

        y += 56
        for index, char in enumerate(sorted(
            chars, key=lambda c: (-c["level"], c["name"].casefold())
        )):
            top = y
            fill = PANEL if index % 2 == 0 else (20, 27, 41)
            draw.rounded_rectangle(
                (78, top, 1122, top + 66), radius=9,
                fill=fill, outline=(39, 50, 68), width=1,
            )
            draw.text((100, top + 19), char["name"][:24], font=name_font, fill=WHITE)
            draw.text((590, top + 21), char["class"][:18], font=body_font, fill=MUTED)
            draw.text((790, top + 21), f"Lv. {char['level']}", font=label_font, fill=GOLD)

            bar_x, bar_y, bar_w, bar_h = 910, top + 26, 155, 13
            draw.rounded_rectangle(
                (bar_x, bar_y, bar_x + bar_w, bar_y + bar_h),
                radius=6, fill=TRACK,
            )
            progress = max(0, min(60, char["level"])) / 60
            fill_w = int(bar_w * progress)
            if fill_w:
                draw.rounded_rectangle(
                    (bar_x, bar_y, bar_x + fill_w, bar_y + bar_h),
                    radius=6, fill=GREEN,
                )

            y += 74
        y += 8

    footer_y = height - 55
    draw.rectangle((60, footer_y - 12, 1140, footer_y - 10), fill=BORDER)
    draw.text(
        (62, footer_y),
        f"CHARACTERS: {row_count}  |  OWNERS: {len(ordered_groups)}",
        font=small_font, fill=GOLD,
    )

    stockholm = ZoneInfo("Europe/Stockholm")
    if updated_at is None:
        timestamp = datetime.now(timezone.utc)
    elif not isinstance(updated_at, datetime):
        raise ValueError("updated_at must be a timezone-aware datetime")
    elif updated_at.tzinfo is None or updated_at.utcoffset() is None:
        raise ValueError("updated_at must include a timezone")
    else:
        timestamp = updated_at

    local_timestamp = timestamp.astimezone(stockholm)
    draw.text(
        (700, footer_y),
        "UPDATED " + local_timestamp.strftime("%Y-%m-%d %H:%M"),
        font=small_font, fill=MUTED,
    )

    target = Path(output_path) if output_path else OUTPUT_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, format="PNG", optimize=True)
    print(f"Panel skapad: {target}")
    print(f"Riktiga karaktärer: {row_count}")
    print(f"Ägargrupper: {len(ordered_groups)}")
    print(f"Bildstorlek: {image.width}x{image.height}")


if __name__ == "__main__":
    raise SystemExit("Use render_panel(owners, output_path=...) from a caller.")
