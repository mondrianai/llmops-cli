import io
import json

import pytest

from llmopscli import cli, config
from llmopscli.evaluate import load_dataset, run_eval, score
from fake_server import start


@pytest.fixture()
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("LLMOPS_CONFIG", str(tmp_path / "cfg.json"))
    for k in ("LLMOPS_URL", "LLMOPS_TOKEN", "LLMOPS_USERNAME", "LLMOPS_PASSWORD"):
        monkeypatch.delenv(k, raising=False)
    srv, url = start()
    yield url
    srv.shutdown()


def _login(url):
    assert cli.main(["login", "--url", url, "--username", "alice", "--password", "pw"]) == 0


def test_login_saves_token_with_0600(server, tmp_path):
    _login(server)
    data = json.loads((tmp_path / "cfg.json").read_text())
    assert data["token"] == "fake-token" and data["url"] == server
    assert oct((tmp_path / "cfg.json").stat().st_mode & 0o777) == "0o600"


def test_login_bad_password_exit_3(server, capsys):
    assert cli.main(["login", "--url", server, "--username", "alice", "--password", "x"]) == 3
    assert "invalid username or password" in capsys.readouterr().err


def test_unauthenticated_exit_3(server):
    assert cli.main(["models", "list", "--url", server]) == 3


def test_models_list_and_show(server, capsys):
    _login(server)
    capsys.readouterr()
    assert cli.main(["models", "list"]) == 0
    assert "qwen3-1.7b" in capsys.readouterr().out
    assert cli.main(["models", "list", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["status"] == "ready"
    assert cli.main(["models", "show", "11111111-1111-1111-1111-111111111111"]) == 0
    assert json.loads(capsys.readouterr().out)["versions"] == []
    assert cli.main(["models", "show", "nope"]) == 1


def test_pools_and_chat(server, capsys):
    _login(server)
    capsys.readouterr()
    assert cli.main(["pools", "list"]) == 0
    assert "qwen-pool" in capsys.readouterr().out
    assert cli.main(["chat", "--model", "qwen3-1.7b", "대한민국의", "수도는?"]) == 0
    assert "서울" in capsys.readouterr().out
    assert cli.main(["chat", "--model", "nope", "hi"]) == 1
    err = capsys.readouterr().err
    assert "서빙 중인 풀이 아닙니다" in err
    assert "지금 서빙 중: qwen3-1.7b." in err and "llmopscli pools list" in err      # 복구 방법을 같이 말한다


def test_table_aligns_wide_korean_columns(capsys):
    cli._table([{"a": "demo-alias", "b": "모델"}, {"a": "x", "b": "qwen"}], [("a", "서빙 별칭(--model)"), ("b", "모델")])
    lines = capsys.readouterr().out.splitlines()
    # 둘째 열이 같은 표시 칸에서 시작한다 — 한글 머리 '서빙 별칭' 은 글자 4개지만 8칸이다
    starts = {cli._width(ln[: ln.index(tok)]) for ln, tok in zip(lines, ("모델", "모델", "qwen"))}
    assert len(starts) == 1 and cli._width("서빙 별칭") == 9


def test_env_token_overrides_config(server, monkeypatch, capsys):
    monkeypatch.setenv("LLMOPS_URL", server)
    monkeypatch.setenv("LLMOPS_TOKEN", "fake-token")
    assert cli.main(["whoami"]) == 0
    assert json.loads(capsys.readouterr().out)["username"] == "alice"


def test_eval_run_writes_result(server, tmp_path, capsys):
    _login(server)
    ds = tmp_path / "q.jsonl"
    ds.write_text('{"prompt": "대한민국의 수도는?", "expected": "서울"}\n'
                  '{"input": "2+3 은?", "answer": 5}\n'
                  '{"question": "하늘색?", "gold": "파랑"}\n', encoding="utf-8")
    out = tmp_path / "r.json"
    assert cli.main(["eval", "run", "--model", "qwen3-1.7b", "--dataset", str(ds), "--out", str(out)]) == 0
    res = json.loads(out.read_text())
    assert res["items"][0]["prompt"] == "대한민국의 수도는?" and res["items"][1]["prompt"] == "2+3 은?"
    s = res["summary"]
    assert (s["total"], s["correct"], s["errors"]) == (3, 2, 0)
    assert s["accuracy"] == pytest.approx(0.6667)
    assert "정답 2/3" in capsys.readouterr().out


def test_eval_bad_dataset_exit_2(server, tmp_path):
    ds = tmp_path / "bad.jsonl"
    ds.write_text('{"foo": 1}\n', encoding="utf-8")
    assert cli.main(["eval", "run", "--model", "m", "--dataset", str(ds), "--url", server]) == 2


def test_dataset_json_array_and_messages(tmp_path):
    p = tmp_path / "a.json"
    p.write_text(json.dumps([{"messages": [{"role": "user", "content": "x"}], "expected": "y"}]))
    items = load_dataset(str(p))
    assert items[0]["messages"][0]["content"] == "x" and items[0]["expected"] == "y"


def test_score_and_error_isolation():
    assert score("The answer is Seoul", "seoul", "contains") is True
    assert score(" Seoul ", "seoul", "exact") is True
    assert score("x", None, "exact") is None

    calls = iter([RuntimeError("boom"), {"response": {"choices": [{"message": {"content": "ok"}}]}}])

    def chat(_m):
        v = next(calls)
        if isinstance(v, Exception):
            raise v
        return v
    r = run_eval(chat, [{"id": 1, "messages": [], "expected": "ok"}, {"id": 2, "messages": [], "expected": "ok"}])
    assert r["summary"]["errors"] == 1 and r["summary"]["correct"] == 1 and r["summary"]["accuracy"] == 1.0


def test_config_resolve_priority(tmp_path, monkeypatch):
    monkeypatch.setenv("LLMOPS_CONFIG", str(tmp_path / "c.json"))
    monkeypatch.delenv("LLMOPS_URL", raising=False)
    monkeypatch.delenv("LLMOPS_TOKEN", raising=False)
    config.save({"url": "http://file", "token": "t-file"})
    assert config.resolve() == ("http://file", "t-file")
    monkeypatch.setenv("LLMOPS_URL", "http://env")
    assert config.resolve() == ("http://env", None)          # 저장된 토큰은 발급받은 주소에만 보낸다
    assert config.resolve("http://arg", "t-arg") == ("http://arg", "t-arg")


def test_login_reads_password_from_env(server, tmp_path, monkeypatch):
    """비밀번호는 argv 대신 LLMOPS_PASSWORD 로."""
    monkeypatch.setenv("LLMOPS_PASSWORD", "pw")
    monkeypatch.setattr("getpass.getpass", lambda *a, **k: (_ for _ in ()).throw(AssertionError("프롬프트 금지")))
    assert cli.main(["login", "--url", server, "--username", "alice"]) == 0
    assert json.loads((tmp_path / "cfg.json").read_text())["token"] == "fake-token"


def test_login_reads_token_from_env(server, tmp_path, monkeypatch):
    """사용자명·비밀번호 없이 LLMOPS_TOKEN 만으로 로그인(토큰을 argv 에 싣지 않는다)."""
    monkeypatch.setenv("LLMOPS_TOKEN", "fake-token")
    monkeypatch.setattr("builtins.input", lambda *a, **k: (_ for _ in ()).throw(AssertionError("프롬프트 금지")))
    assert cli.main(["login", "--url", server]) == 0
    assert json.loads((tmp_path / "cfg.json").read_text())["token"] == "fake-token"


def test_login_with_username_ignores_env_token(server, tmp_path, monkeypatch):
    monkeypatch.setenv("LLMOPS_TOKEN", "stale")
    monkeypatch.setenv("LLMOPS_PASSWORD", "pw")
    assert cli.main(["login", "--url", server, "--username", "alice"]) == 0
    assert json.loads((tmp_path / "cfg.json").read_text())["token"] == "fake-token"


@pytest.mark.parametrize("url,sent", [
    ("https://a.example/api", True), ("https://A.example:443/api/", True),       # 같은 주소의 다른 표기
    ("https://b.example/api", False), ("https://a.example:8443/api", False),
    ("http://a.example/api", False), ("https://a.example/other", False), ("https://a.example:bad/api", False),
])
def test_saved_token_bound_to_its_url(tmp_path, monkeypatch, url, sent):
    monkeypatch.setenv("LLMOPS_CONFIG", str(tmp_path / "c.json"))
    monkeypatch.delenv("LLMOPS_TOKEN", raising=False)
    config.save({"url": "https://a.example/api", "token": "saved"})
    assert config.resolve(url)[1] == ("saved" if sent else None)
    assert config.resolve(url, "given")[1] == "given"                             # 직접 준 토큰은 그대로


class _Tty(io.StringIO):
    def isatty(self):
        return True


EVIL = "앞\x1b]52;c;eA==\x07\x9b2J\r뒤\n둘째\t줄"


def test_terminal_control_chars_removed_only_on_tty(monkeypatch):
    tty, pipe = _Tty(), io.StringIO()
    assert cli._safe(EVIL, tty) == "앞]52;c;eA==2J뒤\n둘째\t줄"
    assert cli._safe(EVIL, pipe) == EVIL                                          # 파이프로 받는 값은 바꾸지 않는다
    monkeypatch.setattr("sys.stdout", tty)
    cli._table([{"id": EVIL}], [("id", "ID")])
    cli._print_json({"a": EVIL})
    out = tty.getvalue()
    assert not set(out) & {"\x1b", "\x07", "\x9b", "\r"}
    assert out.splitlines()[1] == "앞]52;c;eA==2J뒤 둘째 줄"                       # 표 한 칸은 한 줄
    assert json.loads(out[out.index("{"):])["a"] == EVIL                          # JSON 은 값이 그대로 복원된다


def test_error_message_control_chars_removed(server, monkeypatch):
    def boom(args):
        raise cli.ApiError(500, EVIL)
    monkeypatch.setattr(cli, "cmd_whoami", boom)
    err = _Tty()
    monkeypatch.setattr("sys.stderr", err)
    assert cli.main(["whoami"]) == 1
    assert "\x1b" not in err.getvalue() and "\x9b" not in err.getvalue()
