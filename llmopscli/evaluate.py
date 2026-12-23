"""`llmopscli eval run` — 평가셋(JSONL·JSON) 문항마다 배포 모델을 불러 정답 일치를 센다.

문항 형식(한 줄에 하나, JSON 배열도 받는다):
  {"prompt": "질문", "expected": "정답"}            # input/question, answer/gold 도 같은 뜻
  {"messages": [...], "expected": "정답"}           # 대화형
채점:
  exact    — 공백·대소문자 정규화 후 완전 일치
  contains — 정답 문자열이 응답 안에 있음 (기본)
"""
from __future__ import annotations

import json
import re
import time
from typing import Any, Callable

PROMPT_KEYS = ("prompt", "input", "question")
EXPECTED_KEYS = ("expected", "answer", "gold", "output")


def load_dataset(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    stripped = text.lstrip()
    if stripped.startswith("["):
        items = json.loads(stripped)
    else:
        items = [json.loads(line) for line in text.splitlines() if line.strip()]
    out = []
    for n, it in enumerate(items, 1):
        if not isinstance(it, dict):
            raise ValueError(f"{n}번 문항이 객체가 아닙니다")
        if isinstance(it.get("messages"), list) and it["messages"]:
            messages = it["messages"]
        else:
            prompt = next((it[k] for k in PROMPT_KEYS if it.get(k)), None)
            if prompt is None:
                raise ValueError(f"{n}번 문항에 prompt(또는 input·question·messages)가 없습니다")
            messages = [{"role": "user", "content": str(prompt)}]
        expected = next((it[k] for k in EXPECTED_KEYS if it.get(k) is not None), None)
        out.append({"id": it.get("id", n), "messages": messages,
                    "expected": None if expected is None else str(expected)})
    if not out:
        raise ValueError("평가셋이 비어 있습니다")
    return out


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def score(answer: str, expected: str | None, metric: str) -> bool | None:
    if expected is None:
        return None
    if metric == "exact":
        return _norm(answer) == _norm(expected)
    return _norm(expected) in _norm(answer)


def answer_text(resp: dict) -> str:
    """POST /chat/pool 비스트리밍 응답 → 모델 답 문자열."""
    data = resp.get("response", resp) if isinstance(resp, dict) else {}
    try:
        return str(data["choices"][0]["message"].get("content") or "")
    except (KeyError, IndexError, TypeError, AttributeError):
        return ""


def run_eval(chat: Callable[[list[dict]], dict], items: list[dict], metric: str = "contains",
             clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """chat(messages) → /chat/pool 응답. 문항별 결과와 요약을 돌려준다. 호출 실패는 그 문항만 error 로 남긴다."""
    rows = []
    for it in items:
        t0 = clock()
        # prompt 를 싣는다 — 결과 파일만 보고 틀린 문항을 찾을 수 있게
        user_turns = [m.get("content") for m in it["messages"] if isinstance(m, dict) and m.get("role") == "user"]
        row: dict[str, Any] = {"id": it["id"], "prompt": user_turns[-1] if user_turns else None, "expected": it["expected"]}
        try:
            resp = chat(it["messages"])
            ans = answer_text(resp)
            row.update(answer=ans, correct=score(ans, it["expected"], metric))
        except Exception as exc:  # noqa: BLE001 — 한 문항 실패가 평가 전체를 멈추지 않는다
            row.update(answer=None, correct=None, error=str(exc)[:300])
        row["latency_ms"] = int((clock() - t0) * 1000)
        rows.append(row)
    graded = [r for r in rows if r.get("correct") is not None]
    correct = sum(1 for r in graded if r["correct"])
    lat = sorted(r["latency_ms"] for r in rows)
    summary = {
        "metric": metric,
        "total": len(rows),
        "graded": len(graded),
        "correct": correct,
        "errors": sum(1 for r in rows if "error" in r),
        "accuracy": round(correct / len(graded), 4) if graded else None,
        "latency_ms_p50": lat[len(lat) // 2] if lat else None,
        "latency_ms_max": lat[-1] if lat else None,
    }
    return {"summary": summary, "items": rows}
