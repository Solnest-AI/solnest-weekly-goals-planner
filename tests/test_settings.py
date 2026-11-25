"""scripts/settings.py: the member's settings live in ~/.solnest/weekly-goals-planner, a
damaged file never fails the check (so a typo can never roll a release back), and --save
merges without losing the other settings."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "skill" / "weekly-goals-planner" / "scripts" / "settings.py"


class SettingsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = pathlib.Path(self.tmp.name) / ".solnest"
        self.file = self.home / "weekly-goals-planner" / "settings.json"

    def run_it(self, *args):
        env = dict(os.environ, SOLNEST_HOME=str(self.home))
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True, timeout=60)

    def test_no_file_is_a_first_run_and_writes_nothing(self):
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertTrue(out["first_run"])
        self.assertEqual(out["settings"]["read_calendars"], [])
        self.assertEqual(pathlib.Path(out["log_file"]), self.home / "weekly-goals-planner" / "weekly-goals.md")
        self.assertFalse(self.home.exists())

    def test_save_merges_and_keeps_the_rest(self):
        r = self.run_it("--save", json.dumps({
            "timezone": "America/Chicago",
            "write_calendar": {"name": "Work", "id": "fake-cal-1"},
            "read_calendars": [{"name": "Work", "id": "fake-cal-1"}, "Family"],
            "key_people": ["Sam", " "]}))
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertFalse(out["first_run"])
        self.assertEqual(out["settings"]["read_calendars"],
                         [{"name": "Work", "id": "fake-cal-1"}, {"name": "Family", "id": ""}])
        self.assertEqual(out["settings"]["key_people"], ["Sam"])

        r = self.run_it("--save", '{"log_file": "~/notes/weekly.md"}')
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["settings"]["timezone"], "America/Chicago")
        self.assertEqual(out["settings"]["write_calendar"]["id"], "fake-cal-1")
        self.assertEqual(pathlib.Path(out["log_file"]), pathlib.Path("~/notes/weekly.md").expanduser())
        self.assertEqual(json.loads(self.file.read_text())["key_people"], ["Sam"])

    def test_bad_save_changes_nothing(self):
        self.run_it("--save", '{"timezone": "America/Chicago"}')
        before = self.file.read_text()
        for bad in ('{oops', '{"nope": 1}', '{"timezone": 5}', '[]', '{"read_calendars": "Work"}'):
            r = self.run_it("--save", bad)
            self.assertNotEqual(r.returncode, 0, bad)
            self.assertIn("nothing was saved", r.stderr)
            self.assertEqual(self.file.read_text(), before)

    def test_a_damaged_file_warns_and_still_exits_zero(self):
        self.file.parent.mkdir(parents=True)
        self.file.write_text("{oops", encoding="utf-8")
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("could not be read", r.stderr)
        self.assertTrue(json.loads(r.stdout)["first_run"])
        self.assertEqual(self.file.read_text(), "{oops")      # never "repaired" behind the member's back

    def test_a_wrong_shaped_value_is_ignored_not_fatal(self):
        self.file.parent.mkdir(parents=True)
        self.file.write_text('{"timezone": "Europe/London", "read_calendars": "Work", "extra": 1}', encoding="utf-8")
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["settings"]["timezone"], "Europe/London")
        self.assertEqual(out["settings"]["read_calendars"], [])
        self.assertIn("wrong shape", r.stderr)

    def test_the_shipped_example_matches_the_defaults(self):
        example = json.loads((SCRIPT.parent.parent / "settings.example.json").read_text())
        r = self.run_it()
        self.assertEqual(json.loads(r.stdout)["settings"], example)


if __name__ == "__main__":
    unittest.main()
