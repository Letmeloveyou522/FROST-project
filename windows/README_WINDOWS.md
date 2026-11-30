# FROST — Windows 버전 A to Z

목표: **브라우저 탭 하나가 SSD 읽기 속도만 재서, 다른 탭에서 어떤 웹사이트가 열렸는지 맞히기** (목표 정확도 70% 이상, 8개 클래스).

---

## 0. 원리 한 줄 요약

공격 페이지는 큰 파일(20GB)을 만든 뒤 아무 위치나 4KB씩 계속 읽고, 한 번 읽을 때마다 걸린 시간을 기록합니다.
다른 탭에서 사이트가 열리면 Chrome이 캐시와 DB를 디스크에 쓰고 읽습니다. 그러면 SSD가 바빠져서 공격 페이지의 읽기 시간이 흔들립니다.
**사이트마다 디스크를 쓰는 패턴이 다르기 때문에**, 그 흔들림의 모양만 보고 사이트를 맞힐 수 있습니다.

```
0s ──── 2s ─────────────────────────── 10s
 조용함  │ 사이트 열림 → 디스크 사용 패턴
(기준값) │ (사이트마다 다른 "지문")
```

---

## 1. 준비 (한 번만)

| 항목 | 내용 |
|---|---|
| Python 패키지 | `python -m pip install flask numpy scikit-learn matplotlib joblib` |
| RAMMap | Sysinternals RAMMap을 `C:\tools\RAMMap64.exe`에 둡니다. 이미 있으면 그대로 씁니다. 다른 위치에 두었다면 `$env:RAMMAP`로 경로를 지정합니다. |
| 디스크 여유 공간 | 최소 25GB (측정용 파일이 20GB) |
| 파일 크기 | **RAM보다 커야 합니다.** RAM이 16GB면 20GB를 씁니다. 작으면 파일이 RAM 캐시에서 읽혀서 신호가 사라집니다. |

**왜 RAMMap이 필요한가?** 한 번 읽은 파일은 Windows가 RAM에 캐시합니다(standby list).
trial마다 캐시를 비워야 매번 같은 조건(SSD에서 읽는 상태)에서 측정할 수 있습니다.
캐시 비우기는 **관리자 권한**이 있어야 합니다. 관리자 권한 없이 실행하면 RAMMap은 아무것도 하지 않으면서 성공했다고 끝납니다.
그래서 `reset_cache.cmd`가 먼저 관리자 권한을 확인하고, 없으면 바로 실패합니다.

### 측정 전 PC 상태 (노이즈 줄이기)
- 충전기를 연결하고, 전원 모드를 **최고 성능**으로 설정
- 절전과 화면 꺼짐을 "안 함"으로 설정 (수집이 몇 시간 걸립니다)
- Windows 업데이트 일시 중지, 다른 프로그램(카톡, 클라우드 동기화, 게임 런처 등) 종료
- 수집하는 동안 **PC를 만지지 않기**

---

## 2. 서버 + 측정용 Chrome 켜기

**관리자 권한 PowerShell**을 엽니다(시작 → PowerShell 우클릭 → 관리자 권한으로 실행). 그리고 다음을 실행합니다.

```powershell
cd C:\2026-2\정관기\FROST-project
powershell -ExecutionPolicy Bypass -File windows\start_windows.ps1
```

