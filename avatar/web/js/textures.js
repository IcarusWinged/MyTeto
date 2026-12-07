/** Shrink oversized textures in GPU/CPU memory only. The model file on disk is never touched. */
export function downscaleTextures(root, maxSize) {
  const done = new Map();   // original image -> resized canvas (textures often share images)
  let saved = 0;
  root.traverse((obj) => {
    const mats = Array.isArray(obj.material) ? obj.material : obj.material ? [obj.material] : [];
    for (const mat of mats) {
      for (const tex of Object.values(mat)) {
        if (!tex || !tex.isTexture || !tex.image) continue;
        const img = tex.image, w = img.width, h = img.height;
        if (!w || !h || Math.max(w, h) <= maxSize) continue;
        let canvas = done.get(img);
        if (!canvas) {
          const k = maxSize / Math.max(w, h);
          canvas = document.createElement('canvas');
          canvas.width = Math.max(1, Math.round(w * k));
          canvas.height = Math.max(1, Math.round(h * k));
          canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
          saved += w * h - canvas.width * canvas.height;
          done.set(img, canvas);
        }
        tex.image = canvas;
        tex.needsUpdate = true;
      }
    }
  });
  for (const img of done.keys()) if (img.close) img.close();
  return saved;   // pixels saved, for the debug overlay
}
