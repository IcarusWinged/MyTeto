// Logical animation names (the same words the sprite characters use) -> avatar behaviour.
// Mirrors Character.aliases on the Python side: add a row here to add a new "animation".
export const STATES = {
  idle:       { emotion: 'neutral', gesture: null,     talking: false, eyesClosed: false },
  sleep:      { emotion: 'neutral', gesture: 'sleep',  talking: false, eyesClosed: true },
  blink:      { emotion: 'neutral', gesture: null,     talking: false },
  think:      { emotion: 'neutral', gesture: 'think',  talking: false },
  talk:       { talking: true },
  talk_smile: { emotion: 'joy',     talking: true },
  talk_angry: { emotion: 'angry',   talking: true },
  talk_sad:   { emotion: 'sorrow',  talking: true },
  happy:      { emotion: 'joy',     gesture: 'nod',    talking: false },
  wave:       { emotion: 'fun',     gesture: 'wave',   talking: false },
  sad:        { emotion: 'sorrow',  gesture: 'tilt',   talking: false },
  shock:      { emotion: 'surprised', gesture: 'bounce', talking: false },
  curse:      { emotion: 'angry',   gesture: 'shake',  talking: false },
  blush:      { emotion: 'fun',     gesture: 'tilt',   talking: false },
};
