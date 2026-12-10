/* commandlog.js - the command log list under the map (the last eight commands of the snapshot). */
import { Fmt } from './format.js';
export const CommandLog = (function () {
  'use strict';

  var txt = Fmt.txt, el = Fmt.el;
  function render(ol, world) {
    ol.textContent = '';
    var list = world && world.commands && Array.isArray(world.commands.recent) ? world.commands.recent : null;
    if (!list) { ol.appendChild(el('li', { text: 'Command log unknown.' })); return; }
    if (!list.length) { ol.appendChild(el('li', { text: 'No commands yet.' })); return; }
    list.slice(-8).forEach(function (c) {
      c = c && typeof c === 'object' ? c : {};
      ol.appendChild(el('li', {
        className: 'st-' + txt(c.state),
        text: txt(c.state) + ' · ' + txt(c.verb) + ' ' + txt(c.repo) + (c.task ? ' · ' + c.task : '') + (c.message ? ' — ' + c.message : '')
      }));
    });
  }
  return { render: render };
})();
