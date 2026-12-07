export class Blink {
  constructor(vrm, cfg) {
    this.mgr = vrm.expressionManager;
    this.cfg = cfg;
    this.next = this._gap();
    this.phase = -1;   // -1 = open, else seconds into the blink
    this.held = false; // eyes kept shut (sleep)
  }
  hold(on) { this.held = !!on; }
  _gap() { return this.cfg.min + Math.random() * (this.cfg.max - this.cfg.min); }
  update(dt) {
    if (!this.mgr) return;
    this.next -= dt;
    if (this.phase < 0 && this.next <= 0) this.phase = 0;
    let v = 0;
    if (this.phase >= 0) {
      this.phase += dt;
      const p = this.phase / this.cfg.duration;
      v = p < 1 ? Math.sin(p * Math.PI) : 0;
      if (p >= 1) { this.phase = -1; this.next = this._gap(); }
    }
    this.mgr.setValue('blink', this.held ? 1 : v);
  }
}
