import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";

export type PoseName =
  | "wink-gun"
  | "hands-up"
  | "double-v"
  | "heart"
  | "bunny"
  | "failed";

export type RowName =
  | "idle"
  | "running-right"
  | "running-left"
  | "waving"
  | "jumping"
  | "failed"
  | "waiting"
  | "running"
  | "review";

type RowConfig = {
  name: RowName;
  frames: number;
};

type Motion = {
  pose: PoseName;
  x: number;
  y: number;
  scale: number;
  scaleX?: number;
  scaleY?: number;
  rotate: number;
  opacity?: number;
  mirror?: boolean;
  dim?: boolean;
};

const rows: RowConfig[] = [
  { name: "idle", frames: 6 },
  { name: "running-right", frames: 8 },
  { name: "running-left", frames: 8 },
  { name: "waving", frames: 4 },
  { name: "jumping", frames: 5 },
  { name: "failed", frames: 8 },
  { name: "waiting", frames: 6 },
  { name: "running", frames: 6 },
  { name: "review", frames: 6 },
];

export const ROWS = rows;
export const TOTAL_FRAMES = rows.reduce((sum, row) => sum + row.frames, 0);

const poseFiles: Record<PoseName, string> = {
  "wink-gun": "poses/ai-hoshino-pet.png",
  "hands-up": "poses/ai-hoshino-pet-hands-up.png",
  "double-v": "poses/ai-hoshino-pet-double-v.png",
  heart: "poses/ai-hoshino-pet-heart.png",
  bunny: "poses/ai-hoshino-pet-bunny.png",
  failed: "poses/ai-hoshino-pet-failed.png",
};

const poseScale: Record<PoseName, number> = {
  "wink-gun": 0.17,
  "hands-up": 0.165,
  "double-v": 0.162,
  heart: 0.168,
  bunny: 0.168,
  failed: 0.168,
};

const rowAtFrame = (frame: number) => {
  let cursor = 0;
  for (const row of rows) {
    if (frame < cursor + row.frames) {
      return { row, local: frame - cursor };
    }
    cursor += row.frames;
  }

  const last = rows[rows.length - 1];
  return { row: last, local: last.frames - 1 };
};

