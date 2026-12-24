# 설치 안내

## 지원 환경

| 운영체제 | 버전 |
|---|---|
| macOS | Apple 칩: 11 이상, Intel: 10.15 이상 |
| Windows | 10 이상 (x64) |
| Linux | Python 3.9 이상 |

## macOS

1. [Releases](https://github.com/mondrianai/llmops-cli/releases)에서 `llmopscli-0.2.5-macos.pkg`를 받아 실행합니다.
2. 새 터미널에서 `llmopscli --version`을 실행합니다.

실행이 차단되면 시스템 설정 > 개인정보 보호 및 보안에서 "그래도 열기"를 선택합니다.

제거:

```bash
sudo rm -r /usr/local/llmopscli /usr/local/bin/llmopscli
```

## Windows

1. [Releases](https://github.com/mondrianai/llmops-cli/releases)에서 `llmopscli-0.2.5-windows-x64.msi`를 받아 실행합니다.
2. 새 터미널에서 `llmopscli --version`을 실행합니다.

실행이 차단되면 "추가 정보" > "실행"을 선택합니다.

제거: 설정 > 앱에서 `llmopscli`를 제거합니다.

## Linux

```bash
pip install llmopscli-0.2.5-py3-none-any.whl
```

설치하지 않고 실행하려면 `.pyz` 파일을 사용합니다.

```bash
python3 llmopscli-0.2.5.pyz --version
```

## 압축 파일

설치 권한이 없는 환경에서는 zip 파일을 받아 압축을 풀고 그 폴더에서 실행합니다.

| 운영체제 | 파일 | 실행 |
|---|---|---|
| macOS (Apple 칩) | `llmopscli-0.2.5-macos-arm64.zip` | `./llmopscli` |
| macOS (Intel) | `llmopscli-0.2.5-macos-x64.zip` | `./llmopscli` |
| Windows (x64) | `llmopscli-0.2.5-windows-x64.zip` | `.\llmopscli.cmd` |

macOS에서 실행이 차단되면 압축을 푼 폴더에서 `xattr -dr com.apple.quarantine .`을 실행합니다.

## 파일 확인

받은 파일이 손상되지 않았는지 `SHA256SUMS`로 확인할 수 있습니다.

```bash
shasum -a 256 -c SHA256SUMS --ignore-missing
```

## 업데이트

새 버전의 설치 파일을 실행하면 기존 버전을 대체합니다. 로그인 정보는 유지됩니다.

프로그램을 제거해도 로그인 정보는 남습니다. 함께 지우려면 `~/.config/llmops/config.json`을 삭제합니다.
