"""설정 파일 — 서버 주소와 토큰. 우선순위: 명령 인자 > 환경변수(LLMOPS_URL·LLMOPS_TOKEN) > 설정 파일.

파일 위치: $LLMOPS_CONFIG 또는 ~/.config/llmops/config.json (권한 600 으로 쓴다 — 토큰이 들어 있다).
"""
from __future__ import annotations

import json
import os
import urllib.parse
from pathlib import Path


def path() -> Path:
    p = os.environ.get("LLMOPS_CONFIG")
    return Path(p) if p else Path.home() / ".config" / "llmops" / "config.json"


def load() -> dict:
    p = path()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(data: dict) -> Path:
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, p)
    return p


def _origin(url: str | None) -> tuple | None:
    """주소 비교용 (스킴, 호스트, 포트, 경로). 읽을 수 없는 주소면 None."""
    try:
        u = urllib.parse.urlsplit(url or "")
        port = u.port or {"http": 80, "https": 443}.get(u.scheme)
    except ValueError:
        return None
    return (u.scheme, u.hostname, port, u.path.rstrip("/")) if u.hostname else None


def resolve(url: str | None = None, token: str | None = None) -> tuple[str | None, str | None]:
    """설정 파일의 토큰은 발급받은 주소(cfg["url"])로 갈 때만 쓴다. 주소만 바꿔 실행했을 때 다른 서버로 새지 않게."""
    cfg = load()
    url = url or os.environ.get("LLMOPS_URL") or cfg.get("url")
    token = token or os.environ.get("LLMOPS_TOKEN")
    if not token and url and _origin(url) is not None and _origin(url) == _origin(cfg.get("url")):
        token = cfg.get("token")
    return url, token
