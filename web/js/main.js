/* main.js - dsm-realm frontend entry point: start-up, data flow, painting, side panel and commands. The one module index.html loads.
 * ES modules, no build. Drawing lives in js/art/, demo data in demo.js, snapshot helpers in world.js.
 * Rule: nothing is animated unless the snapshot says it is running, and null/missing values are drawn as fog.
 */
import { Fmt } from './format.js';
import { Tips } from './tooltips.js';
import { atlas } from './atlas.js';
import { Layout } from './layout.js';
import { art } from './art/core.js';
import './art/villagers.js';
import './art/stations.js';
import './art/icons.js';
import './art/terrain.js';
import { Village } from './village.js';
import { Parts } from './parts.js';
import { Panel } from './panel.js';
import { ListView } from './listview.js';
import { Demo } from './demo.js';
import './scenarios.js';
import { Health } from './health.js';
import { Announce } from './announce.js';
import { Effects } from './effects.js';
import { PlanView } from './planview.js';
import { Net } from './net.js';
import { Input } from './input.js';
import { Heartbeat } from './heartbeat.js';
import * as World from './world.js';
import { CommandLog } from './commandlog.js';
import { createLoop } from './loop.js';
import { createMotion } from './motion.js';
import { Living } from './living.js';
import './art/living.js';

