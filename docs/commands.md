# 명령 참조

각 명령의 설명은 `llmopscli <명령> --help`로도 볼 수 있습니다.

## `llmopscli`

```text
usage: llmopscli [-h] [--version] <명령> ...

LLMOps 플랫폼에 배포된 모델을 사용하는 명령줄 도구입니다.

시작하기:
  1) llmopscli login --url https://<your-platform>/api
  2) llmopscli pools list
  3) llmopscli chat --model <별칭> "질문"

명령별 도움말: llmopscli <명령> --help

positional arguments:
  <명령>
    login     플랫폼 로그인
    whoami    로그인한 사용자 확인
    models    등록된 모델 조회
    pools     서빙 중인 모델 조회
    chat      모델에 질문
    eval      모델 평가

options:
  -h, --help  show this help message and exit
  --version   버전 표시

예:
  llmopscli chat --model qwen3-1.7b "대한민국의 수도는?"

종료 코드: 0 성공, 1 API 오류, 2 사용법 오류, 3 로그인 필요, 130 사용자 중단
```

## `llmopscli login`

```text
usage: llmopscli login [-h] [--url URL] [--token TOKEN] [--timeout TIMEOUT] [--username USERNAME]
                       [--password PASSWORD]

플랫폼에 로그인하고 주소와 토큰을 설정 파일에 저장합니다.
토큰(LLMOPS_TOKEN 또는 --token)이나 아이디(--username)로 로그인합니다.

출력: 로그인한 사용자, 팀, 설정 파일 경로

options:
  -h, --help           show this help message and exit
  --url URL            플랫폼 API 주소 (환경 변수 LLMOPS_URL)
  --token TOKEN        인증 토큰 (환경 변수 LLMOPS_TOKEN 권장)
  --timeout TIMEOUT    요청 제한 시간(초) (기본 120)
  --username USERNAME  사용자 아이디
  --password PASSWORD  비밀번호 (생략하면 입력 요청, 환경 변수 LLMOPS_PASSWORD)

예:
  llmopscli login --url https://llmops.example/api
  llmopscli login --url https://llmops.example/api --username alice

종료 코드: 0 성공, 1 API 오류, 2 사용법 오류, 3 로그인 필요, 130 사용자 중단
```

## `llmopscli whoami`

```text
usage: llmopscli whoami [-h] [--url URL] [--token TOKEN] [--timeout TIMEOUT]

로그인한 사용자를 확인합니다.

출력: 사용자 정보(JSON)

options:
  -h, --help         show this help message and exit
  --url URL          플랫폼 API 주소 (환경 변수 LLMOPS_URL)
  --token TOKEN      인증 토큰 (환경 변수 LLMOPS_TOKEN 권장)
  --timeout TIMEOUT  요청 제한 시간(초) (기본 120)

예:
  llmopscli whoami

종료 코드: 0 성공, 1 API 오류, 2 사용법 오류, 3 로그인 필요, 130 사용자 중단
```

## `llmopscli models list`

```text
usage: llmopscli models list [-h] [--url URL] [--token TOKEN] [--timeout TIMEOUT] [--q Q] [--json]

등록된 모델 목록을 조회합니다.
서빙 중인 모델의 별칭은 llmopscli pools list 로 확인합니다.

출력: ID, 이름, 상태, 종류

options:
  -h, --help         show this help message and exit
  --url URL          플랫폼 API 주소 (환경 변수 LLMOPS_URL)
  --token TOKEN      인증 토큰 (환경 변수 LLMOPS_TOKEN 권장)
  --timeout TIMEOUT  요청 제한 시간(초) (기본 120)
  --q Q              검색어 (이름, 설명, 태그)
  --json             JSON 으로 출력

예:
  llmopscli models list
  llmopscli models list --q qwen --json

종료 코드: 0 성공, 1 API 오류, 2 사용법 오류, 3 로그인 필요, 130 사용자 중단
```

## `llmopscli models show`

```text
usage: llmopscli models show [-h] [--url URL] [--token TOKEN] [--timeout TIMEOUT] model_id

모델의 상세 정보를 조회합니다.

출력: 모델 정보(JSON)

positional arguments:
  model_id           모델 ID

options:
  -h, --help         show this help message and exit
  --url URL          플랫폼 API 주소 (환경 변수 LLMOPS_URL)
  --token TOKEN      인증 토큰 (환경 변수 LLMOPS_TOKEN 권장)
  --timeout TIMEOUT  요청 제한 시간(초) (기본 120)

예:
  llmopscli models show 3f0c1a52-7c1e-4b7e-9d43-0a5c2f6e8b10

종료 코드: 0 성공, 1 API 오류, 2 사용법 오류, 3 로그인 필요, 130 사용자 중단
```