이 스크립트는 다음을 순서대로 합니다.
1. 관리자 권한 확인
2. 캐시 리셋을 한 번 실행해 보고, standby 캐시가 줄어드는지 확인 (예: `3.2 GB -> 0.1 GB`)
3. 데이터를 `data_windows\`에 저장하도록 설정 (Mac 데이터가 있는 `data\`와 섞이지 않게)
4. 측정용 Chrome을 띄움 (별도 프로필 `.auto_profile`, DevTools 포트 9222)

> **반드시 이때 뜬 Chrome 창에서 작업하세요.** 서버는 이 Chrome을 통해서만 탭을 열고 닫을 수 있습니다.

### 로그인
instagram, chatgpt, figma는 로그인 여부에 따라 보이는 페이지가 다릅니다.
측정용 Chrome에서 **한 번 로그인할지 말지 정하고, 수집하는 동안 바꾸지 마세요.**
프로필이 유지되기 때문에 다음에 켜도 로그인 상태가 남아 있습니다.

### 첫 실행
20GB 파일을 처음 만들 때 몇 분이 걸립니다. 그 뒤로는 만들어 둔 파일을 다시 씁니다.
첫 수집 전에 위쪽 **Start Measurement**를 한 번 눌러서 파일을 미리 만들어 두면 편합니다.

---

## 3. 데이터 수집 — "Multi-site auto collection"

페이지 위쪽에서 설정을 확인합니다.

| 설정 | 값 |
|---|---|
| File size (GB) | `30` (기존 Windows 데이터와 같은 값. RAM 16GB보다 커야 함) |
| Duration (s) | `10` |
| Open link at | `2` (논문과 같음: 10초 녹화, 2초에 사이트 열기) |
| Buffer | `5` |
| Reset OS page cache | ✅ 체크 |

**Multi-site auto collection** 칸에는 사이트 8개가 기본으로 들어 있습니다.

```
idle
youtube https://www.youtube.com/
google https://www.google.com/
chatgpt https://chatgpt.com/
instagram https://www.instagram.com/
coupang https://www.coupang.com/
navermap https://map.naver.com/
figma https://www.figma.com/
```

`Rounds` = **60**으로 두고 **Start Multi-site Collection**을 누르면 됩니다.

- 한 라운드에서 8개 사이트를 **무작위 순서로** 한 번씩 측정합니다.
  사이트를 하나씩 몰아서 모으면 "그 시간대의 PC 상태"를 사이트로 착각하는 모델이 됩니다. 섞어서 모으면 이 문제가 없습니다.
- trial 하나 ≈ 캐시 리셋(~9초) + 대기 5초 + 녹화 10초 ≈ **25초** 걸립니다.
  60라운드 × 8 = 480 trial이고, **약 3시간 20분**입니다. 상태창에 남은 시간이 표시됩니다.
- **Stop**을 누르면 지금 측정 중인 trial까지만 하고 멈춥니다. 나중에 다시 Start하면 같은 파일에 이어서 저장됩니다.
- 사이트를 바꾸거나 추가하려면 칸에 `라벨 링크` 한 줄을 넣으면 됩니다. 라벨에는 영문, 숫자, `_`, `-`만 쓸 수 있습니다.

결과는 `data_windows\youtube.jsonl`처럼 라벨별로 저장됩니다. 한 줄이 trial 하나입니다.

> 빠르게 확인만 하고 싶다면 `Rounds = 10`(~35분)으로 먼저 돌리고, 아래 4단계에서 신호가 나오는지 봅니다.

---

## 4. 모델 학습

일반 PowerShell에서 실행하면 됩니다(관리자 권한 필요 없음).

```powershell
python windows\train.py
```

출력 예시 (기존 Mac 데이터로 실제로 돌린 결과는 아래 6번에 있습니다):

```
=== TEST ACCURACY: 9x.x%  (random guess: 12.5%) ===
  idle         100.0%
  youtube       ...
What the model looks at ...
  by second:  0-1s 3%  1-2s 2%  2-3s 32%  3-4s 23% ...
