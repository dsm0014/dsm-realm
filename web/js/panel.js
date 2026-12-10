/* panel.js - builds the details panel for one village (spec 04, 12, 14). DOM only; everything it needs comes in through env, so it
 * reads no shared state and sends nothing by itself. Loaded after parts.js. */
import { Fmt } from './format.js';
import { Parts } from './parts.js';
import { Replay } from './replay.js';
export const Panel = (function () {
  'use strict';

  var txt = Fmt.txt, when = Fmt.when, el = Fmt.el, stepItem = Parts.stepItem, recentTable = Parts.recentTable;

  // env: { haiku, left, taskPick, block, busy, send, notice, history, plan } from the page: the snapshot's Haiku figures, the remaining calls, the task
  // chosen per repo, why commands are blocked ('' when they are not), whether a swarm is busy, the send function and the last notice.
  function build(body, rep, env) {
    var run = rep.running, mt = rep.maintainer || {}, h = env.haiku || {}, tasks = Array.isArray(rep.tasks) ? rep.tasks : [];
    var left = env.left;
    if (rep.kind === 'unassigned') return unassigned(body, rep);
    body.appendChild(el('h2', { text: rep.repo }));
    body.appendChild(el('p', { className: 'meta', text:
      'Allowed: ' + (rep.allowed === true ? 'yes' : rep.allowed === false ? 'no (refused)' : 'unknown') +
      ' · maintainer mode: ' + txt(mt.mode) + ' · ' + (mt.suspended === true ? 'suspended' : mt.suspended === false ? 'running' : 'suspended or running: unknown') +
      ' · last pass: ' + txt(mt.last_status) + ' at ' + when(mt.last_ts) }));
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
    var sel = el('select', { id: 'task-select', 'aria-label': 'Task for ' + rep.repo, onchange: function () { env.taskPick[rep.repo] = this.value; } });
    if (tasks.length) {
      var pick = env.taskPick[rep.repo];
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

    var block = env.block, noTask = !sel.value ? 'No task selected.' : '';
    var busy = env.busy;
    var runWhy = block || noTask || (busy ? 'Another swarm is running: the realm allows one run at a time.' : '');
    var leftTxt = left === null ? 'unknown' : String(left);
    body.appendChild(el('div', { className: 'actions' }, [
      el('button', {
        type: 'button', id: 'btn-plan', text: 'Dry-run plan', disabled: !!(block || noTask), title: block || noTask,
        onclick: function () { env.send({ verb: 'plan', repo: rep.repo, task: sel.value }); }
      }),
      el('button', {
        type: 'button', id: 'btn-run', text: 'Run', disabled: !!runWhy, title: runWhy,
        onclick: function () {
          var t = sel.value;
          env.send({ verb: 'run', repo: rep.repo, task: t }, 'Run task "' + t + '" in ' + rep.repo + '?\n' +
            'This spends Haiku calls.\nHaiku calls remaining today: ' + leftTxt + '.');
        }
      }),
      el('button', {
        type: 'button', id: 'btn-maint', text: 'Maintainer pass', disabled: !!block, title: block,
        onclick: function () {
          env.send({ verb: 'maint-run', repo: rep.repo }, 'Run a manual maintainer pass on ' + rep.repo + '?\n' +
            'This spends Haiku calls.\nHaiku calls remaining today: ' + leftTxt + '.');
        }
      })
    ]));
    var pl = env.plan;                                  // { cmd, shown, idle, toggle }: the dry-run plan on the board (spec 10)
    if (pl && pl.cmd) {
      body.appendChild(el('div', { className: 'actions' }, [el('button', { type: 'button', id: 'btn-show-plan', text: pl.shown ? 'Hide the plan' : 'Show plan on the board',
        disabled: !pl.shown && !pl.idle, title: !pl.shown && !pl.idle ? 'A run is in progress: the board shows it.' : '', onclick: pl.toggle })]));
    }
    if (block) body.appendChild(el('p', { className: 'muted', text: block }));
    else if (runWhy) body.appendChild(el('p', { className: 'muted', text: runWhy }));
    if (env.notice) body.appendChild(el('p', { className: 'notice', text: env.notice }));

    body.appendChild(el('h3', { text: 'Recent runs' }));
    var recent = rep.recent;
    if (!Array.isArray(recent)) body.appendChild(el('p', { className: 'muted', text: 'Unknown.' }));
    else if (!recent.length) body.appendChild(el('p', { className: 'muted', text: 'No runs yet.' }));
    else body.appendChild(recentTable(recent.slice(-10).reverse()));

    historySection(body, rep, env.history || {});

    body.appendChild(el('h3', { text: 'Available tasks' }));
    body.appendChild(tasks.length
      ? el('ul', null, tasks.map(function (t) { return el('li', { text: txt(t.name) + ' (' + txt(t.kind) + ')' }); }))
      : el('p', { className: 'muted', text: 'None listed.' }));
  }

  // Runs whose task maps to no repository (kind "unassigned"): a list of runs only. It is not a repository, so there is no allowlist
  // state, maintainer, task picker or command button, and no village on the map.
  function unassigned(body, rep) {
    body.appendChild(el('h2', { text: 'Runs with no repository' }));
    body.appendChild(el('p', { className: 'meta', text: 'These runs are not tied to a repository, so there is no allowlist state, maintainer or command for them.' }));
    var run = rep.running;
    if (run && typeof run === 'object') body.appendChild(el('p', { text: 'Running: ' + txt(run.task) + ' · run ' + txt(run.run_id) + ' · started ' + when(run.started_ts) }));
    body.appendChild(el('h3', { text: 'Recent runs' }));
    var recent = rep.recent;
    if (!Array.isArray(recent)) body.appendChild(el('p', { className: 'muted', text: 'Unknown.' }));
    else if (!recent.length) body.appendChild(el('p', { className: 'muted', text: 'No runs yet.' }));
    else body.appendChild(recentTable(recent.slice(-10).reverse()));
  }

  // Past runs and the replay scrubber (spec 11). h: { runs: array | 'error' | undefined (loading), replay: { repo, detail, t } | null,
  // open(run), close(), scrub(t, released) }. Dragging the slider only updates the label and redraws the map (the panel is not rebuilt
  // mid-drag); releasing it asks for a full render.
  function historySection(body, rep, h) {
    body.appendChild(el('h3', { text: 'Past runs' }));
    var rp = h.replay && h.replay.repo === rep.repo ? h.replay : null;
    if (rp) {
      var d = rp.detail, t = Replay.clamp(d, rp.t);
      var label = el('span', { id: 'scrub-when', className: 'when', text: when(t) + ' · ' + Math.round(t - d.start) + ' s into the run' });
      body.appendChild(el('div', { className: 'scrub' }, [
        el('label', { for: 'scrub', text: 'Replay of ' + Fmt.clean(d.run_id, 60) + ' (not live)' }),
        el('input', { type: 'range', id: 'scrub', min: d.start, max: d.end, step: 1, value: t, list: 'scrub-ticks',
                      oninput: function () { label.textContent = when(+this.value) + ' · ' + Math.round(+this.value - d.start) + ' s into the run'; h.scrub(+this.value, false); },
                      onchange: function () { h.scrub(+this.value, true); } }),
        el('datalist', { id: 'scrub-ticks' }, Replay.ticks(d).map(function (x) { return el('option', { value: x }); })),
        label,
        d.plan_known === false ? el('span', { className: 'when', text: 'The plan was not kept for this run: the steps are its output files, and their workers and dependencies are unknown.' }) : null,
        el('button', { type: 'button', id: 'btn-close-replay', text: 'Close replay', onclick: h.close })
      ]));
    }
    if (h.runs === undefined) body.appendChild(el('p', { className: 'muted', text: 'Loading...' }));
    else if (h.runs === 'error') body.appendChild(el('p', { className: 'muted', text: 'History is not available.' }));
    else if (!h.runs.length) body.appendChild(el('p', { className: 'muted', text: 'No past runs.' }));
    else {
      body.appendChild(el('ul', { className: 'pastruns' }, h.runs.slice(0, 10).map(function (r) {
        return el('li', null, [
          when(r.ts) + ' · ' + Fmt.clean(r.task, 40) + ' · ' + Fmt.clean(r.status, 12),
          r.has_detail ? el('button', { type: 'button', text: 'Replay', 'aria-label': 'Replay run ' + Fmt.clean(r.run_id, 60), onclick: function () { h.open(r); } })
                       : el('span', { className: 'muted', text: 'no detail kept' })
        ]);
      })));
    }
  }

  return { build: build };
})();
