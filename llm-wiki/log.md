# Operation Log

## [2026-06-15] init | Project scaffolding and wiki setup
- Created: llm-wiki/ structure (SCHEMA.md, index.md, log.md, raw-sources/index.md)
- Created: architecture/README.md — system design
- Created: sessions/README.md — session management
- Created: recording/README.md — interaction recording
- Created: codegen/README.md — code generation
- Created: decisions/README.md — architecture decisions

## [2026-06-15] build | SKILL.md + Extension + templates
- Created: SKILL.md — comprehensive web2cli skill instructions
- Created: web2cli.ts — extension with 9 custom tools (record, replay, generate, sessions)
- Created: templates/cli.sh — bash CLI template with parameter substitution
- Created: examples/twitter-search/ — worked example (recording + generated CLI)
- Created: .web2cli/config.json — default configuration
- Created: references/recording-schema.md — full recording JSON schema
- Created: AGENTS.md — pi context file for project
- Created: README.md — GitHub landing page
- Created: package.json — pi package manifest
- Created: llm-wiki/structure.md — file layout documentation

## [2026-06-15] refactor | Removed extension, went Python-first
- Deleted: web2cli.ts (TypeScript extension with 8 tools)
- Deleted: templates/cli.sh, references/recording-schema.md (codegen artifacts)
- Deleted: ~/.pi/agent/extensions/web2cli.ts symlink
- Rewrote: SKILL.md — now instructions-only, Python-first workflow
- Created: references/patterns.md — QR login, infinite scroll, extraction recipes
- Rewrote: AGENTS.md, README.md, package.json — removed extension references
- Updated: llm-wiki architecture/, decisions/, structure.md — ADR-2 supersedes extension
- Kept: recordings/ (working bash CLIs from development)
- Kept: python/ (shared library + xiaohongshu example)

Rationale: The extension's record-and-generate model couldn't handle real-world
complexity (QR login, infinite scroll, Kitty display). Real CLIs need hand-written
Python. Matches ceair/12306 pattern.

## [2026-06-15] simplify | Remove playwright-cli fallback
- Simplified: python/web2cli/__init__.py — Browser only wraps agent-browser
  (removed detect_browser_tool fallback, playwright-cli translation in _run(),
  --persistent and goto branches)
- Removed: self-referencing symlink web2cli/web2cli (was shadowing python/web2cli package)
- Updated: SKILL.md (allowed-tools, description, headers)
- Updated: README.md, AGENTS.md — agent-browser only
- Updated: llm-wiki architecture/, decisions/ (ADR-1 now sole backend),
  SCHEMA.md

Rationale: agent-browser works well. A fallback adds complexity for no benefit.

## [2026-06-15] extract | Moved xhs CLI to standalone repo
- Moved: python/xiaohongshu/ → ../xhs/xhs/ (renamed package, updated imports)
- Moved: python/web2cli/ → ../xhs/web2cli/ (bundled in xhs repo)
- Moved: recordings/xiaohongshu-* bash CLIs → ../xhs/legacy/
- Added: references/web2cli/ (reference copy of shared library for copying)
- Updated: SKILL.md, AGENTS.md, README.md — point to ../xhs/ as example
- Updated: llm-wiki structure.md, architecture/ — standalone repo model
- Uninstalled: xiaohongshu-cli package; Installed: xhs-cli from ../xhs/

Rationale: xhs is the first production CLI. It deserves its own working dir
and repo for continued feature development. Each site CLI is now a standalone
repo that bundles the web2cli library.

## [2026-06-15] refactor | Slim shared library, stop prescribing structure
- Removed: collect_feeds() from web2cli shared library (site-specific)
- Moved: collect_feeds() into ../xhs/xhs/cli.py as a local helper
- Library now contains only generic primitives: Browser, find_ref_by_text,
  display_image, detect_browser_tool (~170 lines)
- Updated: SKILL.md, AGENTS.md, README.md, references/patterns.md —
  don't prescribe <site-repo>/<site>/ structure; describe as "standard
  Python project"
- Updated: llm-wiki architecture/, structure.md — library boundary clarified

Rationale: collect_feeds bakes in Xiaohongshu selectors. The shared library
should only hold CLI-independent browser primitives. Site-specific extraction
logic belongs in the site CLI, composed from those primitives. Also: the
skill shouldn't dictate project layout — it's just a normal Python package.
