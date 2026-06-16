---
title: Project Structure
type: reference
updated: 2026-06-15
sources:
  - project-design
---

# Project Structure

```
web2cli/                        # This skill (instructions + patterns)
├── SKILL.md                     # (Required) Skill entry point.
│                                # Agent reads this when web2cli triggers.
│                                # Python-first workflow: explore → build → test
│
├── AGENTS.md                    # Context file for pi when working in this
│                                # project. Loaded automatically.
│
├── README.md                    # GitHub landing page.
│
├── package.json                 # Pi package manifest (skills only).
│
├── references/
│   ├── patterns.md              # Recipes: QR login, infinite scroll, JS
│   │                            # extraction, terminal display, click+rich CLI.
│   └── web2cli/                 # Reference copy of the shared library to copy
│       ├── __init__.py          #   into each site repo: Browser, find_ref,
│       └── lib.py               #   display_image, find_ref_by_text
│
└── llm-wiki/                    # Knowledge base
    ├── SCHEMA.md
    ├── index.md
    ├── log.md
    ├── structure.md             # This file
    ├── architecture/            # Design overview
    └── decisions/               # Architecture Decision Records

../xhs/                          # First CLI built with this skill (standalone repo)
├── pyproject.toml
├── web2cli/                     # Bundled copy of the shared library
└── xhs/                         # Xiaohongshu CLI
    ├── cli.py
    └── config.py
```

## Design Principles

1. **SKILL.md is instructions, not tools.** The agent uses built-in `bash`,
   `read`, `write`, `edit` to build CLIs. No custom extension tools.

2. **Python-first.** Site CLIs are real Python packages with `pyproject.toml`,
   not generated scripts. Matches ceair/12306 pattern.

3. **Shared library.** `web2cli/` provides generic browser primitives
   (`Browser`, `find_ref_by_text`, `display_image`) — copied into each site
   project. Users may modify their copy. Site-specific logic lives in the CLI.

4. **The extension is gone.** The original TypeScript extension with
   record/generate/replay tools was removed (see ADR-2 in decisions/).

5. **Each site is a standalone repo.** Example: `../xhs/` bundles the web2cli
   library and the Xiaohongshu CLI together.

## What was removed

- `web2cli.ts` — TypeScript extension (deleted, see ADR-2)
- `python/` — moved to `../xhs/` (first standalone CLI repo)
- `templates/cli.sh` — bash codegen template (obsolete)
- `references/recording-schema.md` — JSON recording schema (obsolete)
- Extension symlink in `~/.pi/agent/extensions/` (removed)
