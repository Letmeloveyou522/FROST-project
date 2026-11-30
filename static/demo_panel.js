// 발표용 Top-3 그래프 패널. ?reveal=1 일 때만 뜬다.
// 측정 1회마다, 모델의 1·2·3위 후보의 '훈련 범위(파란 띠)' 위에 '방금 측정(주황)'을 겹쳐
// 그린다. 측정이 훈련 범위를 벗어난 부분은 빨강으로 칠해, 빨강이 적을수록(잘 맞을수록)
// 상위인 게 보인다. 1위 그래프가 가장 크다. static/bands.json 사용.
(function () {
  const params = new URLSearchParams(location.search);
  if (!params.get("reveal")) return;

  const NAMES = { youtube: "YouTube", google: "Google", chatgpt: "ChatGPT", instagram: "Instagram",
                  coupang: "쿠팡", navermap: "네이버지도", figma: "Figma", idle: "(없음)" };
  const nm = (s) => NAMES[s] || s || "?";
  const YMAX = 3.0;

  let BANDS = null, BINS = 100;
  fetch("/bands.json").then((r) => r.json()).then((d) => { BANDS = d.sites; BINS = d.bins || 100; }).catch(() => {});

  const css = `
  #frostPanel{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);width:min(980px,98vw);
    background:#0b0b10;color:#eaeaea;border:1px solid #2a2a3a;border-radius:14px;
    box-shadow:0 18px 60px rgba(0,0,0,.6);font-family:system-ui,"Malgun Gothic",sans-serif;z-index:99999;overflow:hidden}
  #frostPanel .hd{display:flex;align-items:center;gap:8px;padding:12px 18px;background:#14141c;border-bottom:1px solid #2a2a3a}
  #frostPanel .dot{width:10px;height:10px;border-radius:50%;background:#ff4d4d;box-shadow:0 0 10px #ff4d4d;animation:fp 1s infinite}
  @keyframes fp{50%{opacity:.3}}
  #frostPanel .hd b{font-size:16px}
  #frostPanel .hd .lg{margin-left:auto;font-size:12px;color:#9aa}
  #frostPanel .hd .sw{display:inline-block;width:18px;height:0;border-top:3px solid;vertical-align:middle;margin:0 4px}
  #frostPanel .st{padding:9px 18px;font:13px/1.4 monospace;color:#9aa;border-bottom:1px solid #1d1d28;min-height:18px}
  #frostPanel .rows{max-height:68vh;overflow:auto;padding:4px 0}
  #frostPanel .rb{padding:12px 16px;border-bottom:1px solid #16161f}
  #frostPanel .rb .rh{font-size:15px;margin:0 4px 8px}
  #frostPanel .rb .rh b{color:#fff}
  #frostPanel .rh .tag{margin-left:8px;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:700}
  #frostPanel .tag.ok{background:#1f7a3d;color:#dfffe9}
  #frostPanel .tag.t3{background:#8a6d12;color:#fff6d8}
  #frostPanel .tag.no{background:#8a2020;color:#ffdede}
  #frostPanel .charts{display:flex;gap:12px;align-items:flex-end;flex-wrap:nowrap}
  #frostPanel .ch{background:#07070b;border:1px solid #20202c;border-radius:10px;padding:8px 8px 4px;min-width:0}
  #frostPanel .ch1{flex:1.8}  #frostPanel .ch2{flex:1.25}  #frostPanel .ch3{flex:1}
  #frostPanel .ch.hit{border-color:#2bbf5a;box-shadow:0 0 0 2px #2bbf5a inset}
  #frostPanel .ct{font-size:14px;font-weight:700;margin:2px 4px 4px;color:#cdd;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  #frostPanel .ch1 .ct{font-size:16px}
  #frostPanel .ch.hit .ct{color:#5ad17a}
  #frostPanel svg{display:block;width:100%;height:auto}
  #frostPanel .ft{padding:14px 18px;font-size:18px;font-weight:700;text-align:center;background:#14141c;border-top:1px solid #2a2a3a}
  #frostPanel button{margin:0 18px 14px;width:calc(100% - 36px);padding:9px;border:0;border-radius:8px;background:#b22;color:#fff;font:inherit;cursor:pointer}
  `;
  const style = document.createElement("style"); style.textContent = css; document.head.appendChild(style);

  const el = document.createElement("div");
  el.id = "frostPanel";
  el.innerHTML = `<div class="hd"><span class="dot"></span><b>숨은 측정 → Top-3</b>
      <span class="lg"><span class="sw" style="border-color:#2b6cff"></span>훈련 범위
        <span class="sw" style="border-color:#ff7a00"></span>측정
        <span class="sw" style="border-color:#ff3b3b"></span>범위 벗어남</span></div>
    <div class="st" id="fpSt">준비 중...</div><div class="rows" id="fpRows"></div><div class="ft" id="fpFt" style="display:none"></div>`;
  document.body.appendChild(el);
  const st = el.querySelector("#fpSt"), rows = el.querySelector("#fpRows"), ft = el.querySelector("#fpFt");
  let n = 0, top1 = 0, top3 = 0;

  // 후보 사이트: 훈련 띠(파랑) + 중앙값 + 측정(주황), 띠를 벗어난 구간은 빨강.
  function chart(site, meas) {
    const W = 320, H = 165, pad = 20, N = (meas && meas.length) || BINS;
    const x = (i) => pad + (i / (N - 1)) * (W - 2 * pad);
    const y = (v) => H - pad - (Math.min(Math.max(v, 0), YMAX) / YMAX) * (H - 2 * pad);
    const b = BANDS && BANDS[site];
    const open = x(20);
    let band = "", misfit = "";
    if (b) {
      const up = b.hi.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`);
      const dn = b.lo.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).reverse();
      band = `<polygon points="${up.concat(dn).join(" ")}" fill="#2b6cff" fill-opacity="0.18"/>
              <polyline points="${b.med.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}" fill="none" stroke="#2b6cff" stroke-width="1.3"/>`;
      if (meas) {  // 측정이 띠를 벗어난 구간: 띠 경계 -> 측정값까지 빨강
        const segs = [];
        for (let i = 0; i < meas.length; i++) {
          const m = meas[i];
          if (m > b.hi[i] + 0.002) segs.push(`M${x(i).toFixed(1)},${y(b.hi[i]).toFixed(1)}L${x(i).toFixed(1)},${y(m).toFixed(1)}`);
          else if (m < b.lo[i] - 0.002) segs.push(`M${x(i).toFixed(1)},${y(b.lo[i]).toFixed(1)}L${x(i).toFixed(1)},${y(m).toFixed(1)}`);
        }
        if (segs.length) misfit = `<path d="${segs.join("")}" stroke="#ff3b3b" stroke-width="1.3" opacity="0.75"/>`;
      }
    }
    const mpts = meas ? meas.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ") : "";
    const ticks = [1, 2, 3].map((v) =>
      `<line x1="${pad}" y1="${y(v)}" x2="${W - pad}" y2="${y(v)}" stroke="#1c1c26"/>
       <text x="2" y="${y(v) + 3}" fill="#555" font-size="8">${v}</text>`).join("");
    return `<svg viewBox="0 0 ${W} ${H}">
      <rect x="0" y="0" width="${W}" height="${H}" fill="#07070b"/>${ticks}
      <line x1="${open}" y1="${pad}" x2="${open}" y2="${H - pad}" stroke="#777" stroke-dasharray="2 2"/>
      <text x="${open + 2}" y="${pad + 8}" fill="#999" font-size="8">2초(열림)</text>
      ${band}${misfit}
      <polyline points="${mpts}" fill="none" stroke="#ff7a00" stroke-width="2"/>
    </svg>`;
  }

  function addResult(d) {
    const rb = document.createElement("div"); rb.className = "rb";
    if (d.error) {
      rb.innerHTML = `<div class="rh">실제 <b>${nm(d.site)}</b> <span class="tag no">오류</span> ${d.error}</div>`;
      rows.appendChild(rb); rows.scrollTop = rows.scrollHeight; return;
    }
    const top = (d.top || []).slice(0, 3);
    const isTop1 = d.guess === d.site, inTop3 = top.some((t) => t.site === d.site);
    n++; if (isTop1) top1++; if (inTop3) top3++;
    const tag = isTop1 ? `<span class="tag ok">✓ 1위 정답</span>`
      : inTop3 ? `<span class="tag t3">△ Top-3 적중</span>` : `<span class="tag no">✗ 빗나감</span>`;
    const charts = top.map((t, i) => {
      const hit = t.site === d.site;
      return `<div class="ch ch${i + 1}${hit ? " hit" : ""}"><div class="ct">${i + 1}위: ${nm(t.site)} · ${Math.round(t.p * 100)}%</div>${chart(t.site, d.sig)}</div>`;
    }).join("");
    rb.innerHTML = `<div class="rh">측정 ${n} · 실제 <b>${nm(d.site)}</b> ${tag}</div><div class="charts">${charts}</div>`;
    rows.appendChild(rb); rows.scrollTop = rows.scrollHeight;
  }

  window.addEventListener("message", (e) => {
    const d = e.data; if (!d || !d.frost) return;
    if (d.type === "status") st.textContent = d.msg;
    else if (d.type === "note" && d.msg) st.textContent = d.msg;
    else if (d.type === "result") addResult(d);
    else if (d.type === "alldone") {
      st.textContent = "측정 종료";
      ft.style.display = "block";
      ft.innerHTML = n ? `1위 정답 ${top1}/${n} · <span style="color:#e6c54a">Top-3 적중 ${top3}/${n}</span>` : "결과 없음";
    } else if (d.type === "error") st.textContent = "오류: " + d.msg;
  });

  window.frostAddStop = (iframe) => {
    if (el.querySelector("button")) return;
    const bb = document.createElement("button");
    bb.textContent = "■ 정지 & 저장";
    bb.onclick = () => { iframe.contentWindow.postMessage({ frostStop: true }, "*"); bb.disabled = true; bb.textContent = "저장 중..."; };
    el.appendChild(bb);
  };
})();
