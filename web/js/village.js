/* village.js - draws one village (spec 04, 05). Canvas only; no DOM, no shared state. Loaded after art.js, layout.js, tooltips.js. */
import { Fmt } from './format.js';
import { Tips } from './tooltips.js';
import { Layout } from './layout.js';
import { BoardLayout } from './board-layout.js';
import { Metrics } from './metrics.js';
import { art } from './art/core.js';
import { PlanView } from './planview.js';
import { Living } from './living.js';
import { Maint } from './maint.js';
export const Village = (function () {
  'use strict';

  var txt = Fmt.txt, shortName = Fmt.shortName, stateOf = Fmt.stateOf, L = Metrics.L;
  var VW = Layout.VW, VH = Layout.VH;
  var villageTip = Tips.village, stepTip = Tips.step, boardTip = Tips.board, maintainerTip = Tips.maintainer, recentTip = Tips.recent;
  function boardGraph(steps) { return BoardLayout.boardGraph(steps, stateOf); }

  function drawVillage(c, T, rep, t, isHalted, isSelected) {
    var run = rep.running, mt = rep.maintainer || {};
    var animate = !isHalted;
    var at = animate ? t : 0;                   // 0 = still pose
    var known = function (l) { return Array.isArray(l.steps) && l.steps.some(function (s) { return s && (s.worker === 'chat' || s.worker === 'haiku'); }); };
    var tale = run === null && !isHalted && rep.last && rep.last.did_work && known(rep.last) ? rep.last : null;   // idle: the last task's work carries on; with no known worker nobody could carry it, so the villagers rest
    var carry = function (st) { return !!tale && st === 'passed'; };
    var src = run ? run.steps : tale ? tale.steps : null;
    var steps = Array.isArray(src) ? src.filter(function (s) { return s && typeof s === 'object'; }) : [];

    c.save();
    c.translate(T.ox, T.oy);
    c.scale(T.s, T.s);
    if (isSelected) art.drawSelectRing(c, VW / 2, VH + 12);
    art.ground(c, 0, 0, VW, VH, isSelected, rep.repo, rep.allowed === false);
    T.reg(0, 0, VW, VH, villageTip(rep), null, true);

    if (rep.allowed === false) {
      art.drawGate(c, VW, VH);
      T.reg(62, 28, 76, 96, 'Gate and portcullis: this repository is not in the allowlist, so it is closed and commands for it are refused');
      T.reg(40, 100, 24, 26, 'Guard: stands at the closed gate, this repository is refused');
      T.reg(136, 100, 24, 26, 'Guard: stands at the closed gate, this repository is refused');
    } else {
      // quest board (top left)
      var ghost = run === null && rep.ghost ? rep.ghost : null;                 // a dry-run plan shown on an idle board (spec 10)
      var title = ghost ? String(ghost.task || 'plan') : run === undefined ? null : tale ? String(tale.task || 'last task') : run === null ? 'no quest' : (run.task === null || run.task === undefined ? null : String(run.task));
      var graph = ghost ? boardGraph(PlanView.steps(ghost)) : run || tale ? boardGraph(steps) : { nodes: [], edges: [], more: 0 };
      art.drawBoard(c, L.board.x, L.board.y, L.board.w, L.board.h, { title: title, idle: run === null && !tale, ghost: !!ghost, nodes: graph.nodes, edges: graph.edges, more: graph.more, animate: animate, t: at });
      T.reg(L.board.x, L.board.y, L.board.w, L.board.h, ghost ? 'Quest board: a dry-run plan only, nothing has run' :
        tale ? 'Idle: last task ' + String(tale.task || '?') + ' (' + String(tale.status) + ')' : boardTip(run));
      graph.nodes.forEach(function (n) { T.reg(n.x - 3, n.y - 3, 6, 6, ghost ? Tips.planStep(ghost.steps[n.src]) : stepTip(steps[n.src])); });   // one tip per note, on top of the board's

      // tavern: idle villagers rest here when no quest runs, and sit when the realm is halted
      if ((run === null && !tale) || isHalted) {
        art.drawProps(c, L.props.x, L.props.y, L.props.w, L.props.h);
        art.drawTavern(c, L.tavern.x, L.tavern.y, L.tavern.w, L.tavern.h, at);
        var pose = animate ? 'stand' : 'sit';
        L.resters.forEach(function (r) { art.drawVillager(c, 'idle', r.x, r.y, 0, pose); });
        T.reg(L.tavern.x, L.tavern.y, L.tavern.w, L.tavern.h, isHalted ? 'Realm halted: villagers sit idle' : 'Idle: villagers rest at the tavern');
      } else if (run === undefined) {
        art.fog(c, L.tavern.x, L.tavern.y, L.tavern.w, L.tavern.h, '?');
        T.reg(L.tavern.x, L.tavern.y, L.tavern.w, L.tavern.h, 'Run state unknown');
      }

      // town crier with bell: maintainer mode on the banner, last status as its colour
      var pass = Maint.of(rep), ringing = pass === true;
      art.drawBanner(c, L.banner.x, L.banner.y, L.banner.w, L.banner.h, mt.mode ? String(mt.mode) : '?',
        mt.last_status ? art.statusColor(mt.last_status) : art.COL.unknown, mt.last_status);
      if (isHalted) {
        art.drawGateOpen(c, L.gateOpen.x, L.gateOpen.y);
        T.reg(L.gateOpen.x - 10, L.gateOpen.y - 26, 20, 26, 'Open gate: the realm is halted, so no new work starts');
      }
      art.drawEmblem(c, L.emblem.x, L.emblem.y, mt.mode);
      art.drawVillager(c, 'crier', L.crier.x, L.crier.y, at, ringing && animate ? 'bell' : 'stand');   // rings only while a pass runs: Maint.of (spec 05)
      T.reg(L.crier.x - 6, L.crier.y - 22, 14, 22, 'Town crier: ' + (pass === true ? 'ringing, a maintainer pass is running now' : pass === false ? 'quiet, no maintainer pass is running' : 'maintainer pass state unknown'));
      T.reg(L.banner.x, L.banner.y, L.banner.w, 62 - L.banner.y, maintainerTip(mt) + (pass === true ? ' · a pass is running now, the crier rings' : ''));

      // fields: one per chat step; state drives soil, crop and farmer
      if (run === undefined) {
        art.fog(c, 8, 64, 180, 46, '?');
      } else {
        var fields = steps.filter(function (s) { return s.worker !== 'haiku'; });
        var shown = fields.length > 12 ? 11 : fields.length;
        for (var i = 0; i < shown; i++) {
          var s = fields[i], fb = L.field(i), fx = fb.x, fy = fb.y;
          var fs = s.worker === 'chat' ? stateOf(s) : null;   // unknown worker: fog
          art.drawField(c, fx, fy, fb.w, fb.h, fs, { animate: animate && (fs === 'running' || carry(fs)), t: at, working: carry(fs) });
          T.reg(fx, fy, fb.w, fb.h, stepTip(s));
        }
        if (fields.length > 12) {
          art.text(c, '+' + (fields.length - 11), 171, 100, 8, art.COL.ink, 'center', true);
        }
      }

      // haiku steps: cooks at cookpots, and fishermen at ponds for research/search steps
      if (run !== undefined) {
        var pots = steps.filter(function (s) { return s.worker === 'haiku'; });
        if (pots.length > 3) art.text(c, '+' + (pots.length - 3), 104, 126, 7, art.COL.ink, 'center', true);
        pots.slice(0, 3).forEach(function (s, i) {
          var pb = L.pot(i), px = pb.x - 6, ps = stateOf(s);
          art.drawCookpot(c, pb.x, pb.y, ps, { animate: animate && (ps === 'running' || carry(ps)), t: at, working: carry(ps) });
          T.reg(px, 116, 32, 20, stepTip(s));
        });
        var ponds = pots.filter(function (s) { return /research|search/i.test(String(s.title || '')); });
        ponds.slice(0, 2).forEach(function (s, k) {
          var pd = L.pond(k), kx = pd.x, kstate = stateOf(s);
          art.drawPond(c, kx, pd.y, pd.w, pd.h, kstate, { animate: animate && (kstate === 'running' || carry(kstate)), t: at });
          T.reg(kx, 116, pd.w, 20, stepTip(s));
        });
      }

      // recent runs as scrolls (sealed when a PR exists)
      var recent = rep.recent;
      if (recent === undefined || recent === null) {
        art.fog(c, 6, 139, 40, 10, '?');
        T.reg(6, 139, 40, 10, 'Recent runs unknown');
      } else if (!Array.isArray(recent) || recent.length === 0) {
        art.text(c, 'no runs yet', 6, 144, 7, art.COL.muted, 'left');
      } else {
        recent.slice(-12).forEach(function (r, i) {
          var sb = L.scroll(i), x = sb.x, st = r && typeof r.status === 'string' ? r.status : null;
          art.drawScroll(c, x, sb.y, st, !!(r && r.pr_url));
          T.reg(x, sb.y, 9, 11, recentTip(r));
        });
      }
      var pc = Living.parcel(rep);                                              // a parcel only while the newest pull request is open (spec 23)
      if (pc) {
        art.drawParcel(c, L.parcel.x, L.parcel.y, L.parcel.w, L.parcel.h);
        T.reg(L.parcel.x, L.parcel.y, L.parcel.w, L.parcel.h, Tips.parcel(pc), function () { if (typeof window !== 'undefined') window.open(pc.url, '_blank', 'noopener,noreferrer'); }, true);
      }
    }

    var label = shortName(rep.repo) + (rep.allowed === true ? '' : rep.allowed === false ? ' (closed)' : ' ?');
    art.text(c, art.clip(label, 24), 6, 8, 9, art.COL.ink, 'left', true);
    c.restore();
  }


  return { draw: drawVillage };
})();
