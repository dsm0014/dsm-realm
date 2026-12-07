/* panel.js - builds the details panel for one village (spec 04, 12, 14). DOM only; everything it needs comes in through env, so it
 * reads no shared state and sends nothing by itself. Loaded after parts.js. */
var Panel = (function () {
  'use strict';

  var txt = Fmt.txt, when = Fmt.when, el = Fmt.el, stepItem = Parts.stepItem, recentTable = Parts.recentTable;

  // env: { haiku, left, taskPick, block, busy, send, notice } from the page: the snapshot's Haiku figures, the remaining calls, the task
  // chosen per repo, why commands are blocked ('' when they are not), whether a swarm is busy, the send function and the last notice.
  function build(body, rep, env) {
    var run = rep.running, mt = rep.maintainer || {}, h = env.haiku || {}, tasks = Array.isArray(rep.tasks) ? rep.tasks : [];
    var left = env.left;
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
    if (block) body.appendChild(el('p', { className: 'muted', text: block }));
    else if (runWhy) body.appendChild(el('p', { className: 'muted', text: runWhy }));
    if (env.notice) body.appendChild(el('p', { className: 'notice', text: env.notice }));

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

  return { build: build };
})();
