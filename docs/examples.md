# 사용 예제

## 모델에 질문하기

```bash
llmopscli pools list
llmopscli chat --model <별칭> "대한민국의 수도는?"
```

답변은 표준 출력으로, 응답 시간과 토큰 수는 표준 오류로 출력됩니다. 답변만 파일로 저장할 수 있습니다.

```bash
cat 보고서.txt | llmopscli chat --model <별칭> --system "세 줄로 요약" > 요약.txt
```

## Python에서 호출하기

```python
import json
import subprocess

result = subprocess.run(
    ["llmopscli", "chat", "--model", "<별칭>", "--json", "대한민국의 수도는?"],
    capture_output=True, text=True, encoding="utf-8", check=True,
)
answer = json.loads(result.stdout)["response"]["choices"][0]["message"]["content"]
print(answer)
```

## 모델 평가하기

평가셋은 한 줄에 한 문항씩 작성한 JSONL 파일입니다.

```json
{"prompt": "대한민국의 수도는? 한 단어로.", "expected": "서울"}
{"prompt": "2+3은? 숫자만.", "expected": "5"}
```

```bash
llmopscli eval run --model <별칭> --dataset q.jsonl --out result.json
```

```text
모델 <별칭> · 평가셋 q.jsonl · 채점 contains
정답 2/2 (정확도 1.0) · 오류 0 · 지연 p50 210 ms
문항별 결과: result.json
```

| 채점 방식 | 정답 기준 |
|---|---|
| `--metric contains` (기본값) | 답변에 정답이 포함됨 |
| `--metric exact` | 답변이 정답과 일치함 |

## CI에서 합격 기준 적용하기

정확도가 80% 미만이면 작업을 실패로 처리하는 예입니다.

```bash
llmopscli eval run --model <별칭> --dataset q.jsonl --out result.json
python3 -c 'import json; s = json.load(open("result.json"))["summary"]; exit(s["accuracy"] is None or s["accuracy"] < 0.8)'
```

## 종료 코드

| 코드 | 의미 |
|---|---|
| 0 | 성공 |
| 1 | API 오류 |
| 2 | 사용법 오류 |
| 3 | 로그인 필요 |
| 130 | 사용자 중단 |

`eval run`은 정확도와 관계없이 한 문항이라도 답변을 받으면 0으로 종료됩니다.
