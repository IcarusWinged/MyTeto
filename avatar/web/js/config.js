// Every tunable number lives here. Nothing else in js/ hard-codes a magic value.
export const CONFIG = {
  fpsCap: 60,               // upper limit; the adaptive quality controller keeps the real rate at 30+ on weak GPUs
  pixelRatioCap: 1,         // never render above 1x
  antialias: false,
  quality: {
    targetFps: 40,          // below this the controller steps down one level (headroom above the 30 fps floor)
    warmup: 3,              // seconds after load before judging (shader compile, texture upload)
    settle: 2,              // seconds to wait after each step before judging again
    levels: [               // 0 = best. renderScale multiplies the pixel ratio; outline = MToon outline pass
      { renderScale: 1.0,  outline: true,  spring: true  },
      { renderScale: 0.8,  outline: true,  spring: true  },
      { renderScale: 0.65, outline: false, spring: true  },
      { renderScale: 0.5,  outline: false, spring: false },
      { renderScale: 0.38, outline: false, spring: false },
    ],
  },
  maxTextureSize: 1024,     // textures larger than this are downscaled in memory (the .vrm file is never changed)
  camera: {
    fov: 22,                // narrow FOV = flat, portrait-lens look
    visibleHeight: 0.58,    // metres of model visible vertically (head + shoulders)
    targetOffsetY: 0.02,    // look-at height relative to the head joint
    near: 0.05,
    far: 10,
  },
  light: { intensity: Math.PI, position: [1, 1, 1] },   // MToon wants one directional light
  blink: { min: 2.0, max: 5.0, duration: 0.16 },
  breathing: { speed: 1.6, amount: 0.012 },
  rest: { upperArm: 1.2, lowerArm: 0.18, shoulder: 0.06 },   // radians: brings the arms down out of the T-pose
  sway: { speed: 0.5, yaw: 0.03, roll: 0.02 },
  emotionRate: 10,          // how fast expressions blend (per second)
  mouth: { rate: 28, decay: 9, flutter: 0.25, idleAfter: 0.3 },
  lookAt: { range: 1.0, headFollow: 0.35, smooth: 8 },
};