## `llmopscli pools list`

```text
usage: llmopscli pools list [-h] [--url URL] [--token TOKEN] [--timeout TIMEOUT] [--json]

서빙 중인 모델과 별칭을 조회합니다.
서빙 별칭은 chat 과 eval run 의 --model 에 사용합니다.

출력: 서빙 별칭, 풀, 모델, 준비된 인스턴스 수

options:
  -h, --help         show this help message and exit
  --url URL          플랫폼 API 주소 (환경 변수 LLMOPS_URL)
  --token TOKEN      인증 토큰 (환경 변수 LLMOPS_TOKEN 권장)
  --timeout TIMEOUT  요청 제한 시간(초) (기본 120)
  --json             JSON 으로 출력

예:
  llmopscli pools list
  llmopscli pools list --json

종료 코드: 0 성공, 1 API 오류, 2 사용법 오류, 3 로그인 필요, 130 사용자 중단
```

## `llmopscli chat`

```text
usage: llmopscli chat [-h] [--url URL] [--token TOKEN] [--timeout TIMEOUT] --model MODEL
                      [--system SYSTEM] [--max-tokens MAX_TOKENS] [--temperature TEMPERATURE]
                      [--json]
                      [prompt ...]

배포된 모델에 질문합니다. 질문을 생략하면 표준 입력을 읽습니다.

출력: 모델의 답변. 응답 시간과 토큰 수는 표준 오류로 출력합니다.

positional arguments:
  prompt                질문 (생략하면 표준 입력)

options:
  -h, --help            show this help message and exit
  --url URL             플랫폼 API 주소 (환경 변수 LLMOPS_URL)
  --token TOKEN         인증 토큰 (환경 변수 LLMOPS_TOKEN 권장)
  --timeout TIMEOUT     요청 제한 시간(초) (기본 120)
  --model MODEL         서빙 별칭
  --system SYSTEM       시스템 프롬프트
  --max-tokens MAX_TOKENS
                        최대 토큰 수 (기본 512)
  --temperature TEMPERATURE
                        샘플링 온도
  --json                전체 응답을 JSON 으로 출력

예:
  llmopscli chat --model qwen3-1.7b "대한민국의 수도는?"
  echo "한 문장으로 자기소개" | llmopscli chat --model qwen3-1.7b --max-tokens 64
  llmopscli chat --model qwen3-1.7b --json "2+3?" > answer.json

종료 코드: 0 성공, 1 API 오류, 2 사용법 오류, 3 로그인 필요, 130 사용자 중단
```

## `llmopscli eval run`

```text
usage: llmopscli eval run [-h] [--url URL] [--token TOKEN] [--timeout TIMEOUT] --model MODEL
                          --dataset DATASET [--metric {contains,exact}] [--limit LIMIT]
                          [--max-tokens MAX_TOKENS] [--out OUT] [--json]

평가셋으로 모델을 평가합니다.
평가셋은 문항마다 prompt 와 expected 가 있는 JSONL 또는 JSON 배열입니다.

채점 방식:
  contains  답변에 정답이 포함되면 정답 (기본값)
  exact     답변이 정답과 일치하면 정답

출력: 정답 수, 정확도, 오류 수, 응답 시간

options:
  -h, --help            show this help message and exit
  --url URL             플랫폼 API 주소 (환경 변수 LLMOPS_URL)
  --token TOKEN         인증 토큰 (환경 변수 LLMOPS_TOKEN 권장)
  --timeout TIMEOUT     요청 제한 시간(초) (기본 120)
  --model MODEL         서빙 별칭
  --dataset DATASET     평가셋 파일 (JSONL, JSON)
  --metric {contains,exact}
                        채점 방식 (기본 contains)
  --limit LIMIT         평가할 문항 수
  --max-tokens MAX_TOKENS
                        문항당 최대 토큰 수 (기본 256)
  --out OUT             결과 저장 경로
  --json                전체 결과를 JSON 으로 출력

예:
  llmopscli eval run --model qwen3-1.7b --dataset q.jsonl --out result.json

종료 코드: 0 성공, 1 API 오류, 2 사용법 오류, 3 로그인 필요, 130 사용자 중단
```
