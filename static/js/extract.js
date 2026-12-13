/* Logika UI halaman Ekstrak & Dekripsi (LSB) */
(function () {
  var form = document.getElementById("extractForm");
  var fileEl = document.getElementById("stego");
  var dropzone = document.getElementById("stegoDropzone");
  var fileNameEl = document.getElementById("stegoFileName");
  var preview = document.getElementById("stegoPreview");
  var emptyState = document.getElementById("emptyExtractState");
  var errEl = document.getElementById("extractError");
  var btn = document.getElementById("btnExtract");
  var btnDefaultHtml = btn.innerHTML;

  fileEl.addEventListener("change", function () {
    var f = fileEl.files && fileEl.files[0];
    if (!f) {
      preview.hidden = true;
      if (fileNameEl) fileNameEl.hidden = true;
      return;
    }
    if (fileNameEl) {
      fileNameEl.textContent = "📎 " + f.name;
      fileNameEl.hidden = false;
    }
    preview.src = URL.createObjectURL(f);
    preview.hidden = false;
  });

  if (dropzone) {
    ["dragenter", "dragover"].forEach(function (ev) {
      dropzone.addEventListener(ev, function (e) {
        e.preventDefault();
        dropzone.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach(function (ev) {
      dropzone.addEventListener(ev, function () {
        dropzone.classList.remove("dragover");
      });
    });
  }

  function updateExtractStepper(layers) {
    var s1 = document.getElementById("stepExtLsb");
    var s2 = document.getElementById("stepExtQr");
    var s3 = document.getElementById("stepExtAes");
    var l1 = document.getElementById("extLine1");
    var l2 = document.getElementById("extLine2");
    if (!layers || !s1 || !s2 || !s3) return;

    function applyState(el, stateObj) {
      el.classList.remove("done", "fail");
      if (stateObj && stateObj.ok) el.classList.add("done");
      else if (stateObj && stateObj.msg) el.classList.add("fail");
    }
    applyState(s1, layers.ekstraksi);
    applyState(s2, layers.qr);
    applyState(s3, layers.dekripsi);
    if (l1) l1.classList.toggle("done", !!(layers.ekstraksi && layers.ekstraksi.ok));
    if (l2) l2.classList.toggle("done", !!(layers.qr && layers.qr.ok));
  }

  document.getElementById("copyBtn").addEventListener("click", function () {
    var text = document.getElementById("plain").textContent;
    if (navigator.clipboard) navigator.clipboard.writeText(text);
  });

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    errEl.hidden = true;
    btn.disabled = true;
    btn.textContent = "⏳ MEMBONGKAR STEGO & DEKRIPSI...";

    fetch("/api/extract-decrypt", { method: "POST", body: new FormData(form) })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (!d.layers) {
          errEl.textContent = d.error || "Terjadi kesalahan.";
          errEl.hidden = false;
          return;
        }
        if (emptyState) emptyState.hidden = true;
        updateExtractStepper(d.layers);

        var order = [
          ["ekstraksi", "Lapis 3 — Ekstraksi Bit & Header"],
          ["qr", "Lapis 2 — Pembacaan QR Code"],
          ["dekripsi", "Lapis 1 — Dekripsi AES-256-GCM"],
        ];
        document.getElementById("layers").innerHTML = order.map(function (it) {
          var st = d.layers[it[0]];
          var icon = st.ok ? "✅" : "❌";
          return '<li class="' + (st.ok ? "ok" : "fail") + '"><b>' + icon + " " + it[1] +
            "</b><span>" + st.msg + "</span></li>";
        }).join("");

        var msgBox = document.getElementById("msgBox");
        if (d.ok && d.message !== null) {
          document.getElementById("plain").textContent = d.message;
          msgBox.hidden = false;
        } else {
          msgBox.hidden = true;
        }

        var qrFig = document.getElementById("qrFig");
        if (d.qr_image) {
          document.getElementById("qrImg").src = d.qr_image;
          qrFig.hidden = false;
        } else {
          qrFig.hidden = true;
        }

        var t = d.timings || {};
        document.getElementById("timing").textContent =
          "Waktu — Ekstraksi: " + (t.ekstraksi_ms || 0) + " ms · Decode QR: " +
          (t.decode_qr_ms || 0) + " ms · Dekripsi: " + (t.dekripsi_ms || 0) + " ms";
        document.getElementById("statusCard").hidden = false;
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
