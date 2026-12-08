// pure/decor.js - Deterministic decoration placement
// Missing: hash function from pure/ground.js and spec 08 decor list

/**
 * Place decorations deterministically using a seed.
 * @param {number} seed - Randomness seed
 * @param {number} width - World width
 * @param {number} height - World height
 * @param {Array<{x: number, y: number, w: number, h: number}>} avoid - Rectangles to avoid
 * @param {number} count - Maximum decorations to place
 * @returns {Array<{id: string, x: number, y: number}>} Placed decorations
 */
export function placeDecor(seed, width, height, avoid, count) {
    // PLACEHOLDER: Hash function from pure/ground.js
    // Must be deterministic and match pure/ground.js
    const hash = (s, i) => {
        // TODO: Replace with actual hash function from pure/ground.js
        return (s * 1664525 + i + 1013904223) & 0xFFFFFFFF;
    };

    // PLACEHOLDER: Spec 08 decor list
    const decorList = [
        // TODO: Replace with actual decor list from spec 08
        { id: "tree", weight: 1 },
        { id: "rock", weight: 1 },
        // ... other decor types
    ];

    const result = [];
    const attemptsPerItem = 20;

    for (let i = 0; i < count && i < decorList.length; i++) {
        let placed = false;
        for (let attempt = 0; attempt < attemptsPerItem; attempt++) {
            const hashed = hash(seed, i * attemptsPerItem + attempt);
            const x = (hashed % width) | 0;
            const y = ((hashed / width) % height) | 0;

            // Check if point is outside all avoid rectangles
            let isValid = true;
            for (const rect of avoid) {
                if (x >= rect.x && x < rect.x + rect.w &&
                    y >= rect.y && y < rect.y + rect.h) {
                    isValid = false;
                    break;
                }
            }

            if (isValid) {
                result.push({
                    id: decorList[i % decorList.length].id,
                    x,
                    y
                });
                placed = true;
                break;
            }
        }
        if (!placed) break; // Skip if no valid position found
    }

    return result;
}
