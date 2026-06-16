# web2cli — Project Context

A pi skill that turns websites into Python CLI tools by driving real browsers
with agent-browser.

**Browser tool: agent-browser**

## Key Files

- `SKILL.md` — Main skill instructions. Agent reads this when user wants to
  turn a website into a CLI.
- `references/patterns.md` — Recipes: QR login, infinite scroll, JS extraction,
  terminal image display, Python CLI structure.
- `web2cli/` — The generic browser primitives library (copied into each site
  project): Browser, find_ref_by_text, display_image.
- [`../xhs/`](../xhs/) — First CLI built with this skill (Xiaohongshu).
  Complete standalone repo with login + search.
- `llm-wiki/` — Knowledge base documenting architecture and decisions.

## Architecture

**Python-first, not record-and-generate.** web2cli is a skill, not an
installable library. Each site CLI is a standalone Python project that
contains a copy of the `web2cli/` library dir. The skill teaches the agent to:
1. Explore the site with agent-browser (headed mode)
2. Create a standard Python project (copy `web2cli/`, write site code)
3. Test with the user watching

See [`../xhs/`](../xhs/) for a complete example.

See [`../xhs/`](../xhs/) for a complete example.

The web2cli library provides reusable helpers:
- `Browser` — wraps agent-browser session commands
- `find_ref_by_text()` — dynamic element ref lookup from snapshots
- `display_image()` — Kitty protocol terminal images

Site-specific logic (feed extraction, form parsing) lives in the CLI itself.

## Workflow

1. **Explore**: Open browser `--headed`, take snapshots, understand login/search flow
2. **Build**: Create a standard Python project, copy `web2cli/`, write site CLI
3. **Test**: `pip install -e .` then run with `--headed` for user verification

See [`../xhs/`](../xhs/) for a complete example.

## Session Management

- Sessions persist via agent-browser daemon
- **Never close an authenticated session without asking the user first**
- Use `--session-name` for cookie/localStorage persistence
- Multiple sessions = multiple users (isolated browser contexts)
