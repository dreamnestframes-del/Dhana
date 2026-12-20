// Export the timing source (web/src/timeline-data.js) to timeline/timeline.json for the audio tools and for reference.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as T from '../web/src/timeline-data.js';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
fs.mkdirSync(path.join(root, 'timeline'), { recursive: true });
const data = {
  fps: T.FPS, sceneLen: T.SCENE_LEN, duration: T.DURATION, narrationStart: T.NARRATION_START, narrationMaxEnd: T.NARRATION_MAX_END,
  xfade: T.XFADE, chapters: T.CHAPTERS, speedProfile: T.SPEED_PROFILE,
  scenes: T.SCENES.map((s) => ({ ...s, start: (s.id - 1) * T.SCENE_LEN, end: s.id * T.SCENE_LEN })),
};
fs.writeFileSync(path.join(root, 'timeline/timeline.json'), JSON.stringify(data, null, 2) + '\n');
console.log('wrote timeline/timeline.json');
