import json
import subprocess
import sys
import unittest
from pathlib import Path

from PIL import Image


PROJECT = Path(__file__).resolve().parents[1]
BUILD_ASSETS = PROJECT / "scripts" / "build_assets.py"
BUILD_CODEX = PROJECT / "scripts" / "build_codex_pet.py"
OUTPUT = PROJECT / "codex-pet-output"
PACKAGE = Path(r"D:\workspace\.codex\pets\ai-hoshino-codex-pet")


class AiPetPackageTests(unittest.TestCase):
    def test_asset_pipeline_removes_background_and_watermark(self):
        result = subprocess.run(
            [sys.executable, str(BUILD_ASSETS), "--project", str(PROJECT)],
            cwd=PROJECT,
            text=True,
            capture_output=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

        expected_pose_files = [
            PROJECT / "assets" / "processed" / "ai-hoshino-pet.png",
            PROJECT / "assets" / "processed" / "ai-hoshino-pet-hands-up.png",
            PROJECT / "assets" / "processed" / "ai-hoshino-pet-double-v.png",
            PROJECT / "assets" / "processed" / "ai-hoshino-pet-heart.png",
            PROJECT / "assets" / "processed" / "ai-hoshino-pet-bunny.png",
            PROJECT / "assets" / "processed" / "ai-hoshino-pet-failed.png",
        ]
        cleaned_source = PROJECT / "assets" / "processed" / "ai-hoshino-pet-source-cleaned.png"
        preview_path = PROJECT / "assets" / "processed" / "ai-hoshino-pet-preview.png"

        for path in (*expected_pose_files, cleaned_source, preview_path):
            self.assertTrue(path.exists(), f"missing generated asset: {path}")

        with Image.open(cleaned_source) as image:
            width, height = image.size
            watermark_region = image.crop((int(width * 0.72), int(height * 0.84), width, height))
            non_white = sum(
                1
                for red, green, blue in watermark_region.convert("RGB").getdata()
                if red < 248 or green < 248 or blue < 248
            )
            self.assertEqual(non_white, 0, "bottom-right watermark area was not painted white")

        for png_path in expected_pose_files:
            with Image.open(png_path) as image:
                self.assertEqual(image.mode, "RGBA")
                width, height = image.size
                self.assertEqual((width, height), (960, 960))
                corners = [
                    image.getpixel((0, 0))[3],
                    image.getpixel((width - 1, 0))[3],
                    image.getpixel((0, height - 1))[3],
                    image.getpixel((width - 1, height - 1))[3],
                ]
                self.assertTrue(all(alpha == 0 for alpha in corners), corners)
                opaque_pixels = sum(1 for value in image.getchannel("A").getdata() if value > 220)
                self.assertGreater(opaque_pixels / (width * height), 0.08)
                self.assertLess(opaque_pixels / (width * height), 0.78)

    def test_build_codex_pet_creates_valid_atlas_and_package(self):
        subprocess.run(
            [sys.executable, str(BUILD_ASSETS), "--project", str(PROJECT)],
            cwd=PROJECT,
            text=True,
            capture_output=True,
            check=True,
        )
        result = subprocess.run(
            [
                sys.executable,
                str(BUILD_CODEX),
                "--project",
                str(PROJECT),
                "--output-root",
                str(OUTPUT),
                "--package-root",
                r"D:\workspace\.codex",
            ],
            cwd=PROJECT,
            text=True,
            capture_output=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

        spritesheet = OUTPUT / "final" / "spritesheet.webp"
        validation = OUTPUT / "final" / "validation.json"
        contact_sheet = OUTPUT / "qa" / "contact-sheet.png"
        pet_json = PACKAGE / "pet.json"
        package_sheet = PACKAGE / "spritesheet.webp"
        frame_manifest = OUTPUT / "frames" / "frames-manifest.json"
        remotion_manifest = OUTPUT / "remotion-frames" / "remotion-render-manifest.json"

        for path in (
            spritesheet,
            validation,
            contact_sheet,
            pet_json,
            package_sheet,
            frame_manifest,
            remotion_manifest,
        ):
            self.assertTrue(path.exists(), f"missing generated Codex pet artifact: {path}")

        with Image.open(spritesheet) as image:
            self.assertEqual(image.mode, "RGBA")
            self.assertEqual(image.size, (1536, 1872))

        validation_data = json.loads(validation.read_text(encoding="utf-8"))
        self.assertTrue(validation_data["ok"], validation_data)
        self.assertEqual(validation_data["errors"], [])

        package_data = json.loads(pet_json.read_text(encoding="utf-8"))
        self.assertEqual(package_data["id"], "ai-hoshino-codex-pet")
        self.assertEqual(package_data["spritesheetPath"], "spritesheet.webp")

        frame_data = json.loads(frame_manifest.read_text(encoding="utf-8"))
        self.assertEqual(frame_data["note"].split()[0], "Frames")
        self.assertIn("Remotion", frame_data["note"])
        self.assertEqual(sum(row["frame_count"] for row in frame_data["rows"]), 57)

        remotion_data = json.loads(remotion_manifest.read_text(encoding="utf-8"))
        self.assertEqual(remotion_data["composition"], "AiPetSequence")
        self.assertEqual(remotion_data["frameCount"], 57)
        self.assertEqual((remotion_data["width"], remotion_data["height"]), (192, 208))

    def test_manifest_records_selected_references_and_actions(self):
        manifest = json.loads((PROJECT / "manifest.json").read_text(encoding="utf-8"))

        self.assertEqual(manifest["id"], "ai-hoshino-codex-pet")
        self.assertEqual(
            manifest["selectedBaseReference"],
            "assets/source/ai-reference-02-wink-gun.jpg",
        )
        self.assertEqual(
            [action["letter"] for action in manifest["actions"]],
            ["A", "B", "C", "D", "E", "F", "G", "H"],
        )
        self.assertIn("watermark", " ".join(manifest["notes"]).lower())
        self.assertIn("remotion", " ".join(manifest["notes"]).lower())


if __name__ == "__main__":
    unittest.main()
