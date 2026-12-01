# Personal Codex plugins

## Install `my-workflows` from GitHub

Register this public GitHub repository as a marketplace, then install the plugin. Codex fetches the published version directly.

```sh
codex plugin marketplace add perweij/codex-plugins
codex plugin add my-workflows@codex-plugins
```

## Install from a local checkout

To use the files in a local checkout, run these commands from the repository root.

```sh
codex plugin marketplace add "$PWD"
codex plugin add my-workflows@codex-plugins
```

## Verify the installation

```sh
codex plugin list --marketplace codex-plugins
```

Open `/hooks` in Codex, review and trust the `my-workflows` startup hook, then start a fresh session. The hook loads [your personal defaults](plugins/my-workflows/AGENTS.md) across projects.

## Use the skills

Ask Codex “Clean up my old worktrees” to inventory clones, choose owners and review a batch before removal. The skill uses Linux, Python 3.10+, Git and authenticated GitHub CLI access for pull request checks.

In a Git repository with executables you want to distribute, ask Codex “Add Fleet packaging to this repository” or invoke `$my-workflows:fleet-prepare-git-repo`. The skill identifies the public commands, adds `fleet.scm`, and verifies that each command runs through a Fleet-style symlink.

Invoke `$my-workflows:athena-prod` to search Swedish public-sector publications and inspect metadata, passages, or source files in production Athena. The skill can query the public APIs directly. To use Athena MCP as well, register it once and start a fresh Codex session.

```sh
codex mcp add athena-prod --url https://athena.datalabbet.se/mcp
```

To add a skill, hook, or plugin, follow the [repository guide](AGENTS.md).