const ease = (value: number) =>
  interpolate(value, [0, 1], [0, 1], {
    easing: Easing.bezier(0.34, 1.56, 0.64, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

const wave = (local: number, frames: number) =>
  Math.sin((local / Math.max(1, frames - 1)) * Math.PI * 2);

const motionFor = (name: RowName, local: number): Motion => {
  switch (name) {
    case "idle": {
      const poses: PoseName[] = ["wink-gun", "wink-gun", "heart", "wink-gun", "wink-gun", "wink-gun"];
      const bob = wave(local, 6);
      return {
        pose: poses[local],
        x: 0,
        y: bob * -2,
        scale: poseScale[poses[local]] + (local === 2 ? 0.004 : 0),
        rotate: bob * 1.0,
      };
    }
    case "running-right": {
      const poses: PoseName[] = [
        "hands-up",
        "bunny",
        "wink-gun",
        "heart",
        "hands-up",
        "bunny",
        "wink-gun",
        "hands-up",
      ];
      const bob = wave(local, 8);
      const travel = interpolate(local, [0, 7], [-12, 12], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return {
        pose: poses[local],
        x: travel,
        y: bob * -5,
        scale: poseScale[poses[local]],
        scaleX: 1.03,
        scaleY: 0.97 + Math.abs(bob) * 0.05,
        rotate: bob * 3.2,
      };
    }
    case "running-left": {
      const poses: PoseName[] = [
        "hands-up",
        "bunny",
        "wink-gun",
        "heart",
        "hands-up",
        "bunny",
        "wink-gun",
        "hands-up",
      ];
      const bob = wave(local, 8);
      const travel = interpolate(local, [0, 7], [12, -12], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return {
        pose: poses[local],
        x: travel,
        y: bob * -5,
        scale: poseScale[poses[local]],
        scaleX: 1.03,
        scaleY: 0.97 + Math.abs(bob) * 0.05,
        rotate: bob * -3.2,
        mirror: true,
      };
    }
    case "waving": {
      const poses: PoseName[] = ["wink-gun", "bunny", "hands-up", "wink-gun"];
      return {
        pose: poses[local],
        x: [0, 3, -3, 0][local],
        y: [1, -7, -5, 0][local],
        scale: poseScale[poses[local]] + [0, 0.006, 0.01, 0][local],
        rotate: [0, -5, 6, 0][local],
      };
    }
    case "jumping": {
      const poses: PoseName[] = ["wink-gun", "hands-up", "heart", "hands-up", "wink-gun"];
      return {
        pose: poses[local],
        x: [0, -2, 0, 2, 0][local],
        y: [11, -8, -27, -15, 4][local],
        scale: poseScale[poses[local]] + [0.002, 0.006, 0.012, 0.006, 0][local],
        scaleX: [1.05, 0.99, 0.98, 1.0, 1.03][local],
        scaleY: [0.94, 1.03, 1.04, 1.02, 0.98][local],
        rotate: [0, -3, 2, -1, 0][local],
      };
    }
    case "failed": {
      const poses: PoseName[] = [
        "wink-gun",
        "failed",
        "failed",
        "failed",
        "failed",
        "failed",
        "heart",
        "wink-gun",
      ];
      return {
        pose: poses[local],
        x: [0, -1, -2, -2, 2, 2, 1, 0][local],
        y: [3, 5, 8, 7, 8, 7, 4, 3][local],
        scale: poseScale[poses[local]] + (local >= 1 && local <= 5 ? -0.005 : 0),
        rotate: [0, -4, -7, -5, 5, 7, 2, 0][local],
        dim: local >= 1 && local <= 5,
      };
    }
    case "waiting": {
      const poses: PoseName[] = ["wink-gun", "double-v", "bunny", "bunny", "double-v", "wink-gun"];
      return {
        pose: poses[local],
        x: [0, -1, 1, 3, 1, 0][local],
        y: [2, -1, -4, -4, 0, 2][local],
        scale: poseScale[poses[local]] + [0, 0.004, 0.01, 0.012, 0.004, 0][local],
        rotate: [0, -3, -6, 6, 3, 0][local],
      };
    }
    case "running": {
      const poses: PoseName[] = ["wink-gun", "double-v", "heart", "double-v", "bunny", "wink-gun"];
      return {
        pose: poses[local],
        x: [-3, 0, 3, 0, -2, 0][local],
        y: [0, -3, -1, -4, -1, 1][local],
        scale: poseScale[poses[local]] + [0, 0.01, 0.006, 0.012, 0.006, 0][local],
        rotate: [-3, 0, 3, 0, -2, 0][local],
      };
    }
    case "review": {
      const poses: PoseName[] = ["wink-gun", "double-v", "heart", "bunny", "double-v", "wink-gun"];
      const close = ease(local / 5);
      return {
        pose: poses[local],
        x: [0, 0, -2, 2, 0, 0][local],
        y: -close * 8,
        scale: poseScale[poses[local]] + (local >= 1 && local <= 4 ? 0.014 : 0),
        rotate: [0, -3, -5, 5, 2, 0][local],
      };
    }
  }
};

const PoseImage: React.FC<{ motion: Motion; opacity?: number }> = ({ motion, opacity }) => {
  const scaleX = motion.scale * (motion.scaleX ?? 1) * (motion.mirror ? -1 : 1);
  const scaleY = motion.scale * (motion.scaleY ?? 1);
  return (
    <Img
      src={staticFile(poseFiles[motion.pose])}
      style={{
        position: "absolute",
        left: 96 - 480,
        top: 104 - 480,
        width: 960,
        height: 960,
        objectFit: "contain",
        opacity: opacity ?? motion.opacity ?? 1,
        filter: motion.dim ? "brightness(0.76) saturate(0.72)" : "none",
        transform: `translate(${motion.x}px, ${motion.y}px) rotate(${motion.rotate}deg) scale(${scaleX}, ${scaleY})`,
        transformOrigin: "center center",
      }}
    />
  );
};

export const AiPetSequence: React.FC = () => {
  const frame = useCurrentFrame();
  const { row, local } = rowAtFrame(frame);
  const motion = motionFor(row.name, local);

  return (
    <AbsoluteFill style={{ backgroundColor: "transparent", overflow: "hidden" }}>
      <PoseImage motion={motion} />
    </AbsoluteFill>
  );
};
