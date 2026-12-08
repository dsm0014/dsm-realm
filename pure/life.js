// Constants
const FNV_PRIME = 0x01000193;
const FNV_OFFSET = 0x811c9dc5;
const BREATHE_CYCLE = 1.0;
const SMOKE_CYCLE = 1.5;
const SMOKE_STEPS = 4;

// Hashing
function fnv1aHash(seed) {
    let h = FNV_OFFSET;
    for (let i = 0; i < seed.length; i++) {
        const c = seed.charCodeAt(i);
        h = Math.imul(h ^ c, FNV_PRIME);
    }
    return h >>> 0;
}

// Ambient motion engine
/**
 * @param {number} t - Time in seconds
 * @param {string} seed - Seed string for deterministic behavior
 * @param {string} kind - Type of ambient motion ('breathe', 'smoke', 'flicker')
 * @returns {number} - Motion value based on time and seed
 */
export function ambientFrame(t, seed, kind) {
    const hash = fnv1aHash(seed);
    const phase = hash >>> 0;

    switch (kind) {
        case 'breathe': {
            const cyclePhase = (t % BREATHE_CYCLE) / BREATHE_CYCLE;
            const offset = phase / 0x100000000;
            return (cyclePhase + offset) < 0.5 ? 1 : 0;
        }
        case 'smoke': {
            const cyclePhase = (t % SMOKE_CYCLE) / SMOKE_CYCLE;
            const offset = phase / 0x100000000 * SMOKE_CYCLE;
            const puffPhase = (cyclePhase + offset) % 1.0;
            const stepSize = 1.0 / SMOKE_STEPS;
            const step = Math.floor(puffPhase / stepSize);
            const localPhase = puffPhase % stepSize;
            return Math.floor(localPhase * SMOKE_STEPS);
        }
        case 'flicker': {
            const segmentLength = (phase % 0x10000) / 0x10000 * 0.8 + 0.2;
            const segmentIndex = Math.floor(t / segmentLength);
            const segmentHash = (phase + segmentIndex) >>> 0;
            const segmentPhase = (t % segmentLength) / segmentLength;
            const onValue = (segmentHash % 2) === 0 ? 1 : 0;
            return segmentPhase < 0.5 ? onValue : 0;
        }
        default:
            return 0;
    }
}
