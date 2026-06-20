from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


PROJECT = Path(__file__).resolve().parents[1]
POSES = [
    (
        "A Stage Cheer / Jump",
        PROJECT / "assets" / "processed" / "ai-hoshino-pet-hands-up.png",
        "existing reference #1",
    ),
    (
        "B Idle / G Work",
        PROJECT / "assets" / "processed" / "ai-hoshino-pet.png",
        "existing reference #2",
    ),
    (
        "C Heart charm",
        PROJECT / "assets" / "processed" / "ai-hoshino-pet-heart.png",
        "generated key pose",
    ),
    (
        "F Waiting / H Selfie",
        PROJECT / "assets" / "processed" / "ai-hoshino-pet-double-v.png",
        "existing reference #3",
    ),
    (
        "D Bunny accessory focus",
        PROJECT / "assets" / "processed" / "ai-hoshino-pet-bunny.png",
        "generated key pose",
    ),
    (
        "E Failed recovery",
        PROJECT / "assets" / "processed" / "ai-hoshino-pet-failed.png",
        "generated key pose",
    ),
]


def checker(size: tuple[int, int], square: int = 16) -> Image.Image:
    image = Image.new("RGBA", size, (236, 240, 246, 255))
    draw = ImageDraw.Draw(image)
    for y in range(0, size[1], square):
        for x in range(0, size[0], square):
            if (x // square + y // square) % 2:
                draw.rectangle((x, y, x + square - 1, y + square - 1), fill=(210, 218, 230, 255))
    return image


def main() -> int:
    output = PROJECT / "key-poses" / "key-pose-contact-sheet.png"
    output.parent.mkdir(parents=True, exist_ok=True)

    cell_w = 220
    cell_h = 270
    label_h = 56
    sheet = Image.new("RGBA", (cell_w * len(POSES), cell_h + label_h), (248, 250, 252, 255))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    for index, (label, path, note) in enumerate(POSES):
        x = index * cell_w
        draw.rectangle((x, 0, x + cell_w - 1, label_h - 1), fill=(17, 24, 39, 255))
        draw.text((x + 8, 8), label, fill=(255, 255, 255, 255), font=font)
        draw.text((x + 8, 30), note, fill=(210, 230, 255, 255), font=font)
        bg = checker((cell_w, cell_h))
        if path is None:
            missing = Image.new("RGBA", (cell_w, cell_h), (255, 255, 255, 0))
            d = ImageDraw.Draw(missing)
            d.rectangle((34, 72, cell_w - 34, cell_h - 72), outline=(220, 38, 38, 255), width=3)
            d.text((54, 128), "KEY POSE\nNEEDED", fill=(180, 30, 30, 255), font=font)
            bg.alpha_composite(missing)
        else:
            with Image.open(path) as opened:
                pose = opened.convert("RGBA")
            pose.thumbnail((190, 210), Image.Resampling.LANCZOS)
            bg.alpha_composite(pose, ((cell_w - pose.width) // 2, (cell_h - pose.height) // 2))
        sheet.alpha_composite(bg, (x, label_h))
        draw.rectangle((x, label_h, x + cell_w - 1, label_h + cell_h - 1), outline=(31, 41, 55, 255))

    sheet.convert("RGB").save(output)
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
