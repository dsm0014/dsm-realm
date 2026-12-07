/* village.js - draws one village (spec 04, 05). Canvas only; no DOM, no shared state. Loaded after art.js, layout.js, tooltips.js. */
var Village = (function () {
  'use strict';

  var txt = Fmt.txt, shortName = Fmt.shortName, stateOf = Fmt.stateOf;
  var VW = Layout.VW, VH = Layout.VH;
  var villageTip = Tips.village, stepTip = Tips.step, boardTip = Tips.board, maintainerTip = Tips.maintainer, recentTip = Tips.recent;
  function boardGraph(steps) { return Layout.boardGraph(steps, stateOf); }

  function drawVillage(c, T, rep, t, isHalted, isSelected) {
    var run = rep.running, mt = rep.maintainer || {};
    var animate = !isHalted;
    var at = animate ? t : 0;                   // 0 = still pose
    var steps = run && Array.isArray(run.steps) ? run.steps.filter(function (s) { return s && typeof s === 'object'; }) : [];

    c.save();
    c.translate(T.ox, T.oy);
    c.scale(T.s, T.s);
    if (isSelected) art.drawSelectRing(c, VW / 2, VH + 12);
    art.ground(c, 0, 0, VW, VH, isSelected);
    T.reg(0, 0, VW, VH, villageTip(rep), null, true);

    if (rep.allowed === false) {
      art.drawGate(c, VW, VH);
    } else {
      // quest board (top left)
      var ghost = run === null && rep.ghost ? rep.ghost : null;                 // a dry-run plan shown on an idle board (spec 10)
      var title = ghost ? String(ghost.task || 'plan') : run === undefined ? null : run === null ? 'no quest' : (run.task === null || run.task === undefined ? null : String(run.task));
      var graph = ghost ? boardGraph(PlanView.steps(ghost)) : run ? boardGraph(steps) : { nodes: [], edges: [], more: 0 };
      art.drawBoard(c, 6, 16, 80, 42, { title: title, idle: run === null, ghost: !!ghost, nodes: graph.nodes, edges: graph.edges, more: graph.more, animate: animate, t: at });
      T.reg(6, 16, 80, 42, ghost ? 'Quest board: a dry-run plan only, nothing has run' : boardTip(run));
      graph.nodes.forEach(function (n) { T.reg(n.x - 3, n.y - 3, 6, 6, ghost ? Tips.planStep(ghost.steps[n.src]) : stepTip(steps[n.src])); });   // one tip per note, on top of the board's

      // tavern: idle villagers rest here when no quest runs, and sit when the realm is halted
      if (run === null || isHalted) {
        art.drawProps(c, 6, 66, 188, 78);
        art.drawTavern(c, 92, 16, 58, 40);
        var pose = animate ? 'stand' : 'sit';
        art.drawVillager(c, 'idle', 104, 62, 0, pose);
        art.drawVillager(c, 'idle', 136, 62, 0, pose);
        T.reg(92, 16, 58, 40, isHalted ? 'Realm halted: villagers sit idle' : 'Idle: villagers rest at the tavern');
      } else if (run === undefined) {
        art.fog(c, 92, 16, 58, 40, '?');
        T.reg(92, 16, 58, 40, 'Run state unknown');
      }

      // town crier with bell: maintainer mode on the banner, last status as its colour
      art.drawBanner(c, 150, 15, 46, 8, mt.mode ? String(mt.mode) : '?',
        mt.last_status ? art.statusColor(mt.last_status) : art.COL.unknown, mt.last_status);
      if (isHalted) art.drawGateOpen(c, 178, 146);
      art.drawEmblem(c, 158, 62, mt.mode);
      art.drawVillager(c, 'crier', 178, 62, 0, 'bell');
      T.reg(150, 15, 46, 62, maintainerTip(mt));

      // fields: one per chat step; state drives soil, crop and farmer
      if (run === undefined) {
        art.fog(c, 8, 64, 180, 46, '?');
      } else {
        var fields = steps.filter(function (s) { return s.worker !== 'haiku'; });
        var shown = fields.length > 12 ? 11 : fields.length;
        for (var i = 0; i < shown; i++) {
          var s = fields[i], fx = 8 + (i % 6) * 30, fy = i < 6 ? 64 : 90;
          var fs = s.worker === 'chat' ? stateOf(s) : null;   // unknown worker: fog
          art.drawField(c, fx, fy, 26, 20, fs, { animate: animate && fs === 'running', t: at });
          T.reg(fx, fy, 26, 20, stepTip(s));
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
          var px = 6 + i * 34, ps = stateOf(s);
          art.drawCookpot(c, px + 6, 134, ps, { animate: animate && ps === 'running', t: at });
          T.reg(px, 116, 32, 20, stepTip(s));
        });
        var ponds = pots.filter(function (s) { return /research|search/i.test(String(s.title || '')); });
        ponds.slice(0, 2).forEach(function (s, k) {
          var kx = 110 + k * 40, kstate = stateOf(s);
          art.drawPond(c, kx, 118, 38, 16, kstate, { animate: animate && kstate === 'running', t: at });
          T.reg(kx, 116, 38, 20, stepTip(s));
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
          var x = 6 + i * 12, st = r && typeof r.status === 'string' ? r.status : null;
          art.drawScroll(c, x, 139, st, !!(r && r.pr_url));
          T.reg(x, 139, 9, 11, recentTip(r));
        });
      }
    }

    var label = shortName(rep.repo) + (rep.allowed === true ? '' : rep.allowed === false ? ' (closed)' : ' ?');
    art.text(c, art.clip(label, 24), 6, 8, 9, art.COL.ink, 'left', true);
    c.restore();
  }


  return { draw: drawVillage };
})();
