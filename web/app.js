/* app.js - dsm-realm frontend: data flow, map layout and hit-testing, side panel and commands.
 * Plain browser script (no modules, no build). Drawing lives in art.js, demo data in demo.js.
 * Rule: nothing is animated unless the snapshot says it is running, and null/missing values are drawn as fog.
 */
(function () {
  'use strict';

  var MAP_W = 1000, MAP_H = 700;          // logical map units; the canvas scales to the stage width
  var VW = Layout.VW, VH = Layout.VH;      // one village, in map units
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
    view: 'map',          // map | list (the List view is the text equivalent, spec 14)
    notice: ''            // result of the last command request, shown in the panel
  };
  var taskPick = {};      // repo -> task chosen in the panel (kept across re-renders)
  var regions = [];      // hit regions from the last paint, in paint order (later = on top)
  var lastSig = '';
  var rafId = null, animating = false;
  var reduced = Input.reducedMotion(function (v) { reduced = v; schedule(); });   // the reduced-motion preference
  var canvas, ctx, stage, tipEl, dpr = 1, scale = 1, still = false;

  function $(id) { return document.getElementById(id); }
  var txt = Fmt.txt, num = Fmt.num, shortName = Fmt.shortName, when = Fmt.when, stateOf = Fmt.stateOf, el = Fmt.el, STEP_STATES = Fmt.STEP_STATES;
  var villageTip = Tips.village, stepTip = Tips.step, boardTip = Tips.board, maintainerTip = Tips.maintainer, recentTip = Tips.recent;
  var stepItem = Parts.stepItem, prLink = Parts.prLink, recentTable = Parts.recentTable, drawVillage = Village.draw;
  function halted(g) { return !!g && (g.paused === true || (Array.isArray(g.kill_switches) && g.kill_switches.length > 0)); }
  function glob() { return (state.world && state.world.global) || {}; }
  function repos() {
    return state.world && Array.isArray(state.world.repos)
      ? state.world.repos.filter(function (r) { return r && typeof r.repo === 'string'; })
      : [];
  }
  function findRepo(name) {
    var list = repos();
    for (var i = 0; i < list.length; i++) if (list[i].repo === name) return list[i];
    return null;
  }
  // running: null = idle, an object = running, undefined = unknown (treated as busy, to be safe).
  function anyBusy() { return repos().some(function (r) { return r.running !== null; }); }
  function haikuLeft() {
    var h = glob().haiku || {}, used = num(h.used_today), cap = num(h.daily_cap);
    return used === null || cap === null ? null : Math.max(0, cap - used);
  }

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

  function boardGraph(steps) { return Layout.boardGraph(steps, stateOf); }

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
    var g = glob(), list = repos(), lay = layoutMap(list), isHalt = halted(g), animate = !isHalt;       // animate = working poses (a halted village sits); motion is separate
    animating = animate && !reduced && !still && list.some(function (r) { return r.running && typeof r.running === 'object'; });   // spec 20: frames only while something moves
    var root = makeT(0, 0, 1, null);
    var mx = MILL.x + MILL.w / 2, my = MILL.y + MILL.h / 2, gx = GRANARY.x + GRANARY.w / 2;

    // roads first, so the villages sit on top of them
    lay.ring.forEach(function (v) {
      art.road(ctx, v.cx, v.cy, mx, my);
      art.road(ctx, v.cx, v.cy, gx, my);
    });
    if (lay.laneY !== null) {                    // hamlets share one lane with a single trunk to the mill and granary
      art.road(ctx, 40, lay.laneY, 960, lay.laneY);
      art.road(ctx, 500, lay.laneY, mx, my);
      art.road(ctx, 500, lay.laneY, gx, my);
    }

    // river: water level is VRAM used / total; fogged when either is unknown
    var gpu = g.gpu || {}, vUsed = num(gpu.vram_used_mb), vTotal = num(gpu.vram_total_mb);
    var level = vUsed !== null && vTotal !== null && vTotal > 0 ? Math.min(1, vUsed / vTotal) : null;
    art.drawRiver(ctx, RIVER.x0, RIVER.x1, RIVER.y, RIVER.h, level);
    root.reg(RIVER.x0, RIVER.y, RIVER.x1 - RIVER.x0, RIVER.h,
      level === null ? 'River: VRAM level unknown' : 'River: VRAM ' + vUsed + ' of ' + vTotal + ' MB used', null, true);

    // mill (Ollama): millstones = local slot cap, lit while in use; the wheel turns only while in use
    var sl = g.local_slots || {}, inUse = num(sl.in_use), cap = num(sl.cap);
    art.drawMill(ctx, MILL.x, MILL.y, { inUse: inUse, cap: cap, angle: animate && inUse > 0 ? t / 600 : 0 });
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
    Input.drawFocus(ctx);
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

  // Animation loop: runs only while the tab is visible.
  function frame(t) {
    rafId = null;
    if (document.hidden) return;
    paint(still ? 0 : t);
    if (animating) schedule();
  }
  function schedule() {
    if (rafId === null && !document.hidden) rafId = requestAnimationFrame(frame);
  }

  /* ---------- commands ---------- */

  function globalBlock() {
    if (state.demo) return 'Demo mode: commands are off.';
    if (Health.executorOffline(state.world)) return 'The executor is offline, so commands would not run.';
    if (!state.sessionKnown) return 'Command session status unknown.';
    if (!state.commandsEnabled) return 'Commands are disabled on this server.';
    if (!state.token) return 'Enter the command token first.';
    return '';
  }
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
    render();
  }

  function statusWord(rep) {
    if (rep.allowed === false) return 'refused';
    if (rep.running === undefined) return 'unknown';
    return rep.running === null ? 'idle' : 'running';
  }

  function renderChrome() {
    var g = glob(), conn = $('conn');
    conn.textContent = state.conn;
    conn.className = 'badge ' + state.conn;
    var old = state.demo ? '' : Health.age(state.world, Date.now() / 1000), hn = Health.notes(state.world);
    $('asof').textContent = (state.world && num(state.world.ts) !== null ? 'as of ' + when(state.world.ts) : '') + (old ? ' · ' + old : '');
    $('exec-badge').hidden = !Health.executorOffline(state.world);
    $('health-note').textContent = 'Unknown or fogged: ' + hn.join(' · ');
    $('health-note').hidden = !hn.length;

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
    var run = rep.running, mt = rep.maintainer || {}, h = glob().haiku || {}, tasks = Array.isArray(rep.tasks) ? rep.tasks : [];
    var left = haikuLeft();
    body.appendChild(el('h2', { text: rep.repo }));
    body.appendChild(el('p', { className: 'meta', text:
      'Allowed: ' + (rep.allowed === true ? 'yes' : rep.allowed === false ? 'no (refused)' : 'unknown') +
      ' · maintainer mode: ' + txt(mt.mode) + ' · ' + (mt.suspended === true ? 'suspended' : mt.suspended === false ? 'running' : 'suspended or running: unknown') +
      ' · last: ' + txt(mt.last_status) + ' at ' + when(mt.last_ts) }));
    body.appendChild(el('p', { className: 'muted', text: 'To suspend or resume the maintainer, run make maint-suspend or make maint-resume in dsm-shai.' }));
    body.appendChild(el('p', { className: 'meta', text:
      'Haiku today: ' + txt(h.used_today) + ' used of ' + txt(h.daily_cap) + ' · left: ' + (left === null ? 'unknown' : left) }));

    body.appendChild(el('h3', { text: 'Running' }));
    if (run === undefined) {
      body.appendChild(el('p', { className: 'muted', text: 'Unknown: the run state is not in the snapshot.' }));
    } else if (run === null) {
      body.appendChild(el('p', { className: 'muted', text: 'Idle: no run in progress.' }));
    } else {
      body.appendChild(el('p', { text: 'Task: ' + txt(run.task) + ' · run ' + txt(run.run_id) + ' · started ' + when(run.started_ts) }));
      var steps = Array.isArray(run.steps) ? run.steps : [];
      body.appendChild(steps.length
        ? el('ol', { className: 'steps' }, steps.map(stepItem))
        : el('p', { className: 'muted', text: 'No steps listed.' }));
    }

    body.appendChild(el('h3', { text: 'Actions' }));
    var sel = el('select', { id: 'task-select', 'aria-label': 'Task for ' + rep.repo, onchange: function () { taskPick[rep.repo] = this.value; } });
    if (tasks.length) {
      var pick = taskPick[rep.repo];
      tasks.forEach(function (t) {
        var o = el('option', { value: txt(t.name), text: txt(t.name) + ' (' + txt(t.kind) + ')' });
        o.selected = t.name === pick || (!pick && t === tasks[0]);
        sel.appendChild(o);
      });
    } else {
      sel.appendChild(el('option', { value: '', text: 'no tasks listed' }));
      sel.disabled = true;
    }
    body.appendChild(el('label', { for: 'task-select', text: 'Task' }));
    body.appendChild(sel);

    var block = repoBlock(rep), noTask = !sel.value ? 'No task selected.' : '';
    var busy = anyBusy();
    var runWhy = block || noTask || (busy ? 'Another swarm is running: the realm allows one run at a time.' : '');
    var leftTxt = left === null ? 'unknown' : String(left);
    body.appendChild(el('div', { className: 'actions' }, [
      el('button', {
        type: 'button', id: 'btn-plan', text: 'Dry-run plan', disabled: !!(block || noTask), title: block || noTask,
        onclick: function () { send({ verb: 'plan', repo: rep.repo, task: sel.value }); }
      }),
      el('button', {
        type: 'button', id: 'btn-run', text: 'Run', disabled: !!runWhy, title: runWhy,
        onclick: function () {
          var t = sel.value;
          send({ verb: 'run', repo: rep.repo, task: t }, 'Run task "' + t + '" in ' + rep.repo + '?\n' +
            'This spends Haiku calls.\nHaiku calls remaining today: ' + leftTxt + '.');
        }
      }),
      el('button', {
        type: 'button', id: 'btn-maint', text: 'Maintainer pass', disabled: !!block, title: block,
        onclick: function () {
          send({ verb: 'maint-run', repo: rep.repo }, 'Run a manual maintainer pass on ' + rep.repo + '?\n' +
            'This spends Haiku calls.\nHaiku calls remaining today: ' + leftTxt + '.');
        }
      })
    ]));
    if (block) body.appendChild(el('p', { className: 'muted', text: block }));
    else if (runWhy) body.appendChild(el('p', { className: 'muted', text: runWhy }));
    if (state.notice) body.appendChild(el('p', { className: 'notice', text: state.notice }));

    body.appendChild(el('h3', { text: 'Recent runs' }));
    var recent = rep.recent;
    if (!Array.isArray(recent)) body.appendChild(el('p', { className: 'muted', text: 'Unknown.' }));
    else if (!recent.length) body.appendChild(el('p', { className: 'muted', text: 'No runs yet.' }));
    else body.appendChild(recentTable(recent.slice(-10).reverse()));

    body.appendChild(el('h3', { text: 'Available tasks' }));
    body.appendChild(tasks.length
      ? el('ul', null, tasks.map(function (t) { return el('li', { text: txt(t.name) + ' (' + txt(t.kind) + ')' }); }))
      : el('p', { className: 'muted', text: 'None listed.' }));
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

  function renderLog() {
    var ol = $('log');
    ol.textContent = '';
    var list = state.world && state.world.commands && Array.isArray(state.world.commands.recent) ? state.world.commands.recent : null;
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
    var prev = state.world;
    state.world = w;
    if (prev) ann.push(Announce.diff(prev, w));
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
    if (q.get('focus')) Input.showFocus();           // ?focus=1 shows the keyboard focus ring (screenshots)
    if (q.get('view') === 'list') state.view = 'list';   // ?view=list opens the List view (screenshots)
    if (q.get('select')) state.selected = q.get('select');   // ?select=NAME opens that village's panel (screenshots)
    if (!still) setInterval(function () { setWorld(Demo.step(state.world)); }, 3500);
  }

  /* ---------- start-up ---------- */

  function start() {
    if (window.atlas) atlas.load('assets/atlas.png', 'assets/atlas.json').then(render);  // sprites; every draw falls back to the procedural art until it loads
    canvas = $('map');
    ctx = canvas.getContext('2d');
    stage = $('stage');
    tipEl = $('tip');

    Input.attach(canvas, stage, tipEl, function () { return regions; }, function () { return scale; }, function () { paint(still ? 0 : performance.now()); },
      { escape: function () { state.selected = null; render(); }, announce: say });
    window.addEventListener('resize', resize);
    if (window.ResizeObserver) new ResizeObserver(function () { resize(); }).observe(stage);
    document.addEventListener('visibilitychange', schedule);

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
    resize();
    render();
  }

  window.__realm = { render: render, paint: paint, setWorld: setWorld, state: state };
  start();
})();
