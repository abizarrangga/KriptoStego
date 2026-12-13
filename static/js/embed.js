/* Logika UI halaman Enkripsi & Sisipkan (LSB) */
(function () {
  var form = document.getElementById("embedForm");
  var msgEl = document.getElementById("message");
  var countEl = document.getElementById("msgCount");
  var errEl = document.getElementById("embedError");
  var btn = document.getElementById("btnEmbed");
  var btnDefaultHtml = btn.innerHTML;

  var coverInput = document.getElementById("cover");
  var coverDropzone = document.getElementById("coverDropzone");
  var coverFileName = document.getElementById("coverFileName");
  var emptyState = document.getElementById("emptyEmbedState");

  var stegoPinView = document.getElementById("stegoPinView");
  var pwInput = document.getElementById("password");
  var randCheck = document.getElementById("random_positions");

  msgEl.addEventListener("input", function () {
    countEl.textContent = new TextEncoder().encode(msgEl.value).length;
  });

  // Jika pengguna mengisi Stego Password, aktifkan otomatis posisi piksel acak (PRNG)
  // dan sinkronkan ke password utama bila Secret Key masih kosong
  if (stegoPinView) {
    stegoPinView.addEventListener("input", function () {
      if (stegoPinView.value.trim().length > 0 && randCheck) {
        randCheck.checked = true;
      }
    });
  }

  function updateCoverBadge() {
    var f = coverInput.files && coverInput.files[0];
    if (f) {
      coverFileName.textContent = "📎 " + f.name;
      coverFileName.hidden = false;
    } else {
      coverFileName.hidden = true;
    }
  }

  coverInput.addEventListener("change", updateCoverBadge);

  if (coverDropzone) {
    ["dragenter", "dragover"].forEach(function (ev) {
      coverDropzone.addEventListener(ev, function (e) {
        e.preventDefault();
        coverDropzone.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach(function (ev) {
      coverDropzone.addEventListener(ev, function () {
        coverDropzone.classList.remove("dragover");
      });
    });
  }

  function setStepperDone(done) {
    ["stepCipher", "stepQR", "stepStego"].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.classList.toggle("done", done);
    });
    ["line1", "line2"].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.classList.toggle("done", done);
    });
  }

  function fmt(v, digits) {
    if (v === null || v === undefined) return "∞";
    return Number(v).toFixed(digits);
  }

  function renderMetrics(d) {
    var items = [
      ["MSE", fmt(d.metrics.mse, 4)],
      ["PSNR", fmt(d.metrics.psnr, 2) + " dB"],
      ["SSIM", fmt(d.metrics.ssim, 5)],
      ["Versi QR", "v" + d.qr_version + " (" + d.qr_modules + "×" + d.qr_modules + ")"],
      ["Payload Base64", d.payload_b64_len + " karakter"],
      ["Batas Cover", "≤ " + d.max_chars + " karakter"],
      ["Mode LSB", d.embed_info.mode + (d.embed_info.random_positions ? " (acak)" : "")],
      ["Total Waktu", fmt(d.timings.total_ms, 1) + " ms"],
    ];
    document.getElementById("metricGrid").innerHTML = items.map(function (it) {
      return '<div class="metric"><small>' + it[0] + "</small><strong>" + it[1] + "</strong></div>";
    }).join("");

    var bars = [
      ["Enkripsi AES", d.timings.enkripsi_ms],
      ["Generate QR", d.timings.generate_qr_ms],
      ["Penyisipan LSB", d.timings.embed_ms],
    ];
    var maxT = Math.max.apply(null, bars.map(function (b) { return b[1]; }).concat([1]));
    document.getElementById("timingBars").innerHTML = bars.map(function (b) {
      var pct = Math.max(2, (b[1] / maxT) * 100);
      return '<div class="bar-row"><span>' + b[0] + '</span><div class="bar-track">' +
        '<div class="bar-fill" style="width:' + pct + '%"></div></div><span>' +
        fmt(b[1], 1) + " ms</span></div>";
    }).join("");

    document.getElementById("jpegWarn").textContent = "⚠️ " + d.warning;
    document.getElementById("metricsCard").hidden = false;
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (stegoPinView && !pwInput.value && stegoPinView.value) {
      pwInput.value = stegoPinView.value;
    }
    errEl.hidden = true;
    btn.disabled = true;
    btn.textContent = "⏳ MEMPROSES ENKRIPSI & LSB...";

    fetch("/api/encrypt-embed", { method: "POST", body: new FormData(form) })
      .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
      .then(function (res) {
        if (!res.ok || !res.d.ok) {
          errEl.textContent = res.d.error || "Terjadi kesalahan.";
          errEl.hidden = false;
          setStepperDone(false);
          return;
        }
        var d = res.d;
        if (emptyState) emptyState.hidden = true;
        setStepperDone(true);
        renderMetrics(d);
        document.getElementById("imgCover").src = d.images.cover;
        document.getElementById("imgQR").src = d.images.qr;
        document.getElementById("imgStego").src = d.images.stego;
        document.getElementById("imgDiff").src = d.images.diff;
        document.getElementById("dlStego").href = d.images.stego;
        document.getElementById("dlQR").href = d.images.qr;
        document.getElementById("resultCard").hidden = false;
      })
      .catch(function (err) {
        errEl.textContent = "Gagal menghubungi server lokal: " + err;
        errEl.hidden = false;
      })
      .finally(function () {
        btn.disabled = false;
        btn.innerHTML = btnDefaultHtml;
      });
  });
})();
