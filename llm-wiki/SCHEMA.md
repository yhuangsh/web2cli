# Wiki Schema — web2cli

Per-project conventions for the web2cli skill builder.

## Domain

This wiki tracks the design, architecture, implementation decisions, and
learnings for `web2cli` — a pi skill that turns websites into command-line
tools. Covers: browser-automation learning, interaction recording/replay,
CLI code generation, session management, parameter inference, and test
patterns.

Out of scope: general browser automation — agent-browser is a standalone
CLI tool with its own docs.
general CLI tooling, non-web sources.

## Source buckets

- `references/` — agent-browser docs, project design notes
- `conversations/` — agent sessions, design discussions
- `code-references/` — generated CLI templates, example outputs

## Topic taxonomy

- `architecture/` — overall design, component relationships
- `sessions/` — browser session lifecycle, persistence, isolation
- `recording/` — how user interactions are captured and structured
- `codegen/` — how recordings become CLI tools (templates, parameter inference)
- `decisions/` — architecture decision records

## Page types

Standard types from SKILL.md: `concept`, `decision`, `bug`, `open-question`,
`source`, `reference`, `synthesis`, `stub`.

## Lint rules

- Stale-claim threshold: 30 days.
- Bidirectional links: if page A links to page B, page B must link back.
