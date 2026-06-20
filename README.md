# Ai Hoshino Codex Pet

A local Codex pet package built from the user-provided chibi Ai Hoshino references.

## What Is Included

- Source references: `assets/source/`
- Transparent runtime key poses: `assets/processed/ai-hoshino-pet*.png`
- Lossless WebP runtime key poses: `assets/processed/ai-hoshino-pet*.webp`
- Checkerboard preview: `assets/processed/ai-hoshino-pet-preview.png`
- Cleaned source without the lower-right watermark: `assets/processed/ai-hoshino-pet-source-cleaned.png`
- Generated key pose sources: `key-poses/generated/`
- Key pose contact sheet: `key-poses/key-pose-contact-sheet.png`
- Remotion project and frame renderer: `remotion/`
- Remotion PNG frames: `codex-pet-output/remotion-frames/`
- Codex animated atlas: `codex-pet-output/final/spritesheet.webp`
- GitHub-ready install package: `package/ai-hoshino-codex-pet/`
- Workspace-local Codex package: `D:\workspace\.codex\pets\ai-hoshino-codex-pet\`
- Metadata: `manifest.json`
- Asset generation scripts: `scripts/`
- Verification tests: `tests/`

## Selected Design

The selected main reference is `assets/source/ai-reference-02-wink-gun.jpg`.

The selected action set is A-H:

- A: Stage Cheer
- B: Star-Eye Wink
- C: Heart Charm
- D: Bunny Accessory
- E: Failed Recovery
- F: Waiting Approval
- G: Working Focus
- H: Selfie Close-Up

The bottom-right watermark is removed before subject extraction so it does not enter the transparent pet image or final atlas.

The animation is key-pose-first: the original three references are processed into transparent poses, then separate generated heart, bunny accessory, and failed recovery poses are chroma-keyed into transparent assets. Remotion renders the final 57 transparent PNG frames, and the hatch-pet scripts compose those frames into the Codex atlas.

## Regenerate Assets

From `D:\workspace\codex_pet_ai_hoshino`, run:

```powershell
python scripts/build_assets.py --project .
```

This rebuilds:

- `assets/processed/ai-hoshino-pet-source-cleaned.png`
- `assets/processed/ai-hoshino-pet.png`
- `assets/processed/ai-hoshino-pet.webp`
- `assets/processed/ai-hoshino-pet-preview.png`
- `assets/processed/ai-hoshino-pet-heart.png`
- `assets/processed/ai-hoshino-pet-bunny.png`
- `assets/processed/ai-hoshino-pet-failed.png`
- matching `.webp`, preview, and cleaned-source files for every key pose

To rebuild the key-pose contact sheet:

```powershell
python scripts/make_key_pose_sheet.py
```

## Build The Codex Pet Package

From `D:\workspace\codex_pet_ai_hoshino`, run:

```powershell
python scripts/build_codex_pet.py --project . --output-root D:\workspace\codex_pet_ai_hoshino\codex-pet-output --package-root D:\workspace\.codex
```

This creates:

- `codex-pet-output/remotion-frames/*.png`
- `codex-pet-output/frames/*/*.png`
- `codex-pet-output/final/spritesheet.webp`
- `codex-pet-output/final/validation.json`
- `codex-pet-output/qa/contact-sheet.png`
- `codex-pet-output/qa/previews/*.gif`
- `D:\workspace\.codex\pets\ai-hoshino-codex-pet\pet.json`
- `D:\workspace\.codex\pets\ai-hoshino-codex-pet\spritesheet.webp`

The package root is intentionally under `D:\workspace` so generated files do not go to the default C drive Codex home.
