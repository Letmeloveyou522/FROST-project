# FROST 데모 — 내 모델 넣고 바로 실행 (macOS / Windows)

이 브랜치는 **데모 코드만** 들어 있습니다. **이미 학습해둔 자기 모델(`model.joblib`)을
`windows/out/` 에 넣기만 하면** "숨은 측정 → Top-3 그래프" 데모가 돕니다. **다시 학습할 필요 없습니다.**

겉보기엔 평범한 음악 페이지(MyTunes)인데, 숨은 광고칸(iframe)이 SSD를 측정해서
다른 탭에서 열린 사이트를 맞히고, Top-3 그래프로 보여줍니다.

---

## 1. 코드 받기
```bash
git clone https://github.com/Letmeloveyou522/FROST-project.git
cd FROST-project
git checkout SJ-develop_new
```
(이미 받았으면: `cd FROST-project && git fetch origin && git checkout SJ-develop_new`)

## 2. 패키지 설치 (한 번만)
```bash
pip3 install flask numpy scikit-learn matplotlib joblib
```

## 3. 내 모델 넣기 ★이게 전부
이미 학습해둔 모델 파일을 그 자리에 복사만 하면 됩니다:
```bash
mkdir -p windows/out
cp /내model위치/model.joblib windows/out/model.joblib
```
> 데모의 예측은 이 `windows/out/model.joblib` 하나만 읽습니다. **재학습 안 함.**
> (joblib 안이 `{"model": 분류기}`든, 분류기만 저장했든 둘 다 받습니다. `predict_proba`와 `classes_`만 있으면 됨 — 이 프로젝트 `train.py`/노트북의 flat 모델이면 그대로 호환.)

## 4. 실행
### macOS — 더블클릭
Finder에서 `windows/start_mac.command` **더블클릭** (처음엔 우클릭 → 열기).
또는 터미널에서:
```bash
chmod +x windows/start_mac.command   # 처음 한 번
./windows/start_mac.command
```
### Windows
관리자 PowerShell:
```powershell
powershell -ExecutionPolicy Bypass -File windows\start_windows.ps1
```
→ 측정용 **Chrome 창**이 자동으로 뜨면서 **MyTunes** 가 열립니다.

## 5. 화면에서 보는 것
측정용 Chrome(평소 Chrome 아님) 하단 패널에:
- 측정 1회마다 **1·2·3위 후보의 "훈련 범위(파랑) vs 방금 측정(주황)"** 그래프
- 측정이 범위를 벗어난 곳은 **빨강**, **1위가 제일 크게**, 정답은 **초록 테두리**
- 주소에서 `reveal=1`을 빼면 그냥 음악 페이지(= 몰래 측정 시연)

---

## 한 번만 하면 좋은 설정 (정확도용, 선택)
측정마다 디스크 캐시를 비우면 정확도가 올라갑니다(관리자 권한 필요).
- **macOS**: `echo "$(whoami) ALL=(root) NOPASSWD: /usr/sbin/purge" | sudo tee /etc/sudoers.d/frost-purge`
- **Windows**: RAMMap을 `C:\tools\RAMMap64.exe`에 두기 (start_windows.ps1이 사용)

## 알아둘 점
- **측정 파일은 내 RAM보다 커야** 합니다(아니면 캐시에서 읽혀 신호 없음). 기본 30GB.
  8GB RAM이면 주소에 `&sizeGB=10`, 16GB면 `&sizeGB=20`처럼 조절.
- **시간 드리프트**: 모델 학습 시점과 측정 시점이 많이 벌어지면 정확도가 떨어집니다. 모델의 진짜 정확도는 `python windows/top3_eval.py`(학습에 안 쓴 데이터로 평가)로 봅니다.
- 쿠팡은 라이브에서 불안정해 데모에서 `exclude=coupang` 권장(주소에 포함돼 있음).
- 데이터·모델·측정 프로필(`.auto_profile`)은 커밋에서 제외됩니다.

> 실험 원리·모델 학습·특징·시나리오 등 **자세한 설명**은 팀에 따로 공유한 PDF(`FROST_실험정리.pdf`)를 참고하세요.
