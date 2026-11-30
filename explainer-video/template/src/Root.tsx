import React from 'react';
import { Composition } from 'remotion';
import { Video } from './Video';
import { FPS, totalFrames } from './timing';

// A second cut (e.g. a non-technical version) gets its own script, manifest, scene registry and Composition here.
export const Root: React.FC = () => (
  <Composition id="Video" component={Video} durationInFrames={totalFrames()} fps={FPS} width={1920} height={1080} />
);
