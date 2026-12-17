export default function({parentElement, data, setTriggerValue}) {
  const el = id => parentElement.querySelector("#" + id);
  const review = el("reviewText");
  const button = el("analyzeBtn");
  const label = button.querySelector("span");
  const idleLabel = "Deteksi Sentimen";
  const hint = parentElement.querySelector("#emptyResult strong");
  if (hint) hint.textContent = idleLabel;
  const options = [...parentElement.querySelectorAll(".example-chip")];
  const names = {positive: "Positif", neutral: "Netral", negative: "Negatif"};
  const marks = {positive: "✓", neutral: "–", negative: "!"};
  const percent = value => value.toLocaleString("id-ID", {
    minimumFractionDigits: 2, maximumFractionDigits: 2
  }) + "%";


  function setBusy(busy) {
    button.disabled = busy;
    label.textContent = busy ? "Menganalisis…" : idleLabel;
    el("resultPanel").setAttribute("aria-busy", String(busy));
  }

  function clearResult() {
    el("emptyResult").classList.remove("hidden");
    el("resultContent").classList.add("hidden");
    el("errorMessage").textContent = "";
    if (el("processing")) el("processing").open = false;
    if (el("cleaned")) el("cleaned").textContent = "";
    if (el("normalized")) el("normalized").textContent = "";
  }

  function changed() {
    // Jangan tampilkan respons yang terlambat setelah teks diubah atau direset.
    delete button.dataset.request;
    setBusy(false);
    clearResult();
    el("charCount").textContent = review.value.length.toLocaleString("id-ID");
    for (const chip of options) {
      chip.classList.toggle("chosen", review.value === chip.dataset.text);
    }
  }

  function fill(text) {
    review.value = text;
    changed();
    review.focus();
  }

  function present(result) {
    const key = result.sentiment;
    if (!Object.hasOwn(names, key) || !Number.isFinite(result.confidence) ||
        !Object.keys(names).every(k => Number.isFinite(result.probabilities?.[k]))) {
      throw new Error("Format hasil prediksi tidak sesuai. Periksa konfigurasi model.");
    }
    el("sentimentName").textContent = names[key];
    el("confidenceValue").textContent = percent(result.confidence);
    const icon = el("sentimentIcon");
    icon.className = "sentiment-icon " + key;
    icon.textContent = marks[key];
    if (el("cleaned")) el("cleaned").textContent = result.preprocessing.lowercase_clean;
    if (el("normalized")) el("normalized").textContent = result.preprocessing.normalized;
    if (el("limitNote")) el("limitNote").hidden = !result.truncated;
    for (const field of Object.keys(names)) {
      const value = result.probabilities[field];
      el(field + "Value").textContent = percent(value);
      el(field + "Bar").style.width = value + "%";
    }
    el("emptyResult").classList.add("hidden");
    el("resultContent").classList.remove("hidden");
  }

  function analyze() {
    const text = review.value.trim();
    clearResult();
    if (!text) {
      el("errorMessage").textContent = "Masukkan teks terlebih dahulu.";
      review.focus();
      return;
    }
    const id = crypto.randomUUID();
    button.dataset.request = id;
    setBusy(true);
    setTriggerValue("submission", {id, text});
  }

  review.oninput = changed;
  options.forEach(chip => chip.onclick = () => fill(chip.dataset.text));
  el("resetBtn").onclick = () => fill("");
  button.onclick = analyze;

  if (data && button.dataset.request === data.id) {
    delete button.dataset.request;
    setBusy(false);
    if (data.error) el("errorMessage").textContent = data.error;
    else {
      present(data);
      el("processing").hidden = false;
    }
  }
}
