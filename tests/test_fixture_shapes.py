"""Spec 21: the scenario fixtures and the real state builder describe the same snapshot. A snapshot built by realm.state from a spool
(a catalog, an audit log, a run in progress with a plan and a finished step) uses only fields that some fixture also uses, so a field the
builder adds cannot be missing from every scenario. Skipped when node is not installed."""
import json, os, unittest

from realm import state
from tests.helpers import Env
from tests.test_contract import paths

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


class FixtureShapeTests(unittest.TestCase):
    def test_real_builder_fields_appear_in_the_fixtures(self):
        e = Env()
        try:
            e.publish_catalog()
            e.make_run("20261207T010000", [{"id": "s1", "title": "a", "tag": "normal", "deps": []}, {"id": "m", "title": "merge", "tag": "hard", "deps": ["s1"]}], done=["s1"])
            real = paths(state.build_world(e.scfg))
        finally:
            e.close()
        seen = set()
        for name in os.listdir(FIX):
            if name.endswith(".json"):
                with open(os.path.join(FIX, name), encoding="utf-8") as f:
                    seen |= paths(json.load(f))
        missing = sorted(real - seen)
        self.assertEqual(missing, [], "fields the real builder emits that no fixture shows")


if __name__ == "__main__":
    unittest.main()
