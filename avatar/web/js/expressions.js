// Emotion name (what Python / the LLM says) -> candidate expression names, first one the model has wins.
const EMOTIONS = {
  neutral:   ['neutral'],
  joy:       ['happy'],
  happy:     ['happy'],
  fun:       ['relaxed'],
  relaxed:   ['relaxed'],
  angry:     ['angry'],
  sorrow:    ['sad'],
  sad:       ['sad'],
  surprised: ['surprised', 'Surprised', 'unknown'],
};

export class ExpressionController {
  constructor(vrm, cfg) {
    this.mgr = vrm.expressionManager;
    this.rate = cfg.emotionRate;
    this.names = this.mgr ? Object.keys(this.mgr.expressionMap) : [];
    this.resolved = {};
    for (const [emo, cands] of Object.entries(EMOTIONS)) {
      const hit = cands.find((c) => this.names.includes(c));
      if (hit) this.resolved[emo] = hit;
    }
    this.current = {};   // expression name -> weight
    this.target = {};
  }
  has(emotion) { return emotion in this.resolved; }
  setEmotion(emotion, strength = 1) {
    this.target = {};
    const expr = this.resolved[emotion];
    if (expr && emotion !== 'neutral') this.target[expr] = Math.max(0, Math.min(1, strength));
  }
  update(dt) {
    if (!this.mgr) return;
    const k = Math.min(1, this.rate * dt);
    const keys = new Set([...Object.keys(this.current), ...Object.keys(this.target)]);
    for (const n of keys) {
      const c = this.current[n] || 0, t = this.target[n] || 0;
      const v = c + (t - c) * k;
      this.current[n] = v < 0.001 ? 0 : v;
      this.mgr.setValue(n, this.current[n]);
    }
  }
}
