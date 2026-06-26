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
        # Request-throttle gate: minimum spacing between request-triggering
        # actions (set by xhs via --req-gap). 0 = disabled (default).
        self._req_gap_ms: int = 0
        import time as _t
        self._last_action_time: float = 0.0
        self._time = _t  # stash for the gate, avoid repeated imports

    def _gate(self) -> None:
        """Sleep just enough so consecutive actions are spaced >= _req_gap_ms apart.

        Call this at the start of any method that triggers server requests
        (open, goto, click, fill, type, press, eval, eval_value,
        scroll_container, scrollintoview). Pure-info methods (snapshot,
        screenshot, set_viewport, close) skip it. No-op when _req_gap_ms == 0.
        """
        gap = self._req_gap_ms
        if gap <= 0:
            return
        now = self._time.monotonic()
        elapsed_ms = (now - self._last_action_time) * 1000.0
        wait_ms = gap - elapsed_ms
        if wait_ms > 0:
            self._time.sleep(wait_ms / 1000.0)
        self._last_action_time = self._time.monotonic()

    def _run(self, *args: str, timeout: int = 30, retries: int = 1) -> subprocess.CompletedProcess:
        cmd = ["agent-browser", "--session", self.session, *args]
        last_exc = None
        for attempt in range(retries + 1):
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
                # Surface agent-browser's 'option ignored' warnings to stderr instead of
                # discarding them. Without this, '--headed ignored' / '--user-agent
                # ignored' / '--args ignored' on an already-running daemon are silent,
                # and callers believe their flag took effect when it didn't.
                if r.stderr:
                    import sys as _sys
                    _sys.stderr.write(r.stderr)
                    _sys.stderr.flush()
                return r
            except subprocess.TimeoutExpired as e:
                last_exc = e
                if attempt < retries:
                    import time as _t
                    _t.sleep(2)  # brief backoff before retry
                    continue
                raise
        raise last_exc  # unreachable, but satisfies type checkers

    def _session_exists(self) -> bool:
        """Return True if agent-browser currently has a live browser for this session.

        Used by open() to decide between a launch open (with flags) and a bare
        navigation open. agent-browser silently ignores launch flags
        (--headed/--user-agent/--args) on an already-running daemon AND, when
        the new flags differ from how the session was originally launched,
        RELAUNCHES the session with defaults — killing the existing window.
        So once a session exists we must navigate with NO launch flags and
        inherit whatever the session was started with.
        """
        try:
            r = subprocess.run(
                ["agent-browser", "session", "list"],
                capture_output=True, text=True, timeout=10,
            )
        except Exception:
            return False
        for line in r.stdout.splitlines():
            if line.strip().lstrip("\u2192-> ").strip() == self.session:
                return True
        return False

    def open(self, url: str, *, headed: bool = False) -> str:
        self._gate()
        # If a session is already running, navigate with a BARE open (no
        # launch flags). Passing launch flags here would either be ignored
        # or trigger an unwanted relaunch that loses the original headedness /
        # disguise config. Launch flags belong only at session creation.
        if self._session_exists():
            r = self._run("open", url, timeout=60, retries=2)
            return r.stdout.strip()
        args: list[str] = ["open", url]
        if headed:
            args.append("--headed")
        if hasattr(self, '_ua') and self._ua:
            args.extend(["--user-agent", self._ua])
        # Chrome launch flags via --args (the only form agent-browser honors;
        # bare --flag=value is silently ignored). Comma-separated per the
        # agent-browser contract. Always pass --no-sandbox: it is required
        # in containers/VMs/most Linux servers (Chrome refuses to start
        # otherwise) and a harmless no-op on macOS/desktop.
        chrome_flags = ["--no-sandbox"]
        if hasattr(self, '_disable_blink') and self._disable_blink:
            # Hides navigator.webdriver (verified: webdriver true -> false).
            chrome_flags.append("--disable-blink-features=AutomationControlled")
        args.extend(["--args", ",".join(chrome_flags)])
        r = self._run(*args, timeout=60, retries=2)
        return r.stdout.strip()

    def goto(self, url: str) -> str:
        self._gate()
        r = self._run("open", url, timeout=60, retries=2)
        return r.stdout.strip()

    def click(self, selector: str) -> str:
        self._gate()
        r = self._run("click", selector, timeout=15)
        return r.stdout.strip()

    def fill(self, selector: str, value: str) -> str:
        self._gate()
        r = self._run("fill", selector, value, timeout=15)
        return r.stdout.strip()

    def type(self, selector: str, value: str) -> str:
        self._gate()
        r = self._run("type", selector, value, timeout=15)
        return r.stdout.strip()

    def press(self, key: str) -> str:
        self._gate()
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
        self._gate()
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
        self._gate()
        self.eval(f"var s=document.querySelector('{selector}');if(s)s.scrollTop=s.scrollHeight")

    def scrollintoview(self, selector: str) -> str:
        """Scroll an element into view (useful before clicking off-screen elements)."""
        self._gate()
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
