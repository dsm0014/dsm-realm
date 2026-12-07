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
  var POLL_MS = 3000;

  var state = {
    world: null,          // last snapshot, or null before the first one
    selected: null,       // repo shown in the side panel
    openHamlet: null,     // repo of an expanded hamlet
    token: null,          // command token: kept in this variable only (no storage, no cookies)
    sessionKnown: false,  // GET /api/session answered
    commandsEnabled: false,
    conn: 'connecting',   // connecting | live | polling | disconnected | demo
    demo: false,
    notice: ''            // result of the last command request, shown in the panel
  };
  var taskPick = {};      // repo -> task chosen in the panel (kept across re-renders)
  var regions = [];      // hit regions from the last paint, in paint order (later = on top)
  var lastSig = '';
  var rafId = null, pollTimer = null;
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
      reg: function (x, y, w, h, tip, click) {
        regions.push({ x: ox + x * s, y: oy + y * s, w: w * s, h: h * s, tip: tip || '', click: click || onClick || null });
      }
    };
  }

  function boardGraph(steps) { return Layout.boardGraph(steps, stateOf); }

  /* ---------- painting and hit-testing ---------- */

  function paint(t) {
    if (!ctx) return;
    ctx.setTransform(dpr * scale, 0, 0, dpr * scale, 0, 0);
    regions = [];
    art.background(ctx, MAP_W, MAP_H);
    if (!state.world) {
      art.text(ctx, 'Waiting for the realm...', MAP_W / 2, MAP_H / 2, 22, art.COL.muted, 'center');
      return;
    }
    var g = glob(), list = repos(), lay = layoutMap(list), isHalt = halted(g), animate = !isHalt;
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
      level === null ? 'River: VRAM level unknown' : 'River: VRAM ' + vUsed + ' of ' + vTotal + ' MB used');

    // mill (Ollama): millstones = local slot cap, lit while in use; the wheel turns only while in use
    var sl = g.local_slots || {}, inUse = num(sl.in_use), cap = num(sl.cap);
    art.drawMill(ctx, MILL.x, MILL.y, { inUse: inUse, cap: cap, angle: animate && inUse > 0 ? t / 600 : 0 });
    root.reg(MILL.x, MILL.y, MILL.w, MILL.h + 16, 'Mill (local model): ' +
      (inUse === null || cap === null ? 'slots unknown' : inUse + ' of ' + cap + ' millstones in use'));

    // granary (Haiku daily cap): filled fraction = 1 - used / cap
    var hk = g.haiku || {}, hUsed = num(hk.used_today), hCap = num(hk.daily_cap);
    var frac = hCap !== null && hCap > 0 && hUsed !== null ? Math.max(0, Math.min(1, 1 - hUsed / hCap)) : null;
    art.drawGranary(ctx, GRANARY.x, GRANARY.y, GRANARY.w, GRANARY.h, frac);
    root.reg(GRANARY.x, GRANARY.y, GRANARY.w, GRANARY.h + 4, 'Granary (Haiku daily cap): used ' +
      txt(hUsed) + ' of ' + txt(hCap) + (haikuLeft() === null ? '' : ', ' + haikuLeft() + ' left'));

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
      });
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
  }

  function toMap(e) {
    var r = canvas.getBoundingClientRect();
    return { x: (e.clientX - r.left) / scale, y: (e.clientY - r.top) / scale };
  }
  function hitAt(p) {
    for (var i = regions.length - 1; i >= 0; i--) {
      var r = regions[i];
      if (p.x >= r.x && p.x <= r.x + r.w && p.y >= r.y && p.y <= r.y + r.h) return r;
    }
    return null;
  }
  function showTip(e, text) {
    var box = stage.getBoundingClientRect();
    tipEl.textContent = text;
    tipEl.hidden = false;
    var x = e.clientX - box.left + 14, y = e.clientY - box.top + 14;
    x = Math.max(4, Math.min(x, box.width - tipEl.offsetWidth - 4));
    y = Math.max(4, Math.min(y, box.height - tipEl.offsetHeight - 4));
    tipEl.style.left = x + 'px';
    tipEl.style.top = y + 'px';
  }
  function hideTip() { tipEl.hidden = true; }

  function onMove(e) {
    var r = hitAt(toMap(e));
    canvas.style.cursor = r && r.click ? 'pointer' : 'default';
    if (r && r.tip) showTip(e, r.tip); else hideTip();
  }
  function onClick(e) {
    var r = hitAt(toMap(e));
    if (r && r.click) r.click();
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
    schedule();
  }
  function schedule() {
    if (rafId === null && !document.hidden) rafId = requestAnimationFrame(frame);
  }

  /* ---------- commands ---------- */

  function globalBlock() {
    if (state.demo) return 'Demo mode: commands are off.';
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
    fetch('/api/command', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Realm-Token': state.token || '' },
      body: JSON.stringify(body)
    })
      .then(function (res) {
        return res.json().catch(function () { return {}; }).then(function (j) { return { status: res.status, body: j || {} }; });
      })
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
    $('asof').textContent = state.world && num(state.world.ts) !== null ? 'as of ' + when(state.world.ts) : '';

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
  function render() {
    renderChrome();
    renderRoster();
    renderPanel();
    renderLog();
    paint(still ? 0 : performance.now());
    schedule();
  }

  // Accepts a snapshot. Identical snapshots are ignored, so polling does not rebuild the page.
  function setWorld(w) {
    if (!w || typeof w !== 'object') return;
    var sig = JSON.stringify(w);
    if (sig === lastSig) return;
    lastSig = sig;
    state.world = w;
    if (state.selected && !findRepo(state.selected)) state.selected = null;
    if (state.openHamlet && !findRepo(state.openHamlet)) state.openHamlet = null;
    render();
  }

  /* ---------- data connections ---------- */

  function fetchWorld() {
    return fetch('/api/world', { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(setWorld)
      .catch(function () { /* the badge shows the state; the next poll retries */ });
  }

  function fetchSession() {
    return fetch('/api/session', { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (j) {
        state.commandsEnabled = !!j && j.commands_enabled === true;
        state.sessionKnown = true;
      })
      .catch(function () { state.sessionKnown = false; })
      .then(render);
  }

  function setConn(s) {
    state.conn = s;
    renderChrome();
  }

  function startPolling() {
    if (pollTimer === null) pollTimer = setInterval(fetchWorld, POLL_MS);
  }
  function stopPolling() {
    if (pollTimer !== null) { clearInterval(pollTimer); pollTimer = null; }
  }

  function connectEvents() {
    if (!window.EventSource) { setConn('polling'); startPolling(); return; }
    var es = new EventSource('/api/events');
    es.addEventListener('world', function (e) {
      try { setWorld(JSON.parse(e.data)); } catch (err) { /* ignore a malformed frame */ }
    });
    es.onopen = function () { stopPolling(); setConn('live'); };
    es.onerror = function () { setConn('disconnected'); startPolling(); };
  }

  function startDemo() {
    state.demo = true;
    state.sessionKnown = true;
    state.commandsEnabled = false;
    setConn('demo');
    var q = new URLSearchParams(window.location.search), name = q.get('scenario');
    var world = name ? Demo.scenario(name) : null;
    if (name && !world) {
      state.badScenario = 'Unknown scenario "' + name + '". Known: ' + Demo.scenarios.join(', ') + '.';
    }
    still = q.get('still') === '1' || !!world;     // a named scenario is fixed: no stepping, still poses
    setWorld(world || Demo.sample());
    if (q.get('select')) state.selected = q.get('select');   // ?select=NAME opens that village's panel (screenshots)
    if (!still) setInterval(function () { setWorld(Demo.step(state.world)); }, 3500);
  }

  /* ---------- start-up ---------- */

  function start() {
    if (window.atlas) atlas.load('assets/atlas.png', 'assets/atlas.json');  // sprites; every draw falls back to the procedural art until it loads
    canvas = $('map');
    ctx = canvas.getContext('2d');
    stage = $('stage');
    tipEl = $('tip');

    canvas.addEventListener('pointermove', onMove);
    canvas.addEventListener('pointerleave', hideTip);
    canvas.addEventListener('click', onClick);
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
    $('panel-toggle').addEventListener('click', function () {
      var collapsed = $('panel').classList.toggle('collapsed');
      this.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
    });

    if (new URLSearchParams(window.location.search).get('demo') === '1') {
      startDemo();
    } else {
      fetchSession();
      fetchWorld();
      connectEvents();
    }
    resize();
    render();
  }

  window.__realm = { render: render, setWorld: setWorld, state: state };
  start();
})();
