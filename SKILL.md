---
name: web2cli
description: Turn any website into a command-line tool by driving a real browser with agent-browser, then building a Python CLI package that wraps those interactions. Use when the user wants to automate a web workflow, create a CLI for a website, build a browser automation tool, or extract data from a web app.
allowed-tools: Bash(agent-browser:*) Bash(pip3:*) Bash(python3:*) Bash(npx:*) Bash(npm:*) read write edit
---

# web2cli — Websites → CLI Tools

Build Python CLI tools that drive real browsers to automate web workflows.
**Browser tool: agent-browser.**

## How it works

```
1. Explore    →  Use agent-browser to understand the site's login/interaction flow
2. Build      →  Create a Python package (click + rich) using the web2cli shared library
3. Test       →  Run the CLI, iterate with the user watching (--headed)
```

Unlike a "record clicks → emit script" approach, web2cli CLIs are **hand-written
Python** that call `agent-browser` commands. This handles real-world complexity:
QR logins, infinite scroll, JavaScript extraction, terminal image display.

## Prerequisites

```bash
# Browser tool
which agent-browser || npm install -g agent-browser
agent-browser install   # download Chromium

# Python CLI deps
pip3 install --break-system-packages click rich
```

## Architecture

**web2cli is a skill**, not an installable library. The skill repo contains
`web2cli/` — a directory of generic browser primitives that gets **copied**
into each site CLI project (just like any skill-provided helper code).

Each site CLI is a **standard standalone Python project**. The web2cli
library dir lives inside it as a sibling of the site package.

A typical site project layout (see [`../xhs/`](../xhs/) as example):

```
xhs/                          # the project repo
├── pyproject.toml           # click + rich deps, entry point
├── web2cli/                 # copied from the web2cli skill
│   └── __init__.py          # Browser, find_ref_by_text, display_image
└── xhs/                     # the importable package
    ├── cli.py               # click commands + site-specific helpers
    └── config.py            # URLs, session name, paths
```

The web2cli skill repo itself:

```
web2cli/                      # this repo (a normal skill)
├── SKILL.md                 # skill instructions
├── web2cli/                 # the library users copy into their project
│   └── __init__.py          # Browser, find_ref_by_text, display_image
├── references/
│   └── patterns.md          # QR login, scroll, extraction recipes
└── llm-wiki/                # architecture decisions
```

The user is free to modify their copied `web2cli/` — it's their code now.
This is just a normal Python project. The skill doesn't prescribe naming —
use whatever conventions fit.

### Dev setup for skill authors

While developing the web2cli skill alongside a site CLI (e.g. xhs), use a
**symlink** instead of a copy so edits propagate live:

```bash
cd /path/to/xhs
ln -s ../web2cli/web2cli web2cli   # gitignored in xhs
```

This is a dev convenience documented in the site project's AGENTS.md.

## The web2cli shared library

A directory of **generic browser primitives only** — no site-specific logic.
Copied into each site project (like any skill-provided helper code).

**What belongs in the library:**
- `Browser` — wraps agent-browser session commands
- `find_ref_by_text` — parse snapshot for element ref by visible text
- `display_image` — Kitty protocol terminal image display
- `detect_browser_tool` — precondition check

**What does NOT belong in the library:** anything site-specific —
selectors, extraction logic, scroll loops, filter rules. That lives in
the site CLI, composed from the primitives.

Users are free to modify their copied `web2cli/` — it's their code.

```python
from web2cli import Browser, display_image, find_ref_by_text

browser = Browser("session-name")   # wraps agent-browser session
browser.open("https://example.com")  # navigate
browser.click("@e5")                 # click by snapshot ref
browser.fill("@e3", "text")          # fill input
browser.eval_value("document.title") # eval JS, JSON-decoded result
browser.snapshot()                   # accessibility tree (for finding refs)
browser.scroll_container(".feed")    # scroll a container to bottom

# Find element ref dynamically (refs change across page loads)
ref = find_ref_by_text(browser, "搜索", "textbox")

# Display image in terminal (Kitty protocol — Ghostty/Kitty/WezTerm)
display_image("/tmp/qr.png", resize=4)
```

