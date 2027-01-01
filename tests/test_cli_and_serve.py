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


def _serve():
    sys.path.insert(0, str(ROOT / "tools"))
    import serve

    server = HTTPServer(("127.0.0.1", 0), serve.处理)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return serve, server


def _post(port, cookie=None):
    headers = {"Content-Type": "application/json"}
    if cookie:
        headers["Cookie"] = cookie
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/ask",
        data=json.dumps({"q": "2025Q4上海浦东国际机场综合得分是多少"}).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
        set_cookie = resp.headers.get("Set-Cookie", "")
    return payload, set_cookie


def test_uncookied_post_gets_fresh_session_cookie():
    serve, server = _serve()
    try:
        serve._会话们.clear()
        port = server.server_address[1]
        payload, set_cookie = _post(port)
        assert payload["结局"] in {"答", "反问", "答不出"}
        assert "capse_sid=" in set_cookie
        sid = set_cookie.split("capse_sid=", 1)[1].split(";", 1)[0]
        assert len(sid) == 32
        assert all(ch in "0123456789abcdef" for ch in sid)
        assert "网页" not in serve._会话们
        assert sid in serve._会话们
    finally:
        server.shutdown()
        server.server_close()


def test_two_cookies_keep_separate_sessions():
    serve, server = _serve()
    try:
        serve._会话们.clear()
        port = server.server_address[1]
        sid_a = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        sid_b = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        _post(port, f"capse_sid={sid_a}")
        _post(port, f"capse_sid={sid_b}")
        assert sid_a in serve._会话们
        assert sid_b in serve._会话们
        assert serve._会话们[sid_a][0] is not serve._会话们[sid_b][0]
    finally:
        server.shutdown()
        server.server_close()


def test_invalid_cookie_is_replaced():
    serve, server = _serve()
    try:
        serve._会话们.clear()
        port = server.server_address[1]
        _payload, set_cookie = _post(port, "capse_sid=not-a-valid-session")
        assert "capse_sid=" in set_cookie
        sid = set_cookie.split("capse_sid=", 1)[1].split(";", 1)[0]
        assert sid != "not-a-valid-session"
        assert "not-a-valid-session" not in serve._会话们
        assert sid in serve._会话们
    finally:
        server.shutdown()
        server.server_close()
