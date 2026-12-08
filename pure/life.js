// Ambient motion generator using deterministic FNV-1a hashing
export function ambientFrame(t, seed, kind) {
    // FNV-1a 32-bit hash helper
    const fnv1a = (str) => {
        let h = 0x811c9dc5;
        for (const c of str) h = (h ^ c.charCodeAt(0)) * 0x01000193 >>> 0;
        return h >>> 0;
    };

    // Modulo that always returns positive results
    const mod = (x, m) => ((x % m) + m) % m;

    // Handle non-finite time inputs
    if (!Number.isFinite(t)) return 0;

    // Base offset from seed
    const off = fnv1a(String(seed));

    // Breathe: 1-second cycle (0 or 1)
    if (kind === 'breathe') {
        const phase = mod(t + (off % 1000) / 1000, 1);
        return phase < 0.5 ? 1 : 0;
    }

    // Smoke: 1.5-second puffs (0-3)
    if (kind === 'smoke') {
        const phase = mod(t + (off % 6000) / 1000, 6);
        return Math.floor(phase / 1.5);
    }

    // Flicker: irregular 0.2-second segments
    if (kind === 'flicker') {
        const n = Math.floor(t / 0.2);
        const h2 = fnv1a(String(seed) + ':' + n);
        return (h2 >>> 16) & 1;
    }

    // Unknown kind: return 0
    return 0;
}
