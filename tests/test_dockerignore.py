"""The Docker build context is kept small (Docker Desktop copies it over the Windows filesystem on every build): .dockerignore
excludes everything except what the Dockerfile copies, and the Dockerfile copies nothing that .dockerignore excludes."""
import os, re, unittest

from tests.helpers import read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rules():
    return [l.strip() for l in read(os.path.join(ROOT, ".dockerignore")).splitlines() if l.strip() and not l.startswith("#")]


class DockerContextTests(unittest.TestCase):
    def test_everything_is_excluded_except_what_the_dockerfile_copies(self):
        r = rules()
        self.assertEqual(r[0], "*")                                                 # exclude all, then allow by name
        allowed = {x[1:] for x in r if x.startswith("!")}
        copied = set()
        for line in read(os.path.join(ROOT, "Dockerfile")).splitlines():
            m = re.match(r"^COPY\s+(?!--)(\S+)\s+\S+", line)
            if m:
                copied.add(m.group(1).rstrip("/"))
        self.assertEqual(copied, {"realm", "web"})
        self.assertEqual(allowed, copied)                                           # nothing is allowed that is not copied, nothing copied is excluded

    def test_the_large_directories_stay_out_of_the_context(self):
        r = rules()
        for big in ("docs", "tests", "art", ".git", "tools", "specs"):
            self.assertNotIn("!" + big, r)


if __name__ == "__main__":
    unittest.main()