```

- `windows\out\confusion.png`: 어떤 사이트를 어떤 사이트로 헷갈렸는지 보여줍니다.
- `windows\out\model.joblib`: 전체 데이터로 다시 학습한 최종 모델입니다.

### 모델이 하는 일
1. **특징 만들기**(`frost_features.py`): 10초를 0.1초 구간 100개로 나누고, 구간마다 5가지를 계산합니다. 그래서 trial 하나가 **숫자 500개**가 됩니다.
   - 평균 지연시간, 읽기 횟수, 0.5ms를 넘은 읽기 비율, 2ms를 넘은 읽기 비율, 지연시간의 흩어짐(표준편차)
   - 모두 **0.5~2초(사이트를 열기 전)의 값으로 나눕니다.** 날마다 PC 속도가 조금 달라도 모양만 남게 하기 위해서입니다.
2. **분할**: 사이트마다 **가장 나중에 측정한 20%**를 테스트에 씁니다. 모델이 "본 적 없는, 나중에 측정한 trial"을 맞히는지 보는 정직한 평가입니다.
3. **증강**: 학습 데이터만 사이트가 열린 시점을 ±0.1초, ±0.2초 밀어서 복사본을 만듭니다. 실제로는 페이지 로딩이 정확히 2초에 시작하지 않기 때문입니다.
4. **분류기**: HistGradientBoosting과 ExtraTrees의 확률을 평균냅니다(soft voting).

### 70%가 안 나올 때
| 증상 | 해결 |
|---|---|
| 모든 사이트가 비슷하게 틀림 | 캐시 리셋이 되는지 확인합니다(`start_windows.ps1` 출력의 GB 변화). 측정 결과에서 "% of reads from RAM"이 높으면 파일 크기를 키웁니다. |
| idle만 맞고 나머지는 엉망 | trial 수가 부족합니다. Rounds를 늘립니다. |
| 특정 두 사이트끼리만 헷갈림 | 정상입니다. 디스크 사용량이 비슷한 사이트들입니다. 링크를 더 구체적인 페이지로 바꾸거나 trial을 늘립니다. |
| `[skip] ... label does not match` | 라벨과 링크가 맞지 않는 trial입니다(라벨 오타). 자동으로 학습에서 뺍니다. |

---

## 5. 시연 — 모델이 처음 보는 trial 맞히기

1. 페이지 **Auto collection** 칸에서 Label = `quiz`, Link = 학습한 사이트 중 아무거나, Trials = 5로 실행합니다.
   라벨에는 정답이 없고, 정답(링크)은 trial에 따로 저장됩니다.
2. 다음을 실행합니다.

```powershell
python windows\predict.py data_windows\quiz.jsonl
```

```
guess youtube     [youtube 81%, google 9%, figma 4%]   actually: https://www.youtube.com/   OK
...
5/5 right (100%)
```

---

## 6. 검증 결과 (2026-11-29)

| 데이터 | trial 수 | 테스트 정확도 |
|---|---|---|
| **내 Windows 데이터** (`data/data.zip` → `data_windows\`, 2026-11-23, 30GB) | 209 (사이트당 20~31) | **75.6%** (31/41) |
| 팀원 Mac 데이터 (`data\`, `--data data`) | 749 (사이트당 ~100) | 94.0% |

Windows 데이터에서 사이트별 결과: figma, google, navermap 100%, youtube 83%, chatgpt 75%, idle 67%, coupang 40%, instagram 25%.
테스트 trial이 41개뿐이라 이 숫자는 몇 %p씩 흔들릴 수 있습니다.
Mac 데이터는 사이트당 약 100 trial로 94%가 나왔습니다. 그래서 **3단계의 섞어서 수집하는 방식으로 사이트당 60~100 trial까지 늘리면** Windows에서도 더 올라갈 것으로 기대합니다.
SSD와 OS가 다르기 때문에 Mac 모델을 Windows에 그대로 쓰면 안 되고, Windows 데이터로 학습해야 합니다.

참고: 기존 Windows 데이터는 trial마다 preload 설정이 섞여 있습니다(사이트마다 10개는 꺼짐, 나머지는 켜짐). 새로 수집할 때는 한 가지로 통일하세요(기본: 꺼짐).

---

## 7. 숨은 iframe 데모 (교육용, localhost 전용)

"측정 코드는 눈에 안 보여도 돈다"를 **내 PC 안에서만** 보여주는 데모입니다.
평범한 레시피 블로그처럼 보이는 페이지(`demo_host.html`)가, 화면 밖 1px iframe
(= 광고칸이라고 생각하면 됩니다) 안에서 FROST 측정을 몰래 돌립니다. 결과는 **내 로컬
서버에만** 저장되고 외부로 전송되지 않습니다. 남의 사이트에 심는 코드, 원격 유출,
난독화는 들어 있지 않습니다.

### 돌리는 법
1. 먼저 모델이 있어야 합니다: `python windows\train.py` (`windows\out\model.joblib` 생성)
2. 브라우저 안에서 추측까지 보려면 `/demo/predict` 경로가 필요해서 **서버를 한 번
   재시작**합니다(관리자 PowerShell에서 `start_windows.ps1` 다시 실행). 재시작이 번거로우면
   건너뛰고 아래 4번의 `predict.py`로 확인해도 됩니다.
3. 측정용 Chrome에서 아래 주소를 엽니다. 발표용으로 "지금 측정 중" 패널을 보려면 `?reveal=1`:
   ```
   http://localhost:8000/demo_host.html?reveal=1
   ```
   - 블로그가 뜨고, **버튼을 하나도 안 눌러도** 숨은 iframe이 캐시 리셋 → 2초 뒤 사이트
     하나를 새 탭으로 열고 → 10초 측정을 합니다. (어떤 사이트인지는 무작위로 고릅니다.
     `?site=https://www.youtube.com/` 로 지정할 수도 있습니다.)
   - `reveal`을 켜면 오른쪽 아래에 실제로 열린 사이트와 **모델의 추측**이 뜹니다.
   - `reveal` 없이 열면 화면상 블로그만 보입니다. 측정이 돌았다는 건 서버 로그
     (`[saved] label=stealth_demo ...`)로만 드러납니다.
