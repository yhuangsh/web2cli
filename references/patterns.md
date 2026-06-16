# Common patterns for browser-driven CLIs

Real-world recipes learned from building xiaohongshu-cli. Each pattern has
working code in [`../xhs/xhs/cli.py`](../../xhs/xhs/cli.py) and [`../xhs/web2cli/__init__.py`](../../xhs/web2cli/__init__.py).

## QR code login

Many Chinese sites (小红书, 12306, ceair) use QR scan login on web.

### Extract QR from DOM

```python
# The QR is usually an <img> with a base64 data URL src
qr_data_url = browser.eval_value(
    "document.querySelector('.qrcode-img')?.src || ''"
)
# Returns: "data:image/png;base64,iVBORw0KGgo..."

import base64
b64_data = qr_data_url.replace("data:image/png;base64,", "")
qr_bytes = base64.b64decode(b64_data)
Path("/tmp/qr.png").write_bytes(qr_bytes)
```

### Display in terminal

```python
from web2cli import display_image
# resize=4 makes it 4× larger for phone camera scanning
display_image("/tmp/qr.png", resize=4)
```

Uses Kitty image protocol (`\033_Ga=T,f=100,m=N;<base64>\033\\`).
Works in Ghostty, Kitty, WezTerm. Falls back to printing the file path.

### Poll for login confirmation

```python
import time
for _ in range(max_polls):
    check = browser.eval_value(
        "document.querySelector('.login-modal') === null ? 'ok' : 'no'"
    )
    if check == "ok":
        print("Logged in!")
        return
    time.sleep(3)
```

The exact selector depends on the site. Common patterns:
- Login modal disappears: `.login-modal`, `.reds-modal.login-modal`
- URL change: `location.href.includes('/home')`
- User element appears: `document.querySelector('.user-avatar')`

---

## Infinite scroll feed collection

Social feeds load more content as you scroll. The trick: find the right
scrollable container.

### Find the scrollable container

The page itself often doesn't scroll — a nested div does:

```python
# Check candidates
containers = browser.eval_value(
    "Array.from(document.querySelectorAll('[class*=layout],[class*=feed],[class*=scroll]'))"
    ".filter(e => e.scrollHeight > e.clientHeight + 10)"
    ".map(e => e.className).join(', ')"
)
```

For 小红书 search, it's `.search-layout-wrapper` (has `overflow-y: auto`).

### Resize viewport first

Some lazy-loaders use IntersectionObserver, which needs a tall viewport:

```python
browser.set_viewport(1200, 2000)
```

### Scroll and collect

Feed collection is **site-specific** — selectors, URL filters, and title
lengths all depend on the site. Write it in your CLI using the generic
primitives (`browser.scroll_container()`, `browser.eval_value()`):

```python
# In your CLI — not the shared library
JS_GET_FEEDS = (
    "var c=document.querySelector('.feeds-container');"
    "var links=c?c.querySelectorAll('a'):[];"
    "var t=[];"
    "for(var i=0;i<links.length;i++){"
    "var tx=(links[i].textContent||'').trim();var h=links[i].href||'';"
    "if(tx.length>8&&tx.length<60&&h.includes('search_result')){"
    "if(t.indexOf(tx)===-1)t.push(tx);}}"
    "t.join('||')"
)

feeds = []
seen = set()
for _ in range(80):
    raw = browser.eval_value(JS_GET_FEEDS)
    if raw:
        for title in raw.split("||"):
            if title not in seen:
                seen.add(title)
                feeds.append(title)
    if len(feeds) >= 200:
        break
    browser.scroll_container(".search-layout-wrapper")
    time.sleep(2)
```

See `../xhs/xhs/cli.py` (`collect_feeds` local helper) for the full pattern
with stall detection and progress callbacks.

---

## Dynamic element ref lookup

Snapshot refs (`@e5`, `@e12`) are **ephemeral** — they change across page
loads. Never hardcode them.

```python
from web2cli import find_ref_by_text

# Returns ref number as string, e.g. "183"
ref = find_ref_by_text(browser, "搜索或输入任何问题", "textbox")
if ref:
    browser.click(f"@e{ref}")
    browser.type(f"@e{ref}", "search query")
```

For elements without visible text, use CSS selectors via `eval`:

```python
browser.eval("document.querySelector('#search-input')?.click()")
```

---

## JavaScript extraction patterns

### Extract feed titles

```python
feeds = browser.eval_value("""
    var links = document.querySelectorAll('a');
    var titles = [];
    for (var i = 0; i < links.length; i++) {
        var text = links[i].textContent.trim();
        var href = links[i].href;
        if (text.length > 8 && text.length < 60
            && href.includes('search_result')
            && !href.includes('user/')) {
            if (titles.indexOf(text) === -1) titles.push(text);
        }
    }
    titles.join('||');
""")
# Returns a string separated by || — split in Python
```

### Extract AI/panel content

```python
ai_text = browser.eval_value(
    "document.querySelector('.ai-chat-section')?.textContent?.trim() || ''"
)
```

### Check page state

```python
title = browser.eval_value("document.title")
url = browser.eval_value("location.href")
is_logged_in = browser.eval_value(
    "document.querySelector('a[href*=\"user/profile\"]') ? true : false"
)
```

---

## Terminal image display (Kitty protocol)

```python
from web2cli import display_image

# Basic display
display_image("/tmp/screenshot.png")

# Resized (for QR codes that need to be scannable)
display_image("/tmp/qr.png", resize=4)
```

The Kitty protocol sends base64-encoded image data as escape sequences:
```
\033_Ga=T,f=100,m=1;<first_4096_chars>\033\\
\033_Ga=T,f=100,m=1;<next_4096_chars>\033\\
\033_Ga=T,f=100,m=0;<last_chunk>\033\\
```

**Important**: ANSI color codes (like `\033[38;2;r;g;bm`) get stripped when
output is captured (e.g. by pi's bash tool or piping). The Kitty protocol
works in real terminals (Ghostty/Kitty/WezTerm) but NOT through captured
output. For testing through automation, save to file instead.

---

## Python CLI structure (click + rich)

### Entry point

```python
# cli.py
import click
from rich.console import Console
from rich.panel import Panel

console = Console()

@click.group()
def cli():
    """Site CLI description."""
    pass

@cli.command()
@click.argument("query")
@click.option("--feeds", default=100, help="Number of feeds")
def search(query, feeds):
    """Search the site."""
    console.print(Panel(f"Search: {query}", style="bold blue"))
    # ... implementation

if __name__ == "__main__":
    cli()
```

### pyproject.toml

```toml
[project]
name = "site-cli"
version = "1.0.0"
dependencies = ["click>=8.1", "rich>=13.0"]

[project.scripts]
site = "site.cli:cli"
```

### Install

```bash
cd python && pip3 install --break-system-packages -e .
site --help
```
