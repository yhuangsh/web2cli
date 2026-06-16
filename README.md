# web2cli — Websites → CLI Tools

Build Python CLI tools that drive real browsers to automate web workflows.

**Browser tool: agent-browser.**

## Quick Start

```bash
# 1. Explore the site with a headed browser
agent-browser --session mysite --headed open https://example.com

# 2. Build a Python CLI (see ../xhs/ for a complete example)
cd python && pip3 install --break-system-packages -e .

# 3. Use it
xhs login          # QR code login
xhs search "宝马x3" # search + extract feeds
```

## How It Works

Unlike "record clicks → emit script" tools, web2cli CLIs are **hand-written
Python** that call `agent-browser` commands via the shared `web2cli` library.
This handles real-world complexity: QR logins, infinite scroll, JavaScript
extraction, terminal image display.

```
<site-repo>/                  # standalone repo per site
├── pyproject.toml           # Package manifest
├── web2cli/                 # Bundled shared library (copied from this skill)
│   └── __init__.py          # Browser, find_ref_by_text, display_image
└── <site>/                  # Site-specific CLI
    ├── cli.py               # click commands: login, search
    └── config.py            # URLs, session, paths
```

## The web2cli Library

```python
from web2cli import Browser, display_image, find_ref_by_text

browser = Browser("session-name")    # wraps agent-browser session
browser.open("https://example.com")
browser.click("@e5")
browser.eval_value("document.title")  # JSON-decoded JS result
browser.scroll_container(".feed")     # scroll to trigger lazy load

display_image("/tmp/qr.png", resize=4)         # Kitty protocol
```

## Example: Xiaohongshu CLI

```bash
xhs login                     # QR code → scan with phone → confirm
xhs search "宝马x3"           # default 100 feeds
xhs search "宝马x3" --feeds 200 --headed
xhs search "奔驰GLC" -o ./out # custom output dir
```

Outputs:
- `ai-info.md` — AI-generated summary (点点)
- `feeds.md` — Feed post titles

## Installation

This is a pi skill. Install from this directory:

```bash
pi install git:github.com/<user>/web2cli
```

Or link locally:

```bash
ln -s /path/to/web2cli ~/.pi/agent/skills/web2cli
```

## Key Lessons

- **Sessions persist** via agent-browser daemon — keep them alive, never close authenticated sessions
- **Refs are ephemeral** (`@e5` changes across page loads) — always re-snapshot, use `find_ref_by_text()`
- **Kitty protocol** for terminal images (Ghostty/Kitty/WezTerm) — ANSI codes get stripped in captured output
- **Infinite scroll** needs the right container (e.g. `.search-layout-wrapper`), not `window.scroll()`

## See Also

- [SKILL.md](SKILL.md) — Detailed skill instructions
- [references/patterns.md](references/patterns.md) — QR login, scroll, extraction recipes
- [../xhs/](../xhs/) — Complete working CLI (first tool built with this skill)
- [llm-wiki/](llm-wiki/) — Architecture decisions
