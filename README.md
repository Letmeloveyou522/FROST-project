# FROST 데모 — 내 모델로 돌려보기 (macOS / Windows)

이 브랜치는 **데모 코드만** 들어 있습니다. 데이터·학습된 모델은 없으니(각자 생성),
**자기가 훈련한 모델을 끼워서** "숨은 측정 → Top-3 그래프" 데모를 돌려보세요.

겉보기엔 평범한 음악 페이지(MyTunes)인데, 숨은 광고칸(iframe)이 SSD를 측정해서
다른 탭에서 열린 사이트를 맞히고, 그 결과를 Top-3 그래프로 보여줍니다.

> 측정에는 **Chrome**이 필요하고, 측정 파일 크기는 **내 RAM보다 커야** 합니다(아니면 캐시에서 읽혀 신호가 안 나옴). 기본 30GB.

---

## 0. 사전 준비 (한 번만, 공통)
```bash
pip install flask numpy scikit-learn matplotlib joblib
```
- **Chrome** 설치
- 디스크 여유 공간 25GB+ (측정 파일용)

## 1. 브랜치 받기 (공통)
```bash
git fetch origin
git checkout SJ-develop_new
```

## 2. 내 모델 넣기 ★핵심 (공통)
데모의 예측은 `windows/out/model.joblib` 파일을 읽습니다. **이 파일만 자기 걸로 바꾸면** 내 모델로 돕니다.

- **직접 학습**: 수집한 trace를 `data_windows/` 폴더에 넣고
  ```bash
  python windows/train.py          # windows/out/model.joblib 생성
  ```
- **이미 만든 모델 사용**: 내 `model.joblib`을 `windows/out/model.joblib`로 복사

그다음 데모 그래프의 "훈련 범위(파란 띠)"를 내 데이터 기준으로 맞춥니다:
```bash
python windows/make_bands.py       # static/bands.json 갱신
```
> 스크립트는 `data_windows/` 폴더를 읽습니다. 맥에서 모은 데이터도 그 폴더에 넣으면 됩니다.

## 3. 데모 실행 — 플랫폼별

### macOS
캐시 리셋에 `purge`(관리자 권한)가 필요합니다. 비밀번호 없이 되게 한 번 설정:
```bash
echo "$(whoami) ALL=(root) NOPASSWD: /usr/sbin/purge" | sudo tee /etc/sudoers.d/frost-purge
```
그다음 서버 + 측정용 Chrome을 MyTunes로 바로 열기 (`FROST_DATA_DIR`로 저장 폴더를 스크립트와 맞춤):
```bash
FROST_DATA_DIR=data_windows python server.py --launch-browser --open-page "demo_music.html?reveal=1&exclude=coupang"
```
(캐시 리셋이 싫으면 `purge` 설정 없이 그냥 실행해도 되지만, 학습과 조건이 달라 정확도가 떨어집니다.)

### Windows
**관리자 권한 PowerShell**에서(캐시 리셋에 RAMMap 필요, `C:\tools\RAMMap64.exe`):
```powershell
powershell -ExecutionPolicy Bypass -File windows\start_windows.ps1
```
→ 측정용 Chrome이 MyTunes로 열림. UAC 뜨면 "예".

### 공통 — 화면에서 보는 것
열린 **측정용 Chrome**(평소 Chrome 아님)에서 MyTunes 하단에:
- 측정 1회마다 **1·2·3위 후보의 "훈련 범위(파랑) vs 방금 측정(주황)"** 그래프
- 측정이 범위를 벗어난 곳은 **빨강**, **1위가 제일 크게**, 정답은 **초록 테두리**
- 주소에 `?reveal=1`을 빼면 그냥 음악 페이지처럼 보임(은폐 시연). `sizeGB`를 바꾸려면 `&sizeGB=20`.

## 4. (선택) 데이터 수집 / 발표용 그래프
```bash
# 수집: 사이트당 N라운드 (macOS)
FROST_DATA_DIR=data_windows python server.py --launch-browser --autostart-rounds 30
#       (Windows)  powershell -File windows\start_windows.ps1 -Rounds 30

# 발표용 Top-3 그래프 (학습에 안 쓴 데이터로 평가) -> windows/out/top3.png
python windows/top3_eval.py
```

---

## 알아둘 점
- **파일 크기는 RAM보다 커야** 합니다. 8GB RAM이면 측정 페이지에서 `sizeGB`를 10+로, 16GB면 20+로(기본 30). `demo_music.html?...&sizeGB=20` 처럼 조절.
- **캐시 리셋엔 관리자 권한**(맥 `purge` / 윈도우 RAMMap)이 필요합니다. 제대로 되는지 서버 로그에서 확인하세요.
- **시간 드리프트**: 학습 시점과 측정 시점이 많이 벌어지면 정확도가 떨어집니다. 가장 좋은 정확도는 **같은 날 학습 후 바로** 측정할 때 나옵니다.
- 쿠팡은 라이브에서 유독 불안정해 데모에선 `exclude=coupang` 권장.
- 데이터·모델·측정 프로필(`.auto_profile`)은 `.gitignore`로 커밋에서 제외됩니다.

> 실험 원리·모델 학습·특징·시나리오 등 **자세한 설명**은 팀에 따로 공유한 PDF(`FROST_실험정리.pdf`)를 참고하세요.
