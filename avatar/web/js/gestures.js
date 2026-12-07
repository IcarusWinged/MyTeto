const TAU = Math.PI * 2;

// name -> { dur seconds (Infinity = hold until replaced), pose(p, pose) } ; p = 0..1 progress (or ease-in for holds)
const GESTURES = {
  nod:    { dur: 0.8, pose: (p, pose) => pose.add('head', Math.sin(p * TAU) * 0.16, 0, 0) },
  shake:  { dur: 0.9, pose: (p, pose) => pose.add('head', 0, Math.sin(p * TAU * 2) * 0.28 * (1 - p), 0) },
  tilt:   { dur: 1.6, pose: (p, pose) => pose.add('head', 0.03, 0, Math.sin(p * Math.PI) * 0.2) },
  bounce: { dur: 0.6, pose: (p, pose) => { const s = Math.sin(p * Math.PI); pose.add('chest', -s * 0.05, 0, 0); pose.add('head', -s * 0.08, 0, 0); } },
  // A raised hand is out of frame in the head-and-shoulders crop, so "wave" is a cheerful head tilt + bounce.
  wave:   { dur: 1.8, pose: (p, pose) => {
    const env = Math.sin(p * Math.PI);
    pose.add('head', -0.05 * env, 0, Math.sin(p * TAU * 2) * 0.12 * env);
    pose.add('chest', -0.03 * env, 0, 0);
    pose.add('rightShoulder', 0, 0, 0.05 * env);
  } },
  sleep:  { dur: Infinity, pose: (p, pose) => { pose.add('head', 0.32 * p, 0, 0.14 * p); pose.add('chest', 0.05 * p, 0, 0); } },
  think:  { dur: Infinity, pose: (p, pose) => { pose.add('head', -0.06 * p, 0.12 * p, 0.12 * p); } },
};

export class Gestures {
  constructor() { this.active = null; this.age = 0; }
  names() { return Object.keys(GESTURES); }
  play(name) {
    const g = GESTURES[name];
    this.active = g ? { g, name } : null;
    this.age = 0;
  }
  update(dt, pose) {
    if (!this.active) return;
    const { g } = this.active;
    this.age += dt;
    if (g.dur === Infinity) { g.pose(Math.min(1, this.age * 4), pose); return; }
    const p = this.age / g.dur;
    if (p >= 1) { this.active = null; return; }
    g.pose(p, pose);
  }
}
