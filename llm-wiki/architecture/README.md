---
title: web2cli Architecture
type: concept
updated: 2026-06-15
sources:
  - project-design
  - xiaohongshu-cli-implementation
---

# Architecture Overview

**Python-first browser-driven CLIs.** Not record-and-generate.

## Design

Each site CLI is a **standalone repo** that bundles the `web2cli` shared
library. The skill provides instructions + a reference copy; the actual
code lives in per-site repos.

```
┌─────────────────────────────────────────────────────────┐
│                    SKILL.md (Instructions)                │
│  Teaches agent to explore → build Python → test          │
└──────────────────────────────┬──────────────────────────┘
                               │
           ┌───────────────────┴───────────────────┐
           ▼                                       ▼
┌─────────────────────┐              ┌──────────────────────┐
│  references/        │   copy into  │  <site-repo>/        │
│  web2cli/ (ref)     │─────────────►│  web2cli/ (bundled)  │
│  - Browser          │              │  - Browser           │
│  - display_image    │              │  - display_image     │
│  - find_ref_by_text │              │  - find_ref_by_text  │
└─────────────────────┘              │                      │
                                     │  <site>/             │
                                     │  - cli.py (click)    │
                                     │    + site-specific   │
                                     │      helpers (e.g.   │
                                     │      collect_feeds)  │
                                     │  - config.py         │
                                     └──────────┬───────────┘
                                                │ calls via subprocess
                                                ▼
                                    ┌──────────────────────┐
                                    │  agent-browser CLI   │
                                    └──────────────────────┘
```

## Why Python-first (not record-and-generate)

The original design was an extension with record/generate/replay tools that
emitted bash scripts. This was **abandoned** after real-world testing:

| Record-and-generate problem | Python-first solution |
|---|---|
| "Click list → bash" can't express QR login | Hand-written `login` command with QR extraction |
| Infinite scroll doesn't fit step model | Site CLI uses `scroll_container()` + `eval_value()` loop |
| Kitty image display needs Python anyway | Native Python throughout |
| Generated bash had escaping bugs (`${BASH_SOURCE}`) | No escaping traps |
| Fragile ref hardcoding | `find_ref_by_text()` dynamic lookup |

Real CLIs (ceair, 12306, xiaohongshu) need: custom JS extraction,
container-specific scrolling, Pillow image processing, polling loops.
None of this fits a declarative step model.

## The web2cli shared library

`references/web2cli/__init__.py` (also bundled in each site repo) — **generic
browser primitives only**:

- **`Browser`** — wraps agent-browser session commands:
  `open/click/fill/eval_value/snapshot/set_viewport/scroll_container`
- **`find_ref_by_text()`** — parse snapshot for element ref by visible text
- **`display_image()`** — Kitty protocol terminal images (with optional resize)
- **`detect_browser_tool()`** — checks that agent-browser is installed

**Site-specific logic** (selectors, extraction loops, filter rules) lives in
the site CLI, composed from these primitives. The library stays small and
generic.

## Browser session management

Sessions persist via agent-browser daemon. Key rules:
- Keep sessions alive across commands (don't close prematurely)
- **Never close an authenticated session without user confirmation**
- Multiple sessions simulate multiple users (isolated contexts)
- Use `--session-name` for cookie/localStorage persistence

## See Also

- [Decision Records](../decisions/README.md)
- [Project Structure](../structure.md)
- [Patterns](../../references/patterns.md)
