"""플랫폼 API 공개 API 클라이언트 (표준 라이브러리 urllib).

인증은 `POST /auth/login` 이 주는 Bearer 토큰이다. 플랫폼 웹 화면과 같은 API 를 같은 권한(팀 범위)으로 부른다.
base_url 은 플랫폼 API 루트다 — 보통 `https://<your-platform>/api`.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class ApiError(Exception):
    """HTTP 4xx·5xx 또는 연결 실패. status=0 이면 연결 실패."""

    def __init__(self, status: int, message: str, body: Any = None):
        super().__init__(f"HTTP {status}: {message}" if status else message)
        self.status = status
        self.body = body


def _detail(body: Any) -> str:
    if isinstance(body, dict):
        d = body.get("detail", body.get("user_message", body))
        if isinstance(d, dict):
            return str(d.get("message") or d)
        return str(d)
    return str(body)[:300]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """리다이렉트를 따라가지 않는다 — urllib 은 리다이렉트 때 Authorization 헤더를 새 주소로 그대로 보낸다."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        err = urllib.error.HTTPError(req.full_url, code, msg, headers, fp)
        err.newurl = newurl
        raise err


_OPENER = urllib.request.build_opener(_NoRedirect)
# 로컬 주소는 http 를 허용하므로 프록시를 거치지 않는다 — 거치면 토큰이 프록시까지 평문으로 나간다.
_LOCAL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
_LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def _check_base_url(base_url: str) -> None:
    """https 가 아니면 거절한다(토큰이 평문으로 나감). 로컬 주소와 LLMOPS_ALLOW_INSECURE=1 은 예외."""
    u = urllib.parse.urlsplit(base_url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ApiError(0, f"서버 주소 형식이 아닙니다: {base_url}")
    if u.scheme == "http" and u.hostname not in _LOOPBACK and os.environ.get("LLMOPS_ALLOW_INSECURE") != "1":
        raise ApiError(0, "http 주소에는 토큰을 보내지 않습니다. https 주소를 쓰세요"
                          " (꼭 필요하면 LLMOPS_ALLOW_INSECURE=1).")


class Client:
    def __init__(self, base_url: str, token: str | None = None, timeout: float = 120.0):
        if not base_url:
            raise ApiError(0, "서버 주소가 없습니다. `llmopscli login --url ...` 또는 LLMOPS_URL 을 지정하세요.")
        _check_base_url(base_url)
        self.base_url = base_url.rstrip("/")
        self.token = token
        self._opener = _LOCAL_OPENER if urllib.parse.urlsplit(base_url).hostname in _LOOPBACK else _OPENER
        self.timeout = timeout

    def request(self, method: str, path: str, body: Any = None, query: dict | None = None) -> Any:
        url = self.base_url + path
        if query:
            q = {k: v for k, v in query.items() if v is not None}
            if q:
                url += "?" + urllib.parse.urlencode(q)
        data = None
        headers = {"Accept": "application/json", "User-Agent": "llmopscli"}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with self._opener.open(req, timeout=self.timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            newurl = getattr(exc, "newurl", None)
            if newurl:
                target = newurl[:-len(path)] if newurl.endswith(path) else newurl
                raise ApiError(exc.code, f"서버가 다른 주소로 넘기려 합니다({target}). 토큰 보호를 위해 따라가지 않았습니다."
                                         " 이 주소가 맞으면 서버 주소를 바꿔 다시 실행하세요.") from None
            raw = exc.read()
            try:
                parsed = json.loads(raw.decode("utf-8", "replace"))
            except ValueError:
                parsed = raw.decode("utf-8", "replace")
                if parsed.lstrip().startswith("<"):   # 플랫폼이 아닌 웹 서버의 HTML 오류 화면
                    parsed = str(exc.reason)
            raise ApiError(exc.code, _detail(parsed), parsed) from None
        except (urllib.error.URLError, OSError) as exc:
            raise ApiError(0, f"서버에 연결하지 못했습니다: {url} ({exc})") from None
        if not raw:
            return None
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError:
            return raw.decode("utf-8", "replace")

    # ---- 명령별 호출
    def login(self, username: str, password: str) -> dict:
        return self.request("POST", "/auth/login", {"username": username, "password": password})

    def me(self) -> dict:
        return self.request("GET", "/auth/me")

    def models(self, q: str | None = None) -> list:
        return self.request("GET", "/models", query={"q": q})

    def model(self, model_id: str) -> dict:
        return self.request("GET", f"/models/{urllib.parse.quote(model_id, safe='')}")

    def pools(self) -> dict:
        return self.request("GET", "/chat/pools")

    def chat(self, alias: str, messages: list[dict], **params: Any) -> dict:
        body = {"alias": alias, "messages": messages, "stream": False}
        body.update({k: v for k, v in params.items() if v is not None})
        return self.request("POST", "/chat/pool", body)
