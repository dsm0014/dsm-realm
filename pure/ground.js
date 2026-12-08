/**
 * Returns a grass tile ID ('tile_grass_a', 'tile_grass_b', or 'tile_grass_c')
 * based on a seeded hash of the input seed, column, and row.
 * @param {string} seed - The seed string used for hashing.
 * @param {number} col - The column index.
 * @param {number} row - The row index.
 * @returns {'tile_grass_a'|'tile_grass_b'|'tile_grass_c'} The selected grass tile ID.
 */
function groundTile(seed, col, row) {
    let h = 0x811c9dc5;
    for (let i = 0; i < seed.length; i++) {
        const code = seed.charCodeAt(i);
        h = (h ^ code) >>> 0;
        h = Math.imul(h, 0x01000193) >>> 0;
    }
    const c = col | 0;
    const r = row | 0;
    for (let shift = 0; shift < 32; shift += 8) {
        h = (h ^ ((c >>> shift) & 0xff)) >>> 0;
        h = Math.imul(h, 0x01000193) >>> 0;
    }
    for (let shift = 0; shift < 32; shift += 8) {
        h = (h ^ ((r >>> shift) & 0xff)) >>> 0;
        h = Math.imul(h, 0x01000193) >>> 0;
    }
    return ['tile_grass_a', 'tile_grass_b', 'tile_grass_c'][h % 3];
}

/**
 * Returns a dirt tile ID ('tile_dirt_a' or 'tile_dirt_b')
 * based on a seeded hash of the input seed, column, and row.
 * @param {string} seed - The seed string used for hashing.
 * @param {number} col - The column index.
 * @param {number} row - The row index.
 * @returns {'tile_dirt_a'|'tile_dirt_b'} The selected dirt tile ID.
 */
function pathTile(seed, col, row) {
    let h = 0x811c9dc5;
    for (let i = 0; i < seed.length; i++) {
        const code = seed.charCodeAt(i);
        h = (h ^ code) >>> 0;
        h = Math.imul(h, 0x01000193) >>> 0;
    }
    const c = col | 0;
    const r = row | 0;
    for (let shift = 0; shift < 32; shift += 8) {
        h = (h ^ ((c >>> shift) & 0xff)) >>> 0;
        h = Math.imul(h, 0x01000193) >>> 0;
    }
    for (let shift = 0; shift < 32; shift += 8) {
        h = (h ^ ((r >>> shift) & 0xff)) >>> 0;
        h = Math.imul(h, 0x01000193) >>> 0;
    }
    return ['tile_dirt_a', 'tile_dirt_b'][h % 2];
}

export { groundTile, pathTile };
