import { CONFIG } from './config.js';
import { createStage } from './scene.js';
import { startLoop } from './loop.js';
import { loadVrm } from './vrm_loader.js';
import { downscaleTextures } from './textures.js';
import { frameBust } from './framing.js';
import { PoseBlend } from './pose.js';
import { ExpressionController } from './expressions.js';
import { Blink } from './blink.js';
import { Lipsync } from './lipsync.js';
import { IdleMotion } from './idle_motion.js';
import { Gestures } from './gestures.js';
import { LookAt } from './look_at.js';
import { exposeBridge } from './bridge.js';
import { createStats } from './debug.js';
import { QualityController } from './quality.js';

const params = new URLSearchParams(location.search);
const say = (msg) => console.log('[avatar] ' + msg);   // Python listens for this prefix

async function main() {
  const modelUrl = params.get('model');
  if (!modelUrl) throw new Error('no ?model= given');
  const stats = createStats(params.has('debug'));
  const stage = createStage(document.getElementById('stage'), CONFIG);

  const vrm = await loadVrm(modelUrl);
  stats.textureSavedMpx = Math.round(downscaleTextures(vrm.scene, CONFIG.maxTextureSize) / 1e5) / 10;
  stage.scene.add(vrm.scene);
  const anchor = frameBust(stage.camera, vrm, CONFIG.camera);

  const pose = new PoseBlend(vrm.humanoid);
  const expr = new ExpressionController(vrm, CONFIG);
  const blink = new Blink(vrm, CONFIG.blink);
  const lipsync = new Lipsync(vrm, CONFIG.mouth);
  const idle = new IdleMotion(CONFIG, vrm.meta && vrm.meta.metaVersion === '0' ? 1 : -1);
  const gestures = new Gestures();
  const look = new LookAt(vrm, stage.scene, anchor, CONFIG.lookAt);
  const springManager = vrm.springBoneManager;
  const springs = { set(on) { vrm.springBoneManager = on ? springManager : null; } };

  const quality = new QualityController({ stage, vrm, springs, cfg: CONFIG.quality });
  quality.setMode(params.get('quality') || '4');             // ?quality=auto|0..4 ; default 4 = lowest resolution
  exposeBridge({ vrm, expr, lipsync, gestures, look, springs, blink, stats, quality });

  startLoop({
    fpsCap: CONFIG.fpsCap,
    update(dt, t) {
      idle.update(t, pose);
      gestures.update(dt, pose);
      look.update(dt, pose);
      pose.apply();
      expr.update(dt);
      blink.update(dt);
      lipsync.update(dt);
      vrm.update(dt);
    },
    render: () => stage.renderer.render(stage.scene, stage.camera),
    onFrame: (dt) => { stats.onFrame(dt); quality.update(dt); },
  });
  say('ready');
}

main().catch((e) => say('error ' + (e && e.message ? e.message : e)));
