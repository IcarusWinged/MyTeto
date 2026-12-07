/** `?debug=1` shows an fps counter. Cheap enough to leave on while measuring. */
export function createStats(enabled) {
  const el = document.getElementById('debug');
  const stats = { fps: 0, textureSavedMpx: 0, frames: 0, since: performance.now() };
  if (enabled) el.hidden = false;
  stats.onFrame = () => {
    stats.frames++;
    const now = performance.now();
    if (now - stats.since >= 1000) {
      stats.fps = Math.round((stats.frames * 1000) / (now - stats.since));
      stats.frames = 0; stats.since = now;
      if (enabled) el.textContent = `${stats.fps} fps`;
    }
  };
  return stats;
}
