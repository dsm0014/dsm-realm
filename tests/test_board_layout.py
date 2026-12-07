"""web/layout.js boardGraph and Fmt.clean under Node (spec 10): every step right of all its dependencies, plan order within a column,
at most 12 notes plus a count of the rest, cycles and odd input never hang or crash, and titles are plain text with control
characters removed. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const box = { Math, String, Array, Object, Number, Date, isFinite }; vm.createContext(box);
for (const f of ['format.js', 'layout.js', 'tooltips.js']) vm.runInContext(fs.readFileSync(WEB + '/' + f, 'utf8'), box);
const L = vm.runInContext('Layout', box), F = vm.runInContext('Fmt', box), T = vm.runInContext('Tips', box);
const st = (s) => (s && typeof s.state === 'string' ? s.state : null);
const step = (id, deps, state) => ({ id, deps: deps || [], title: 't' + id, tag: 'normal', worker: 'chat', state: state === undefined ? 'queued' : state });
const out = {};
// diamond: a -> (b, c) -> d ; numeric-looking ids must keep plan order, not numeric order
let g = L.boardGraph([step('10'), step('2', ['10']), step('3', ['10']), step('1', ['2', '3'])], st);
out.diamond = { x: g.nodes.map(n => n.x), src: g.nodes.map(n => n.src), edges: g.edges, more: g.more, ys: g.nodes.map(n => n.y) };
// a step is right of the deepest of its dependencies even when listed earlier than them
g = L.boardGraph([step('late', ['mid']), step('mid', ['first']), step('first')], st);
out.reversed = g.nodes.map(n => [n.id, n.x]);
// more than 12: first 12 drawn, the rest counted
const many = Array.from({ length: 30 }, (_, i) => step('s' + i, i ? ['s' + (i - 1)] : []));
g = L.boardGraph(many, st); out.many = { nodes: g.nodes.length, more: g.more, edges: g.edges.length, lastId: g.nodes[g.nodes.length - 1].id };
g = L.boardGraph(Array.from({ length: 12 }, (_, i) => step('s' + i)), st); out.exactly12 = { nodes: g.nodes.length, more: g.more };
// dependencies on steps beyond the cap or unknown ids are ignored
g = L.boardGraph(Array.from({ length: 13 }, (_, i) => step('s' + i, i === 0 ? ['s12', 'ghost'] : [])), st); out.beyondCap = { edges: g.edges.length, x0: g.nodes[0].x, more: g.more };
// cycles, self-dependency, duplicate ids, missing ids, junk input
g = L.boardGraph([step('a', ['b']), step('b', ['a']), step('c', ['c']), step('a', []), { title: 'no id' }, null, 5, 'x'], st);
out.odd = { nodes: g.nodes.length, ids: g.nodes.map(n => n.id), finite: g.nodes.every(n => isFinite(n.x) && isFinite(n.y)) };
out.empty = [L.boardGraph([], st), L.boardGraph(null, st), L.boardGraph(undefined, st), L.boardGraph({}, st)].map(x => [x.nodes.length, x.edges.length, x.more]);
// states pass through, unknown stays null
g = L.boardGraph([step('a', [], 'passed'), step('b', [], null), { id: 'c' }], st); out.states = g.nodes.map(n => n.state);
// plain text
out.clean = [F.clean('a\u0000b\u001b[31mred\nline2\ttab'), F.clean('<script>alert(1)</script>'), F.clean('x'.repeat(100), 80).length, F.clean('x'.repeat(100), 80).slice(-1), F.clean(null), F.clean('  spaced   out  ')];
out.tip = T.step({ id: 's1', title: '<b>bold</b>\u0007' + 'y'.repeat(100), tag: 'hard', worker: 'haiku', state: 'running' });
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class BoardLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_a_step_is_right_of_all_its_dependencies_and_plan_order_is_kept_in_a_column(self):
        d = self.o["diamond"]
        self.assertEqual(d["src"], [0, 1, 2, 3])                              # plan order, not numeric id order
        self.assertLess(d["x"][0], d["x"][1])
        self.assertEqual(d["x"][1], d["x"][2])                                # same depth, same column
        self.assertLess(d["x"][1], d["x"][3])
        self.assertLess(d["ys"][1], d["ys"][2])                               # earlier in the plan, higher in the column
        self.assertEqual(sorted(map(tuple, d["edges"])), [(0, 1), (0, 2), (1, 3), (2, 3)])

    def test_listing_a_step_before_its_dependencies_does_not_move_it_left(self):
        x = dict(self.o["reversed"])
        self.assertLess(x["first"], x["mid"])
        self.assertLess(x["mid"], x["late"])

    def test_more_than_twelve_steps_draw_twelve_and_count_the_rest(self):
        m = self.o["many"]
        self.assertEqual((m["nodes"], m["more"], m["edges"], m["lastId"]), (12, 18, 11, "s11"))
        self.assertEqual(self.o["exactly12"], {"nodes": 12, "more": 0})

    def test_dependencies_outside_the_drawn_steps_are_ignored(self):
        self.assertEqual(self.o["beyondCap"]["edges"], 0)
        self.assertEqual(self.o["beyondCap"]["more"], 1)

    def test_cycles_duplicates_and_junk_input_neither_hang_nor_crash(self):
        o = self.o["odd"]
        self.assertEqual(o["ids"], ["a", "b", "c"])                           # first 'a' wins; no id, null, numbers and strings are ignored
        self.assertTrue(o["finite"])
        self.assertEqual(self.o["empty"], [[0, 0, 0]] * 4)

    def test_states_pass_through_and_unknown_stays_null(self):
        self.assertEqual(self.o["states"], ["passed", None, None])

    def test_titles_are_plain_text_without_control_characters_and_at_most_80_characters(self):
        c = self.o["clean"]
        self.assertEqual(c[0], "a b [31mred line2 tab")                      # NUL, ESC, newline and tab become spaces
        self.assertEqual(c[1], "<script>alert(1)</script>")                  # never interpreted: textContent and canvas text only
        self.assertEqual((c[2], c[3]), (80, "…"))
        self.assertEqual(c[4], "unknown")
        self.assertEqual(c[5], "spaced out")
        tip = self.o["tip"]
        self.assertTrue(tip.startswith("s1 · <b>bold</b> y"))
        self.assertNotIn("\x07", tip)
        self.assertTrue(tip.endswith("· tag hard · worker haiku · state running (inferred from the run directory)"))
        self.assertLess(len(tip.split(" · ")[1]), 81)


if __name__ == "__main__":
    unittest.main()
