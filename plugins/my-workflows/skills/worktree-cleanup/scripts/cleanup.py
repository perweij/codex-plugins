"""Inventory, evaluate and retire explicitly selected Git worktrees on Linux."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time


def command(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_TERMINAL_PROMPT="0", GH_PROMPT_DISABLED="1", GIT_NO_REPLACE_OBJECTS="1"
    )
    result = subprocess.run(args, env=env, capture_output=True, timeout=60)
    if result.returncode:
        raise ValueError(os.fsdecode(result.stderr).strip() or "command failed")
    return os.fsdecode(result.stdout)


def git(path, *args):
    return command(
        "git", "--no-optional-locks", "-C", path, "-c", "core.fsmonitor=false", *args
    )


def common(path):
    return Path(
        git(path, "rev-parse", "--path-format=absolute", "--git-common-dir").rstrip(
            "\n"
        )
    ).resolve(strict=True)


def registry(path):
    records = []
    for record in (
        git(path, "worktree", "list", "--porcelain", "-z").rstrip("\0").split("\0\0")
    ):
        fields = dict(field.partition(" ")[::2] for field in record.split("\0"))
        records.append(fields)
    return records


def inventory(roots):
    seen = set()
    for root in roots:
        if not root.is_dir():
            continue
        for path in [root, *root.iterdir()]:
            if path.is_symlink() or not (path / ".git").exists():
                continue
            try:
                identity = common(path)
                if identity in seen:
                    continue
                records = registry(path)
                seen.add(identity)
                yield dict(
                    owner=records[0]["worktree"],
                    common=str(identity),
                    linked=len(records) - 1,
                )
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                yield dict(path=str(path), error=str(exc))


def active(path):
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            if proc.stat().st_uid == os.getuid():
                cwd = (proc / "cwd").readlink()
                if cwd.is_relative_to(path):
                    return True
        except FileNotFoundError:
            continue
    return False


def quiet(path, admin):
    cutoff = time.time() - 7 * 86400

    def fail(error):
        raise error

    for root in (path, admin):
        for folder, dirs, files in os.walk(root, onerror=fail):
            for item in [Path(folder), *(Path(folder) / n for n in dirs + files)]:
                if item.lstat().st_mtime >= cutoff:
                    return False
    return True


def finished(owner, head, branch):
    url = git(owner, "remote", "get-url", "origin").strip()
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:)([\w.-]+/[\w.-]+?)(?:\.git)?/?", url
    )
    if not match:
        return "PR and integration status unverified"
    repo = match[1]

    def api(endpoint, *args):
        return command("gh", "api", "--hostname", "github.com", endpoint, *args)

    def pulls(endpoint):
        return [
            p
            for page in json.loads(api(endpoint, "--paginate", "--slurp"))
            for p in page
        ]

    associated = pulls(f"repos/{repo}/commits/{head}/pulls")
    if branch:
        from urllib.parse import urlencode

        query = urlencode(dict(state="open", head=repo.split("/")[0] + ":" + branch))
        associated += pulls(f"repos/{repo}/pulls?{query}")
    if any(p["state"] == "open" for p in associated):
        return "open pull request"
    default = api(f"repos/{repo}", "--jq", ".default_branch").strip()
    if any(
        p.get("merged_at") and p["head"]["sha"] == head and p["base"]["ref"] == default
        for p in associated
    ):
        return ""
    base = git(
        owner, "ls-remote", "--exit-code", "origin", "refs/heads/" + default
    ).split()[0]
    git(owner, "merge-base", "--is-ancestor", head, base)
    return ""


def reason(owner, row):
    path = Path(row["worktree"])
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    if path.is_relative_to((codex_home / "worktrees").resolve()):
        return "Codex-managed worktree location"
    if any(k in row for k in ("locked", "prunable", "bare")):
        return "locked, missing or bare"
    if path.resolve(strict=True) != path or common(path) != common(owner):
        return "ownership mismatch"
    if Path(git(path, "rev-parse", "--show-toplevel").rstrip("\n")) != path:
        return "checkout root mismatch"
    admin = Path(git(path, "rev-parse", "--absolute-git-dir").rstrip("\n"))
    if (admin / "gitdir").read_text().rstrip("\n") != str(path / ".git"):
        return "worktree registration points elsewhere"
    if any(
        (admin / n).exists()
        for n in (
            "MERGE_HEAD",
            "CHERRY_PICK_HEAD",
            "REVERT_HEAD",
            "rebase-apply",
            "rebase-merge",
            "sequencer",
            "BISECT_START",
            "index.lock",
        )
    ):
        return "Git operation in progress"
    if active(path):
        return "in use by a visible user process"
    if git(
        path,
        "status",
        "--porcelain=v1",
        "-z",
        "--ignored",
        "--untracked-files=all",
        "--ignore-submodules=none",
    ):
        return "local changes, untracked or ignored files"
    if any(
        line[:1].islower() or line.startswith("S ")
        for line in git(path, "ls-files", "-v").splitlines()
    ):
        return "index flags can hide local changes"
    if not quiet(path, admin):
        return "activity within seven days"
    if (
        "detached" in row
        and not git(
            owner, "for-each-ref", "--contains", row["HEAD"], "refs/heads", "refs/tags"
        ).strip()
    ):
        return "detached commit lacks a local branch or tag"
    return finished(
        owner, row["HEAD"], row.get("branch", "").removeprefix("refs/heads/")
    )


def evaluate(owner, row):
    try:
        why = reason(owner, row)
        stamp = [
            str(common(owner)),
            row,
            os.stat(owner).st_ino,
            os.stat(row["worktree"]).st_ino,
        ]
        token = hashlib.sha256(json.dumps(stamp, sort_keys=True).encode()).hexdigest()
        return dict(
            owner=str(owner),
            path=row["worktree"],
            reason=why or "finished and recoverable",
            approval=None if why else token,
        )
    except (
        OSError,
        ValueError,
        KeyError,
        IndexError,
        subprocess.SubprocessError,
    ) as exc:
        return dict(
            owner=str(owner),
            path=row["worktree"],
            reason="unverified: " + str(exc),
            approval=None,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    sub.add_parser("inventory").add_argument(
        "roots", type=Path, nargs="*", default=[Path.cwd().parent, Path.home()]
    )
    for name in ("scan", "remove"):
        p = sub.add_parser(name)
        p.add_argument("owner", type=Path)
        if name == "remove":
            p.add_argument("path")
            p.add_argument("approval")
    args = parser.parse_args()
    if args.op == "inventory":
        print(json.dumps(list(inventory(args.roots)), indent=2))
        return
    owner = args.owner.resolve(strict=True)
    rows = registry(owner)
    if str(owner) != rows[0]["worktree"] or "bare" in rows[0]:
        parser.error("select the primary owning checkout")
    if args.op == "scan":
        print(json.dumps([evaluate(owner, r) for r in rows[1:]], indent=2))
        return
    row = next((r for r in rows[1:] if r["worktree"] == args.path), None)
    if not row:
        parser.error("path outside selected owner")
    check = evaluate(owner, row)
    if check["approval"] != args.approval:
        parser.error("skipped: " + check["reason"])
    if row not in registry(owner):
        parser.error("registration or HEAD changed during recheck")
    git(owner, "worktree", "remove", "--", args.path)
    if any(r["worktree"] == args.path for r in registry(owner)):
        parser.error("registration still present")
    print("Removed", args.path)


if __name__ == "__main__":
    main()
