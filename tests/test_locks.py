"""A repo-work run has no plan.json while it works, but the swarm holds locks/<task>.lock for the whole run. The realm reads /proc/locks
(taking no lock itself) to show such a repository as running."""
import fcntl, json, os, subprocess, sys, tempfile, time, unittest

from realm import state
from tests.helpers import Env, write


class FakeProcLocks(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.locks = self.e.state_dir + "/locks"
        os.makedirs(self.locks, exist_ok=True)
        self.proc = self.e.root + "/proc-locks"
        self.cfg = state.config({"state": self.e.state_dir, "haiku_state": self.e.data + "/h", "data": self.e.data, "spool": self.e.spool, "proc_locks": self.proc})

    def tearDown(self):
        self.e.close()

    def lock_file(self, name):
        p = "%s/%s.lock" % (self.locks, name)
        if not os.path.exists(p):                                                        # idempotent: a rewrite would change the start time
            write(p, "")
        st = os.stat(p)
        return "%02x:%02x:%d" % (os.major(st.st_dev), os.minor(st.st_dev), st.st_ino)

    def test_a_held_exclusive_flock_on_a_lock_file_is_reported_by_task_name(self):
        a = self.lock_file("repo-work-dsm0014-dsm-realm")
        b = self.lock_file("repo-work-dsm0014-dsm-shai")
        self.lock_file("swarm-example")                                                  # a lock file nobody holds
        write(self.proc, "\n".join([
            "1: FLOCK  ADVISORY  WRITE 4242 %s 0 EOF" % a,                              # held: reported
            "2: FLOCK  ADVISORY  READ  4243 %s 0 EOF" % b,                              # a shared lock is not a running swarm
            "3: POSIX  ADVISORY  WRITE 4244 %s 0 EOF" % b,                              # another kind of lock
            "4: FLOCK  ADVISORY  WRITE 4245 08:30:999999999 0 EOF",                      # an inode that is not one of ours
            "5: FLOCK  ADVISORY  WRITE 4246 zz:zz:abc 0 EOF", "garbage", "", "6: FLOCK"]))   # malformed lines are skipped
        self.assertEqual(state.held_locks(self.cfg), {"repo-work-dsm0014-dsm-realm"})

    def test_an_unreadable_proc_locks_or_a_missing_locks_directory_means_not_provably_running(self):
        self.assertEqual(state.held_locks(self.cfg), set())                              # /proc-locks file absent
        self.lock_file("repo-work-a-b")
        write(self.proc, "")
        self.assertEqual(state.held_locks(self.cfg), set())
        cfg = dict(self.cfg, state=self.e.root + "/no-such-state")
        self.assertEqual(state.held_locks(cfg), set())

    def snapshot(self, held, task="repo-work-dsm0014-dsm-realm", audit=()):
        self.e.publish_catalog()
        marker = self.lock_file(task)
        write(self.proc, "1: FLOCK  ADVISORY  WRITE 4242 %s 0 EOF\n" % marker if held else "")
        write(self.e.state_dir + "/audit.jsonl", "".join(json.dumps(a) + "\n" for a in audit))
        return {r["repo"]: r for r in state.build_world(self.cfg)["repos"]}

    def test_a_held_repo_work_lock_makes_that_repository_running_with_the_outputs_so_far(self):
        started = int(time.time()) - 30
        self.lock_file("repo-work-dsm0014-dsm-realm")
        os.utime(self.locks + "/repo-work-dsm0014-dsm-realm.lock", (started, started))
        d = self.e.make_run("20261207T120000", [{"id": "s1"}], done=[])                  # a run directory of this run, no audit entry yet
        write(d + "/steps/s1.out", "x")
        old = self.e.make_run("20261207T010000", [{"id": "z"}], done=[])                  # an older run directory that has its audit entry
        write(old + "/steps/z.out", "x")
        by = self.snapshot(True, audit=[{"ts": 1, "task": "repo-work-dsm0014-dsm-realm", "run_id": "20261207T010000", "status": "ok"}])
        run = by["dsm0014/dsm-realm"]["running"]
        self.assertEqual((run["task"], run["run_id"], run["started_ts"]), ("repo-work-dsm0014-dsm-realm", "20261207T120000", started))
        self.assertEqual([(s["id"], s["state"], s["worker"], s["tag"], s["deps"]) for s in run["steps"]], [("s1", "passed", None, None, [])])
        self.assertIsNone(by["dsm0014/dsm-shai"]["running"])                              # only the repository whose lock is held

    def test_no_run_directory_yet_means_running_with_no_steps_and_a_released_lock_means_idle(self):
        run = self.snapshot(True)["dsm0014/dsm-realm"]["running"]
        self.assertEqual((run["run_id"], run["steps"]), (None, []))
        self.assertIsNone(self.snapshot(False)["dsm0014/dsm-realm"]["running"])

    def test_only_repo_work_tasks_and_known_repositories_are_shown_this_way(self):
        self.assertIsNone(self.snapshot(True, task="swarm-example")["dsm0014/dsm-shai"]["running"])     # a yaml task is found by its plan.json instead
        by = self.snapshot(True, task="repo-work-nobody-listed")
        self.assertTrue(all(r["running"] is None for r in by.values()))


@unittest.skipUnless(os.access("/proc/locks", os.R_OK), "/proc/locks is not readable here")
class RealKernelLocks(unittest.TestCase):
    def test_a_lock_held_by_another_process_is_seen_and_looking_takes_no_lock(self):
        e = Env()
        try:
            locks = e.state_dir + "/locks"
            os.makedirs(locks, exist_ok=True)
            path = locks + "/repo-work-a-b.lock"
            code = "import fcntl,sys,time\nf=open(sys.argv[1],'w')\nfcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)\nprint('held', flush=True)\ntime.sleep(30)"
            child = subprocess.Popen([sys.executable, "-c", code, path], stdout=subprocess.PIPE)
            try:
                self.assertEqual(child.stdout.readline().strip(), b"held")
                cfg = state.config({"state": e.state_dir, "haiku_state": e.data + "/h", "data": e.data, "spool": e.spool})
                self.assertEqual(state.held_locks(cfg), {"repo-work-a-b"})
                for _ in range(3):                                                        # looking again and again changes nothing
                    self.assertEqual(state.held_locks(cfg), {"repo-work-a-b"})
            finally:
                child.terminate()
                child.wait()
                child.stdout.close()
            self.assertEqual(state.held_locks(cfg), set())                                # released: no longer reported
        finally:
            e.close()


if __name__ == "__main__":
    unittest.main()
