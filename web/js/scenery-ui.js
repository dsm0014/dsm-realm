/* scenery-ui.js - the Scenery toggle (spec 08): ?scenery=0 turns ground and decoration off, ?scenery=1 on; without the parameter it is on
 * unless the reduced-motion preference is set (then off until the user turns it on). The header button flips it. Kept in memory only. */
import { art } from './art/core.js';

export const SceneryUI = (function () {
  'use strict';

  function initial(search, reduced) {
    var q = new URLSearchParams(search).get('scenery');
    return q === '0' ? false : q === '1' ? true : !reduced;
  }

  // btn: the header button; reducedFn: () => the reduced-motion preference; repaint: called after a change.
  function attach(btn, reducedFn, repaint) {
    var chosen = new URLSearchParams(window.location.search).get('scenery') !== null;
    function show() { btn.setAttribute('aria-pressed', art.scenery.on ? 'true' : 'false'); }
    art.scenery.on = initial(window.location.search, reducedFn());
    show();
    btn.addEventListener('click', function () { chosen = true; art.scenery.on = !art.scenery.on; show(); repaint(); });
    api.follow = function () {                   // the reduced-motion preference changed: follow it unless the user chose
      if (!chosen) { art.scenery.on = !reducedFn(); show(); repaint(); }
    };
  }

  var api = { initial: initial, attach: attach, follow: function () {} };
  return api;
})();
