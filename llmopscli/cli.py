"""llmopscli 명령 진입점.

  llmopscli login --url https://<your-platform>/api [--username U] [--password P | --token T]
  llmopscli models list [--q 검색어] [--json]
  llmopscli models show <모델ID> [--json]
  llmopscli pools list [--json]
  llmopscli chat --model <서빙 별칭> "질문" [--system ...] [--max-tokens N] [--temperature T] [--json]
  llmopscli eval run --model <서빙 별칭> --dataset 평가셋.jsonl [--metric contains|exact] [--out 결과.json]

종료 코드: 0 성공 · 1 API 오류 · 2 사용법 오류 · 3 미로그인(401)
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import unicodedata
from typing import Any

from . import __version__, config
from .client import ApiError, Client
from .evaluate import answer_text, load_dataset, run_eval


def _client(args: argparse.Namespace) -> Client:
    url, token = config.resolve(getattr(args, "url", None), getattr(args, "token", None))
    return Client(url or "", token, timeout=getattr(args, "timeout", 120.0))


def _is_control(ch: str) -> bool:
    return ch not in "\n\t" and unicodedata.category(ch) == "Cc"


def _safe(text: Any, stream: Any) -> str:
    """서버가 준 글자를 터미널에 찍기 전에 제어 문자(ESC 등)를 뺀다. 파이프·파일로 나갈 때는 바꾸지 않는다."""
    text = str(text)
    return "".join(ch for ch in text if not _is_control(ch)) if stream.isatty() else text


def _print_json(obj: Any) -> None:
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    if sys.stdout.isatty():   # json 이 그대로 두는 0x7f~0x9f 도 \\uXXXX 로 적는다(값은 같다)
        text = "".join(f"\\u{ord(ch):04x}" if _is_control(ch) else ch for ch in text)
    print(text)


def _width(text: str) -> int:
    """터미널 표시 폭 — 한글·한자 등 전각(W·F)은 2칸. 글자 수로 맞추면 한글 열 머리에서 표가 어긋난다."""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def _pad(text: str, width: int) -> str:
    return text + " " * max(0, width - _width(text))


def _table(rows: list[dict], cols: list[tuple[str, str]]) -> None:
    if not rows:
        print("(없음)")
        return
    cells = [[_safe(r.get(k) if r.get(k) is not None else "-", sys.stdout) for k, _ in cols] for r in rows]
    if sys.stdout.isatty():
        cells = [[" ".join(c.split()) for c in row] for row in cells]   # 한 칸은 한 줄
    widths = [max(_width(h), *(_width(c[i]) for c in cells)) for i, (_, h) in enumerate(cols)]
    print("  ".join(_pad(h, w) for (_, h), w in zip(cols, widths)).rstrip())
    for c in cells:
        print("  ".join(_pad(v, w) for v, w in zip(c, widths)).rstrip())


# ---------------------------------------------------------------- 명령

def cmd_login(args: argparse.Namespace) -> int:
    cfg = config.load()
    url = args.url or os.environ.get("LLMOPS_URL") or cfg.get("url")
    if not url:
        print("서버 주소가 필요합니다: --url https://<your-platform>/api", file=sys.stderr)
        return 2
    # 이미 발급받은 토큰을 그대로 저장(검증은 /auth/me 로). 사용자명·비밀번호를 주지 않았으면 LLMOPS_TOKEN 환경변수도 받는다 —
    # 토큰을 argv(ps·/proc/<pid>/cmdline 에 보인다)에 싣지 않고 로그인할 수 있게.
    env_token = None if (args.username or args.password) else os.environ.get("LLMOPS_TOKEN")
    if args.token or env_token:
        token = args.token or env_token
        user = Client(url, token).me()
    else:
        username = args.username or os.environ.get("LLMOPS_USERNAME") or input("사용자명: ")
        password = args.password or os.environ.get("LLMOPS_PASSWORD") or getpass.getpass("비밀번호: ")
        res = Client(url).login(username, password)
        token, user = res["token"], res.get("user", {})
    p = config.save({"url": url.rstrip("/"), "token": token, "username": user.get("username")})
    print(_safe(f"로그인 완료: {user.get('username')} ({user.get('team') or '-'}) → {p}", sys.stdout))
    return 0


def cmd_whoami(args: argparse.Namespace) -> int:
    _print_json(_client(args).me())
    return 0


def cmd_models_list(args: argparse.Namespace) -> int:
    rows = _client(args).models(args.q)
    if args.json:
        _print_json(rows)
    else:
        _table(rows, [("id", "ID"), ("name", "이름"), ("status", "상태"), ("modality", "종류")])
    return 0


def cmd_models_show(args: argparse.Namespace) -> int:
    _print_json(_client(args).model(args.model_id))
    return 0


def cmd_pools_list(args: argparse.Namespace) -> int:
    res = _client(args).pools()
    if args.json:
        _print_json(res)
        return 0
    if not res.get("available", True):
        print(_safe(f"서빙 풀을 읽지 못했습니다: {res.get('error')}", sys.stderr), file=sys.stderr)
        return 1
    _table(res.get("pools", []), [("alias", "서빙 별칭(--model)"), ("pool_name", "풀"),
                                  ("model_name", "모델"), ("ready", "ready")])
    return 0


def cmd_chat(args: argparse.Namespace) -> int:
    prompt = " ".join(args.prompt) if args.prompt else sys.stdin.read()
    if not prompt.strip():
        print("질문이 비어 있습니다", file=sys.stderr)
        return 2
    messages = ([{"role": "system", "content": args.system}] if args.system else []) + \
               [{"role": "user", "content": prompt}]
    res = _client(args).chat(args.model, messages, max_tokens=args.max_tokens, temperature=args.temperature)
    if args.json:
        _print_json(res)
    else:
        print(_safe(answer_text(res), sys.stdout))
        usage = (res.get("response") or {}).get("usage") or {}
        print(_safe(f"\n[{res.get('alias')} · {res.get('latency_ms')} ms · tokens {usage.get('total_tokens', '-')}]",
                    sys.stderr), file=sys.stderr)
    return 0


def cmd_eval_run(args: argparse.Namespace) -> int:
    try:
        items = load_dataset(args.dataset)
    except (OSError, ValueError) as exc:
        print(f"평가셋을 읽지 못했습니다: {exc}", file=sys.stderr)
        return 2
    if args.limit:
        items = items[: args.limit]
    client = _client(args)
    result = run_eval(lambda m: client.chat(args.model, m, max_tokens=args.max_tokens, temperature=0),
                      items, metric=args.metric)
    result["summary"].update(model=args.model, dataset=os.path.basename(args.dataset))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    if args.json:
        _print_json(result)
    else:
        s = result["summary"]
        print(f"모델 {s['model']} · 평가셋 {s['dataset']} · 채점 {s['metric']}")
        print(f"정답 {s['correct']}/{s['graded']} (정확도 {s['accuracy']}) · 오류 {s['errors']} · "
              f"지연 p50 {s['latency_ms_p50']} ms")
        if args.out:
            print(f"문항별 결과: {args.out}")
    return 0 if result["summary"]["errors"] < result["summary"]["total"] else 1


# ---------------------------------------------------------------- 파서
#
EXIT_CODES = "종료 코드: 0 성공, 1 API 오류, 2 사용법 오류, 3 로그인 필요, 130 사용자 중단"

HELP = {
    "main": (
        "LLMOps 플랫폼에 배포된 모델을 사용하는 명령줄 도구입니다.\n\n"
        "시작하기:\n"
        "  1) llmopscli login --url https://<your-platform>/api\n"
        "  2) llmopscli pools list\n"
        "  3) llmopscli chat --model <별칭> \"질문\"\n\n"
        "명령별 도움말: llmopscli <명령> --help"
    ),
    "login": (
        "플랫폼에 로그인하고 주소와 토큰을 설정 파일에 저장합니다.\n"
        "토큰(LLMOPS_TOKEN 또는 --token)이나 아이디(--username)로 로그인합니다.\n\n"
        "출력: 로그인한 사용자, 팀, 설정 파일 경로"
    ),
    "whoami": "로그인한 사용자를 확인합니다.\n\n출력: 사용자 정보(JSON)",
    "models": "등록된 모델을 조회합니다.",
    "models list": (
        "등록된 모델 목록을 조회합니다.\n"
        "서빙 중인 모델의 별칭은 llmopscli pools list 로 확인합니다.\n\n"
        "출력: ID, 이름, 상태, 종류"
    ),
    "models show": "모델의 상세 정보를 조회합니다.\n\n출력: 모델 정보(JSON)",
    "pools": "서빙 중인 모델을 조회합니다.",
    "pools list": (
        "서빙 중인 모델과 별칭을 조회합니다.\n"
        "서빙 별칭은 chat 과 eval run 의 --model 에 사용합니다.\n\n"
        "출력: 서빙 별칭, 풀, 모델, 준비된 인스턴스 수"
    ),
    "chat": (
        "배포된 모델에 질문합니다. 질문을 생략하면 표준 입력을 읽습니다.\n\n"
        "출력: 모델의 답변. 응답 시간과 토큰 수는 표준 오류로 출력합니다."
    ),
    "eval": "모델을 평가합니다.",
    "eval run": (
        "평가셋으로 모델을 평가합니다.\n"
        "평가셋은 문항마다 prompt 와 expected 가 있는 JSONL 또는 JSON 배열입니다.\n\n"
        "채점 방식:\n"
        "  contains  답변에 정답이 포함되면 정답 (기본값)\n"
        "  exact     답변이 정답과 일치하면 정답\n\n"
        "출력: 정답 수, 정확도, 오류 수, 응답 시간"
    ),
}

EXAMPLES = {
    "main": "예:\n  llmopscli chat --model qwen3-1.7b \"대한민국의 수도는?\"",
    "login": "예:\n  llmopscli login --url https://llmops.example/api\n"
             "  llmopscli login --url https://llmops.example/api --username alice",
    "whoami": "예:\n  llmopscli whoami",
    "models list": "예:\n  llmopscli models list\n  llmopscli models list --q qwen --json",
    "models show": "예:\n  llmopscli models show 3f0c1a52-7c1e-4b7e-9d43-0a5c2f6e8b10",
    "pools list": "예:\n  llmopscli pools list\n  llmopscli pools list --json",
    "chat": "예:\n  llmopscli chat --model qwen3-1.7b \"대한민국의 수도는?\"\n"
            "  echo \"한 문장으로 자기소개\" | llmopscli chat --model qwen3-1.7b --max-tokens 64\n"
            "  llmopscli chat --model qwen3-1.7b --json \"2+3?\" > answer.json",
    "eval run": "예:\n  llmopscli eval run --model qwen3-1.7b --dataset q.jsonl --out result.json",
}


def _epilog(key: str) -> str:
    return (EXAMPLES.get(key, "") + "\n\n" + EXIT_CODES).strip()


def build_parser() -> argparse.ArgumentParser:
    fmt = argparse.RawDescriptionHelpFormatter
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--url", help="플랫폼 API 주소 (환경 변수 LLMOPS_URL)")
    common.add_argument("--token", help="인증 토큰 (환경 변수 LLMOPS_TOKEN 권장)")
    common.add_argument("--timeout", type=float, default=120.0, help="요청 제한 시간(초) (기본 120)")

    def sub_parser(parent, name: str, key: str, short: str):
        return parent.add_parser(name, parents=[common], help=short, description=HELP[key],
                                 epilog=_epilog(key), formatter_class=fmt)

    p = argparse.ArgumentParser(prog="llmopscli", description=HELP["main"], epilog=_epilog("main"), formatter_class=fmt)
    p.add_argument("--version", action="version", version=f"llmopscli {__version__}", help="버전 표시")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="<명령>")

    s = sub_parser(sub, "login", "login", "플랫폼 로그인")
    s.add_argument("--username", help="사용자 아이디")
    s.add_argument("--password", help="비밀번호 (생략하면 입력 요청, 환경 변수 LLMOPS_PASSWORD)")
    s.set_defaults(func=cmd_login)

    s = sub_parser(sub, "whoami", "whoami", "로그인한 사용자 확인")
    s.set_defaults(func=cmd_whoami)

    m = sub.add_parser("models", help="등록된 모델 조회", description=HELP["models"],
                       formatter_class=fmt).add_subparsers(dest="sub", required=True, metavar="<하위 명령>")
    s = sub_parser(m, "list", "models list", "등록된 모델 목록")
    s.add_argument("--q", help="검색어 (이름, 설명, 태그)")
    s.add_argument("--json", action="store_true", help="JSON 으로 출력")
    s.set_defaults(func=cmd_models_list)
    s = sub_parser(m, "show", "models show", "모델 상세 정보")
    s.add_argument("model_id", help="모델 ID")
    s.set_defaults(func=cmd_models_show)

    pl = sub.add_parser("pools", help="서빙 중인 모델 조회", description=HELP["pools"],
                        formatter_class=fmt).add_subparsers(dest="sub", required=True, metavar="<하위 명령>")
    s = sub_parser(pl, "list", "pools list", "서빙 중인 모델과 별칭 목록")
    s.add_argument("--json", action="store_true", help="JSON 으로 출력")
    s.set_defaults(func=cmd_pools_list)

    s = sub_parser(sub, "chat", "chat", "모델에 질문")
    s.add_argument("--model", required=True, help="서빙 별칭")
    s.add_argument("--system", help="시스템 프롬프트")
    s.add_argument("--max-tokens", type=int, default=512, help="최대 토큰 수 (기본 512)")
    s.add_argument("--temperature", type=float, help="샘플링 온도")
    s.add_argument("--json", action="store_true", help="전체 응답을 JSON 으로 출력")
    s.add_argument("prompt", nargs="*", help="질문 (생략하면 표준 입력)")
    s.set_defaults(func=cmd_chat)

    e = sub.add_parser("eval", help="모델 평가", description=HELP["eval"],
                       formatter_class=fmt).add_subparsers(dest="sub", required=True, metavar="<하위 명령>")
    s = sub_parser(e, "run", "eval run", "평가셋으로 모델 평가")
    s.add_argument("--model", required=True, help="서빙 별칭")
    s.add_argument("--dataset", required=True, help="평가셋 파일 (JSONL, JSON)")
    s.add_argument("--metric", choices=["contains", "exact"], default="contains", help="채점 방식 (기본 contains)")
    s.add_argument("--limit", type=int, help="평가할 문항 수")
    s.add_argument("--max-tokens", type=int, default=256, help="문항당 최대 토큰 수 (기본 256)")
    s.add_argument("--out", help="결과 저장 경로")
    s.add_argument("--json", action="store_true", help="전체 결과를 JSON 으로 출력")
    s.set_defaults(func=cmd_eval_run)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ApiError as exc:
        print(_safe(f"오류: {exc}", sys.stderr), file=sys.stderr)
        detail = exc.body.get("detail") if isinstance(exc.body, dict) else None
        if isinstance(detail, dict) and detail.get("code") == "POOL_NOT_SERVING":
            serving = detail.get("serving")
            now = f" 지금 서빙 중: {', '.join(map(str, serving))}." if isinstance(serving, list) and serving else ""
            print(_safe(f"--model 에는 서빙 별칭을 넣습니다.{now} 목록: llmopscli pools list", sys.stderr), file=sys.stderr)
        if exc.status == 401:
            print("로그인이 필요합니다: llmopscli login --url ...", file=sys.stderr)
            return 3
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
