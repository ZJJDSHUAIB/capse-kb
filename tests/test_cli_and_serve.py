"""CLI smoke checks and the zero-dependency web server."""
from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ask_cli_answers_sql_question():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "ask.py"),
         "--ask", "2025Q4上海浦东国际机场综合得分是多少"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert proc.returncode == 0, proc.stderr
    assert "4.23" in proc.stdout
    assert "SQL" in proc.stdout


def test_ask_cli_accepts_shuorenhua_flag():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "ask.py"),
         "--说人话", "--ask", "2025Q4上海浦东国际机场综合得分是多少"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert proc.returncode == 0, proc.stderr
    assert "4.23" in proc.stdout


def test_serve_homepage_and_ask_endpoint():
    sys.path.insert(0, str(ROOT / "tools"))
    import serve

    server = HTTPServer(("127.0.0.1", 0), serve.处理)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
            html = resp.read().decode("utf-8")
            cookie = resp.headers.get("Set-Cookie", "")
        assert "CAPSE" in html
        assert "capse_sid=" in cookie

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/ask",
            data=json.dumps({"q": "2025Q4上海浦东国际机场综合得分是多少"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "Cookie": cookie.split(";")[0]},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        # Without an LLM key the agent may refuse or fail visibly; it must
        # still return a structured outcome rather than crash the handler.
        assert payload["结局"] in {"答", "反问", "答不出"}
        assert payload["问"]
    finally:
        server.shutdown()
        server.server_close()
        time.sleep(0.05)
