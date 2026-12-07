/** Always-on subtle life: relaxed arms (no T-pose), breathing, slow head sway. */
export class IdleMotion {
  /** armSign: +1 for VRM 0.x models, -1 for VRM 1.0 (their normalized rigs are mirrored on the X axis). */
  constructor(cfg, armSign = 1) { this.b = cfg.breathing; this.s = cfg.sway; this.rest = cfg.rest; this.a = armSign; }
  update(t, pose) {
    // Normalized VRM bones start in a T-pose: left arm points +X, right arm -X. Rotating about Z by +angle (left) / -angle (right) lowers them.
    const r = this.rest, a = this.a;
    pose.add('leftUpperArm', 0, 0, a * r.upperArm);
    pose.add('rightUpperArm', 0, 0, a * (-r.upperArm));
    pose.add('leftLowerArm', 0, 0, a * r.lowerArm);
    pose.add('rightLowerArm', 0, 0, a * (-r.lowerArm));
    pose.add('leftShoulder', 0, 0, a * r.shoulder);
    pose.add('rightShoulder', 0, 0, a * (-r.shoulder));

    const br = Math.sin(t * this.b.speed) * this.b.amount;
    pose.add('chest', br, 0, 0);
    pose.add('upperChest', br * 0.6, 0, 0);
    pose.add('leftUpperArm', 0, 0, a * br * 0.8);       // arms rise and fall a touch with each breath
    pose.add('rightUpperArm', 0, 0, a * -br * 0.8);
    pose.add('head', 0, Math.sin(t * this.s.speed) * this.s.yaw, Math.sin(t * this.s.speed * 0.73) * this.s.roll);
  }
}
