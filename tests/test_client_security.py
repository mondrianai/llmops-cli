"""토큰 보호: 리다이렉트를 따라가지 않고, 원격 http 주소는 거절한다."""
import http.server
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from llmopscli.client import ApiError, Client

ROOT = Path(__file__).resolve().parents[1]


class _Redirect(http.server.BaseHTTPRequestHandler):
    seen_auth = []

    def do_GET(self):  # noqa: N802
        if self.path.startswith("/api/"):
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/leak")
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><head><title>Moved</title></head></html>")
        else:
            _Redirect.seen_auth.append(self.headers.get("Authorization"))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


def test_redirect_not_followed_token_not_forwarded():
    srv = http.server.HTTPServer(("127.0.0.1", 0), _Redirect)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        c = Client(f"http://127.0.0.1:{srv.server_port}/api", token="secret-token")
        with pytest.raises(ApiError) as ei:
            c.me()
        assert ei.value.status == 302
        assert _Redirect.seen_auth == []
        # 서버가 보낸 HTML 대신 이유와 새 주소를 안내한다
        assert "다른 주소" in str(ei.value) and "/leak" in str(ei.value)
        assert "<" not in str(ei.value)
    finally:
        srv.shutdown()


@pytest.mark.parametrize("code,location,expected", [
    (301, "https://new.example.com/api/auth/me", "https://new.example.com/api"),   # 요청 경로를 뗀 서버 주소를 안내한다
    (308, "https://new.example.com/api/auth/me", "https://new.example.com/api"),
    (301, None, "Moved Permanently"),                                             # 새 주소를 안 알려 준 경우
    (502, None, "Bad Gateway"),
])
def test_html_response_is_not_printed(code, location, expected):
    class Html(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(code)
            if location:
                self.send_header("Location", location)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"\r\n<html>\r\n<h1>nginx</h1></html>")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Html)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with pytest.raises(ApiError) as ei:
            Client(f"http://127.0.0.1:{srv.server_port}/api", token="secret-token").me()
        assert ei.value.status == code
        assert expected in str(ei.value) and "<" not in str(ei.value)
        assert "/auth/me" not in str(ei.value)
    finally:
        srv.shutdown()


def test_remote_http_rejected(monkeypatch):
    monkeypatch.delenv("LLMOPS_ALLOW_INSECURE", raising=False)
    with pytest.raises(ApiError):
        Client("http://example.com/api", token="t")


def test_remote_http_allowed_with_override(monkeypatch):
    monkeypatch.setenv("LLMOPS_ALLOW_INSECURE", "1")
    Client("http://example.com/api", token="t")


def test_https_and_loopback_ok():
    Client("https://example.com/api")
    Client("http://localhost:8080/api")


def test_loopback_request_bypasses_proxy():
    """로컬 http 주소는 프록시를 거치지 않는다 — 거치면 토큰이 프록시까지 평문으로 나간다."""
    seen = []

    class Proxy(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            seen.append(self.headers.get("Authorization"))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *a):
            pass

    proxy = http.server.HTTPServer(("127.0.0.1", 0), Proxy)
    threading.Thread(target=proxy.serve_forever, daemon=True).start()
    try:
        # 프록시 설정은 모듈을 읽을 때 정해지므로 새 프로세스에서 확인한다
        env = {k: v for k, v in os.environ.items() if k.lower() not in ("no_proxy", "http_proxy")}
        env["http_proxy"] = f"http://127.0.0.1:{proxy.server_port}"
        code = ("from llmopscli.client import ApiError, Client\n"
                "try:\n    Client('http://localhost:1/api', token='secret-token', timeout=3).me()\n"
                "except ApiError as e:\n    print(e.status)\n")
        r = subprocess.run([sys.executable, "-c", code], env=env, cwd=ROOT, capture_output=True, text=True, timeout=30)
        assert r.stdout.strip() == "0" and seen == []
    finally:
        proxy.shutdown()
