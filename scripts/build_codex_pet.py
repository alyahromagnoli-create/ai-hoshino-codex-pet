import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image


PROJECT = Path(__file__).resolve().parents[1]
HATCH_PET_SKILL = Path(r"C:\Users\HP\.codex\skills\hatch-pet")
CELL_WIDTH = 192
CELL_HEIGHT = 208
PET_ID = "ai-hoshino-codex-pet"
DISPLAY_NAME = "Ai Hoshino Codex Pet"
DESCRIPTION = (
    "A Codex pet based on the approved chibi Ai Hoshino reference, with Remotion-rendered "
    "key-pose animations for idol, heart, bunny accessory, failed, waiting, work, and review states."
)
POSE_IMAGES = {
    "wink-gun": "ai-hoshino-pet.png",
    "hands-up": "ai-hoshino-pet-hands-up.png",
    "double-v": "ai-hoshino-pet-double-v.png",
    "heart": "ai-hoshino-pet-heart.png",
    "bunny": "ai-hoshino-pet-bunny.png",
    "failed": "ai-hoshino-pet-failed.png",
}
ROW_SPECS = [
    ("idle", 6),
    ("running-right", 8),
    ("running-left", 8),
    ("waving", 4),
    ("jumping", 5),
    ("failed", 8),
    ("waiting", 6),
    ("running", 6),
    ("review", 6),
]


def clear_transparent_rgb(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    data = bytearray(rgba.tobytes())
    for index in range(0, len(data), 4):
        if data[index + 3] == 0:
            data[index] = 0
            data[index + 1] = 0
            data[index + 2] = 0
    return Image.frombytes("RGBA", rgba.size, bytes(data))


def copy_remotion_pose_assets(project: Path) -> None:
    source_root = project / "assets" / "processed"
    target_root = project / "remotion" / "public" / "poses"
    target_root.mkdir(parents=True, exist_ok=True)

    for filename in POSE_IMAGES.values():
        source = source_root / filename
        if not source.exists():
            raise FileNotFoundError(f"missing processed Remotion pose asset: {source}")
        shutil.copy2(source, target_root / filename)


def run_command(args: list[str], cwd: Path) -> None:
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(
            "command failed:\n"
            + " ".join(args)
            + "\nSTDOUT:\n"
            + result.stdout
            + "\nSTDERR:\n"
            + result.stderr
        )
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip(), file=sys.stderr)


def render_remotion_frames(project: Path, output_root: Path) -> Path:
    copy_remotion_pose_assets(project)
    remotion_root = project / "remotion"
    render_root = output_root / "remotion-frames"
    run_command(
        ["node", "scripts/render_frames.cjs", str(render_root)],
        cwd=remotion_root,
    )
    return render_root


def remotion_frame_path(render_root: Path, frame_index: int) -> Path:
    return render_root / f"frame-{frame_index:02d}.png"


