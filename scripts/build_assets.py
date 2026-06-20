import argparse
from collections import deque
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


SOURCE_IMAGES = {
    "hands-up": "ai-reference-01-hands-up.jpg",
    "wink-gun": "ai-reference-02-wink-gun.jpg",
    "double-v": "ai-reference-03-double-v.jpg",
}
KEY_POSE_IMAGES = {
    "heart": "ai-heart-keypose-source.png",
    "bunny": "ai-bunny-keypose-source.png",
    "failed": "ai-failed-keypose-source.png",
}
PRIMARY_SOURCE_KEY = "wink-gun"
OUTPUT_STEM = "ai-hoshino-pet"


def remove_bottom_right_watermark(image: Image.Image) -> Image.Image:
    cleaned = image.copy()
    width, height = cleaned.size
    # The source references have a faint watermark isolated in the lower-right white margin.
    # Paint only that margin area white before subject detection so it never enters the pet cutout.
    box = (
        int(width * 0.70),
        int(height * 0.83),
        width,
        height,
    )
    draw = ImageDraw.Draw(cleaned)
    draw.rectangle(box, fill=(255, 255, 255))
    return cleaned


def find_subject_bbox(image: Image.Image, tolerance: int = 245):
    rgb = image.convert("RGB")
    bg = Image.new("RGB", rgb.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, bg).convert("L")
    mask = diff.point(lambda value: 255 if value > (255 - tolerance) else 0)
    return mask.getbbox()


def is_background_like(pixel: tuple[int, int, int, int]) -> bool:
    red, green, blue, _alpha = pixel
    return red > 238 and green > 238 and blue > 238


def flood_background_mask(rgba: Image.Image) -> set[tuple[int, int]]:
    width, height = rgba.size
    pixels = rgba.load()
    seen: set[tuple[int, int]] = set()
    queue: deque[tuple[int, int]] = deque()

    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))

    while queue:
        x, y = queue.popleft()
        if (x, y) in seen:
            continue
        if not (0 <= x < width and 0 <= y < height):
            continue
        if not is_background_like(pixels[x, y]):
            continue

        seen.add((x, y))
        queue.append((x + 1, y))
        queue.append((x - 1, y))
        queue.append((x, y + 1))
        queue.append((x, y - 1))

    return seen


def connected_components(alpha: Image.Image, threshold: int = 32) -> list[list[tuple[int, int]]]:
    width, height = alpha.size
    pixels = alpha.load()
    seen: set[tuple[int, int]] = set()
    components: list[list[tuple[int, int]]] = []

    for y in range(height):
        for x in range(width):
            if (x, y) in seen or pixels[x, y] <= threshold:
                continue
            component: list[tuple[int, int]] = []
            queue: deque[tuple[int, int]] = deque([(x, y)])
            seen.add((x, y))

            while queue:
                cx, cy = queue.popleft()
                component.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if not (0 <= nx < width and 0 <= ny < height):
                        continue
                    if (nx, ny) in seen or pixels[nx, ny] <= threshold:
                        continue
                    seen.add((nx, ny))
                    queue.append((nx, ny))

            components.append(component)

    return components


def keep_meaningful_components(rgba: Image.Image) -> Image.Image:
    alpha = rgba.getchannel("A")
    components = connected_components(alpha)
    if not components:
        return rgba

    largest_area = max(len(component) for component in components)
    keep: set[tuple[int, int]] = set()
    for component in components:
        area = len(component)
        xs = [point[0] for point in component]
        ys = [point[1] for point in component]
        width = max(xs) - min(xs) + 1
        height = max(ys) - min(ys) + 1

        is_largest = area == largest_area
        is_supporting_shape = area >= 650 and width >= 18 and height >= 18
        if is_largest or is_supporting_shape:
            keep.update(component)

    cleaned = rgba.copy()
    pixels = cleaned.load()
    width, height = cleaned.size
    for y in range(height):
        for x in range(width):
            if (x, y) not in keep:
                red, green, blue, _alpha = pixels[x, y]
                pixels[x, y] = (red, green, blue, 0)

    return cleaned


