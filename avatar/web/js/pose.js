const BONES = [
  'spine', 'chest', 'upperChest', 'neck', 'head',
  'leftShoulder', 'rightShoulder', 'leftUpperArm', 'rightUpperArm', 'leftLowerArm', 'rightLowerArm',
];

/** Behaviours add small rotations here; apply() writes them once per frame so they never fight each other. */
export class PoseBlend {
  constructor(humanoid) {
    this.humanoid = humanoid;
    this.acc = Object.fromEntries(BONES.map((b) => [b, [0, 0, 0]]));
  }
  add(bone, x = 0, y = 0, z = 0) {
    const a = this.acc[bone];
    if (!a) return;
    a[0] += x; a[1] += y; a[2] += z;
  }
  apply() {
    for (const b of BONES) {
      const node = this.humanoid.getNormalizedBoneNode(b);
      const a = this.acc[b];
      if (node) node.rotation.set(a[0], a[1], a[2]);
      a[0] = a[1] = a[2] = 0;
    }
  }
}
