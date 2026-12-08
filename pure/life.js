// Pure, deterministic ambient motion schedule. The output depends only on the
// arguments: no randomness, clock, DOM, or global state.

function fnv1a(str) {
  let h = 0x811c9dc5;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

export function ambientFrame(t, seed, kind) {
  if (kind === 'breathe') {
    const phase = ((t % 1) + 1) % 1;
    return phase < 0.5 ? 0 : 1;
  }
  if (kind === 'smoke') {
    const offset = (fnv1a(seed) % 1500) / 1000;
    const phase = (((t - offset) % 1.5) + 1.5) % 1.5;
    return Math.min(3, Math.floor(phase / 0.375));
  }
  if (kind === 'flicker') {
    const n = Math.floor(t * 4);
    return (fnv1a(seed + ':' + n) >>> 13) & 1;
  }
  return 0;
}
