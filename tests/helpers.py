import json, os, shutil, tempfile, time
from realm import demo, executor, state


class Env:
    """A temp swarm environment (demo.build) with configs for the executor and state builder."""
    SCRUB = ("SWARM_", "REALM_", "MAINT_", "CLAUDE_HAIKU_", "HERMES_HOME")   # the swarm pod sets these; a test must not read the host's values

    def __init__(self, **ov):
        self._environ = dict(os.environ)
        for k in [k for k in os.environ if k.startswith(self.SCRUB)]:
            del os.environ[k]
        self.root = tempfile.mkdtemp(prefix="realm-test-")
        self.data, self.jobs = demo.build(self.root)
        self.spool = self.data + "/realm"
        self.state_dir = self.data + "/swarm"
        base = {"jobs": self.jobs, "spool": self.spool, "state": self.state_dir,
                "swarm_repos": ["dsm0014/dsm-shai", "dsm0014/dsm-realm", "dsm0014/fishdex"],
                "maint_repos": ["dsm0014/dsm-shai"], "swarm_run": "/x/swarm/run.sh", "maint_run": "/x/maint/run.sh"}
        base.update(ov)
        self.ecfg = executor.config(base)
        self.scfg = state.config({"state": self.state_dir, "haiku_state": self.data + "/claude-haiku", "data": self.data, "spool": self.spool,
                                   "maint_state": self.data + "/maintainer"})   # not /opt/data/maintainer: in the swarm pod that is the real maintainer state

    def publish_catalog(self):
        executor.write_json(self.spool + "/catalog.json", executor.load_catalog(self.ecfg))

    def make_run(self, rid, steps, done=(), age=0):
        d = "%s/runs/%s" % (self.state_dir, rid)
        os.makedirs(d + "/steps", exist_ok=True)
        write(d + "/plan.json", json.dumps({"steps": steps}))
        for s in done:
            write("%s/steps/%s.out" % (d, s), "x")
        if age:
            t = time.time() - age
            os.utime(d, (t, t))
        return d

    def close(self):
        os.environ.clear()
        os.environ.update(self._environ)
        shutil.rmtree(self.root, ignore_errors=True)


def write(path, data, mode="w", **kw):
    """Write a file and close it."""
    with open(path, mode, **kw) as f:
        f.write(data)


def read(path, mode="r", **kw):
    """Read a whole file and close it."""
    with open(path, mode, **kw) as f:
        return f.read()


def cmd(**kw):
    c = {"id": "c1-abcdef123456", "ts": int(time.time()), "verb": "plan", "repo": "dsm0014/dsm-shai", "task": "swarm-example"}
    c.update(kw)
    return {k: v for k, v in c.items() if v is not None}


class FakeProc:
    def __init__(self, argv, rc=None):
        self.argv, self.rc, self.pid = argv, rc, 4242

    def poll(self):
        return self.rc
