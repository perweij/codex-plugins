import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = next(
    Path(__file__).resolve().parents[1].glob("plugins/*/skills/*/scripts/cleanup.py")
)
spec = importlib.util.spec_from_file_location("cleanup", SCRIPT)
cleanup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cleanup)


class Worktrees(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        seed = self.root / "seed"
        cleanup.command("git", "init", "-b", "main", seed)
        cleanup.git(
            seed,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "--allow-empty",
            "-m",
            "initial",
        )
        self.owners = [self.root / name for name in ("red", "green", "blue")]
        self.paths = []
        for i, owner in enumerate(self.owners):
            cleanup.command("git", "clone", seed, owner)
            path = self.root / ("review near " + self.owners[i - 1].name)
            cleanup.git(owner, "worktree", "add", "-b", "review", path)
            self.paths.append(path)
        self.owner = self.owners[0]
        self.path = self.paths[0]
        self.row = cleanup.registry(self.owner)[1]

    def remove(self, owner, token):
        with patch.object(
            sys, "argv", ["cleanup", "remove", str(owner), str(self.path), token]
        ):
            cleanup.main()

    def test_ownership_and_recheck(self):
        self.assertEqual(len(list(cleanup.inventory([self.root]))), 4)
        with patch.object(cleanup, "quiet", return_value=True), patch.object(
            cleanup, "finished", return_value=""
        ):
            token = cleanup.evaluate(self.owner, self.row)["approval"]
            self.assertTrue(token)
            with self.assertRaises(SystemExit):
                self.remove(self.owners[1], token)
            (self.path / "scratch").touch()
            with self.assertRaises(SystemExit):
                self.remove(self.owner, token)
            (self.path / "scratch").unlink()
            self.remove(self.owner, token)
        self.assertTrue(all(p.is_dir() for p in self.paths[1:]))
        self.assertEqual(len(cleanup.registry(self.owner)), 1)
        cleanup.git(self.owner, "show-ref", "--verify", "refs/heads/review")
        cleanup.git(self.owner, "fsck")

    def test_local_protections(self):
        self.assertIn("seven days", cleanup.reason(self.owner, self.row))
        proc = subprocess.Popen(["sleep", "60"], cwd=self.path)
        try:
            self.assertIn("process", cleanup.reason(self.owner, self.row))
        finally:
            proc.terminate()
            proc.wait()
        (self.owner / ".git/info/exclude").write_text("secret\n")
        (self.path / "secret").touch()
        self.assertIn("ignored", cleanup.reason(self.owner, self.row))
        cleanup.git(self.owner, "worktree", "lock", self.path)
        self.assertIn(
            "locked", cleanup.reason(self.owner, cleanup.registry(self.owner)[1])
        )

    def test_detached_only_commit(self):
        cleanup.git(self.path, "checkout", "--detach")
        cleanup.git(
            self.path,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "--allow-empty",
            "-m",
            "precious",
        )
        with patch.object(cleanup, "quiet", return_value=True):
            self.assertIn(
                "detached", cleanup.reason(self.owner, cleanup.registry(self.owner)[1])
            )

    def test_open_pr(self):
        cleanup.git(
            self.owner,
            "remote",
            "set-url",
            "origin",
            "https://github.com/example/sample.git",
        )
        original = cleanup.command

        def fake(*args):
            if args[0] == "gh":
                return json.dumps([[{"state": "open"}]])
            return original(*args)

        with patch.object(cleanup, "command", side_effect=fake):
            self.assertEqual(
                cleanup.finished(self.owner, self.row["HEAD"], "review"),
                "open pull request",
            )
