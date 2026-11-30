# FROST 데모 — 내 모델로 돌려보기 (Windows)

이 브랜치는 **데모 코드만** 들어 있습니다. 데이터·학습된 모델은 없으니(각자 생성),
**자기가 훈련한 모델을 끼워서** "숨은 측정 → Top-3 그래프" 데모를 돌려보세요.

겉보기엔 평범한 음악 페이지(MyTunes)인데, 숨은 광고칸(iframe)이 SSD를 측정해서
다른 탭에서 열린 사이트를 맞히고, 그 결과를 Top-3 그래프로 보여줍니다.

---

## 0. 사전 준비 (한 번만)
- 패키지:
  ```powershell
  python -m pip install flask numpy scikit-learn matplotlib joblib
  ```
- **RAMMap**을 `C:\tools\RAMMap64.exe`에 두기 (Sysinternals, 캐시 리셋용)
- C드라이브 여유 공간 25GB+ (측정 파일 30GB)

## 1. 브랜치 받기
```powershell
git fetch origin
git checkout SJ-develop_new
```

## 2. 내 모델 넣기 ★핵심
데모의 예측은 `windows\out\model.joblib` 파일을 읽습니다. **이 파일만 자기 걸로 바꾸면** 내 모델로 돕니다. 둘 중 하나:

- **직접 학습**: 내가 수집한 trace를 `data_windows\`에 넣고
  ```powershell
  python windows\train.py        # windows\out\model.joblib 생성
  ```
- **이미 만든 모델 사용**: 내 `model.joblib`을 `windows\out\model.joblib`로 복사

그다음 데모 그래프의 "훈련 범위(파란 띠)"를 내 데이터 기준으로 맞춥니다:
```powershell
python windows\make_bands.py     # static\bands.json 갱신
```

## 3. 데모 실행
**관리자 권한 PowerShell**에서(캐시 리셋에 필요):
```powershell
powershell -ExecutionPolicy Bypass -File windows\start_windows.ps1
```
→ 측정용 Chrome이 **MyTunes 데모**로 열립니다. UAC 뜨면 "예".

Top-3 그래프를 보려면 그 창에서:
```
http://localhost:8000/demo_music.html?reveal=1&exclude=coupang
```
- `reveal=1` : 하단에 "실제 사이트 → Top-3 후보 그래프" 패널이 뜸 (빼면 그냥 음악 페이지 = 은폐 시연)
- 각 측정마다 1·2·3위 후보의 **훈련 범위(파랑) vs 방금 측정(주황)** 그래프. 범위 벗어난 곳은 빨강, 1위가 제일 크게, 정답은 초록 테두리.

## 4. (선택) 데이터 수집 / 정확도 그래프
```powershell
powershell -ExecutionPolicy Bypass -File windows\start_windows.ps1 -Rounds 30   # 사이트당 30회 수집
python windows\top3_eval.py      # 발표용 Top-3 그래프 windows\out\top3.png (held-out)
```

---

## 알아둘 점
- **파일 크기(30GB)는 RAM보다 커야** 합니다. 작으면 캐시에서 읽혀 신호가 안 나옵니다.
- **캐시 리셋엔 관리자 권한**이 필요합니다. 없으면 RAMMap이 아무 것도 안 하면서 성공으로 끝나니, `start_windows.ps1` 출력에서 `standby ... GB -> 0 GB`로 줄어드는지 확인하세요.
- **시간 드리프트**: 학습 시점과 측정 시점이 많이 벌어지면 정확도가 떨어집니다. 가장 좋은 정확도는 **같은 날 학습 후 바로** 측정할 때 나옵니다.
- 데이터·모델·측정 프로필(`.auto_profile`)은 `.gitignore`로 커밋에서 제외됩니다.

> 실험 원리·모델 학습·특징·시나리오 등 **자세한 설명**은 팀에 따로 공유한 PDF(`FROST_실험정리.pdf`)를 참고하세요.
