// static/js/app.js

const $ = (sel) => document.querySelector(sel);

function showError(msg) {
  const b = $("#errorBanner");
  b.textContent = msg;
  b.style.display = "block";
}
function clearError() {
  $("#errorBanner").style.display = "none";
}
function showLoading(on = true) {
  $("#dtc-loading").style.display = on ? "flex" : "none";
}
function toast(msg, ms = 2200) {
  const t = $("#dtc-toaster");
  t.textContent = msg;
  t.style.display = "block";
  setTimeout(() => (t.style.display = "none"), ms);
}

let currentWorkdir = null;

window.addEventListener("DOMContentLoaded", () => {
  const uploadForm = $("#uploadForm");
  const modelSel = $("#modelSelect");
  const previewBlock = $("#previewBlock");
  const iframe = $("#previewFrame");
  const btnRetry = $("#btnRetry");
  const btnGenerate = $("#btnGenerate");
  const btnRaw = $("#btnRaw");
  const btnHtml = $("#btnHtml");

  uploadForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();

    const file = $("#imageInput").files[0];
    if (!file) {
      showError("Please select an image to upload.");
      return;
    }
    const fd = new FormData();
    fd.append("image", file);
    fd.append("model", modelSel.value);
    fd.append("max_tokens", "6000");

    showLoading(true);
    try {
      const res = await fetch("/api/convert", { method: "POST", body: fd });
      const data = await res.json();
      if (!data.ok) {
        showError(data.error || "Conversion failed.");
        showLoading(false);
        return;
      }
      currentWorkdir = data.workdir;
      iframe.src = `/preview/${currentWorkdir}`;
      previewBlock.style.display = "block";
      btnRaw.href = `/download/${currentWorkdir}/raw_response.txt`;
      btnHtml.href = `/download/${currentWorkdir}/generated.html`;
      toast("Preview generated.");
    } catch (err) {
      showError("Network error during conversion.");
    } finally {
      showLoading(false);
    }
  });

  btnRetry.addEventListener("click", async () => {
    if (!currentWorkdir) return;
    clearError();
    showLoading(true);
    const fd = new FormData();
    fd.append("workdir", currentWorkdir);
    fd.append("model", modelSel.value);
    fd.append("max_tokens", "6000");
    try {
      const res = await fetch("/api/retry", { method: "POST", body: fd });
      const data = await res.json();
      if (!data.ok) {
        showError(data.error || "Retry failed.");
        showLoading(false);
        return;
      }
      currentWorkdir = data.workdir;
      $("#previewFrame").src = `/preview/${currentWorkdir}`;
      $("#btnRaw").href = `/download/${currentWorkdir}/raw_response.txt`;
      $("#btnHtml").href = `/download/${currentWorkdir}/generated.html`;
      toast("New version generated.");
    } catch (e) {
      showError("Network error during retry.");
    } finally {
      showLoading(false);
    }
  });

  btnGenerate.addEventListener("click", async () => {
    if (!currentWorkdir) return;
    clearError();
    showLoading(true);
    const fd = new FormData();
    fd.append("workdir", currentWorkdir);
    try {
      const res = await fetch("/api/generate_siebel", { method: "POST", body: fd });
      const data = await res.json();
      if (!data.ok) {
        showError(data.error || "Generation failed.");
      } else {
        toast(data.message || "Generated Siebel WebTemplate.");
      }
    } catch (e) {
      showError("Network error during generation.");
    } finally {
      showLoading(false);
    }
  });
});
