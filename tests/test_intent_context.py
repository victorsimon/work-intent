import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/work-intent/scripts/intent-context.py"


class IntentLookupTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.child = self.root / "nested" / "work"
        self.child.mkdir(parents=True)

    def write(self, root, filename, fields, body, directory=".intent"):
        folder = root / directory
        folder.mkdir(parents=True, exist_ok=True)
        (folder / filename).write_text(f"---\n{fields}\n---\n{body}\n", encoding="utf-8")

    def run_script(self, *args, payload=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            input=json.dumps(payload) if payload is not None else "",
            capture_output=True, text=True, cwd=self.child, check=True,
        ).stdout

    def test_new_path_only_and_old_path_ignored_when_both_exist(self):
        self.write(self.root, "project.md", "kind: project", "Legacy only", ".hermes/intent")
        self.assertEqual(self.run_script("--check"), "(nothing to inject)\n")
        self.write(self.root, "project.md", "kind: project", "Current only")
        root = self.run_script("--check", str(self.root))
        self.assertEqual(self.run_script("--check"), root)
        self.assertIn(".intent/project.md", root)
        self.assertIn("Current only", root)
        self.assertNotIn("Legacy only", root)

    def test_nearest_directory_with_selected_files(self):
        self.write(self.root, "project.md", "kind: project", "Parent project")
        self.write(self.root, "parent.md", "kind: task\nstatus: active", "Parent task")
        self.write(self.child.parent, "project.md", "kind: project", "Legacy child", ".hermes/intent")
        (self.child / ".intent").mkdir()
        self.assertIn("Parent project", self.run_script("--check"))
        self.write(self.child.parent, "closed.md", "kind: task\nstatus: closed", "Closed task")
        inherited = self.run_script("--check")
        self.assertIn("Parent task", inherited)
        self.assertNotIn("Closed task", inherited)
        self.assertNotIn("Legacy child", inherited)
        self.write(self.child.parent, "active.md", "kind: task\nstatus: active", "Closest task")
        local = self.run_script("--check")
        self.assertIn("Closest task", local)
        self.assertNotIn("Parent project", local)
        self.assertNotIn("Closed task", local)

    def test_hermes_and_claude_protocols_use_their_working_directory(self):
        self.write(self.root, "project.md", "kind: project", "Shared intent")
        preview = self.run_script("--check")
        request = {"cwd": str(self.child)}
        hermes = self.run_script(payload={**request, "hook_event_name": "pre_llm_call"})
        claude = self.run_script(payload={**request, "hook_event_name": "UserPromptSubmit"})
        self.assertEqual(json.loads(hermes), {"context": preview.rstrip("\n")})
        self.assertEqual(claude, preview)

    def test_first_turn_notice_does_not_read_legacy_file(self):
        self.write(self.root, "project.md", "kind: project", "Legacy only", ".hermes/intent")
        later = self.run_script(payload={"cwd": str(self.child)})
        first = self.run_script(payload={"cwd": str(self.child), "extra": {"is_first_turn": True}})
        self.assertEqual(later, "")
        self.assertIn("No work intent is stored", json.loads(first)["context"])
        self.assertNotIn("Legacy only", first)


if __name__ == "__main__":
    unittest.main()
