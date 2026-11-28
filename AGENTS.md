# Maintaining this marketplace

The catalog lives in `.agents/plugins/marketplace.json`. Each entry points to a self-contained package under `plugins/`.

- Edit `plugins/my-workflows/AGENTS.md` for personal defaults that should load across projects. Its `SessionStart` hook prints that file from the installed bundle. Keep marketplace maintenance instructions here.
- Add a reusable workflow in `plugins/my-workflows/skills/<skill-name>/SKILL.md`. Give it YAML front matter with a `name` and a `description` that explains when to use it. Keep supporting scripts and references alongside the skill.
- Declare hook events in the package's `hooks/hooks.json`. Resolve bundled scripts and files through the quoted `"$PLUGIN_ROOT"` path so hooks work from any project directory.
- For a separately installable plugin, add `plugins/<name>/plugin.json` and a matching catalog entry with source path `./plugins/<name>`. Keep the directory, manifest name, and catalog entry name consistent.
- Bump the manifest version when releasing changes to an installed package. Check that the marketplace lists the package and verify changed hooks or skills in a fresh session.
