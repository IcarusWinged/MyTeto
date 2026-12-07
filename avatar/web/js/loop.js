/** Fixed-cap render loop. `update(dt, t)` then `render()`. rAF already pauses when the window is hidden. */
export function startLoop({ fpsCap, update, render, onFrame }) {
  const minStep = 1000 / fpsCap;
  let last = performance.now(), t = 0;
  function tick(now) {
    requestAnimationFrame(tick);
    const step = now - last;
    if (step < minStep - 1) return;
    last = now;
    const dt = Math.min(step / 1000, 0.1);
    t += dt;
    update(dt, t);
    render();
    if (onFrame) onFrame(dt);
  }
  requestAnimationFrame(tick);
}