4. (2번을 건너뛰었다면) 모은 트레이스로 추측을 확인:
   ```powershell
   python windows\predict.py data_windows\stealth_demo.jsonl --last 1
   ```

### 발표에서 말할 것 / 솔직한 한계
- **블로그를 닫으면 측정도 멈춥니다.** JavaScript는 열려 있는 페이지 안에서만 돌기
  때문입니다. "아무 페이지도 없이" 도는 공격은 없습니다. 실제 공격은 이 블로그 자리에
  **피해자가 어차피 보는 멀쩡한 사이트(+그 안의 광고 iframe)**가 들어갑니다.
- 이 데모는 학습과 조건을 맞추려고 캐시를 리셋합니다. **실제 공격자는 피해자 PC의 캐시를
  리셋할 수 없으므로** 현실에선 신호가 더 지저분합니다. 이 점을 방어/한계로 같이 설명하면 좋습니다.
- `stealth_demo` 라벨은 학습에서 자동으로 빠지므로(`frost_features.py`) 데이터가 오염되지
  않습니다. 필요하면 `data_windows\stealth_demo.jsonl`을 지워도 됩니다.

## 8. 발표용 데모 (화면에 바로 보이는 버전) ⭐

청중이 터미널 없이 **페이지 위에서** 과정과 결과를 보도록 만든 버전입니다. 겉보기엔
평범한 음악 페이지인데, 숨은 광고칸(iframe)이 측정을 반복하면서 "**실제 사이트 → 모델
추측 → ✓/✗**" 점수판을 실시간으로 띄웁니다. 전부 내 PC 안에서만 돌고 외부 전송은 없습니다.

### 준비 (한 번)
1. 모델: `python windows\train.py` (`windows\out\model.joblib`)
2. **서버를 관리자 PowerShell에서 (다시) 실행** — 브라우저 내 추측(`/demo/predict`)과
   캐시 리셋 때문에 필요합니다:
   ```powershell
   powershell -ExecutionPolicy Bypass -File windows\start_windows.ps1
   ```

### 발표에서 열 주소 (측정용 Chrome에서)
```
http://localhost:8000/demo_music.html?reveal=1&rounds=5
```
- 음악 페이지가 뜨고, 숨은 iframe이 **버튼 하나 없이** 5번 반복합니다. 매 회: 캐시 리셋
  → 측정 시작 → 서버가 사이트 하나를 새 탭으로 잠깐 열었다 닫음 → 모델이 맞힘.
- 오른쪽 아래가 아니라 화면 하단 가운데에 **큰 점수판**이 뜨고, `youtube ✓`, `쿠팡 ✓` …
  식으로 쌓이며 마지막에 `맞힌 사이트 5/5` 같은 점수가 나옵니다.
