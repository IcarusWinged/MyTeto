import * as THREE from 'three';

/** Aim the camera so only head and shoulders are visible (the "crop to the head" shot). */
export function frameBust(camera, vrm, camCfg) {
  vrm.scene.updateMatrixWorld(true);
  const head = vrm.humanoid.getNormalizedBoneNode('head');
  const p = new THREE.Vector3();
  head.getWorldPosition(p);
  const y = p.y + camCfg.targetOffsetY;
  const dist = (camCfg.visibleHeight / 2) / Math.tan(THREE.MathUtils.degToRad(camCfg.fov / 2));
  camera.position.set(p.x, y, dist);
  camera.lookAt(p.x, y, 0);
  return { headX: p.x, headY: p.y, distance: dist };
}
