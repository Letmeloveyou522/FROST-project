// Main-thread orchestrator. The actual OPFS reads/writes happen inside
// worker.js, because createSyncAccessHandle() only works in a Worker.

// onMeasureStart: optional callback fired the instant the worker starts recording.
// extra: optional object merged into the /submit payload (auto-mode metadata).
// stopFlag: optional Int32Array on a SharedArrayBuffer; set [0] = 1 to end the
// recording early (long recordings pass durationMs = Infinity and stop this way).
function runAttack({ label, sizeGB, durationMs, preload, session, onStatus, onMeasureStart, extra, stopFlag }) {
  return new Promise((resolve, reject) => {
    // [수정] 측정 시작 시각을 기록한다. 나중에 측정 순서나 시간대를 확인할 때 쓴다.
    const startedAt = new Date().toISOString();
    const worker = new Worker("/worker.js");

    worker.onmessage = async (e) => {
      const msg = e.data;

      if (msg.type === "status") {
        onStatus(msg.msg);
        return;
      }

      if (msg.type === "measuring") {
        if (onMeasureStart) onMeasureStart(msg);
        return;
      }

      if (msg.type === "error") {
        worker.terminate();
        reject(new Error(msg.message));
        return;
      }

      if (msg.type === "done") {
        worker.terminate();
        onStatus("Uploading...");
        try {
          // A network error ("Failed to fetch") never reached the server, so
          // it is safe to send again; a few retries keep a long collection
          // from stopping on one hiccup. Server errors (400) are not retried.
          const post = async (body) => {
            for (let attempt = 1; ; attempt++) {
              try {
                return await fetch("/submit", { method: "POST", headers: { "Content-Type": "application/json" }, body });
              } catch (err) {
                if (attempt >= 4) throw err;
                onStatus(`Upload failed (${err.message}), retrying ${attempt}/3...`);
                await new Promise((r) => setTimeout(r, 2000 * attempt));
              }
            }
          };
          const res = await post(
            // [수정] 측정 조건과 브라우저 정보를 함께 보낸다.
            // userAgent는 같은 기기·브라우저에서 모은 데이터인지 구분하는 데 쓴다.
            JSON.stringify({
              label: msg.label,
              trace: msg.trace,
              times: msg.times,
              sizeGB: msg.sizeGB,
              fileSizeBytes: msg.fileSizeBytes,
              durationMs: msg.durationMs,
              preload: msg.preload,
              startEpochMs: msg.startEpochMs,
              session,
              startedAt,
              userAgent: navigator.userAgent,
              ...(extra || {}),
            }),
          );
          const result = await res.json();
          // [수정] 서버가 400을 돌려주면 (잘못된 데이터) 에러로 처리해서 화면에 보여준다.
          if (!res.ok) throw new Error(result.error || "upload failed");
          // Reads this fast (<= 0.02 ms) were served from RAM, not the SSD.
          const fromRam = msg.trace.filter((v) => v <= 0.02).length;
          const ramPct = ((100 * fromRam) / msg.trace.length).toFixed(1);
          const gb = (msg.fileSizeBytes / 1024 ** 3).toFixed(2);
          onStatus(
            `Done. Saved ${result.samples} samples under label "${msg.label}". ` +
            `File ${gb} GB, preload ${msg.preload ? "on" : "off"}, ${ramPct}% of reads from RAM.`
          );
          resolve({ trace: msg.trace, times: msg.times, ...result });  // result: server reply (samples, visits)
        } catch (err) {
          reject(err);
        }
      }
    };

    worker.onerror = (e) => {
      worker.terminate();
      reject(new Error(e.message || "worker error"));
    };

    worker.postMessage({ label, sizeGB, durationMs, preload: !!preload, stopFlag });
  });
}

window.runAttack = runAttack;
