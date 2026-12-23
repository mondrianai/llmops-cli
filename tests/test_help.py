"""명령마다 --help 에 하는 일·출력·종료 코드·예가 있다."""
import pytest

from llmopscli import __version__, cli

COMMANDS = [["login"], ["whoami"], ["models", "list"], ["models", "show"], ["pools", "list"], ["chat"], ["eval", "run"]]


def _help(argv, capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main([*argv, "--help"])
    assert exc.value.code == 0
    return capsys.readouterr().out


@pytest.mark.parametrize("argv", COMMANDS, ids=lambda a: " ".join(a))
def test_every_command_help_explains_output(argv, capsys):
    out = _help(argv, capsys)
    assert "출력:" in out, "출력이 무엇인지 적혀 있어야 한다"
    assert "종료 코드: 0 성공" in out
    assert "예:" in out and "llmopscli " + argv[0] in out.rsplit("\n예:", 1)[1]


def test_top_help_lists_commands_and_first_steps(capsys):
    out = _help([], capsys)
    for name in ("login", "whoami", "models", "pools", "chat", "eval"):
        assert f"    {name}" in out
    assert "시작하기" in out and "llmopscli <명령> --help" in out


def test_specific_output_descriptions(capsys):
    assert "서빙 별칭, 풀, 모델, 준비된 인스턴스 수" in _help(["pools", "list"], capsys)
    chat = _help(["chat"], capsys)
    assert "출력: 모델의 답변" in chat and "표준 오류" in chat
    ev = _help(["eval", "run"], capsys)
    assert "정답 수, 정확도, 오류 수, 응답 시간" in ev
    assert "ID, 이름, 상태, 종류" in _help(["models", "list"], capsys)


def test_version(capsys):
    with pytest.raises(SystemExit):
        cli.main(["--version"])
    assert capsys.readouterr().out.strip() == f"llmopscli {__version__}"


def test_help_examples_match_real_parser():
    """예시 줄이 실제 파서로 파싱된다(문서와 동작이 어긋나지 않게)."""
    p = cli.build_parser()
    for argv in (["chat", "--model", "qwen3-1.7b", "대한민국의 수도는?"],
                 ["chat", "--model", "qwen3-1.7b", "--json", "2+3?"],
                 ["eval", "run", "--model", "qwen3-1.7b", "--dataset", "q.jsonl", "--out", "result.json"],
                 ["models", "list", "--q", "qwen", "--json"], ["pools", "list", "--json"]):
        assert p.parse_args(argv).func