- `reveal`을 빼면(`demo_music.html`) 점수판이 안 보입니다 → "몰래 돈다"를 보여줄 때 사용.
- 블로그 버전도 있습니다: `demo_host.html?reveal=1&rounds=5` (같은 동작, 다른 겉모습).

### 발표 흐름 추천 (2분)
1. `demo_music.html` (reveal 없이) 열기 → "그냥 음악 페이지죠?" (아무것도 안 보임)
2. 같은 페이지를 `?reveal=1&rounds=5`로 열기 → 점수판이 뜨며 사이트를 하나씩 맞힘
3. "이 페이지는 측정 버튼이 없습니다. 광고칸에서 몰래 돈 겁니다."

### "정직한 한계" 슬라이드 (선택)
위 발표용은 학습과 같은 조건(캐시 리셋)이라 잘 맞는 **상한선**입니다. 실제 공격자는
피해자 캐시를 리셋 못 합니다. 그걸 보여주는 버전:
```
http://localhost:8000/demo_music.html?reveal=1&mode=live&sec=90
```
- 긴 측정이 조용히 시작됩니다. 내가 **직접** 다른 탭에서 유튜브·쿠팡 등을 엽니다.
- 정지 버튼을 누르면 저장되고, 터미널에서:
  ```powershell
  python windows\detect_long.py data_windows\demo_long.jsonl
  ```
- 실제 측정에선 "언제 열렸나(시점)"는 잘 새지만, 캐시가 따뜻하면 "무엇인지(이름)"는
  흐려집니다. 이 **상한선 vs 현실** 대비가 좋은 발표 포인트입니다.

## 팀원용 — 내가 훈련한 모델로 데모 돌리기

이 브랜치엔 **데모 코드만** 있고 데이터·모델은 없습니다(각자 생성). 내 모델로 돌리려면:

1. **모델 준비** — 직접 수집한 `data_windows\`로 학습하거나, 이미 만든 모델을 복사:
   ```powershell
   python windows\train.py            # windows\out\model.joblib 생성
   ```
2. **훈련 띠 갱신** — 데모 그래프(파란 띠)를 내 데이터 기준으로:
   ```powershell
   python windows\make_bands.py       # static\bands.json 갱신
   ```
3. **데모 실행** — 관리자 PowerShell에서 `start_windows.ps1` → MyTunes가 열림.

> `/demo/predict`는 `windows\out\model.joblib`을 읽어 예측합니다. **그 파일만 자기 걸로 바꾸면** 데모가 그 모델로 돕니다.

## 파일 정리

| 파일 | 역할 |
|---|---|
| `windows/start_windows.ps1` | 관리자 권한 확인, 캐시 리셋 테스트, 서버와 측정용 Chrome 실행 |
| `windows/reset_cache.cmd` | RAMMap으로 Windows 파일 캐시 비우기 (`-Es` → `-Et`) |
| `windows/frost_features.py` | 데이터 로드, trial 하나를 500개 특징으로 바꾸기 |
| `windows/train.py` | 학습, 평가, 혼동행렬 그림, 모델 저장 |
| `windows/predict.py` | 저장된 모델로 새 trial 맞히기 |
| `static/index.html` | "Multi-site auto collection" 추가 (사이트를 섞어서 자동 수집) |
| `static/demo_host.html` | 평범한 블로그 겉모습 (숨은 측정 iframe, 발표용 점수판) |
| `static/demo_music.html` | 평범한 음악 플레이어 겉모습 (clean=점수판 / mode=live=정직 버전) |
| `static/demo_measure.html` | 숨은 iframe: 캐시 리셋 단발 측정을 반복, 매 회 모델 추측 전송 |
| `static/demo_measure_long.html` | 숨은 iframe: 긴 측정(내가 직접 브라우징, 정직 버전) |
| `static/demo_panel.js` | ?reveal=1일 때 뜨는 발표용 점수판 |
| `windows/detect_long.py` | 긴 트레이스에서 방문을 찾아 사이트를 맞힘 |
| `server.py` | `FROST_DATA_DIR`로 저장 폴더 지정, Windows 경로 처리, `/demo/predict`(데모용 추측) |