def split_remotion_frames(render_root: Path, frames_root: Path) -> None:
    if frames_root.exists():
        shutil.rmtree(frames_root)
    frames_root.mkdir(parents=True, exist_ok=True)

    cursor = 0
    rows: list[dict[str, object]] = []
    for row_index, (state, frame_count) in enumerate(ROW_SPECS):
        state_dir = frames_root / state
        state_dir.mkdir(parents=True, exist_ok=True)
        for frame_index in range(frame_count):
            source = remotion_frame_path(render_root, cursor)
            if not source.exists():
                raise FileNotFoundError(f"missing Remotion frame {cursor}: {source}")
            with Image.open(source) as opened:
                frame = clear_transparent_rgb(opened.convert("RGBA"))
            if frame.size != (CELL_WIDTH, CELL_HEIGHT):
                raise ValueError(f"{source} is {frame.size}; expected {(CELL_WIDTH, CELL_HEIGHT)}")
            frame.save(state_dir / f"{frame_index:02d}.png")
            cursor += 1
        rows.append(
            {
                "state": state,
                "row": row_index,
                "frame_count": frame_count,
                "method": "components",
                "source": "remotion-key-pose-sequence",
            }
        )

    expected_total = sum(frame_count for _state, frame_count in ROW_SPECS)
    if cursor != expected_total:
        raise ValueError(f"unexpected split cursor {cursor}; expected {expected_total}")

    manifest = {
        "source": str(render_root),
        "cell": {"width": CELL_WIDTH, "height": CELL_HEIGHT},
        "chroma_key": {"rgb": [0, 255, 0], "removed_before_remotion": True},
        "rows": rows,
        "selected_actions": {
            "A": "stage cheer / jump",
            "B": "star-eye wink idle",
            "C": "heart charm key pose",
            "D": "bunny accessory focus key pose",
            "E": "failed recovery key pose",
            "F": "waiting approval",
            "G": "working/focus loop",
            "H": "selfie/review loop",
        },
        "note": (
            "Frames are rendered by Remotion from six transparent key-pose images. "
            "The generated heart, bunny, and failed poses are real source poses rather than overlay-only effects."
        ),
    }
    (frames_root / "frames-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def write_package(output_root: Path, package_root: Path) -> Path:
    pet_dir = package_root / "pets" / PET_ID
    pet_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(output_root / "final" / "spritesheet.webp", pet_dir / "spritesheet.webp")
    pet_json = {
        "id": PET_ID,
        "displayName": DISPLAY_NAME,
        "description": DESCRIPTION,
        "spritesheetPath": "spritesheet.webp",
    }
    (pet_dir / "pet.json").write_text(json.dumps(pet_json, indent=2) + "\n", encoding="utf-8")
    return pet_dir


def write_summary(output_root: Path, pet_dir: Path) -> None:
    summary = {
        "ok": True,
        "pet_id": PET_ID,
        "run_dir": str(output_root),
        "spritesheet": str(output_root / "final" / "spritesheet.webp"),
        "validation": str(output_root / "final" / "validation.json"),
        "contact_sheet": str(output_root / "qa" / "contact-sheet.png"),
        "review": str(output_root / "qa" / "review.json"),
        "preview_dir": str(output_root / "qa" / "previews"),
        "package": str(pet_dir),
        "animation_source": "Remotion key-pose frame sequence",
    }
    (output_root / "qa" / "run-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=PROJECT)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=PROJECT / "codex-pet-output",
        help="Directory for generated atlas, frames, and QA files.",
    )
    parser.add_argument(
        "--package-root",
        type=Path,
        default=Path(r"D:\workspace\.codex"),
        help="D: workspace-local Codex package root.",
    )
    args = parser.parse_args()

    project = args.project.resolve()
    output_root = args.output_root.resolve()
    package_root = args.package_root.resolve()

    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "final").mkdir(parents=True, exist_ok=True)
    (output_root / "qa").mkdir(parents=True, exist_ok=True)

    render_root = render_remotion_frames(project, output_root)
    frames_root = output_root / "frames"
    split_remotion_frames(render_root, frames_root)

    inspect = HATCH_PET_SKILL / "scripts" / "inspect_frames.py"
    compose = HATCH_PET_SKILL / "scripts" / "compose_atlas.py"
    validate = HATCH_PET_SKILL / "scripts" / "validate_atlas.py"
    contact = HATCH_PET_SKILL / "scripts" / "make_contact_sheet.py"
    previews = HATCH_PET_SKILL / "scripts" / "render_animation_previews.py"

    run_command(
        [
            sys.executable,
            str(inspect),
            "--frames-root",
            str(frames_root),
            "--json-out",
            str(output_root / "qa" / "review.json"),
            "--require-components",
            "--edge-pixel-threshold",
            "120",
        ],
        cwd=project,
    )
    run_command(
        [
            sys.executable,
            str(compose),
            "--frames-root",
            str(frames_root),
            "--output",
            str(output_root / "final" / "spritesheet.png"),
            "--webp-output",
            str(output_root / "final" / "spritesheet.webp"),
        ],
        cwd=project,
    )
    run_command(
        [
            sys.executable,
            str(validate),
            str(output_root / "final" / "spritesheet.webp"),
            "--json-out",
            str(output_root / "final" / "validation.json"),
        ],
        cwd=project,
    )
    run_command(
        [
            sys.executable,
            str(contact),
            str(output_root / "final" / "spritesheet.webp"),
            "--output",
            str(output_root / "qa" / "contact-sheet.png"),
        ],
        cwd=project,
    )
    run_command(
        [
            sys.executable,
            str(previews),
            "--frames-root",
            str(frames_root),
            "--output-dir",
            str(output_root / "qa" / "previews"),
        ],
        cwd=project,
    )

    pet_dir = write_package(output_root, package_root)
    write_summary(output_root, pet_dir)
    print(f"package: {pet_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
