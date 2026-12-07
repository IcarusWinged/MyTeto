import * as THREE from 'three';

/** Renderer + scene + camera + one light. No model knowledge here. */
export function createStage(canvas, cfg) {
  const renderer = new THREE.WebGLRenderer({
    canvas, alpha: true, antialias: cfg.antialias, powerPreference: 'low-power',
  });
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  const light = new THREE.DirectionalLight(0xffffff, cfg.light.intensity);
  light.position.set(...cfg.light.position).normalize();
  scene.add(light);

  const camera = new THREE.PerspectiveCamera(cfg.camera.fov, 1, cfg.camera.near, cfg.camera.far);

  let scale = 1;
  const ratio = () => Math.min(window.devicePixelRatio || 1, cfg.pixelRatioCap) * scale;
  function setRenderScale(s) { scale = s; renderer.setPixelRatio(ratio()); resize(); }

  function resize() {
    const w = Math.max(1, window.innerWidth), h = Math.max(1, window.innerHeight);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  window.addEventListener('resize', resize);
  renderer.setPixelRatio(ratio());
  resize();

  return { THREE, renderer, scene, camera, resize, setRenderScale };
}