(function () {
  'use strict';

  var MAP_W = 1000, MAP_H = 700;          // logical map units; the canvas scales to the stage width
  var MILL = { x: 392, y: 300, w: 56, h: 44 };
  var GRANARY = { x: 552, y: 300, w: 56, h: 44 };
  var RIVER = { x0: 240, x1: 760, y: 372, h: 26 };

  var state = {
    world: null,          // last snapshot, or null before the first one
    selected: null,       // repo shown in the side panel
    openHamlet: null,     // repo of an expanded hamlet
    token: null,          // command token: kept in this variable only (no storage, no cookies)
    sessionKnown: false,  // GET /api/session answered
    commandsEnabled: false,
    conn: 'connecting',   // connecting | live | polling | disconnected | demo
    demo: false,
    runs: {},             // repo -> its past runs (array), 'error', or absent while loading
    plan: null,           // { repo, plan, at }: a dry-run plan shown ghosted on that repo's board (spec 10)
    replay: null,         // { repo, run_id, detail, t }: a past run shown instead of the live one (spec 11)
    view: 'map',          // map | list (the List view is the text equivalent, spec 14)
    notice: ''            // result of the last command request, shown in the panel
  };
  var taskPick = {};      // repo -> task chosen in the panel (kept across re-renders)
  var regions = [];      // hit regions from the last paint, in paint order (later = on top)
  var lastSig = '', changedAt = null;
  var animating = false, loop;
  var motion = createMotion(Input.reducedMotion(function (v) { motion.setPreference(v); }), function (v) { reduced = v; motionChanged(); });   // the preference, and the header "Motion" toggle over it (spec 09)
  var reduced = motion.reduced();
  var canvas, ctx, stage, tipEl, dpr = 1, scale = 1, still = false;

  function $(id) { return document.getElementById(id); }
  var txt = Fmt.txt, num = Fmt.num, shortName = Fmt.shortName, when = Fmt.when, el = Fmt.el;
  var villageTip = Tips.village;
  var drawVillage = Village.draw, fx = Effects.create();
  var halted = World.halted, statusWord = World.statusWord;
  function glob() { return World.glob(state.world); }
  function repos() { return World.repos(state); }
  function findRepo(name) { return World.findRepo(state, name); }
  function anyBusy() { return World.anyBusy(state); }
  function haikuLeft() { return World.haikuLeft(state.world); }

  /* ---------- layout ---------- */

  var layoutMap = Layout.layoutMap;

  // A transform for drawing one village-sized block at (ox, oy) with scale s. T.reg registers a
  // hit region in local units; sub-regions default to the block's click handler.
  function makeT(ox, oy, s, onClick) {
    return {
      ox: ox, oy: oy, s: s,
      reg: function (x, y, w, h, tip, click, focus) {
        regions.push({ x: ox + x * s, y: oy + y * s, w: w * s, h: h * s, tip: tip || '', click: click || onClick || null, focus: !!focus });
      }
    };
  }


  /* ---------- painting and hit-testing ---------- */

  function paint(t) {
    if (!ctx) return;
    if (reduced) t = 0;                              // reduced motion: working poses, no movement
    Input.view(ctx, dpr, scale);
    regions = [];
    art.background(ctx, MAP_W, MAP_H);
    if (!state.world) {
      art.text(ctx, 'Waiting for the realm...', MAP_W / 2, MAP_H / 2, 22, art.COL.muted, 'center');
      return;
    }
    var g = glob(), list = repos(), lay = layoutMap(list), isHalt = halted(g), animate = !isHalt;    
    var live = reduced ? [] : fx.active(t);          // event effects (spec 09)
    animating = !reduced && !still && (live.length > 0 || animate && list.some(function (r) { return r.running && typeof r.running === 'object'; }));
    var root = makeT(0, 0, 1, null);
    var mx = MILL.x + MILL.w / 2, my = MILL.y + MILL.h / 2, gx = GRANARY.x + GRANARY.w / 2;

    // roads first, so the villages sit on top of them
    safely(function () {                         // scenery must never hide the status picture
      if (!reduced && !still && !isHalt) art.drawAmbient(ctx, t, MAP_W, MAP_H);   // ambient decoration: behind everything, no region, no label (spec 23)
      lay.ring.forEach(function (v) {
        art.road(ctx, v.cx, v.cy, mx, my);
        art.road(ctx, v.cx, v.cy, gx, my);
      });
      if (lay.laneY !== null) {                  // hamlets share one lane with a single trunk to the mill and granary
        art.road(ctx, 40, lay.laneY, 960, lay.laneY);
        art.road(ctx, 500, lay.laneY, mx, my);
        art.road(ctx, 500, lay.laneY, gx, my);
      }
      var nowS = still ? state.world.ts : Living.nowOf(state.world, changedAt, Date.now());   // a mark only for a hand-off in the last 2 minutes
      Living.marks(Living.handoffs(state.world, nowS), lay.ring, { x: mx, y: my }).forEach(function (m) {
        var p = Living.point(m, isHalt ? 0 : t);
        art.drawLaneMark(ctx, p.x, p.y);
      });
    });

    // river: water level is VRAM used / total; fogged when either is unknown
    var gpu = g.gpu || {}, vUsed = num(gpu.vram_used_mb), vTotal = num(gpu.vram_total_mb);
    var level = vUsed !== null && vTotal !== null && vTotal > 0 ? Math.min(1, vUsed / vTotal) : null;
    var riverCaption = level === null ? 'GPU memory: unknown' : 'GPU memory ' + Math.round(level * 100) + '% (' + vUsed + ' of ' + vTotal + ' MB)';
    art.drawRiver(ctx, RIVER.x0, RIVER.x1, RIVER.y, RIVER.h, level, riverCaption);
    root.reg(RIVER.x0, RIVER.y, RIVER.x1 - RIVER.x0, RIVER.h,
      level === null ? 'River: VRAM level unknown' : 'River: VRAM ' + vUsed + ' of ' + vTotal + ' MB used', null, true);

    // mill (Ollama): millstones = local slot cap, lit while in use; the wheel turns only while in use
    var sl = g.local_slots || {}, inUse = num(sl.in_use), cap = num(sl.cap);
    art.drawMill(ctx, MILL.x, MILL.y, { inUse: inUse, cap: cap, angle: animate ? art.wheelAngle(t, inUse) : 0 });
    root.reg(MILL.x, MILL.y, MILL.w, MILL.h + 16, 'Mill (local model): ' +
      (inUse === null || cap === null ? 'slots unknown' : inUse + ' of ' + cap + ' millstones in use'), null, true);

    // granary (Haiku daily cap): filled fraction = 1 - used / cap
    var hk = g.haiku || {}, hUsed = num(hk.used_today), hCap = num(hk.daily_cap);
    var frac = hCap !== null && hCap > 0 && hUsed !== null ? Math.max(0, Math.min(1, 1 - hUsed / hCap)) : null;
    art.drawGranary(ctx, GRANARY.x, GRANARY.y, GRANARY.w, GRANARY.h, frac);
    root.reg(GRANARY.x, GRANARY.y, GRANARY.w, GRANARY.h + 4, 'Granary (Haiku daily cap): used ' +
      txt(hUsed) + ' of ' + txt(hCap) + (haikuLeft() === null ? '' : ', ' + haikuLeft() + ' left'), null, true);

    lay.ring.forEach(function (v) {
      var T = makeT(v.x, v.y, v.s, function () { select(v.rep.repo); });
      drawVillage(ctx, T, v.rep, t, isHalt, state.selected === v.rep.repo);
    });

    lay.hamlets.forEach(function (h) {
      var open = state.openHamlet === h.rep.repo;
      art.drawHouse(ctx, h.x, h.y, h.w, h.h, shortName(h.rep.repo), open);
      root.reg(h.x, h.y, h.w, h.h, 'Hamlet: ' + h.rep.repo + ' (click to open)', function () {
        state.openHamlet = open ? null : h.rep.repo;
        render();
      }, true);
    });

    if (isHalt) {
      var why = (g.paused === true ? ['paused'] : []).concat(Array.isArray(g.kill_switches) ? g.kill_switches : []);
      art.drawCurfew(ctx, MAP_W, MAP_H, why.join(', ') || 'kill switch');
      root.reg(0, 0, MAP_W, 40, 'Realm halted (' + why.join(', ') + '): villagers sit idle, nothing runs');
    }

    // an expanded hamlet opens as a larger village over a dimmed map
    var ov = state.openHamlet ? findRepo(state.openHamlet) : null;
    if (ov) {
      root.reg(0, 0, MAP_W, MAP_H, 'Click outside to close', function () { state.openHamlet = null; render(); });
      ctx.fillStyle = 'rgba(8,6,4,0.7)';
      ctx.fillRect(0, 0, MAP_W, MAP_H);
      var OT = makeT(380, 250, 1.2, function () { state.openHamlet = null; select(ov.repo); });
      drawVillage(ctx, OT, ov, t, isHalt, state.selected === ov.repo);
      art.text(ctx, 'Hamlet: ' + ov.repo + ' (click the village, or outside, to close)', 500, 232, 10, art.COL.ink, 'center', true);
    }
    safely(function () { Effects.draw(ctx, t, lay.ring, live, still); });
    Input.drawFocus(ctx);
  }

  // Run optional drawing; an exception there leaves the canvas state restored and the rest of the picture drawn.
  function safely(fn) {
    ctx.save();
    try { fn(); } catch (e) { if (window.console) console.error('realm: decoration failed', e); }
    ctx.restore();
  }

  // Size the canvas to the stage (devicePixelRatio aware), keeping the map's aspect ratio.
  function resize() {
    if (!stage) return;
    var w = Math.max(200, stage.clientWidth), h = Math.round(w * MAP_H / MAP_W);
    dpr = window.devicePixelRatio || 1;
    scale = w / MAP_W;
    canvas.style.width = w + 'px';
    canvas.style.height = h + 'px';
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    paint(still ? 0 : performance.now());
  }

  // Frame loop and 8 fps ambient clock (loop.js); idle when hidden, reduced, still or halted.
  function schedule() { loop.schedule(); }
  function motionChanged() {
    var b = $('btn-motion');
    if (b) { b.setAttribute('aria-pressed', reduced ? 'false' : 'true'); b.textContent = reduced ? 'Motion: off' : 'Motion: on'; }
    if (loop) render();                               // draw still frames, or start moving again
  }

  /* ---------- commands ---------- */

  function globalBlock() { return Health.block(state); }
  function repoBlock(rep) {
    return globalBlock() || (rep.allowed === false ? 'This repo is not in the allowlist, so commands are refused for it.' : '');
  }

  // Send one command. If question is given, the user must confirm it first; confirm:true is added only then.
  function send(body, question) {
    var why = globalBlock();
    if (!why && body.repo) {
      var rep = findRepo(body.repo);
      why = rep ? repoBlock(rep) : 'Unknown repo.';
    }
    if (why) { state.notice = why; render(); return; }
    if (question) {
      if (!window.confirm(question)) return;
      body.confirm = true;
    }
    state.notice = 'Sending ' + body.verb + '...';
    render();
    Net.postCommand(body, state.token)
      .then(function (res) {
        state.notice = res.status === 202
          ? 'Queued ' + body.verb + ' (id ' + txt(res.body.id) + '). The result appears in the command log.'
          : 'Refused (HTTP ' + res.status + '): ' + txt(res.body.error);
        render();
      })
      .catch(function (err) {
        state.notice = 'Request failed: ' + err.message;
        render();
      });
  }

  /* ---------- DOM rendering ---------- */

  function select(name) {
    state.selected = name;
    loadRuns(name);
    render();
  }

  /* ---------- history and replay (spec 11) ---------- */

  function hist() { return state.demo ? Demo.history : Net.history; }
  function loadRuns(repo) {
    hist().runs(repo).then(function (j) { state.runs[repo] = Array.isArray(j.runs) ? j.runs : 'error'; }, function () { state.runs[repo] = 'error'; }).then(render);
  }
  function openReplay(repo, run) {
    hist().detail(run.run_id).then(function (d) {
      state.replay = { repo: repo, run_id: run.run_id, detail: d, t: d.start };
      render();
    }, function (err) { state.notice = 'Replay failed: ' + err.message; render(); });
  }
  function togglePlan(repo) {
    var c = PlanView.latest(state.world, repo);
    state.plan = state.plan && state.plan.repo === repo || !c ? null : { repo: repo, plan: c.plan, at: Date.now() };
    if (state.plan) setTimeout(render, PlanView.TTL + 500);        // it ends after ten minutes even if nothing else changes
    render();
  }
  function closeReplay() { state.replay = null; render(); }
  function scrub(t, released) {
    if (!state.replay) return;
    state.replay.t = t;
    if (released) render(); else paint(still ? 0 : performance.now());
  }


  function renderChrome() {
    var g = glob(), conn = $('conn');
    conn.textContent = state.conn;
    conn.className = 'badge ' + state.conn;
    var old = state.demo ? '' : Health.age(state.world, Date.now() / 1000), hn = Health.notes(state.world);
    $('asof').textContent = (state.world && num(state.world.ts) !== null ? 'as of ' + when(state.world.ts) : '') + (old ? ' · ' + old : '');
    $('exec-badge').hidden = !Health.executorOffline(state.world);
    var rp = state.replay;
    $('replay-note').textContent = rp ? 'Replay, not live: ' + rp.repo + ', run ' + Fmt.clean(rp.run_id, 60) + ', at ' + when(rp.t) + '. The other villages are live.' : '';
    $('replay-note').hidden = !rp;
    $('health-note').textContent = state.problem || 'Unknown or fogged: ' + hn.join(' · ');
    $('health-note').hidden = !(state.problem || hn.length);

    var pauseBtn = $('btn-pause'), stopBtn = $('btn-stop'), gb = globalBlock();
    var paused = g.paused;
    var known = typeof paused === 'boolean';
    pauseBtn.textContent = paused === true ? 'Resume' : 'Pause';
    pauseBtn.disabled = !!gb || !known;
    pauseBtn.title = gb || (known ? '' : 'Pause state unknown');
    pauseBtn.onclick = function () { send({ verb: paused === true ? 'resume' : 'pause' }); };
    stopBtn.disabled = !!gb;
    stopBtn.title = gb;
    stopBtn.onclick = function () { send({ verb: 'stop' }); };

    $('auth').hidden = !(state.commandsEnabled && !state.demo && !state.token);
    $('btn-lock').hidden = !state.token;
    var note = state.demo ? 'Demo mode: the map is sample data and commands are off.' + (state.badScenario ? ' ' + state.badScenario : '')
      : !state.sessionKnown ? 'Checking the command session...'
      : !state.commandsEnabled ? 'Commands are disabled on this server, so the command buttons are off.'
      : state.token ? '' : 'Enter the command token to enable the command buttons.';
    $('cmd-note').textContent = note;
    $('cmd-note').hidden = !note;
  }

  function renderRoster() {
    var nav = $('roster');
    nav.textContent = '';
    repos().forEach(function (rep) {
      var on = state.selected === rep.repo;
      nav.appendChild(el('button', {
        type: 'button', className: 'chip' + (on ? ' on' : ''), title: villageTip(rep),
        'aria-pressed': on ? 'true' : 'false',
        onclick: function () { select(rep.repo); }
      }, [shortName(rep.repo) + ' · ' + statusWord(rep)]));
    });
  }

  function buildPanel(body, rep) {
    Panel.build(body, rep, { haiku: glob().haiku, left: haikuLeft(), taskPick: taskPick, block: repoBlock(rep), busy: anyBusy(), send: send, notice: state.notice,
      plan: { cmd: PlanView.latest(state.world, rep.repo), shown: !!state.plan && state.plan.repo === rep.repo, idle: rep.running === null, toggle: function () { togglePlan(rep.repo); } },
      history: { runs: state.runs[rep.repo], replay: state.replay, open: function (r) { openReplay(rep.repo, r); }, close: closeReplay, scrub: scrub } });
  }

  // Rebuilds the panel, keeping its scroll position and keyboard focus.
  function renderPanel() {
    var body = $('panel-body');
    var keepTop = body.scrollTop;
    var focusId = document.activeElement && body.contains(document.activeElement) ? document.activeElement.id : '';
    body.textContent = '';
    var rep = state.selected ? findRepo(state.selected) : null;
    if (!state.world) body.appendChild(el('p', { text: 'Waiting for the realm...' }));
    else if (!rep) body.appendChild(el('p', { className: 'muted', text: 'Select a village on the map or in the list above.' }));
    else buildPanel(body, rep);
    body.scrollTop = keepTop;
    if (focusId) { var f = $(focusId); if (f && !f.disabled) f.focus(); }
  }

  function renderLog() { CommandLog.render($('log'), state.world); }

  // Full repaint of the chrome, panel, roster and log, then one canvas paint.
  // Map or List view; also the canvas's text label and the page title, which follow the snapshot.
  var lvSig = '';
  function say(text) { $('announce').textContent = text; }          // the polite live region
  var ann = Announce.create(say, Date.now, setTimeout);
  function renderView() {
    var list = state.view === 'list', w = state.world, btn = $('btn-view');
    $('stage').hidden = list;
    $('listview').hidden = !list;
    btn.textContent = list ? 'Map view' : 'List view';
    btn.setAttribute('aria-pressed', list ? 'true' : 'false');
    canvas.setAttribute('aria-label', ListView.sentence(w));
    document.title = ListView.title(w);
    var m = w ? ListView.model(w) : null, sig = list ? JSON.stringify(m) : '';
    if (sig === lvSig) return;                       // unchanged: keep the table (and keyboard focus) as it is
    lvSig = sig;
    $('listview').textContent = '';
    if (m) $('listview').appendChild(Parts.listTable(m, select));
  }

  function render() {
    renderChrome();
    renderView();
    renderRoster();
    renderPanel();
    renderLog();
    paint(still ? 0 : performance.now());
    if (animating) schedule();
  }

  // Accepts a snapshot. Identical snapshots are ignored, so polling does not rebuild the page.
  function setWorld(w) {
    if (!w || typeof w !== 'object') return;
    var sig = JSON.stringify(w);
    if (sig === lastSig) return;
    lastSig = sig;
    changedAt = Date.now();
    state.problem = Health.versionProblem(w);       // an unknown snapshot version is not drawn
    if (state.problem) w = null;
    var prev = state.world;
    state.world = w;
    if (prev) ann.push(Announce.diff(prev, w));
    if (prev && !reduced && !still) fx.add(Effects.diff(prev, w), performance.now());
    if (state.selected && !findRepo(state.selected)) state.selected = null;
    if (state.openHamlet && !findRepo(state.openHamlet)) state.openHamlet = null;
    render();
  }

  /* ---------- data connections ---------- */

  function setConn(s) {
    state.conn = s;
    renderChrome();
  }

  // Network access (fetch, event stream, polling) is in net.js; it reports back through these hooks.
  var net = Net.create({
    setWorld: setWorld,
    setConn: setConn,
    session: function (known, enabled) { state.sessionKnown = known; state.commandsEnabled = enabled; render(); }
  });

  function startDemo() {
    state.demo = true;
    state.sessionKnown = true;
    state.commandsEnabled = false;
    setConn('demo');
    var d = Demo.fromQuery(window.location.search), q = d.q;
    state.badScenario = d.error;
    still = d.still;                                 // a named scenario is fixed: no stepping, still poses
    setWorld(d.world);
    if (q.get('zoom')) Input.zoomAt(+q.get('zoom'), +(q.get('zx') || 500), +(q.get('zy') || 150));   // ?zoom=2.5&zx=500&zy=150 (screenshots)
    if (q.get('fx')) fx.add([{ kind: 'sparkle', repo: 'demo/alpha', step: 's2' }, { kind: 'fail_puff', repo: 'demo/beta', step: null }, { kind: 'bell', repo: null, step: null }], 0);   // ?fx=1 shows one of each effect (screenshots)
    if (q.get('focus')) Input.showFocus();           // ?focus=1 shows the keyboard focus ring (screenshots)
    if (q.get('view') === 'list') state.view = 'list';   // ?view=list opens the List view (screenshots)
    if (q.get('select')) select(q.get('select'));
    if (q.get('plan') && PlanView.latest(state.world, q.get('plan'))) togglePlan(q.get('plan'));   // ?plan=demo/beta shows that repo's dry-run plan (screenshots)
    if (q.get('replay')) {                           // ?select=demo/alpha&replay=demo-hist-2&at=0.5 opens a replay at that fraction (screenshots)
      var f = +(q.get('at') || 0.5);
      Demo.history.detail(q.get('replay')).then(function (d) { state.replay = { repo: q.get('select') || 'demo/alpha', run_id: d.run_id, detail: d, t: d.start + f * (d.end - d.start) }; render(); });
    }   // ?select=NAME opens that village's panel (screenshots)
    if (!still) setInterval(function () { setWorld(Demo.step(state.world)); }, 3500);
  }

  /* ---------- start-up ---------- */

  function start() {
    atlas.load('assets/atlas.png', 'assets/atlas.json').then(render);
    atlas.load('assets/scenery.png', 'assets/scenery.json').then(render);  // scenery atlas (spec 08); draws fall back to procedural art until loaded
    canvas = $('map');
    ctx = canvas.getContext('2d');
    stage = $('stage');
    tipEl = $('tip');

    Input.attach(canvas, stage, tipEl, function () { return regions; }, function () { return scale; }, function () { paint(still ? 0 : performance.now()); },
      { escape: function () { state.selected = null; render(); }, announce: say });
    window.addEventListener('resize', resize);
    if (window.ResizeObserver) new ResizeObserver(function () { resize(); }).observe(stage);
    loop = createLoop({ doc: document, raf: function (f) { return window.requestAnimationFrame(f); }, caf: function (i) { window.cancelAnimationFrame(i); },
      every: function (f, ms) { return setInterval(f, ms); }, clear: function (i) { clearInterval(i); }, paint: paint,
      redraw: function () { paint(still ? 0 : performance.now()); if (animating) loop.schedule(); },
      reduced: function () { return reduced; }, still: function () { return still; }, halted: function () { return halted(glob()); }, animating: function () { return animating; } });
    loop.start();
    $('btn-motion').addEventListener('click', function () { motion.toggle(); });
    motionChanged();

    $('auth').addEventListener('submit', function (e) {
      e.preventDefault();
      var input = $('token-input'), v = input.value;
      input.value = '';
      if (v) { state.token = v; render(); }
    });
    $('btn-lock').addEventListener('click', function () { state.token = null; render(); });
    $('btn-view').addEventListener('click', function () { state.view = state.view === 'list' ? 'map' : 'list'; render(); });
    $('panel-toggle').addEventListener('click', function () {
      var collapsed = $('panel').classList.toggle('collapsed');
      this.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
    });

    if (new URLSearchParams(window.location.search).get('demo') === '1') {
      startDemo();
    } else {
      net.fetchSession();
      net.fetchWorld();
      net.connectEvents();
    }
    Heartbeat.start(document.getElementById('heartbeat'), function () { return changedAt; }, null, function () { return still; });
    resize();
    render();
  }

  window.__realm = { render: render, paint: paint, setWorld: setWorld, state: state, regions: function () { return regions; }, effects: function () { return fx.active(performance.now()).length; }, motion: motion, input: Input };
  start();
})();
