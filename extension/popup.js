// popup.js — controls the popup UI and communicates with the FastAPI backend

const API_BASE = "http://localhost:8000";

// ── DOM refs ────────────────────────────────────────────
const statusBadge    = document.getElementById("status-badge");
const statusText     = document.getElementById("status-text");
const textInput      = document.getElementById("text-input");
const charCount      = document.getElementById("char-count");
const correctBtn     = document.getElementById("correct-btn");
const loadingSection = document.getElementById("loading-section");
const resultsSection = document.getElementById("results-section");
const errorSection   = document.getElementById("error-section");
const errorMessage   = document.getElementById("error-message");
const inputSection   = document.getElementById("input-section");
const correctedText  = document.getElementById("corrected-text");
const correctionsList= document.getElementById("corrections-list");
const correctionsCount = document.getElementById("corrections-count");
const copyBtn        = document.getElementById("copy-btn");
const clearBtn       = document.getElementById("clear-btn");

let lastResult = null;

// ── Health check ────────────────────────────────────────
async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/health`, { method: "GET" });
    if (res.ok) {
      const data = await res.json();
      if (data.model_loaded) {
        setStatus("online", "Online");
      } else {
        setStatus("checking", "Loading model…");
        // Re-check in 3 seconds
        setTimeout(checkHealth, 3000);
      }
    } else {
      setStatus("offline", "Offline");
    }
  } catch {
    setStatus("offline", "Offline");
  }
}

function setStatus(state, label) {
  statusBadge.className = `badge badge-${state}`;
  statusText.textContent = label;
}

// ── Character counter ───────────────────────────────────
textInput.addEventListener("input", () => {
  const len = textInput.value.length;
  charCount.textContent = `${len.toLocaleString()} / 5 000`;
  correctBtn.disabled = len === 0;
});

// ── Correct button ──────────────────────────────────────
correctBtn.addEventListener("click", () => {
  const text = textInput.value.trim();
  if (!text) return;
  runCorrection(text);
});

// ── Also allow Ctrl+Enter ───────────────────────────────
textInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    correctBtn.click();
  }
});

// ── API call ────────────────────────────────────────────
async function runCorrection(text) {
  showSection("loading");

  try {
    const res = await fetch(`${API_BASE}/api/correct`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, top_k: 3 }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Server returned ${res.status}`);
    }

    const data = await res.json();
    lastResult = data;
    renderResults(data);
    showSection("results");
  } catch (err) {
    errorMessage.textContent = err.message || "Could not reach the backend.";
    showSection("error");
  }
}

// ── Render results ──────────────────────────────────────
function renderResults(data) {
  const { corrected, corrections } = data;

  if (corrections.length === 0) {
    correctedText.innerHTML = "";
    correctionsList.innerHTML = `
      <div class="no-corrections">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
          <polyline points="22 4 12 14.01 9 11.01"/>
        </svg>
        <p>No typos found — your text looks great!</p>
      </div>`;
    correctionsCount.textContent = "✓ clean";
    return;
  }

  // Highlight corrected words in the output
  let html = escapeHTML(corrected);
  // Build highlight map (reverse so offsets don't shift)
  const sorted = [...corrections].sort((a, b) => b.start - a.start);
  for (const c of sorted) {
    const word = escapeHTML(c.corrected_word);
    // Use a simple regex-replace on the corrected text
    html = html.replace(
      new RegExp(`\\b${escapeRegex(c.corrected_word)}\\b`),
      `<span class="corrected-word" title="was: ${escapeHTML(c.original_word)}">${word}</span>`
    );
  }
  correctedText.innerHTML = html;

  // Corrections cards
  correctionsList.innerHTML = corrections
    .map(
      (c) => `
    <div class="correction-card">
      <span class="word-original">${escapeHTML(c.original_word)}</span>
      <span class="correction-arrow">→</span>
      <span class="word-corrected">${escapeHTML(c.corrected_word)}</span>
      <span class="correction-confidence">${(c.confidence * 100).toFixed(1)}%</span>
    </div>`
    )
    .join("");

  correctionsCount.textContent = `${corrections.length} fix${corrections.length !== 1 ? "es" : ""}`;
}

// ── Copy button ─────────────────────────────────────────
copyBtn.addEventListener("click", async () => {
  if (!lastResult) return;
  try {
    await navigator.clipboard.writeText(lastResult.corrected);
    showToast("Copied to clipboard!");
  } catch {
    showToast("Copy failed — try selecting manually");
  }
});

// ── Clear button ────────────────────────────────────────
clearBtn.addEventListener("click", () => {
  textInput.value = "";
  charCount.textContent = "0 / 5 000";
  correctBtn.disabled = true;
  lastResult = null;
  showSection("input");
});

// ── Section visibility helper ───────────────────────────
function showSection(name) {
  loadingSection.classList.toggle("hidden", name !== "loading");
  resultsSection.classList.toggle("hidden", name !== "results");
  errorSection.classList.toggle("hidden",   name !== "error");
  // Keep input visible unless loading
  inputSection.style.display = name === "loading" ? "none" : "";
}

// ── Toast ───────────────────────────────────────────────
function showToast(msg) {
  let toast = document.querySelector(".toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.className = "toast";
    document.body.appendChild(toast);
  }
  toast.textContent = msg;
  requestAnimationFrame(() => {
    toast.classList.add("visible");
    setTimeout(() => toast.classList.remove("visible"), 2000);
  });
}

// ── Escape helpers ──────────────────────────────────────
function escapeHTML(str) {
  const d = document.createElement("div");
  d.textContent = str;
  return d.innerHTML;
}

function escapeRegex(str) {
  return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

// ── Init ────────────────────────────────────────────────
checkHealth();
