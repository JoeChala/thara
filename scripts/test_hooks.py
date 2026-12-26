"""Tests for the agent hooks and the branch flow, run as real processes."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / ".claude" / "hooks"


def run_hook(name: str, cwd: Path, tool_input: dict) -> subprocess.CompletedProcess:
    event = json.dumps({"cwd": str(cwd), "tool_input": tool_input})
    return subprocess.run(
        [str(HOOKS / name)], input=event, capture_output=True, text=True, check=False
    )


class BashHook(unittest.TestCase):
    def test_refuses(self):
        for command in [
            "git push --force",
            "git push -f origin dev",
            "git push origin +dev",
            "git -C . push --force-with-lease",
            "git reset --hard HEAD~1",
            "git commit -nm x",
            "git commit --no-verify -m x",
            "git -c core.hooksPath=/dev/null commit -m x",
            "git clean -fd",
            "ls && rm -rf target",
            "/bin/rm -r target",
            "FOO=1 sudo apt install x",
            "cargo publish",
            "systemctl --user stop pipewire",
            "wpctl set-volume 1 0.5",
            "pactl set-card-profile card a2dp-sink",
            "LC_ALL=C pactl --format=json set-default-sink x",
            "gsettings set org.gnome.desktop.interface x y",
        ]:
            with self.subTest(command):
                self.assertEqual(run_hook("pre_bash.py", ROOT, {"command": command}).returncode, 2)

    def test_allows(self):
        for command in [
            "just check-fast",
            "git push origin feat/x",
            "git commit -m 'explain rm -rf in the docs'",
            "git reset HEAD file",
            "rm notes.txt",
            "systemctl --user status pipewire",
            "wpctl status | head",
            "LC_ALL=C pactl --format=json list cards",
        ]:
            with self.subTest(command):
                result = run_hook("pre_bash.py", ROOT, {"command": command})
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_blocks_when_the_event_is_malformed(self):
        self.assertEqual(run_hook("pre_bash.py", ROOT, {}).returncode, 2)


class EditHookAcrossRepositories(unittest.TestCase):
    """The branch that counts is the one holding the file, not the session."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base)

    def repository(self, name: str, branch: str) -> Path:
        path = self.base / name
        subprocess.run(
            ["git", "init", "--quiet", f"--initial-branch={branch}", str(path)], check=True
        )
        return path

    def test_protection_follows_the_repository_of_the_file(self):
        for number, (place, session_branch, file_branch, expected) in enumerate([
            ("inside", "dev", "main", 2),
            ("inside", "main", "dev", 0),
            ("beside", "dev", "main", 2),
            ("beside", "main", "dev", 0),
        ]):
            with self.subTest(place=place, session=session_branch, file=file_branch):
                session = self.repository(f"session{number}", session_branch)
                name = f"session{number}/external/tool" if place == "inside" else f"tool{number}"
                tool = self.repository(name, file_branch)
                for file in ["crates/a/src/lib.rs", "docs/plans/a.md"]:
                    result = run_hook("pre_edit.py", session, {"file_path": str(tool / file)})
                    wanted = expected if file.startswith("crates/") else 0
                    self.assertEqual(result.returncode, wanted, f"{file}: {result.stderr}")

    def test_a_file_outside_any_repository_is_allowed(self):
        session = self.repository("session", "main")
        outside = self.base / "crates" / "notes.rs"
        for cwd in [session, self.base]:
            with self.subTest(cwd=cwd.name):
                result = run_hook("pre_edit.py", cwd, {"file_path": str(outside)})
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_blocks_when_git_cannot_read_the_repository(self):
        broken = self.repository("broken", "main")
        (broken / ".git" / "HEAD").write_text("damaged\n")
        result = run_hook("pre_edit.py", self.base, {"file_path": str(broken / "crates/a.rs")})
        self.assertEqual(result.returncode, 2)


class InRepository(unittest.TestCase):
    def setUp(self):
        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo)
        self.git("init", "--quiet", "--initial-branch=main")
        for key, value in {
            "user.name": "t", "user.email": "t@localhost", "commit.gpgsign": "false",
            "tag.gpgsign": "false", "core.hooksPath": "/dev/null",
        }.items():
            self.git("config", key, value)
        self.write("README.md", "start\n")
        self.commit("start")
        self.git("branch", "dev")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.repo, capture_output=True, text=True, check=True
        ).stdout.strip()

    def write(self, name: str, text: str):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self, message: str):
        self.git("add", "--all")
        self.git("commit", "--quiet", "--message", message)

    def flow(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(ROOT / "scripts/flow.sh"), *args],
            cwd=self.repo, capture_output=True, text=True, check=False, env=os.environ,
        )

    def edit(self, name: str) -> int:
        return run_hook("pre_edit.py", self.repo, {"file_path": str(self.repo / name)}).returncode

    def test_code_is_protected_only_on_handwritten_branches(self):
        self.assertEqual(self.edit("crates/a/src/lib.rs"), 2)
        self.assertEqual(self.edit("docs/plans/a.md"), 0)
        self.git("switch", "--quiet", "--create", "color/a")
        self.assertEqual(self.edit("crates/a/src/lib.rs"), 2)
        self.git("switch", "--quiet", "dev")
        self.assertEqual(self.edit("crates/a/src/lib.rs"), 0)
        self.assertEqual(self.edit("Cargo.lock"), 2)

    def reference_on_dev(self):
        self.git("switch", "--quiet", "dev")
        self.write("crates/a/src/lib.rs", "reference\n")
        self.write("crates/a/src/helper.rs", "reference only\n")
        self.write("crates/a/tests/undo.rs", "acceptance\n")
        self.write("docs/coloring-books/undo.md", "# Undo\n\n- test: `crates/a/tests/undo.rs`\n")
        self.commit("feat: undo")

    def test_a_feature_goes_from_reference_to_handwritten(self):
        self.reference_on_dev()
        started = self.flow("color-start", "undo")
        self.assertEqual(started.returncode, 0, started.stderr)
        self.assertTrue((self.repo / "crates/a/tests/undo.rs").exists())
        self.assertFalse((self.repo / "crates/a/src/lib.rs").exists(), "the answer leaked")

        self.write("crates/a/src/lib.rs", "handwritten\n")
        self.commit("feat: undo by hand")
        self.git("switch", "--quiet", "main")
        self.git("merge", "--quiet", "--no-ff", "--message", "merge", "color/undo")
        synced = self.flow("sync-dev", "undo")
        self.assertEqual(synced.returncode, 0, synced.stderr)

        self.assertEqual(self.git("diff", "main", "dev"), "")
        self.assertEqual(self.git("show", "ref/undo:crates/a/src/lib.rs"), "reference")
        self.git("merge-base", "--is-ancestor", "main", "dev")

    def test_sync_refuses_to_drop_setup_changes(self):
        self.reference_on_dev()
        self.flow("color-start", "undo")
        self.git("switch", "--quiet", "main")
        self.git("merge", "--quiet", "color/undo")
        self.git("switch", "--quiet", "dev")
        self.write("justfile", "new recipe\n")
        self.commit("chore: recipe")
        result = self.flow("sync-dev", "undo")
        self.assertEqual(result.returncode, 1)
        self.assertIn("chore: recipe", result.stderr)
        self.assertEqual(self.git("tag"), "")


if __name__ == "__main__":
    unittest.main()
