import * as THREE from 'three';

/** Eyes (via VRM lookAt) and a little head turn follow a pointer position in -1..1 screen space. */
export class LookAt {
  constructor(vrm, scene, anchor, cfg) {
    this.cfg = cfg;
    this.anchor = anchor;   // { headX, headY }
    this.target = new THREE.Object3D();
    this.target.position.set(anchor.headX, anchor.headY, 1.2);
    scene.add(this.target);
    if (vrm.lookAt) vrm.lookAt.target = this.target;
    this.goal = { x: 0, y: 0 };
    this.cur = { x: 0, y: 0 };
  }
  setPointer(nx, ny) {
    const c = (v) => Math.max(-1, Math.min(1, Number(v) || 0));
    this.goal.x = c(nx); this.goal.y = c(ny);
  }
  update(dt, pose) {
    const k = Math.min(1, this.cfg.smooth * dt);
    this.cur.x += (this.goal.x - this.cur.x) * k;
    this.cur.y += (this.goal.y - this.cur.y) * k;
    const r = this.cfg.range;
    this.target.position.set(this.anchor.headX + this.cur.x * r, this.anchor.headY + this.cur.y * r * 0.6, 1.2);
    pose.add('head', -this.cur.y * this.cfg.headFollow * 0.3, this.cur.x * this.cfg.headFollow * 0.4, 0);
  }
}
