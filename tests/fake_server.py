"""단위 시험용 플랫폼 API 서버.

/auth/login·/auth/me·/models·/models/{id}·/chat/pools·/chat/pool 만 흉내 낸다. 답은 질문에 든 키워드로 정한다.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "fake-token"
USER = {"id": 1, "username": "alice", "role": "member", "team": "team-a", "org": "org"}
MODELS = [{"id": "11111111-1111-1111-1111-111111111111", "name": "qwen3-1.7b", "status": "ready",
           "modality": "text"}]
POOLS = [{"alias": "qwen3-1.7b", "pool_id": "7", "pool_name": "qwen-pool", "model_name": "qwen3-1.7b", "ready": 1}]
ANSWERS = {"수도": "대한민국의 수도는 서울입니다.", "2+3": "5"}


class _H(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 조용히
        pass

    def _send(self, code: int, obj) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _authed(self) -> bool:
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self._send(401, {"detail": "invalid or expired token"})
            return False
        return True

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):  # noqa: N802
        path = self.path.split("?")[0]
        if not self._authed():
            return
        if path == "/auth/me":
            return self._send(200, USER)
        if path == "/models":
            return self._send(200, MODELS)
        if path.startswith("/models/"):
            mid = path.rsplit("/", 1)[1]
            m = next((x for x in MODELS if x["id"] == mid), None)
            return self._send(200, dict(m, versions=[])) if m else self._send(404, {"detail": "model not found"})
        if path == "/chat/pools":
            return self._send(200, {"available": True, "pools": POOLS})
        self._send(404, {"detail": "not found"})

    def do_POST(self):  # noqa: N802
        body = self._body()
        if self.path == "/auth/login":
            if body.get("username") == "alice" and body.get("password") == "pw":
                return self._send(200, {"token": TOKEN, "user": USER})
            return self._send(401, {"detail": "invalid username or password"})
        if not self._authed():
            return
        if self.path == "/chat/pool":
            if body.get("alias") not in {p["alias"] for p in POOLS}:
                return self._send(404, {"detail": {"code": "POOL_NOT_SERVING", "serving": sorted(p["alias"] for p in POOLS),
                                                  "message": "서빙 중인 풀이 아닙니다"}})
            q = body["messages"][-1]["content"]
            ans = next((v for k, v in ANSWERS.items() if k in q), "모르겠습니다.")
            return self._send(200, {"alias": body["alias"], "pool_id": "7", "latency_ms": 3, "response": {
                "choices": [{"message": {"role": "assistant", "content": ans}}],
                "usage": {"total_tokens": 12}}})
        self._send(404, {"detail": "not found"})


def start() -> tuple[ThreadingHTTPServer, str]:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"
