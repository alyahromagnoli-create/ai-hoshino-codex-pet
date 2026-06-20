import React from "react";
import { Composition } from "remotion";
import { AiPetSequence, TOTAL_FRAMES } from "./AiPetSequence";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="AiPetSequence"
      component={AiPetSequence}
      durationInFrames={TOTAL_FRAMES}
      fps={30}
      width={192}
      height={208}
    />
  );
};
