---
name: worktree-cleanup
description: Inventory linked Git worktrees across clones, review finished checkouts and retire selected idle worktrees on Linux.
---

Run the bundled `scripts/cleanup.py` with Python 3.10+. Use `inventory /workspaces/work "$HOME"` for workspace and home discovery, or supply the requested roots. Display owning checkout paths and counts. Ask which clones to evaluate unless the request already identifies them.

Run `scan OWNER` for each selected primary checkout. Group results by owner, summarize reasons for keeping paths, and list each candidate with its full path. Only rows with an approval token qualify. PR checks need GitHub CLI authentication and network access. Missing evidence keeps the checkout.

Ask which displayed candidates are idle and may be removed. Mention that paused reviews, editors and processes outside the visible user/process namespace may still need them. For each confirmed candidate invoke `remove OWNER PATH APPROVAL` with its original scan token and quote arguments literally. Report removals and skips. Keep blocked and unknown items for the user. Never use fallback deletion, unlock, force, clean, prune or branch deletion.
