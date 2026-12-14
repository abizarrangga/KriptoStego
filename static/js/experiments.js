/* Logika halaman Pengujian (terhubung sesi Enkripsi & Ekstrak + T1, T2, T3, T4) */
(function () {
  var form = document.getElementById("expForm");
  var btnRun = document.getElementById("btnRun");
  var btnRefresh = document.getElementById("btnRefresh");
  var btnReloadSession = document.getElementById("btnReloadSession");
  var activeCoverInfo = document.getElementById("activeCoverInfo");
  var progWrap = document.getElementById("progWrap");
  var progBar = document.getElementById("progBar");
  var progText = document.getElementById("progText");
  var errEl = document.getElementById("expError");
  var pollTimer = null;

  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function fmt(v, digits) {
    if (v === null || v === undefined) return "∞";
    return Number(v).toFixed(digits);
  }

  function loadSession() {
    fetch("/api/experiments/session")
      .then(function (r) { return r.json(); })
      .then(function (d) {
        var emptyEl = document.getElementById("sessionEmpty");
        var contentEl = document.getElementById("sessionContent");
        if (!d.embed) {
          emptyEl.hidden = false;
          contentEl.hidden = true;
          btnRun.disabled = true;
          activeCoverInfo.className = "alert warn";
          activeCoverInfo.style.background = "";
          activeCoverInfo.style.borderColor = "";
          activeCoverInfo.style.color = "";
          activeCoverInfo.innerHTML =
            'Belum ada citra dari halaman Enkripsi &amp; Sisipkan. Silakan sisipkan pesan terlebih dahulu di halaman ' +
            '<a href="/">Enkripsi &amp; Sisipkan</a> sebelum menjalankan pengujian.';
          return;
        }
        var e = d.embed;
        emptyEl.hidden = true;
        contentEl.hidden = false;
        btnRun.disabled = false;
        activeCoverInfo.className = "alert";
        activeCoverInfo.style.background = "var(--ok-bg)";
        activeCoverInfo.style.borderColor = "var(--ok)";
        activeCoverInfo.style.color = "var(--text)";
        activeCoverInfo.textContent =
          "✅ Citra uji aktif dari Enkripsi & Sisipkan: " + e.cover_name + " (" +
          e.size[0] + "×" + e.size[1] + " px, Mode LSB " + e.embed_info.mode + ", EC " + e.ec + ").";

        document.getElementById("sessionMeta").textContent =
          "Citra: " + e.cover_name + " (" + e.size[0] + "×" + e.size[1] + " px) · Mode LSB: " +
          e.embed_info.mode + " · QR v" + e.qr_version + " (EC " + e.ec + ") · Pukul " + e.timestamp;
        document.getElementById("sessCover").src = e.images.cover;
        document.getElementById("sessQR").src = e.images.qr;
        document.getElementById("sessStego").src = e.images.stego;
        document.getElementById("sessDiff").src = e.images.diff;
        document.getElementById("sessHist").src = e.histogram;

        var items = [
          ["MSE", fmt(e.metrics.mse, 5)],
          ["PSNR", fmt(e.metrics.psnr, 2) + " dB"],
          ["SSIM", fmt(e.metrics.ssim, 5)],
          ["Payload Base64", e.payload_b64_len + " kar"],
          ["Enkripsi AES", fmt(e.timings.enkripsi_ms, 1) + " ms"],
          ["Sisipkan LSB", fmt(e.timings.embed_ms, 2) + " ms"],
        ];
        document.getElementById("sessMetrics").innerHTML = items.map(function (it) {
          return '<div class="metric"><small>' + it[0] + "</small><strong>" + it[1] + "</strong></div>";
        }).join("");

        var extBox = document.getElementById("sessExtract");
        if (!d.extract) {
          extBox.innerHTML = 'Belum ada sesi <a href="/ekstrak">Ekstrak &amp; Dekripsi</a>.';
        } else {
          var x = d.extract;
          var badge = x.ok ? "✅ Berhasil dipulihkan (" + x.message_bytes + " byte)" : "❌ Gagal";
          extBox.innerHTML =
            "<strong>" + badge + "</strong> — File: " + esc(x.stego_name) + " (" + x.timestamp + ")<br>" +
            "Lapis 3 Ekstraksi: " + (x.layers.ekstraksi.ok ? "✅" : "❌") + " · " +
            "Lapis 2 QR: " + (x.layers.qr.ok ? "✅" : "❌") + " · " +
            "Lapis 1 Dekripsi: " + (x.layers.dekripsi.ok ? "✅" : "❌") + "<br>" +
            "Waktu: Ekstraksi " + (x.timings.ekstraksi_ms || 0) + " ms · Decode QR " +
            (x.timings.decode_qr_ms || 0) + " ms · Dekripsi " + (x.timings.dekripsi_ms || 0) + " ms";
        }
      });
  }

  function loadResults() {
    fetch("/api/experiments/results")
      .then(function (r) { return r.json(); })
      .then(function (d) {
        var figBox = document.getElementById("figures");
        if (!d.figures || !d.figures.length) {
          figBox.innerHTML = '<p class="hint">Belum ada grafik hasil.</p>';
        } else {
          var ts = Date.now();
          figBox.innerHTML = d.figures.map(function (f) {
            var url = "/results/figures/" + encodeURIComponent(f);
            return '<figure><img src="' + url + "?t=" + ts + '" alt="' + esc(f) + '">' +
              "<figcaption>" + esc(f) + ' · <a href="' + url + '?download=1">Unduh PNG</a></figcaption></figure>';
          }).join("");
        }

        var tabBox = document.getElementById("tables");
        var names = Object.keys(d.tables || {});
        if (!names.length) {
          tabBox.innerHTML = '<p class="hint">Belum ada tabel CSV.</p>';
        } else {
          tabBox.innerHTML = names.map(function (name) {
            var t = d.tables[name];
            var dl = "/results/" + encodeURIComponent(name) + "?download=1";
            var head = "<tr>" + t.header.map(function (h) { return "<th>" + esc(h) + "</th>"; }).join("") + "</tr>";
            var rows = t.rows.map(function (r) {
              return "<tr>" + r.map(function (c) { return "<td>" + esc(c) + "</td>"; }).join("") + "</tr>";
            }).join("");
            return '<div class="card-head"><h3>' + esc(name) + " (" + t.total_rows + " baris)</h3>" +
              '<a class="btn small" href="' + dl + '">⬇ Unduh CSV</a></div>' +
              '<div class="table-wrap"><table><thead>' + head + "</thead><tbody>" + rows + "</tbody></table></div>";
          }).join("");
        }
      });
  }

  function pollStatus() {
    fetch("/api/experiments/status")
      .then(function (r) { return r.json(); })
      .then(function (st) {
        progWrap.hidden = false;
        progBar.style.width = st.progress + "%";
        progText.textContent = st.progress + "% — " + (st.stage || "");
        if (st.error) {
          errEl.textContent = st.error;
          errEl.hidden = false;
        }
        if (!st.running) {
          clearInterval(pollTimer);
          pollTimer = null;
          btnRun.disabled = false;
          btnRun.textContent = "▶ Jalankan Pengujian";
          loadResults();
        }
      });
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    errEl.hidden = true;
    var tests = Array.from(form.querySelectorAll('input[name="t"]:checked')).map(function (c) { return c.value; });
    if (!tests.length) {
      errEl.textContent = "Pilih minimal satu pengujian.";
      errEl.hidden = false;
      return;
    }
    var reps = Number(document.getElementById("reps").value) || 10;
    btnRun.disabled = true;
    btnRun.textContent = "⏳ Sedang berjalan...";

    fetch("/api/experiments/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tests: tests, reps: reps }),
    })
      .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
      .then(function (res) {
        if (!res.ok || !res.d.ok) {
          errEl.textContent = res.d.error || "Gagal memulai pengujian.";
          errEl.hidden = false;
          btnRun.disabled = false;
          btnRun.textContent = "▶ Jalankan Pengujian";
          return;
        }
        progWrap.hidden = false;
        if (pollTimer) clearInterval(pollTimer);
        pollTimer = setInterval(pollStatus, 1000);
        pollStatus();
      })
      .catch(function (err) {
        errEl.textContent = "Gagal menghubungi server: " + err;
        errEl.hidden = false;
        btnRun.disabled = false;
        btnRun.textContent = "▶ Jalankan Pengujian";
      });
  });

  btnRefresh.addEventListener("click", loadResults);
  btnReloadSession.addEventListener("click", loadSession);
  loadSession();
  loadResults();
})();