def clear_transparent_rgb(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    data = bytearray(rgba.tobytes())
    for index in range(0, len(data), 4):
        if data[index + 3] == 0:
            data[index] = 0
            data[index + 1] = 0
            data[index + 2] = 0
    return Image.frombytes("RGBA", rgba.size, bytes(data))


def remove_white_background(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    pixels = rgba.load()
    width, height = rgba.size
    background = flood_background_mask(rgba)

    for y in range(height):
        for x in range(width):
            red, green, blue, alpha = pixels[x, y]
            if (x, y) in background:
                pixels[x, y] = (red, green, blue, 0)

    alpha = rgba.getchannel("A").filter(ImageFilter.GaussianBlur(radius=0.35))
    rgba.putalpha(alpha)
    return keep_meaningful_components(rgba)


def median_channel(values: list[int]) -> int:
    sorted_values = sorted(values)
    return sorted_values[len(sorted_values) // 2]


def estimate_chroma_key(image: Image.Image, step: int = 8) -> tuple[int, int, int]:
    rgb = image.convert("RGB")
    width, height = rgb.size
    pixels = rgb.load()
    samples: list[tuple[int, int, int]] = []
    for x in range(0, width, step):
        samples.append(pixels[x, 0])
        samples.append(pixels[x, height - 1])
    for y in range(0, height, step):
        samples.append(pixels[0, y])
        samples.append(pixels[width - 1, y])
    return (
        median_channel([sample[0] for sample in samples]),
        median_channel([sample[1] for sample in samples]),
        median_channel([sample[2] for sample in samples]),
    )


def rgb_distance(left: tuple[int, int, int], right: tuple[int, int, int]) -> float:
    return math.sqrt(sum((left[index] - right[index]) ** 2 for index in range(3)))


def remove_chroma_background(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    key = estimate_chroma_key(rgba)
    data = bytearray(rgba.tobytes())
    transparent_threshold = 58.0
    opaque_threshold = 145.0
    ramp = opaque_threshold - transparent_threshold

    for index in range(0, len(data), 4):
        red, green, blue, alpha = data[index : index + 4]
        distance = rgb_distance((red, green, blue), key)
        if distance <= transparent_threshold:
            new_alpha = 0
        elif distance >= opaque_threshold:
            new_alpha = alpha
        else:
            new_alpha = min(alpha, round(((distance - transparent_threshold) / ramp) * 255))

        if new_alpha > 0 and green > max(red, blue) + 24:
            # Remove green-screen spill from antialiased edges without touching blue costume stars.
            data[index + 1] = min(green, max(red, blue) + 10)
        data[index + 3] = new_alpha

    keyed = Image.frombytes("RGBA", rgba.size, bytes(data))
    alpha = keyed.getchannel("A").filter(ImageFilter.GaussianBlur(radius=0.25))
    keyed.putalpha(alpha)
    return clear_transparent_rgb(keep_meaningful_components(keyed))


def write_runtime_outputs(transparent: Image.Image, processed: Path, output_stem: str) -> dict[str, Path]:
    bbox = transparent.getbbox()
    if bbox is None:
        raise ValueError(f"Could not detect visible subject for {output_stem}")

    trimmed = transparent.crop(bbox)
    canvas_size = max(trimmed.width, trimmed.height) + 96
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (255, 255, 255, 0))
    canvas.alpha_composite(
        trimmed,
        ((canvas_size - trimmed.width) // 2, (canvas_size - trimmed.height) // 2),
    )

    runtime_size = 960
    runtime = canvas.resize((runtime_size, runtime_size), Image.Resampling.LANCZOS)
    runtime = runtime.filter(ImageFilter.UnsharpMask(radius=1.0, percent=105, threshold=3))
    runtime = clear_transparent_rgb(runtime)

    png_path = processed / f"{output_stem}.png"
    webp_path = processed / f"{output_stem}.webp"
    preview_path = processed / f"{output_stem}-preview.png"

    runtime.save(png_path)
    runtime.save(webp_path, lossless=True, quality=100, method=6)

    checker = make_checkerboard(runtime.size)
    checker.alpha_composite(runtime)
    checker.save(preview_path)

    return {
        "png": png_path,
        "webp": webp_path,
        "preview": preview_path,
    }


def cutout_source(source: Path, processed: Path, output_stem: str) -> dict[str, Path]:
    processed.mkdir(parents=True, exist_ok=True)

    if not source.exists():
        raise FileNotFoundError(f"Missing source image: {source}")

    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")

    image = remove_bottom_right_watermark(image)
    cleaned_source_path = processed / f"{output_stem}-source-cleaned.png"
    image.save(cleaned_source_path)

    bbox = find_subject_bbox(image)
    if bbox is None:
        raise ValueError("Could not detect subject in source image")

    left, top, right, bottom = bbox
    pad_x = int((right - left) * 0.07)
    pad_y = int((bottom - top) * 0.08)
    crop_box = (
        max(0, left - pad_x),
        max(0, top - pad_y),
        min(image.width, right + pad_x),
        min(image.height, bottom + pad_y),
    )

    cropped = image.crop(crop_box)
    transparent = remove_white_background(cropped)
    outputs = write_runtime_outputs(transparent, processed, output_stem)
    outputs["cleaned_source"] = cleaned_source_path
    return outputs


def cutout_key_pose(source: Path, processed: Path, output_stem: str) -> dict[str, Path]:
    if not source.exists():
        raise FileNotFoundError(f"Missing generated key pose image: {source}")

    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGBA")

    cleaned_source_path = processed / f"{output_stem}-source-cleaned.png"
    image.save(cleaned_source_path)
    transparent = remove_chroma_background(image)
    outputs = write_runtime_outputs(transparent, processed, output_stem)
    outputs["cleaned_source"] = cleaned_source_path
    return outputs


def build_assets(project: Path) -> dict[str, Path]:
    processed = project / "assets" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {}

    for key, filename in SOURCE_IMAGES.items():
        source = project / "assets" / "source" / filename
        stem = OUTPUT_STEM if key == PRIMARY_SOURCE_KEY else f"{OUTPUT_STEM}-{key}"
        generated = cutout_source(source, processed, stem)
        for kind, path in generated.items():
            outputs[f"{key}_{kind}"] = path

    generated_root = project / "key-poses" / "generated"
    for key, filename in KEY_POSE_IMAGES.items():
        source = generated_root / filename
        stem = f"{OUTPUT_STEM}-{key}"
        generated = cutout_key_pose(source, processed, stem)
        for kind, path in generated.items():
            outputs[f"{key}_{kind}"] = path

    return outputs


def make_checkerboard(size: tuple[int, int], square: int = 32) -> Image.Image:
    width, height = size
    image = Image.new("RGBA", size, (236, 240, 246, 255))
    alt = Image.new("RGBA", (square, square), (210, 218, 230, 255))
    for y in range(0, height, square):
        for x in range(0, width, square):
            if (x // square + y // square) % 2 == 0:
                image.alpha_composite(alt, (x, y))
    return image


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()

    outputs = build_assets(args.project.resolve())
    for kind, path in outputs.items():
        print(f"{kind}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
