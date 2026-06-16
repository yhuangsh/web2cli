---
title: Architecture Decision Records
type: synthesis
updated: 2026-06-15
sources:
  - project-design
  - xiaohongshu-cli-implementation
---

# Architecture Decision Records

## ADR-1: agent-browser as Browser Backend

**Status:** Accepted

**Context:** web2cli needs browser automation. agent-browser proved robust
in real-world testing (Xiaohongshu login, search, feed extraction).

**Decision:** Use agent-browser (npm package) as the sole browser backend.
No fallback — agent-browser works well and a fallback adds complexity for
no benefit.

**Consequences:**
- `--session <name>` for sessions, `@ref` for elements, `open` for navigation
- Daemon keeps sessions alive across CLI invocations
- `Browser` class in shared library wraps agent-browser directly
- Prerequisite: `npm install -g agent-browser && agent-browser install`

## ADR-2: Python-first CLIs (not record-and-generate)

**Status:** Accepted. Supersedes the original extension-based approach.

**Context:** The original design had a TypeScript extension with
record/generate/replay tools that emitted bash scripts. After building a real
CLI for Xiaohongshu, we found:

1. The `web2cli_generate` tool had an unfixable-in-session bug
   (`BASH_SOURCE is not defined` — JS template literal escaping)
2. We bypassed the extension entirely, writing CLIs by hand
3. Real workflows (QR login, infinite scroll, Kitty display) are too complex
   for a declarative step → bash model
4. The bash CLIs we wrote were already Python hybrids (embedded heredocs)
5. Reference projects (ceair, 12306) are both hand-written Python packages

**Decision:** Delete the extension. The skill is **SKILL.md only** —
instructions teaching the agent to build Python CLI packages using the
`web2cli` shared library.

**Consequences:**
- No custom tools registered with pi
- Agent uses built-in `bash`, `read`, `write`, `edit` to build CLIs
- `python/web2cli/` library provides reusable Browser/extract/display helpers
- Generated CLIs are real Python packages with `pyproject.toml`
- Matches the ceair/12306 pattern

## ADR-3: Session Persistence — Never Close Authenticated Sessions

**Status:** Accepted

**Context:** During Xiaohongshu development, closing the browser session
to "start fresh" lost the QR-login authentication, requiring re-login.

**Decision:** Sessions persist via the agent-browser daemon. The skill
explicitly instructs: **never close an authenticated session without asking
the user first.**

**Consequences:**
- Login state survives across CLI invocations
- Use `--session-name` for cookie/localStorage persistence
- Multiple sessions = multiple users (isolated contexts)

## ADR-4: Dynamic Element Ref Lookup

**Status:** Accepted

**Context:** Snapshot refs (`@e5`, `@e183`) are ephemeral — they change
across page loads. Hardcoding refs in generated CLIs caused failures.

**Decision:** Always re-snapshot before interacting. Use
`find_ref_by_text()` for dynamic lookup. Never hardcode refs.

**Consequences:**
- CLIs re-snapshot on each run to find current refs
- More robust across page reloads and DOM changes
- Slightly slower (extra snapshot call) but reliable

## ADR-5: Kitty Protocol for Terminal Images

**Status:** Accepted

**Context:** QR codes need to be displayed in the terminal for phone scanning.
ANSI color codes get stripped in captured output. The ceair project already
used Kitty protocol successfully.

**Decision:** Use Kitty image protocol (`\033_Ga=T,f=100,m=N;<base64>\033\\`)
via the shared `display_image()` helper. Resize with Pillow for scannable QR
codes. Fall back to printing file path on unsupported terminals.

**Consequences:**
- Works in Ghostty, Kitty, WezTerm
- Pillow optional dependency (`pip install 'package[image]'`)
- Cannot render through captured output (pi's bash tool) — save to file for testing

## ADR-6: Shared web2cli Python Library

**Status:** Accepted

**Context:** Multiple site CLIs share common patterns: browser calls, feed
collection, image display, ref lookup.

**Decision:** Extract reusable helpers into `python/web2cli/` package.
Each site CLI (`python/<site>/`) imports from it.

**Consequences:**
- New site CLIs are faster to build (reuse Browser, find_ref_by_text, etc.)
- Shared library is tested once, used everywhere
- Sites can override defaults (scroll_selector, feed_selector, etc.)
