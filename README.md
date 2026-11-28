# Personal Codex plugins

From this checkout, register the marketplace and install its first plugin.

```sh
codex plugin marketplace add "$PWD"
codex plugin add my-workflows@codex-plugins
```

Open `/hooks` in Codex, review and trust the `my-workflows` startup hook, then start a fresh session. The hook loads [your personal defaults](plugins/my-workflows/AGENTS.md) across projects.

To add a skill, hook, or plugin, follow the [repository guide](AGENTS.md).
