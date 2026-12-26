"""Tests for shared.sh, with one local repository as Thara and another as a tool."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "shared.sh"
LINTS = '[workspace]\nresolver = "3"\nmembers = ["app"]\n\n[workspace.lints.rust]\nunsafe_code = "{level}"\n'


class SharedFiles(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base)
        self.thara = self.repository("thara")
        self.write(self.thara, "thara.txt", "master\n")
        self.write(self.thara, "shared-paths.txt", "# shared\nguards\nhooks\nshared-paths.txt\n")
        self.write(self.thara, "guards/main.rs", "guard\n")
        self.write(self.thara, "guards/old.rs", "old\n")
        self.write(self.thara, "hooks/pre_edit.py", "hook\n")
        (self.thara / "hooks/pre_edit.py").chmod(0o755)
        self.write(self.thara, "Cargo.toml", LINTS.format(level="forbid"))
        self.first = self.commit(self.thara)

        self.tool = self.repository("tool")
        self.write(self.tool, ".gitignore", "*.local\n")
        self.write(self.tool, "app/Cargo.toml", '[package]\nname = "app"\nedition = "2024"\n')
        self.write(self.tool, "app/src/lib.rs", "")
        self.write(self.tool, "own.rs", "the tool's own code\n")
        self.write(self.tool, "Cargo.toml", LINTS.format(level="forbid"))
        self.commit(self.tool)

    def repository(self, name: str) -> Path:
        path = self.base / name
        subprocess.run(["git", "init", "--quiet", "--initial-branch=main", str(path)], check=True)
        for key, value in {
            "user.name": "t", "user.email": "t@localhost", "commit.gpgsign": "false",
            "core.hooksPath": "/dev/null",
        }.items():
            self.git(path, "config", key, value)
        return path

    def git(self, repo: Path, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=repo, capture_output=True, text=True, check=True
        ).stdout.strip()

    def write(self, repo: Path, name: str, text: str):
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self, repo: Path) -> str:
        self.git(repo, "add", "--all")
        self.git(repo, "commit", "--quiet", "--message", "change")
        return self.git(repo, "rev-parse", "HEAD")

    def shared(self, *args: str, repo: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(SCRIPT), *args], cwd=repo or self.tool, capture_output=True, text=True,
            check=False, env={**os.environ, "THARA_URL": str(self.thara)},
        )

    def synced(self):
        result = self.shared("sync", self.first)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.commit(self.tool)

    def assert_fails(self, result: subprocess.CompletedProcess, named: str):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(named, result.stdout + result.stderr)

    def test_a_synced_copy_matches(self):
        self.synced()
        self.assertEqual((self.tool / "guards/main.rs").read_text(), "guard\n")
        self.assertTrue(os.access(self.tool / "hooks/pre_edit.py", os.X_OK))
        self.assertEqual((self.tool / "own.rs").read_text(), "the tool's own code\n")
        self.assertEqual((self.tool / "thara.txt").read_text(), f"{self.first}\n")
        result = self.shared("check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_sync_stages_everything_it_changed(self):
        self.assertEqual(self.shared("sync", self.first).returncode, 0)
        self.assertIn("Cargo.lock", self.git(self.tool, "diff", "--staged", "--name-only"))
        self.assertEqual(self.git(self.tool, "ls-files", "--others", "--exclude-standard"), "")
        self.assertEqual(self.git(self.tool, "diff", "--name-only"), "")

    def test_syncing_twice_changes_nothing(self):
        self.synced()
        self.assertEqual(self.shared("sync", self.first).returncode, 0)
        self.assertEqual(self.git(self.tool, "status", "--porcelain"), "")

    def test_check_names_each_kind_of_difference(self):
        self.synced()
        start = self.git(self.tool, "rev-parse", "HEAD")
        for kind, name, change in [
            ("edited", "guards/main.rs", lambda path: path.write_text("weaker\n")),
            ("missing", "guards/main.rs", lambda path: path.unlink()),
            ("left over", "guards/extra.rs", lambda path: path.write_text("extra\n")),
            ("not executable", "hooks/pre_edit.py", lambda path: path.chmod(0o644)),
        ]:
            with self.subTest(kind):
                self.git(self.tool, "switch", "--quiet", "--detach", start)
                change(self.tool / name)
                self.commit(self.tool)
                self.assert_fails(self.shared("check"), name)

    def test_shortening_the_tools_own_list_hides_nothing(self):
        self.synced()
        self.write(self.tool, "shared-paths.txt", "hooks\n")
        self.write(self.tool, "guards/main.rs", "weaker\n")
        self.commit(self.tool)
        self.assert_fails(self.shared("check"), "guards/main.rs")

    def test_the_recorded_commit_must_be_on_tharas_main(self):
        self.synced()
        self.write(self.tool, "guards/main.rs", "weaker\n")
        own = self.commit(self.tool)
        self.write(self.tool, "thara.txt", f"{own}\n")
        self.commit(self.tool)
        self.assert_fails(self.shared("check"), own)

    def test_check_fails_when_it_has_nothing_to_compare(self):
        self.assert_fails(self.shared("check"), "thara.txt")
        self.write(self.thara, "shared-paths.txt", "# nothing\n")
        empty = self.commit(self.thara)
        self.write(self.tool, "thara.txt", f"{empty}\n")
        self.commit(self.tool)
        self.assert_fails(self.shared("check"), "shared-paths.txt")

    def test_a_loosened_lint_fails(self):
        self.synced()
        self.write(self.tool, "Cargo.toml", LINTS.format(level="allow"))
        self.commit(self.tool)
        self.assert_fails(self.shared("check"), "workspace.lints")

    def test_sync_leaves_uncommitted_work_alone(self):
        self.synced()
        self.write(self.tool, "guards/main.rs", "my edit\n")
        self.assert_fails(self.shared("sync", self.first), "commit")
        self.assertEqual((self.tool / "guards/main.rs").read_text(), "my edit\n")

    def test_sync_never_touches_ignored_files(self):
        self.synced()
        self.write(self.tool, "guards/mine.local", "private\n")
        self.write(self.thara, "guards/new.rs", "new\n")
        second = self.commit(self.thara)
        self.assertEqual(self.shared("sync", second).returncode, 0)
        self.assertEqual((self.tool / "guards/mine.local").read_text(), "private\n")
        self.commit(self.tool)

        self.write(self.thara, "guards/mine.local", "from thara\n")
        third = self.commit(self.thara)
        self.assert_fails(self.shared("sync", third), "guards/mine.local")
        self.assertEqual((self.tool / "guards/mine.local").read_text(), "private\n")
        self.assertEqual(self.git(self.tool, "status", "--porcelain"), "")

    def test_a_file_dropped_by_thara_is_removed(self):
        self.synced()
        (self.thara / "guards/old.rs").unlink()
        self.write(self.thara, "shared-paths.txt", "guards\nshared-paths.txt\n")
        second = self.commit(self.thara)
        self.assertEqual(self.shared("sync").returncode, 0)
        self.assertFalse((self.tool / "guards/old.rs").exists())
        self.assertFalse((self.tool / "hooks/pre_edit.py").exists())
        self.assertEqual((self.tool / "thara.txt").read_text(), f"{second}\n")
        self.commit(self.tool)
        self.assertEqual(self.shared("check").returncode, 0)

    def test_thara_itself_is_the_master_copy(self):
        self.assertEqual(self.shared("check", repo=self.thara).returncode, 0)
        self.assert_fails(self.shared("sync", self.first, repo=self.thara), "master")
        self.write(self.thara, "shared-paths.txt", "guards\ngone\n")
        self.commit(self.thara)
        self.assert_fails(self.shared("check", repo=self.thara), "gone")


if __name__ == "__main__":
    unittest.main()
