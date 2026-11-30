---
name: fleet-prepare-git-repo
description: Add Fleet packaging to an existing Git repository with one or more executables and no root fleet.scm. Identify its public commands, create the manifest, and make the commands runnable from a Fleet checkout.
---

# Add Fleet packaging to a repository

Start in the program's Git repository. Add `fleet.scm` at its root and make any
entry-point changes needed for its public commands to run from a Fleet checkout.
Follow the repository's instructions and preserve existing command behavior and
unrelated changes.

1. Inspect the README, entry points, and tests to identify what users run. Map
   each intended public command to its executable path. Leave internal helpers
   and test scripts out of the command list. If the intended command set is
   unclear after inspecting the repository, confirm it with the user.
2. Create the [root manifest](#root-manifest) using the identified commands and
   their shared runtime dependencies. Make any needed [entry-point changes](#relocatable-execution)
   so the executables and their assets work directly from the checkout.
3. [Validate](#validate-the-result) the manifest and run every declared command
   through its own symlink from outside the checkout. Report the commands Fleet
   will expose and any remaining prerequisites.

## Fleet's contract

Fleet clones the repository's **main** branch into
`$XDG_DATA_HOME/fleet/components/NAME` (default
`~/.local/share/fleet/components/NAME`) and creates a
`~/.local/bin/COMMAND -> CHECKOUT/EXECUTABLE` link for every declared command.
Versions 1 and 2 have no repository install hook. Ensure every command and its
assets are usable directly from the checkout once the declared host dependencies
are installed.

Fleet fetches updates from `main`, preserves checkouts with local work, and
exposes the checkout through `fleet vc NAME`. The checkout, command symlinks,
and apt dependencies are outside Guix Home rollback. Do not introduce a
`release` branch requirement, commit pin, or custom Guix package.

## Root manifest

Write `fleet.scm` as **one unquoted Scheme association list**, read as data with
evaluation disabled. Choose the version for the new manifest:

- **Version 1** is the default for one public command. Use `command` and
  `executable`.
- **Version 2** is the default for multiple public commands. Use `commands`,
  which accepts one or more command-to-executable pairs.
- **Version 3** uses the same `commands` list and adds `reconcile` for packages
  that manage generated consumer files. See [Consumer reconciliation](#consumer-reconciliation).

For a repository exposing one command, start with this version 1 manifest. It
has exactly five keys, once each.

```scheme
((manifest . 1)
 (name . example-tool)
 (command . "example-tool")
 (executable . "bin/example-tool")
 (requires . (python3 coreutils)))
```

Adapt every example value to the actual program:

- `name`: a Scheme symbol identifying the program. Prefer the intended Fleet
  component name; it need not match the repository's basename.
- `command` (version 1): a nonempty string containing a bare command name, without `/`
  or NUL, and neither `.` nor `..`. Prefer the existing public command name.
- `executable` (version 1): a nonempty repository-relative path, without a leading `/`,
  NUL, empty path segments, `.` segments, or `..` segments. It must resolve to
  an executable regular file available in the checkout. Preserve its executable
  bit in Git; do not rely on an untracked or ignored build artifact.
- `commands` (versions 2 and 3) is a nonempty list of `(COMMAND . EXECUTABLE)`
  string pairs using the same rules as version 1. Command names must be distinct.
  Fleet creates one link per command name.
- `requires`: a list of **apt package-name symbols**, including the runtime
  interpreter and required host utilities. Use `(requires . ())` if empty.
  These are packages Fleet may install, not shell commands, Python/npm
  dependencies, version constraints, or installation instructions.

For a repository exposing multiple commands, start with this version 2 manifest.
It has exactly four keys and one `requires` list covering the runtime
dependencies of all commands.

```scheme
((manifest . 2)
 (name . example-tool)
 (commands . (("example-tool" . "bin/example-tool")
              ("example-helper" . "bin/example-helper")))
 (requires . (python3 coreutils)))
```

Do not add definitions, imports, evaluated code, or additional forms.

Audit dependencies from actual runtime paths and existing prerequisite checks.
Map commands to packages: `python3` → `python3`, `base64`/`readlink` →
`coreutils`, `setfacl`/`getfacl` → `acl`. Include required packages even if
usually preinstalled. Do not copy assistantctl's dependency list into another
program. Verify uncertain mappings against the supported Ubuntu/Debian apt
repositories; syntactic validity is not proof that a package is available.

Dependencies without a suitable apt package belong in the selecting Fleet
role's `external-requirements`, outside this repository's manifest. Fleet's
assistantctl integration handles `uv`/`uvx` this way. Report such prerequisites
explicitly rather than silently dropping them or adding a new manifest field.
Also report host setup such as rootless-container configuration separately;
an apt package declaration does not perform that setup.

## Consumer reconciliation

Version 3 adds `(reconcile . ("bin/tool" "reconcile"))` to the four version 2
fields. This field is an executable path followed by its literal arguments.
After dependencies and command links are in place, Fleet runs the declared
argv with `apply` appended and then with `check` appended. Both must succeed
during initial realization and on upgrades, including retries at the same
revision.

The reconciler must be tracked in Git and executable, and its path must contain
no symlinks. Fleet runs it unprivileged from the clean package checkout with
system PATH, HOME, XDG directories, and the C locale. Implement idempotent
installation and read-only verification, including existing consumers without
provenance and actionable recovery that preserves edits. Never load code from
consumer directories, build or restart containers, mutate firewalls, or
overwrite user settings, secrets, or data. Reconciliation is outside Guix Home
rollback. Test both modes and recovery through Fleet's lifecycle before declaring
version 3.

## Relocatable execution

Each entry point must work when invoked through Fleet's absolute symlink from
an unrelated working directory. Resolve the real entry-point location before
finding bundled modules, templates, configuration defaults, or other assets.
For Python, `Path(__file__).resolve()` is a suitable starting point; select its
parent(s) according to the actual layout. For shell, resolve symlinks before
computing the directory and account for utilities used in `requires`.

Distinguish bundled assets from user-supplied relative paths: preserve the
latter's existing interpretation relative to the caller's working directory.
Set a subprocess working directory explicitly where it needs repository
assets. Do not require users to `cd` into the checkout or invoke Make wrappers.

Keep credentials and runtime state out of tracked files. Prefer appropriate
XDG config, state, cache, and runtime locations over writes into the checkout;
routine execution should not dirty it and block Fleet updates. Do not add
privileged setup, dependency downloads, or credential prompts to a harmless
help/version smoke test.

## Validate the result

Use the project's test framework for meaningful checks of changed behavior:

1. Parse the manifest as data, check the fields for its version and their types,
   and check every executable exists with executable permissions. If dependency checks are
   compared with the manifest, compare through a command-to-package mapping,
   accounting explicitly for external prerequisites.
2. In a temporary directory, create an absolute symlink for each declared command
   pointing to its entry point. Invoke every command from another directory,
   preferably with spaces in the temporary path, using a harmless operation.
   Exercise a bundled asset/module lookup too: `--help` alone may not cover it.
   Isolate HOME/XDG state when the test would otherwise touch user data.
3. Check that the test leaves the checkout free of generated untracked or
   modified files beyond the intended changes. Inspect Git's executable mode
   and ignored/untracked status; merely running `chmod` locally does not prove
   a published checkout will contain the entry point and its assets.

If a Fleet checkout, Guile, and Fleet's Guile dependencies are available, use
Fleet's reader for read-only validation from the target repository root.

```sh
# Run from the target program repository; set this to the Fleet source checkout.
fleet_source=/path/to/fleet
GUILE_AUTO_COMPILE=0 guile -L "$fleet_source/modules" -c '
  (use-modules (fleet git-provider) (fleet provider))
  (let ((manifest (read-git-manifest (getcwd))))
    (for-each
      (lambda (package)
        (unless (valid-apt-package-name? (symbol->string package))
          (error "invalid apt package name" package)))
      (git-manifest-requires manifest)))'
```

The reader checks structure and executable permissions; it does not prove apt
availability or relocatability. If unavailable, state that limitation and run
the repository's relevant checks. Never evaluate `fleet.scm` as Scheme code
to validate it.

## Handoff

Report changed files, validation results, and unresolved external dependencies
or host setup. Check whether `main` exists locally and report publication as
outstanding when appropriate; do not rename branches, commit, or push without
authorization. Fleet needs the manifest, executable mode, and assets published
on the source repository's `main` before another host can consume them.

If useful, give the separate Fleet-side declaration command, substituting the
actual credential-free HTTPS URL and component name:

```sh
fleet create component --type git --source https://forge.example/owner/repo.git example-tool
```

That command belongs in the Fleet repository and does not select a role by
itself. Private-source credentials belong to Fleet's site configuration, never
the URL or manifest. Do not run enrollment or host realization as a validation
step for this skill.

This contract follows Fleet's `SPEC.md` §9, `modules/fleet/git-provider.scm`,
`modules/fleet/provider.scm`, and `tests/test-git-provider.sh`. When available,
consult those sources for the Fleet version the project targets.

## Source and license

Adapted from [Fleet's preparation skill](https://gitlab.com/perweij/fleet/-/blob/f1f32549cb4bb9cab6a513be20a40d366626619d/skills/fleet-prepare-git-repo/SKILL.md)
for `my-workflows` on 2026-11-30. This skill is licensed under
GPL-3.0-or-later. See [LICENSE](LICENSE).
