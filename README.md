# Personal Codex plugins

From this checkout, register the marketplace and install its first plugin.

```sh
codex plugin marketplace add "$PWD"
codex plugin add my-workflows@codex-plugins
```

Open `/hooks` in Codex, review and trust the `my-workflows` startup hook, then start a fresh session. The hook loads [your personal defaults](plugins/my-workflows/AGENTS.md) across projects.

To add a skill, hook, or plugin, follow the [repository guide](AGENTS.md).

Ask Codex “Clean up my old worktrees” to inventory clones, choose owners and review a batch before removal. The skill uses Linux, Python 3.10+, Git and authenticated GitHub CLI access for pull request checks.

In a Git repository with executables you want to distribute, ask Codex “Add Fleet packaging to this repository” or invoke `$my-workflows:fleet-prepare-git-repo`. The skill identifies the public commands, adds `fleet.scm`, and verifies that each command runs through a Fleet-style symlink.
