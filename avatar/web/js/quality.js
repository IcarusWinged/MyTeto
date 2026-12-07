/** Keeps the frame rate at 30+ on weak GPUs: measures fps and steps down through cfg.quality.levels. */
export class QualityController {
  constructor({ stage, vrm, springs, cfg }) {
    this.stage = stage;
    this.springs = springs;
    this.q = cfg;
    this.level = 0;
    this.locked = false;                    // true when a level is pinned
    this.mode = 'auto';
    this.frames = 0;
    this.clock = 0;
    this.grace = cfg.warmup;
    this.outlines = [];
    vrm.scene.traverse((o) => {
      const mats = Array.isArray(o.material) ? o.material : o.material ? [o.material] : [];
      for (const m of mats) if (m.isOutline) this.outlines.push(m);
    });
  }
  /** 'auto' = adapt by measuring fps; a number pins that level (0 = best). */
  setMode(mode) {
    if (mode === 'auto' || mode === null || mode === undefined || Number.isNaN(Number(mode))) {
      this.locked = false;
      this.grace = this.q.warmup;
      this.frames = 0; this.clock = 0;
      this.set(0);
    } else {
      this.locked = true;
      this.set(Number(mode));
    }
    this.mode = this.locked ? String(this.level) : 'auto';
  }
  get maxLevel() { return this.q.levels.length - 1; }
  set(level) {
    this.level = Math.max(0, Math.min(this.maxLevel, level | 0));
    const l = this.q.levels[this.level];
    this.stage.setRenderScale(l.renderScale);
    for (const m of this.outlines) m.visible = l.outline;
    this.springs.set(l.spring);
  }
  /** Call once per rendered frame with the real elapsed seconds. */
  update(dt) {
    if (this.locked) return;
    this.frames++;
    this.clock += dt;
    if (this.clock < 1.5) return;
    const fps = this.frames / this.clock;
    this.frames = 0; this.clock = 0;
    this.grace -= 1.5;
    if (this.grace > 0) return;
    if (fps < this.q.targetFps && this.level < this.maxLevel) {
      this.set(this.level + 1);
      this.grace = this.q.settle;
      console.log(`[avatar] quality ${this.level} (was ${fps.toFixed(0)} fps)`);
    }
  }
}
