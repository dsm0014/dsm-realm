"""Spec 21: the server demo can start in the `running`, `halted` and `kill-switch` states, read back through the real state builder."""
import os, unittest

from realm import demo, state
from tests.helpers import Env


class DemoScenarioTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()

    def tearDown(self):
        self.e.close()

    def test_halted_and_kill_switch_show_in_the_snapshot(self):
        demo.apply_scenario("halted", self.e.data)
        g = state.build_world(self.e.scfg)["global"]
        self.assertTrue(g["paused"])
        demo.apply_scenario("kill-switch", self.e.data)
        self.assertIn("haiku-disabled", state.build_world(self.e.scfg)["global"]["kill_switches"])

    def test_running_queues_a_real_run_through_the_spool(self):
        demo.apply_scenario("running", self.e.data)
        names = os.listdir(self.e.spool + "/commands")
        self.assertEqual(len(names), 1)

    def test_an_unknown_scenario_is_refused(self):
        with self.assertRaises(ValueError):
            demo.apply_scenario("nope", self.e.data)
        self.assertEqual(demo.main(["--scenario", "nope"]), 2)


if __name__ == "__main__":
    unittest.main()
