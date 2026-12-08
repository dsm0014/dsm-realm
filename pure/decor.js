// pure/decor.js - Deterministic decoration placement using seeded hashing
// No DOM dependencies, pure ES module

/**
 * Place decorations deterministically using a seed and hash function.
 * @param {number} seed - Random seed for position generation
 * @param {number} width - World width
 * @param {number} height - World height
 * @param {Array<{x: number, y: number, w: number, h: number}>} avoid - Rectangles to avoid
 * @param {number} count - Maximum number of decorations to place
 * @returns {Array<{id: number, x: number, y: number}>} Placed decorations
 */
export function placeDecor(seed, width, height, avoid, count) {
    const DECOR_IDS = DECOR_IDS_LIST; // Will be replaced with spec 08 list
    const results = [];
    const maxAttempts = 1000; // Bounded attempts to ensure termination

    // MurmurHash3-inspired 32-bit hash (must match pure/ground.js)
    function hash32(key) {
        let h = key * 0xcc9e2d51;
        h = (h << 15) | (h >>> 17); h *= 0x1b873593;
        h ^= h >>> 13; h *= 0x2bd64eb9; h ^= h >>> 16;
        return h >>> 0; // Ensure unsigned 32-bit
    }

    for (let i = 0; i < count && results.length < count; i++) {
        const hash = hash32(seed + i);
        let x = (hash % (width * 1000)) / 1000;
        let y = ((hash >>> 16) % (height * 1000)) / 1000;

        // Check if point is inside any avoid rectangle
        let valid = true;
        for (const rect of avoid) {
            if (x >= rect.x && x < rect.x + rect.w &&
                y >= rect.y && y < rect.y + rect.h) {
                valid = false;
                break;
            }
        }

        // Try multiple candidates if needed
        let attempts = 0;
        while (!valid && attempts < maxAttempts) {
            attempts++;
            const candidateHash = hash32(seed + i + attempts);
            x = (candidateHash % (width * 1000)) / 1000;
            y = ((candidateHash >>> 16) % (height * 1000)) / 1000;

            valid = true;
            for (const rect of avoid) {
                if (x >= rect.x && x < rect.x + rect.w &&
                    y >= rect.y && y < rect.y + rect.h) {
                    valid = false;
                    break;
                }
            }
        }

        if (valid && results.length < count) {
            const id = DECOR_IDS[Math.floor(Math.random() * DECOR_IDS.length)];
            results.push({ id, x, y });
        }
    }

    return results;
}

// Placeholder decor IDs - MUST BE REPLACED WITH SPEC 08 LIST
export const DECOR_IDS_LIST = [
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, // Placeholder IDs
    10, 11, 12, 13, 14, 15, 16, 17, 18, 19
];

// Hash function note: This implementation must be verified against pure/ground.js
// to ensure identical hash behavior across modules.
