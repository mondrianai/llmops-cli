#!/usr/bin/env python3
"""docs/commands.md 를 `llmopscli <명령> --help` 원문으로 만든다.

명령 설명은 llmopscli/cli.py 의 HELP·EXAMPLES 에 있다.
  python3 tools/gen_commands_doc.py            # docs/commands.md 갱신
  python3 tools/gen_commands_doc.py --check    # 어긋나면 1 (tests/test_docs.py 가 같은 검사를 한다)
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "commands.md"

COMMANDS = [[], ["login"], ["whoami"], ["models", "list"], ["models", "show"], ["pools", "list"], ["chat"], ["eval", "run"]]


def help_text(argv: list[str]) -> str:
    os.environ["COLUMNS"] = "100"      # argparse 줄바꿈 폭 고정 — 실행 환경마다 문서가 달라지지 않게
    from llmopscli import cli
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.suppress(SystemExit):
        cli.main([*argv, "--help"])
    return buf.getvalue().rstrip()


def render() -> str:
    parts = ["# 명령 참조", "",
             "각 명령의 설명은 `llmopscli <명령> --help`로도 볼 수 있습니다.", ""]
    for argv in COMMANDS:
        title = "llmopscli" + ("" if not argv else " " + " ".join(argv))
        parts += [f"## `{title}`", "", "```text", help_text(argv), "```", ""]
    return "\n".join(parts)


def main(argv: list[str]) -> int:
    text = render()
    if "--check" in argv:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("일치" if same else f"{OUT} 가 --help 와 다르다 — python3 tools/gen_commands_doc.py 로 다시 만든다")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"썼다: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
