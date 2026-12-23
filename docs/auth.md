# 인증과 설정

## 토큰으로 로그인

```bash
export LLMOPS_TOKEN=<토큰>
llmopscli login --url https://<your-platform>/api
```

토큰은 `--token`으로도 입력할 수 있습니다. 명령 기록에 토큰이 남지 않도록 환경 변수를 권장합니다.

## 아이디와 비밀번호로 로그인

```bash
llmopscli login --url https://<your-platform>/api --username alice
```

비밀번호는 화면에 표시되지 않습니다. 자동 실행 환경에서는 `LLMOPS_USERNAME`과 `LLMOPS_PASSWORD`를 사용합니다.

## 로그인 확인

```bash
llmopscli whoami
```

토큰이 만료되면 다시 로그인합니다.

## 환경 변수

| 이름 | 설명 |
|---|---|
| `LLMOPS_URL` | 플랫폼 API 주소 |
| `LLMOPS_TOKEN` | 인증 토큰 |
| `LLMOPS_USERNAME` | 사용자 아이디 |
| `LLMOPS_PASSWORD` | 비밀번호 |
| `LLMOPS_CONFIG` | 설정 파일 경로 (기본값 `~/.config/llmops/config.json`) |
| `LLMOPS_ALLOW_INSECURE` | `1`이면 `http` 주소 허용. 토큰이 암호화되지 않으므로 권장하지 않습니다. |

명령 인자, 환경 변수, 설정 파일 순서로 적용됩니다. `LLMOPS_URL`과 `LLMOPS_TOKEN`을 설정하면 로그인하지 않아도 모든 명령을 사용할 수 있습니다.

## 보안

- 로그인 정보는 본인만 읽을 수 있는 설정 파일에 저장됩니다. 공용 PC에서는 사용 후 설정 파일을 삭제하세요.
- 저장된 토큰은 로그인한 주소로만 전송됩니다. 다른 주소를 사용하려면 다시 로그인하세요.
- 플랫폼 주소는 `https`를 사용해야 합니다.
- CI에서는 토큰을 비밀 변수로 등록하세요.
