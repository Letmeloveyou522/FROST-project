#!/bin/bash
# FROST 데모 실행 (macOS). Finder에서 더블클릭하거나 터미널에서 실행.
# windows/out/model.joblib(자기 모델)만 있으면 됩니다. 다시 학습할 필요 없음.
cd "$(dirname "$0")/.." || exit 1
export FROST_DATA_DIR=data_windows

if [ ! -f windows/out/model.joblib ]; then
  echo "❌ windows/out/model.joblib 이 없습니다."
  echo "   내가 학습해둔 모델 파일을 windows/out/model.joblib 로 복사한 뒤 다시 실행하세요."
  echo "   폴더가 없으면:  mkdir -p windows/out  후  cp 내model.joblib windows/out/model.joblib"
  read -n 1 -s -r -p "엔터를 누르면 닫힙니다..."
  exit 1
fi

# (선택) 캐시 리셋이 비번 없이 되는지 확인 — 안 되면 정확도가 떨어질 수 있음
if ! sudo -n /usr/sbin/purge >/dev/null 2>&1; then
  echo "ℹ️  캐시 리셋(purge)이 설정 안 됨 → 정확도가 떨어질 수 있습니다. 한 번만 설정하려면:"
  echo '    echo "$(whoami) ALL=(root) NOPASSWD: /usr/sbin/purge" | sudo tee /etc/sudoers.d/frost-purge'
  echo ""
fi

echo "▶ 서버 + 측정용 Chrome(MyTunes)을 엽니다..."
python3 server.py --launch-browser --open-page "demo_music.html?reveal=1&exclude=coupang"
