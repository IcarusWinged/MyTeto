import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';

/** Load a .vrm (0.x or 1.0) unmodified and turn it to face +Z. */
export async function loadVrm(url) {
  const loader = new GLTFLoader();
  loader.register((parser) => new VRMLoaderPlugin(parser));
  const gltf = await loader.loadAsync(url);
  const vrm = gltf.userData.vrm;
  if (!vrm) throw new Error('file is not a VRM model');
  VRMUtils.rotateVRM0(vrm);                       // VRM 0.x faces -Z; no-op for VRM 1.0
  vrm.scene.traverse((o) => { o.frustumCulled = false; });
  return vrm;
}