Site-specific logic (feed extraction, form parsing, etc.) is written in
the site CLI using these primitives. See [`../xhs/`](../xhs/) for examples.

## Browser session management

**Key principle: sessions persist via the agent-browser daemon. Keep them alive.**

```bash
# Open a named session (persists across CLI invocations)
agent-browser --session mysession open https://example.com

# Interact (same session stays alive)
agent-browser --session mysession snapshot
agent-browser --session mysession click @e5

# Close ONLY when truly done
agent-browser --session mysession close
```

**Never close an authenticated session without asking the user first.**
Closing loses login state. Multiple sessions can simulate multiple users:

```bash
agent-browser --session twitter-alice open https://twitter.com
agent-browser --session twitter-bob   open https://twitter.com   # isolated
```

## Building a new site CLI

### Step 1: Explore the site

Use `--headed` so you and the user can watch:

```bash
agent-browser --session <site> --headed open https://example.com
agent-browser --session <site> snapshot          # get element refs
agent-browser --session <site> eval "document.querySelector('.login-btn')?.className"
```

Take snapshots to find element refs. Refs are like `@e5`, `@e12`.
**Refs change across page loads** — always re-snapshot before interacting.

### Step 2: Create a standard Python project

Create a normal Python project with `pyproject.toml` and a package dir.
Copy the `web2cli/` directory from this skill into it (as a sibling of
your package). The user is free to modify their copy.

Look at [`../xhs/`](../xhs/) as a reference example — it's a complete
standalone project with `pyproject.toml`, the copied library, and the CLI
package.

### Step 3: Implement commands

Common patterns (see [references/](references/) for details):

- **QR login**: Extract QR from DOM → display via Kitty protocol → poll for login
- **Search**: Find search box ref dynamically → type → press Enter → extract results
- **Feed extraction**: Scroll container → collect unique post titles
- **Terminal images**: Kitty protocol via `display_image()`

### Step 4: Install and test

```bash
cd <project> && pip3 install --break-system-packages -e .
<command> --help
<command> login          # authenticate
<command> search "..."   # use it
```

Always test with `--headed` first so the user can verify browser behavior.

## Element ref handling

agent-browser snapshots produce refs like `@e5`. These are **ephemeral** —
they change when the page reloads or elements re-render.

**For stable targeting:**
1. Re-snapshot before each interaction: `browser.snapshot()`
2. Parse refs dynamically: `find_ref_by_text(browser, "搜索", "textbox")`
3. Use CSS selectors for persistent elements: `browser.eval("document.querySelector('#search-input')")`

**Never hardcode refs** in generated CLIs (e.g. `@e183`). They will break.

## Key lessons (learned from building xiaohongshu-cli)

1. **QR codes**: Extract from `<img>` src (base64 data URL), resize 4× with Pillow, display via Kitty protocol
2. **Infinite scroll**: Find the scrollable container (e.g. `.search-layout-wrapper`), set `scrollTop = scrollHeight`, poll with 2s delay
3. **Anti-bot**: Some sites flag headless browsers. Use `--headed` or persistent profiles
4. **Session persistence**: Closing the browser loses login. Use `--session-name` for cookie persistence
5. **Terminal images**: Kitty protocol (`\033_Ga=T,f=100,m=N;<base64>\033\\`) works in Ghostty/Kitty/WezTerm. ANSI color codes get stripped in captured output — use Kitty for real images

## References

- [patterns.md](references/patterns.md) — QR login, infinite scroll, terminal display recipes
- [../xhs/](../xhs/) — Complete working example (Xiaohongshu CLI)
- [agent-browser docs](https://github.com/badlogic/agent-browser)

## See also

- [llm-wiki/](llm-wiki/) — Architecture decisions and lessons learned
- [../ceair](../../ceair/) and [../12306](../../12306/) — Similar Python CLI projects for reference
