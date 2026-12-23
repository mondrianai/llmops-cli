# llmopscli

LLMOps 플랫폼에 배포된 모델을 터미널과 외부 앱에서 사용하는 명령줄 도구입니다.

- 배포된 모델을 조회하고 채팅으로 호출합니다.
- 평가셋으로 모델의 정답률과 응답 시간을 측정합니다.
- 결과를 JSON으로 받아 스크립트와 CI에서 활용합니다.

[English](#english)

## 설치

[Releases](https://github.com/mondrianai/llmops-cli/releases)에서 운영체제에 맞는 설치 파일을 받아 실행합니다.

| 운영체제 | 설치 파일 |
|---|---|
| macOS (Apple 칩, Intel) | `llmopscli-0.2.4-macos.pkg` |
| Windows (x64) | `llmopscli-0.2.4-windows-x64.msi` |

새 터미널을 열어 설치를 확인합니다.

```bash
llmopscli --version
```

Linux와 그 밖의 설치 방법은 [설치 안내](docs/install.md)를 참고하세요.

## 시작하기

플랫폼 주소와 토큰은 플랫폼 관리자에게 문의하세요.

```bash
export LLMOPS_TOKEN=<토큰>
llmopscli login --url https://<your-platform>/api
llmopscli pools list
llmopscli chat --model <별칭> "대한민국의 수도는?"
```

Windows PowerShell에서는 첫 줄을 `$env:LLMOPS_TOKEN="<토큰>"`으로 입력합니다.

## 명령

| 명령 | 설명 |
|---|---|
| `llmopscli login` | 플랫폼에 로그인 |
| `llmopscli whoami` | 로그인한 사용자 확인 |
| `llmopscli models list` | 등록된 모델 목록 |
| `llmopscli models show <모델 ID>` | 모델 상세 정보 |
| `llmopscli pools list` | 서빙 중인 모델과 별칭 목록 |
| `llmopscli chat --model <별칭> "질문"` | 모델에 질문 |
| `llmopscli eval run --model <별칭> --dataset <파일>` | 평가셋으로 모델 평가 |

`--model`에는 `pools list`에 표시되는 서빙 별칭을 입력합니다.

## 문서

- [설치 안내](docs/install.md)
- [인증과 설정](docs/auth.md)
- [명령 참조](docs/commands.md)
- [사용 예제](docs/examples.md)

## 문제 해결

| 메시지 | 해결 방법 |
|---|---|
| `서버 주소가 없습니다` | `llmopscli login --url https://<your-platform>/api`로 로그인합니다. |
| `서버에 연결하지 못했습니다` | 플랫폼 주소와 네트워크, 프록시(`HTTPS_PROXY`) 설정을 확인합니다. |
| `로그인이 필요합니다` | 토큰이 없거나 만료되었습니다. 다시 로그인합니다. |
| `서빙 중인 풀이 아닙니다` | `llmopscli pools list`에서 사용할 수 있는 별칭을 확인합니다. |
| `평가셋을 읽지 못했습니다` | 평가셋의 `prompt`와 `expected` 항목을 확인합니다. |

## 과제 정보

이 소프트웨어는 정보통신기획평가원(IITP)의 지원을 받아 개발되었습니다.

- 과제명: 뇌인지 다학제 국제 거버넌스 기반 인공지능 편향성 검출-교정-설명가능 지능적 자율진화 플랫폼 개발 (K25)
- 과제번호: RS-2025-02217259

## 라이선스

Copyright © 2026 Mondrian AI

[CC BY-NC-ND 4.0](LICENSE)에 따라 제공합니다. 포함된 오픈소스는 [오픈소스 고지](THIRD_PARTY_LICENSES.md)를 참고하세요.

---

## English

`llmopscli` is a command-line client for the LLMOps platform. Use it to list deployed models, chat with them, and score them against an evaluation set.

Download the installer for macOS or Windows from [Releases](https://github.com/mondrianai/llmops-cli/releases), then run:

```bash
export LLMOPS_TOKEN=<token>
llmopscli login --url https://<your-platform>/api
llmopscli pools list
llmopscli chat --model <alias> "What is the capital of South Korea?"
llmopscli eval run --model <alias> --dataset q.jsonl --out result.json
```

This work was supported by the Institute of Information & Communications Technology Planning & Evaluation (IITP), Korea (No. RS-2025-02217259).

Copyright © 2026 Mondrian AI. Licensed under [CC BY-NC-ND 4.0](LICENSE). See [third-party notices](THIRD_PARTY_LICENSES.md).
