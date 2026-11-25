"""install.sh: installs the skill into a (fake) home, writes the launcher, leaves the user's
settings, weekly log and own files alone on a second run, skips editor rules (.cursor), and
refuses to overwrite a different skill.
Offline: it installs from this copy of the repo, or from a local archive."""
import os
import pathlib
import shutil
import subprocess
import tarfile
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
BASH = shutil.which("bash")
MINE = '{"timezone": "America/Chicago", "write_calendar": {"name": "Work", "id": "fake-cal-id"}}\n'


@unittest.skipUnless(BASH, "needs bash")
class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = pathlib.Path(self.tmp.name) / "home"
        self.home.mkdir()
        self.dest = self.home / ".claude" / "skills" / "weekly-goals-planner"
        self.mine = self.home / ".solnest" / "weekly-goals-planner"

    def run_install(self, script=None, stdin=None, **extra):
        env = dict(os.environ, HOME=str(self.home), **extra)
        env.pop("SOLNEST_HOME", None)
        args = [BASH, str(script)] if script else [BASH]
        return subprocess.run(args, env=env, capture_output=True, text=True, timeout=300,
                              stdin=stdin or subprocess.DEVNULL, cwd=self.tmp.name)

    def test_installs_and_a_second_run_keeps_the_user_files(self):
        r = self.run_install(REPO / "install.sh")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[ok] settings  check starts", r.stdout)
        self.assertIn("no settings yet", r.stdout)
        for rel in ("SKILL.md", "VERSION", "bin/py", "scripts/settings.py", "scripts/update.py",
                    "scripts/solnest_autoupdate.py", "settings.example.json"):
            self.assertTrue((self.dest / rel).is_file(), rel)
        self.assertEqual((self.dest / "VERSION").read_text(), (REPO / "VERSION").read_text())
        self.assertFalse((self.dest / ".cursor").exists())
        self.assertFalse(self.mine.exists())          # the installer never writes the member's settings
        env = dict(os.environ, HOME=str(self.home))
        env.pop("SOLNEST_HOME", None)
        h = subprocess.run([str(self.dest / "bin" / "py"), str(self.dest / "scripts" / "settings.py")],
                           capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(h.returncode, 0, h.stderr)
        self.assertIn('"first_run": true', h.stdout)

        self.mine.mkdir(parents=True)
        (self.mine / "settings.json").write_text(MINE, encoding="utf-8")
        (self.mine / "weekly-goals.md").write_text("## Week of 2026-01-05\n", encoding="utf-8")
        (self.dest / "my-notes.md").write_text("mine\n", encoding="utf-8")
        r = self.run_install(REPO / "install.sh")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("found your saved calendars and settings", r.stdout)
        self.assertEqual((self.mine / "settings.json").read_text(), MINE)
        self.assertEqual((self.mine / "weekly-goals.md").read_text(), "## Week of 2026-01-05\n")
        self.assertEqual((self.dest / "my-notes.md").read_text(), "mine\n")

    def test_editor_rules_in_the_source_are_never_installed(self):
        """A sync job can drop .cursor/ into any folder; the installer must not carry it along."""
        clone = pathlib.Path(self.tmp.name) / "clone"
        shutil.copytree(REPO, clone, ignore=shutil.ignore_patterns(".git", ".cursor", "__pycache__", ".pytest_cache"))
        rules = clone / "skill" / "weekly-goals-planner" / ".cursor" / "rules"
        rules.mkdir(parents=True)
        (rules / "private.mdc").write_text("private\n", encoding="utf-8")
        r = self.run_install(clone / "install.sh")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.dest / "SKILL.md").is_file())
        self.assertFalse((self.dest / ".cursor").exists())

    def test_piped_install_from_an_archive(self):
        """The `curl ... | bash` path: no local repo, the skill comes from an archive."""
        archive = pathlib.Path(self.tmp.name) / "main.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(REPO / "VERSION", "solnest-weekly-goals-planner-main/VERSION")
            tar.add(REPO / "skill", "solnest-weekly-goals-planner-main/skill",
                    filter=lambda t: None if ("__pycache__" in t.name or ".cursor" in t.name) else t)
        with open(REPO / "install.sh", "rb") as script:
            r = self.run_install(stdin=script, WEEKLY_GOALS_PLANNER_ARCHIVE_URL=archive.as_uri())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("downloading the skill", r.stdout)
        self.assertTrue((self.dest / "SKILL.md").is_file())
        self.assertEqual((self.dest / "VERSION").read_text(), (REPO / "VERSION").read_text())

    def test_refuses_a_different_skill(self):
        self.dest.mkdir(parents=True)
        (self.dest / "SKILL.md").write_text("---\nname: something-else\n---\n", encoding="utf-8")
        r = self.run_install(REPO / "install.sh")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertEqual((self.dest / "SKILL.md").read_text(), "---\nname: something-else\n---\n")
        self.assertFalse((self.dest / "scripts").exists())


if __name__ == "__main__":
    unittest.main()
