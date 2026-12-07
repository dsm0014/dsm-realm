/* metrics.js - the sizes the sprites are drawn at, in one table (spec 07). Heights are in map units, drawn bottom-centre anchored from
 * the sprite's atlas cell; boxes are { w, h }. No draw function carries a bare sprite size: it names one of these. Loaded before art.js. */
var Metrics = (function () {
  'use strict';

  var H = {
    villager: 22,          // the cell that holds the tallest figure (the guard's spear); the others stand shorter in it
    cookpot: 26, fish: 6,
    note: 8, runGlow: 7,   // a step's note on the quest board, and the glow under a running one
    millWheel: 62, millLamps: 10,
    gate: 84, gateOpen: 26, bell: 32,
    banner: 22, emblem: 14,
    selectRing: 24, gauge: 28,
    scarecrow: 26, sheaf: 12, wateringCan: 10,
    questionMax: 20,       // the question mark on a fog panel is as tall as the panel up to this
    sparkle: 16, bellWaves: 22,
    board: null            // the idle notice board is as tall as the board's box (art.drawBoard passes h)
  };

  var BOX = {
    scroll: { w: 12, h: 11 }, seal: { w: 7, h: 6 },       // a recent-run scroll, and the wax seal on it
    houseSprite: { w: 26 }                                 // the hamlet house sprite's width (its height is the hamlet's)
  };

  return { H: H, BOX: BOX };
})();
