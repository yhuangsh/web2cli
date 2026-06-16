"""
web2cli — shared library for browser-driven CLI tools.

Generic browser primitives only. Site-specific extraction logic belongs in
the site CLI, composed from these primitives.

Provides:
  - Browser: wraps agent-browser session commands
  - find_ref_by_text: parse snapshot for element ref by visible text
  - display_image: Kitty protocol terminal image display
  - detect_browser_tool: precondition check
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def detect_browser_tool() -> str:
    """Return 'agent-browser', or raise if not installed."""
    if shutil.which("agent-browser"):
        return "agent-browser"
    raise RuntimeError(
        "agent-browser not found. "
        "Install: npm install -g agent-browser && agent-browser install"
    )


class Browser:
    """Thin wrapper over agent-browser session commands."""

    def __init__(self, session: str):
        self.session = session

    def _run(self, *args: str, timeout: int = 30) -> subprocess.CompletedProcess:
        cmd = ["agent-browser", "--session", self.session, *args]
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

    def open(self, url: str, *, headed: bool = False) -> str:
        args: list[str] = []
        if headed:
            args.append("--headed")
        args.extend(["open", url])
        r = self._run(*args, timeout=30)
        return r.stdout.strip()

    def goto(self, url: str) -> str:
        r = self._run("open", url, timeout=20)
        return r.stdout.strip()

    def click(self, selector: str) -> str:
        r = self._run("click", selector, timeout=15)
        return r.stdout.strip()

    def fill(self, selector: str, value: str) -> str:
        r = self._run("fill", selector, value, timeout=15)
        return r.stdout.strip()

    def type(self, selector: str, value: str) -> str:
        r = self._run("type", selector, value, timeout=15)
        return r.stdout.strip()

    def press(self, key: str) -> str:
        r = self._run("press", key, timeout=15)
        return r.stdout.strip()

    def wait(self, ms_or_selector: str) -> str:
        r = self._run("wait", ms_or_selector, timeout=60)
        return r.stdout.strip()

    def snapshot(self) -> str:
        r = self._run("snapshot", timeout=15)
        return r.stdout

    def screenshot(self, path: str | None = None) -> str:
        args = ["screenshot"]
        if path:
            args.extend(["--filename", path])
        r = self._run(*args, timeout=15)
        return r.stdout.strip()

    def eval(self, js: str) -> str:
        """Evaluate JavaScript, return raw stdout (may be JSON-quoted)."""
        r = self._run("eval", js, timeout=20)
        return r.stdout.strip()

    def eval_value(self, js: str) -> Any:
        """Evaluate JavaScript and return a parsed Python value (JSON-decoded)."""
        raw = self.eval(js)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            return raw

    def set_viewport(self, width: int, height: int) -> str:
        r = self._run("set", "viewport", str(width), str(height), timeout=10)
        return r.stdout.strip()

    def scroll_container(self, selector: str) -> None:
        """Scroll a specific container to its bottom (for infinite scroll)."""
        self.eval(f"var s=document.querySelector('{selector}');if(s)s.scrollTop=s.scrollHeight")

    def scrollintoview(self, selector: str) -> str:
        """Scroll an element into view (useful before clicking off-screen elements)."""
        r = self._run("scrollintoview", selector, timeout=10)
        return r.stdout.strip()

    def close(self) -> str:
        r = self._run("close", timeout=10)
        return r.stdout.strip()


def find_ref_by_text(browser: Browser, text: str, element_type: str = "textbox") -> str | None:
    """Parse snapshot to find an element ref by its visible text.

    Returns the ref number (e.g. '183') or None if not found.
    """
    snapshot = browser.snapshot()
    pattern = rf'{element_type} "{re.escape(text)}" \[ref=e(\d+)\]'
    m = re.search(pattern, snapshot)
    return m.group(1) if m else None


def display_image(path: str | Path, *, resize: int = 1) -> bool:
    """Display an image in the terminal via Kitty protocol.

    Returns True if displayed, False if unsupported.
    """
    term = os.environ.get("TERM", "")
    term_program = os.environ.get("TERM_PROGRAM", "")
    supports_kitty = (
        term_program in ("ghostty", "kitty", "WezTerm")
        or term.startswith("xterm-kitty")
    )

    if not supports_kitty:
        return False

    import base64
    from io import BytesIO

    p = Path(path)
    if not p.exists():
        return False

    data_bytes = p.read_bytes()

    # Optionally resize for better scanning
    if resize > 1:
        try:
            from PIL import Image

            img = Image.open(p).convert("RGBA")
            w, h = img.size
            img = img.resize((w * resize, h * resize), Image.NEAREST)
            buf = BytesIO()
            img.save(buf, format="PNG")
            data_bytes = buf.getvalue()
        except ImportError:
            pass  # Pillow not available, use original

    data = base64.b64encode(data_bytes).decode()
    while data:
        chunk = data[:4096]
        data = data[4096:]
        more = 1 if data else 0
        sys.stdout.write(f"\033_Ga=T,f=100,m={more};{chunk}\033\\")
    sys.stdout.write("\n")
    sys.stdout.flush()
    return True
