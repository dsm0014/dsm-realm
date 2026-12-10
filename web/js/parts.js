/* parts.js - DOM pieces of the details panel: step list item, PR link, recent-runs table.  */
import { Fmt } from './format.js';
export const Parts = (function () {
  'use strict';

  var txt = Fmt.txt, when = Fmt.when, stateOf = Fmt.stateOf, el = Fmt.el, STEP_STATES = Fmt.STEP_STATES;

  function stepItem(s) {
    s = s && typeof s === 'object' ? s : {};
    var st = stateOf(s), cls = STEP_STATES.indexOf(st) >= 0 ? st : 'unknown';
    return el('li', null, [
      el('span', { className: 'pill ' + cls, text: st || 'unknown' }),
      ' ' + txt(s.id) + (txt(s.title) === txt(s.id) ? '' : ' ' + txt(s.title)) + ' (tag ' + txt(s.tag) + ', worker ' + txt(s.worker) + ')'
    ]);
  }

  function prLink(url) {
    if (url === null || url === undefined || url === '') return 'none';
    var s = String(url);
    if (/^https?:\/\//i.test(s)) return el('a', { href: s, target: '_blank', rel: 'noopener noreferrer', text: 'PR' });
    return 'PR (link not shown: not http/https)';
  }

  function recentTable(rows) {
    var head = el('tr', null, ['When', 'Task', 'Status', 'Chat', 'Haiku', 'Secs', 'Dry', 'PR'].map(function (h) {
      return el('th', { scope: 'col', text: h });
    }));
    var body = rows.map(function (r) {
      r = r && typeof r === 'object' ? r : {};
      return el('tr', null, [
        el('td', { text: when(r.ts) }),
        el('td', { text: txt(r.task) }),
        el('td', { className: 'st-' + txt(r.status), text: txt(r.status) + (r.reason ? ' · ' + r.reason : '') }),
        el('td', { text: txt(r.chat_calls) }),
        el('td', { text: txt(r.haiku_calls) }),
        el('td', { text: txt(r.seconds) }),
        el('td', { text: r.dry_run === true ? 'yes' : r.dry_run === false ? 'no' : 'unknown' }),
        el('td', null, [prLink(r.pr_url)])
      ]);
    });
    return el('table', { className: 'runs' }, [el('thead', null, [head]), el('tbody', null, body)]);
  }


  // The List view (spec 14): a table of villages and a table of stations. onSelect(repo) is called from each village's button.
  function listTable(m, onSelect) {
    function th(h) { return el('th', { scope: 'col', text: h }); }
    var rows = m.villages.map(function (v) {
      return el('tr', null, [
        el('th', { scope: 'row' }, [el('button', { type: 'button', text: v.label || v.repo, 'aria-label': 'Select ' + (v.label || v.repo), onclick: function () { onSelect(v.repo); } })]),
        el('td', { text: v.state }), el('td', { text: v.task }), el('td', { text: v.steps }), el('td', { text: v.last }), el('td', { text: v.maintainer })
      ]);
    });
    var srows = m.stations.map(function (x) { return el('tr', null, [el('th', { scope: 'row', text: x.label }), el('td', { text: x.value })]); });
    return el('div', null, [
      el('h2', { text: 'Villages' }),
      el('table', { className: 'runs' }, [el('thead', null, [el('tr', null, ['Village', 'State', 'Task', 'Steps', 'Last run', 'Maintainer'].map(th))]), el('tbody', null, rows)]),
      el('p', { className: 'muted', text: 'The maintainer is read-only here. To suspend or resume it, run make maint-suspend or make maint-resume in dsm-shai.' }),
      el('h2', { text: 'Stations' }),
      el('table', { className: 'runs' }, [el('thead', null, [el('tr', null, ['Station', 'Value'].map(th))]), el('tbody', null, srows)])
    ]);
  }

  return { stepItem: stepItem, prLink: prLink, recentTable: recentTable, listTable: listTable };
})();
