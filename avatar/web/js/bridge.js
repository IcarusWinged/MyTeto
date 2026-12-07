import { STATES } from './states.js';

/** The only thing Python talks to: window.avatar. Every method is safe to call with junk. */
export function exposeBridge(parts) {
  const { vrm, expr, lipsync, gestures, look, springs, blink, stats, quality } = parts;
  const api = {
    setEmotion: (name, strength = 1) => expr.setEmotion(String(name), Number(strength)),
    setTalking: (on) => lipsync.setTalking(on),
    mouth: (vowel, strength = 0.8) => lipsync.pulse(String(vowel), Number(strength)),
    gesture: (name) => gestures.play(String(name)),
    lookAt: (nx, ny) => look.setPointer(nx, ny),
    play(name) {
      const s = STATES[String(name)];
      if (!s) return false;
      if ('emotion' in s) expr.setEmotion(s.emotion);
      if ('gesture' in s) gestures.play(s.gesture);
      if ('talking' in s) lipsync.setTalking(s.talking);
      blink.hold(!!s.eyesClosed);
      return true;
    },
    setSpringBones: (on) => springs.set(!!on),
    setQuality: (level) => quality.set(Number(level)),
    setQualityMode: (mode) => quality.setMode(mode),
    info: () => ({
      meta: vrm.meta ? { name: vrm.meta.name || vrm.meta.title || '', authors: vrm.meta.authors || [vrm.meta.author] } : null,
      expressions: expr.names,
      emotions: Object.keys(STATES),
      gestures: gestures.names(),
      fps: stats.fps,
      quality: quality.level,
      qualityMode: quality.mode,
      textureSavedMpx: stats.textureSavedMpx,
    }),
  };
  window.avatar = api;
  return api;
}
