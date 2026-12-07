"""web/health.js under Node (spec 16): the executor-offline badge logic, source errors in words, snapshot age.
Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const box = { Array, Math, isFinite }; vm.createContext(box);
vm.runInContext(fs.readFileSync(process.argv[process.argv.length - 1] + '/health.js', 'utf8'), box);
const H = vm.runInContext('Health', box), w = (g, ts) => ({ ts, global: g });
console.log(JSON.stringify({
  off: [H.executorOffline(w({ executor: { alive: false } })), H.executorOffline(w({ executor: { alive: true } })), H.executorOffline(w({})), H.executorOffline(null), H.executorOffline(w({ executor: null }))],
  notes: H.notes(w({ source_errors: ['prometheus: unreachable', 'executor: no recent heartbeat (commands will not run)', 'haiku calls: unreadable', 'catalog: unreadable', 'audit: unreadable', 'weird thing', 5, ''] })),
  none: [H.notes(w({})), H.notes(w({ source_errors: 'x' })), H.notes(null)],
  version: [H.versionProblem(w({}, 1)), H.versionProblem({ version: 1 }), H.versionProblem({}), H.versionProblem(null), H.versionProblem({ version: 2 }), H.versionProblem({ version: 'x' }), H.versionProblem({ version: 0 })],
  block: (() => {
    const ok = { demo: false, replay: null, world: { global: { executor: { alive: true } } }, sessionKnown: true, commandsEnabled: true, token: 'tok' };
    const b = (o) => H.block(Object.assign({}, ok, o));
    return { open: b({}), demo: b({ demo: true }), replay: b({ replay: { repo: 'a/b' } }), offline: b({ world: { global: { executor: { alive: false } } } }),
             sessionUnknown: b({ sessionKnown: false }), disabled: b({ commandsEnabled: false }), noToken: b({ token: null }),
             // the order: demo beats replay beats offline beats the rest; a replay blocks even with everything else fine
             demoAndReplay: b({ demo: true, replay: { repo: 'a/b' } }), replayAndOffline: b({ replay: { repo: 'a/b' }, world: { global: { executor: { alive: false } } } }),
             replayWithNoWorld: b({ replay: { repo: 'a/b' }, world: null }) };
  })(),
  age: [H.age(w({}, 1000), 1010), H.age(w({}, 1000), 1031), H.age(w({}, 1000), 1100), H.age(w({}, 1000), 1000 + 600), H.age(w({}, null), 5), H.age(w({}, 5), undefined), H.age(null, 5)]
}));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class HealthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_executor_offline_only_when_the_snapshot_says_so(self):
        self.assertEqual(self.o["off"], [True, False, False, False, False])

    def test_source_errors_are_said_in_words_with_what_is_fogged(self):
        n = self.o["notes"]
        self.assertEqual(n[0], "prometheus (unreachable): the river, the mill gauges and the maintainer switch state are fogged")
        self.assertEqual(n[1], "executor (no recent heartbeat (commands will not run)): commands will not run")
        self.assertEqual(n[2], "haiku calls (unreadable): the granary is fogged")
        self.assertEqual(n[3], "catalog (unreadable): villages, tasks and maintainer modes are unknown")
        self.assertEqual(n[4], "audit (unreadable): recent runs are unknown")
        self.assertEqual(n[5], "weird thing: the affected part is fogged")
        self.assertEqual(len(n), 6)                       # a number and an empty string are ignored

    def test_no_notes_without_errors(self):
        self.assertEqual(self.o["none"], [[], [], []])

    def test_an_unknown_snapshot_version_is_refused_with_a_message_and_a_missing_one_is_drawn(self):
        v = self.o["version"]
        self.assertEqual(v[0], "")                              # the version the page knows
        self.assertEqual(v[1:4], ["", "", ""])                  # a snapshot with no version: an older server, drawn
        self.assertTrue(v[4].startswith("Version mismatch: this page understands snapshot version 1 and the server sent 2."))
        self.assertIn("the server sent something else", v[5])
        self.assertIn("the server sent 0", v[6])                # 0 is a version, not "missing"

    def test_commands_are_blocked_with_a_reason_and_a_replay_always_blocks(self):
        b = self.o["block"]
        self.assertEqual(b["open"], "")
        self.assertEqual(b["demo"], "Demo mode: commands are off.")
        self.assertEqual(b["replay"], "Replay is not live: close it to send commands.")
        self.assertEqual(b["offline"], "The executor is offline, so commands would not run.")
        self.assertEqual(b["sessionUnknown"], "Command session status unknown.")
        self.assertEqual(b["disabled"], "Commands are disabled on this server.")
        self.assertEqual(b["noToken"], "Enter the command token first.")
        self.assertEqual(b["demoAndReplay"], b["demo"])
        self.assertEqual(b["replayAndOffline"], b["replay"])                    # a replay is reported before the executor
        self.assertEqual(b["replayWithNoWorld"], b["replay"])

    def test_snapshot_age_is_stated_only_when_stale(self):
        self.assertEqual(self.o["age"], ["", "snapshot 31 s old", "snapshot 100 s old", "snapshot 10 min old", "", "", ""])


if __name__ == "__main__":
    unittest.main()
