"""Spec 21: every demo scenario has a JSON fixture under tests/fixtures/, the fixtures match what web/scenarios.js builds, and
every fixture uses only fields documented in docs/contract.md (so a scenario cannot drift from the real snapshot). Skipped
when node is not installed."""
import json, os, shutil, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import export_fixtures
from tests.test_contract import documented, paths

FIX = os.path.join(ROOT, "tests", "fixtures")
NAMES = ["idle", "running", "halted", "kill-switch", "executor-offline", "unknown", "many", "fleet", "failures", "long-names", "living", "unassigned"]


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = export_fixtures.build()

    def test_every_scenario_has_a_fixture_and_no_fixture_is_orphaned(self):
        self.assertEqual(sorted(f[:-5] for f in os.listdir(FIX) if f.endswith(".json")), sorted(NAMES))
        self.assertEqual(sorted(self.built), sorted(NAMES))

    def test_fixtures_match_what_the_scenarios_build_now(self):
        for name in NAMES:
            with self.subTest(name):
                with open(os.path.join(FIX, name + ".json"), encoding="utf-8") as f:
                    self.assertEqual(f.read(), export_fixtures.render(self.built[name]),
                                     "stale fixture: run python3 tools/export_fixtures.py")

    def test_fixtures_only_use_documented_fields(self):
        allowed = documented()
        for name in NAMES:
            with self.subTest(name):
                with open(os.path.join(FIX, name + ".json"), encoding="utf-8") as f:
                    undocumented = sorted(paths(json.load(f)) - allowed)
                self.assertEqual(undocumented, [], "fields not in docs/contract.md")

    def test_fixtures_carry_no_real_names_or_tokens(self):
        for name in NAMES:
            with open(os.path.join(FIX, name + ".json"), encoding="utf-8") as f:
                text = f.read()
            for bad in ("dsm0014", "ghp_", "token"):
                self.assertNotIn(bad, text, name)


if __name__ == "__main__":
    unittest.main()
