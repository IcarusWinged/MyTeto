// VRM viseme expressions (three-vrm names) for the five Japanese vowels.
const VISEME = { a: 'aa', i: 'ih', u: 'ou', e: 'ee', o: 'oh' };

/** Cheap lip-sync: Python pulses a vowel per streamed chunk; the mouth eases to it and falls back to closed. */
export class Lipsync {
  constructor(vrm, cfg) {
    this.mgr = vrm.expressionManager;
    this.cfg = cfg;
    this.talking = false;
    this.sincePulse = 99;
    this.target = Object.fromEntries(Object.values(VISEME).map((n) => [n, 0]));
    this.value = { ...this.target };
    this.t = 0;
  }
  setTalking(on) { this.talking = !!on; }
  pulse(vowel, strength = 0.8) {
    const name = VISEME[vowel];
    if (!name) return;
    for (const n of Object.keys(this.target)) this.target[n] = 0;
    this.target[name] = Math.max(0, Math.min(1, strength));
    this.sincePulse = 0;
  }
  update(dt) {
    if (!this.mgr) return;
    const c = this.cfg;
    this.t += dt;
    this.sincePulse += dt;
    // Big chunks / pauses between chunks: keep a gentle flutter going while "talking".
    const flutter = this.talking && this.sincePulse > c.idleAfter
      ? c.flutter * (0.5 + 0.5 * Math.sin(this.t * 14)) : 0;
    for (const n of Object.keys(this.target)) {
      this.target[n] *= Math.exp(-dt * c.decay);
      const goal = n === 'aa' ? Math.max(this.target[n], flutter) : this.target[n];
      this.value[n] += (goal - this.value[n]) * Math.min(1, c.rate * dt);
      this.mgr.setValue(n, this.value[n] < 0.002 ? 0 : this.value[n]);
    }
  }
}
