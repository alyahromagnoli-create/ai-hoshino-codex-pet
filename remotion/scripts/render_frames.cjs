const fs = require("node:fs");
const path = require("node:path");
const { bundle } = require("@remotion/bundler");
const { renderFrames, selectComposition } = require("@remotion/renderer");

const projectRoot = path.resolve(__dirname, "..");
const outputDir = path.resolve(
  process.argv[2] || path.join(projectRoot, "..", "codex-pet-output", "remotion-frames"),
);

const entryPoint = path.join(projectRoot, "src", "index.tsx");
const bundleDir = path.join(projectRoot, ".bundle");

fs.rmSync(outputDir, { recursive: true, force: true });
fs.mkdirSync(outputDir, { recursive: true });
fs.rmSync(bundleDir, { recursive: true, force: true });

const main = async () => {
  const serveUrl = await bundle({
    entryPoint,
    outDir: bundleDir,
    rootDir: projectRoot,
    publicDir: "public",
    onProgress: () => undefined,
    ignoreRegisterRootWarning: false,
    enableCaching: true,
  });

  const composition = await selectComposition({
    serveUrl,
    id: "AiPetSequence",
    inputProps: {},
    logLevel: "warn",
  });

  const result = await renderFrames({
    composition,
    serveUrl,
    outputDir,
    inputProps: {},
    imageFormat: "png",
    concurrency: 2,
    everyNthFrame: 1,
    muted: true,
    logLevel: "warn",
    imageSequencePattern: "frame-[frame].[ext]",
    onStart: ({ frameCount }) => {
      console.log(`rendering ${frameCount} frames`);
    },
    onFrameUpdate: (rendered, frame) => {
      if (rendered === 1 || rendered === composition.durationInFrames || rendered % 10 === 0) {
        console.log(`rendered ${rendered}/${composition.durationInFrames} frame=${frame}`);
      }
    },
  });

  const manifest = {
    composition: "AiPetSequence",
    durationInFrames: composition.durationInFrames,
    width: composition.width,
    height: composition.height,
    fps: composition.fps,
    outputDir,
    frameCount: result.frameCount,
    imageSequenceName: result.assetsInfo.imageSequenceName,
  };
  fs.writeFileSync(
    path.join(outputDir, "remotion-render-manifest.json"),
    `${JSON.stringify(manifest, null, 2)}\n`,
  );
  console.log(`wrote ${outputDir}`);
};

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
