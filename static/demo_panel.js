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
  @font-face{font-family:'GoodNeighbor';
    src:url('https://cdn.jsdelivr.net/gh/projectnoonnu/noonfonts_11-01@1.0/GoodNeighbors-Good-Neighbors-Regular.woff2') format('woff2');
    font-weight:400;font-display:swap}
  body.frostReveal{padding-right:58vw!important;box-sizing:border-box;
    font-family:'GoodNeighbor',system-ui,"Malgun Gothic",sans-serif;background:#F5F5DC!important;color:#5a3a28!important}
  body.frostReveal .wrap{color:#5a3a28}
  body.frostReveal .brand{color:#E35336}
  body.frostReveal .title{color:#5a3a28}
  body.frostReveal .artist{color:#a07a5a}
  body.frostReveal .art{background:radial-gradient(circle at 30% 30%,#F4A460,#E35336 72%)!important;box-shadow:none!important}
  body.frostReveal .bar{background:#ece3cf}
  body.frostReveal .bar>span{background:#E35336}
  body.frostReveal .time{color:#b09a7a}
  body.frostReveal .play{background:#E35336;color:#fff;box-shadow:none}
  body.frostReveal ul.list li{border-top-color:#e6dcc4;color:#7a5a40}
  body.frostReveal ul.list li.now{color:#E35336}
  #frostPanel{position:fixed;right:0;top:0;bottom:0;width:58vw;display:flex;flex-direction:column;
    background:#FBF7EC;color:#5a3a28;border-left:1px solid rgba(160,82,45,.2);
    box-shadow:-18px 0 44px rgba(160,82,45,.07);font-family:'GoodNeighbor',system-ui,"Malgun Gothic",sans-serif;z-index:99999;overflow:hidden}
  #frostPanel .hd{display:flex;align-items:center;gap:10px;padding:18px 24px;border-bottom:1px solid rgba(160,82,45,.14)}
  #frostPanel .dot{width:7px;height:7px;border-radius:50%;background:#E35336;animation:fp 1.8s infinite}
  @keyframes fp{50%{opacity:.35}}
  #frostPanel .hd b{font-size:19px;letter-spacing:.5px;color:#A0522D;font-weight:400}
  #frostPanel .hd .lg{margin-left:auto;font-size:12px;color:#b09a7a}
  #frostPanel .hd .sw{display:inline-block;width:16px;height:0;border-top:3px solid;vertical-align:middle;margin:0 4px;border-radius:2px}
  #frostPanel .st{padding:12px 24px;font:14px/1.5 'GoodNeighbor',system-ui,sans-serif;color:#a07a5a;border-bottom:1px solid rgba(160,82,45,.1);min-height:18px}
  #frostPanel .rows{flex:1 1 auto;min-height:0;overflow:auto;padding:6px 0;scrollbar-width:thin;scrollbar-color:#d98841 transparent}
  #frostPanel .rows::-webkit-scrollbar{width:8px}
  #frostPanel .rows::-webkit-scrollbar-track{background:transparent}
  #frostPanel .rows::-webkit-scrollbar-thumb{background:#d98841;border-radius:999px;border:2px solid transparent;background-clip:padding-box}
  #frostPanel .rows::-webkit-scrollbar-thumb:hover{background:#E35336;background-clip:padding-box}
  #frostPanel .rb{padding:18px 22px;border-bottom:1px solid rgba(160,82,45,.1)}
  #frostPanel .rb .rh{font-size:16px;margin:0 4px 13px;color:#7a5038;font-weight:400}
  #frostPanel .rb .rh b{color:#A0522D}
  #frostPanel .charts{display:flex;gap:16px;align-items:flex-end;flex-wrap:nowrap}
  #frostPanel .ch{background:#fff;border:1px solid rgba(160,82,45,.15);border-radius:12px;padding:13px 13px 8px;min-width:0}
  #frostPanel .ch1{flex:1.8}  #frostPanel .ch2{flex:1.25}  #frostPanel .ch3{flex:1}
  #frostPanel .ch.hit{border-color:#5BA86E;box-shadow:0 0 0 1px #5BA86E inset}
  #frostPanel .ch.hit .ct{color:#4a9d5f}
  #frostPanel .ct{font-size:15px;font-weight:400;margin:2px 4px 7px;color:#8a5a3a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  #frostPanel .ch1 .ct{font-size:17px;color:#A0522D}
  #frostPanel svg{display:block;width:100%;height:auto;border-radius:6px}
  #frostPanel .ft{padding:18px 24px;font-size:18px;font-weight:400;text-align:center;color:#A0522D;border-top:1px solid rgba(160,82,45,.14)}
  #frostPanel button{margin:0 22px 18px;width:calc(100% - 44px);padding:11px;border:1px solid #E35336;border-radius:10px;
    background:#E35336;color:#fff;font:inherit;cursor:pointer;transition:background .2s}
  #frostPanel button:hover{background:#c9442b}
  `;
  const style = document.createElement("style"); style.textContent = css; document.head.appendChild(style);

  const el = document.createElement("div");
  el.id = "frostPanel";
  el.innerHTML = `<div class="hd"><span class="dot"></span><b>숨은 측정 → Top-3</b>
      <span class="lg"><span class="sw" style="border-color:#F4A460"></span>훈련 범위
        <span class="sw" style="border-color:#E35336"></span>측정
        <span class="sw" style="border-color:#A0522D"></span>범위 벗어남</span></div>
    <div class="st" id="fpSt">준비 중...</div><div class="rows" id="fpRows"></div><div class="ft" id="fpFt" style="display:none"></div>`;
  document.body.appendChild(el);
  document.body.classList.add("frostReveal");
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
      band = `<polygon points="${up.concat(dn).join(" ")}" fill="#F4A460" fill-opacity="0.28"/>
              <polyline points="${b.med.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}" fill="none" stroke="#d98841" stroke-width="1.3"/>`;
      if (meas) {  // 측정이 띠를 벗어난 구간: 띠 경계 -> 측정값까지 빨강
        const segs = [];
        for (let i = 0; i < meas.length; i++) {
          const m = meas[i];
          if (m > b.hi[i] + 0.002) segs.push(`M${x(i).toFixed(1)},${y(b.hi[i]).toFixed(1)}L${x(i).toFixed(1)},${y(m).toFixed(1)}`);
          else if (m < b.lo[i] - 0.002) segs.push(`M${x(i).toFixed(1)},${y(b.lo[i]).toFixed(1)}L${x(i).toFixed(1)},${y(m).toFixed(1)}`);
        }
        if (segs.length) misfit = `<path d="${segs.join("")}" stroke="#A0522D" stroke-width="1.3" opacity="0.8"/>`;
      }
    }
    const mpts = meas ? meas.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ") : "";
    const ticks = [1, 2, 3].map((v) =>
      `<line x1="${pad}" y1="${y(v)}" x2="${W - pad}" y2="${y(v)}" stroke="#efe3d0"/>
       <text x="2" y="${y(v) + 3}" fill="#c0a27e" font-size="8">${v}</text>`).join("");
    return `<svg viewBox="0 0 ${W} ${H}">
      <rect x="0" y="0" width="${W}" height="${H}" fill="#fffdf7"/>${ticks}
      <line x1="${open}" y1="${pad}" x2="${open}" y2="${H - pad}" stroke="#d8c3a0" stroke-dasharray="2 2"/>
      <text x="${open + 2}" y="${pad + 8}" fill="#b89a74" font-size="8">2초(열림)</text>
      ${band}${misfit}
      <polyline points="${mpts}" fill="none" stroke="#E35336" stroke-width="2.2"/>
    </svg>`;
  }

  function addResult(d) {
    const rb = document.createElement("div"); rb.className = "rb";
    if (d.error) {
      rb.innerHTML = `<div class="rh">실제 <b>${nm(d.site)}</b> <span class="tag no">오류</span> ${d.error}</div>`;
      rows.appendChild(rb); rows.scrollTop = rows.scrollHeight; return;
    }
    const top = (d.top || []).slice(0, 3);
    n++;
    const charts = top.map((t, i) => {
      const hit = t.site === d.site ? " hit" : "";
      return `<div class="ch ch${i + 1}${hit}"><div class="ct">${i + 1}위: ${nm(t.site)} · ${Math.round(t.p * 100)}%</div>${chart(t.site, d.sig)}</div>`;
    }).join("");
    rb.innerHTML = `<div class="rh">측정 ${n} · 실제 <b>${nm(d.site)}</b></div><div class="charts">${charts}</div>`;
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
      ft.innerHTML = n ? `총 ${n}회 측정` : "결과 없음";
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
