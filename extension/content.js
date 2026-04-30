// content.js — detects typing in inputs/contenteditable and sends messages to background

(() => {
  "use strict";

  const DEBOUNCE_MS = 1500; // wait 1.5s after user stops typing
  let debounceTimer = null;

  // Elements we care about
  const EDITABLE_SELECTOR =
    'input[type="text"], input[type="search"], input:not([type]), textarea, [contenteditable="true"]';

  // ── Attach listeners ───────────────────────────────────
  document.addEventListener("focusin", (e) => {
    const el = e.target;
    if (el.matches && el.matches(EDITABLE_SELECTOR)) {
      el.addEventListener("input", handleInput);
    }
  });

  document.addEventListener("focusout", (e) => {
    const el = e.target;
    if (el.matches && el.matches(EDITABLE_SELECTOR)) {
      el.removeEventListener("input", handleInput);
      clearTimeout(debounceTimer);
    }
  });

  // ── Handle input with debounce ─────────────────────────
  function handleInput(e) {
    clearTimeout(debounceTimer);
    const el = e.target;
    debounceTimer = setTimeout(() => {
      const text = getTextFromElement(el);
      if (text && text.trim().length >= 3) {
        requestCorrection(text, el);
      }
    }, DEBOUNCE_MS);
  }

  // ── Get text from element ──────────────────────────────
  function getTextFromElement(el) {
    if (el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
      return el.value;
    }
    // contenteditable
    return el.innerText || el.textContent;
  }

  // ── Ask background to correct ──────────────────────────
  function requestCorrection(text, el) {
    chrome.runtime.sendMessage(
      { type: "CORRECT_TEXT", text },
      (response) => {
        if (chrome.runtime.lastError) {
          console.warn("[TypoCorrector] Background error:", chrome.runtime.lastError.message);
          return;
        }
        if (response && response.success && response.data) {
          const { corrections, corrected } = response.data;
          if (corrections && corrections.length > 0) {
            showInlineSuggestion(el, corrections, corrected);
          }
        }
      }
    );
  }

  // ── Show a small floating suggestion tooltip ───────────
  function showInlineSuggestion(el, corrections, correctedText) {
    removeTooltip(true); // Force remove previous without animation

    const tooltip = document.createElement("div");
    tooltip.id = "__typo-corrector-tooltip";
    
    // Initial state for animation (hidden and slightly shifted down)
    tooltip.style.cssText = `
      position: absolute;
      z-index: 2147483647;
      background: rgba(30, 30, 42, 0.85);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      color: #e4e4ed;
      border: 1px solid rgba(129,140,248,0.2);
      border-radius: 12px;
      padding: 10px 14px;
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      font-size: 13px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.3), 0 0 0 1px rgba(255,255,255,0.05) inset;
      max-width: 340px;
      line-height: 1.5;
      opacity: 0;
      transform: translateY(8px) scale(0.97);
      transition: opacity 0.3s cubic-bezier(0.16, 1, 0.3, 1), transform 0.3s cubic-bezier(0.16, 1, 0.3, 1);
      pointer-events: none;
    `;

    const header = document.createElement("div");
    header.style.cssText = "font-weight:700;color:#818cf8;margin-bottom:6px;font-size:11px;letter-spacing:0.5px;text-transform:uppercase;";
    header.innerHTML = `<span style="display:inline-block;margin-right:4px;animation:pulse 2s infinite">✨</span> ${corrections.length} typo${corrections.length > 1 ? "s" : ""} found`;
    tooltip.appendChild(header);

    const listContainer = document.createElement("div");
    listContainer.style.cssText = "margin-bottom: 10px;";
    
    corrections.forEach((c) => {
      const row = document.createElement("div");
      row.style.cssText = "margin:3px 0;display:flex;align-items:center;gap:6px;";
      row.innerHTML = `
        <span style="color:#fb7185;text-decoration:line-through;opacity:0.8">${esc(c.original_word)}</span> 
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#6b7280" stroke-width="2"><path d="M5 12h14m-7-7 7 7-7 7"/></svg>
        <span style="color:#34d399;font-weight:600;background:rgba(52,211,153,0.1);padding:0 4px;border-radius:4px">${esc(c.corrected_word)}</span>
      `;
      listContainer.appendChild(row);
    });
    tooltip.appendChild(listContainer);

    // Accept button
    const acceptBtn = document.createElement("button");
    acceptBtn.textContent = "Apply Fixes";
    acceptBtn.style.cssText = `
      width: 100%;
      padding: 6px 12px;
      border-radius: 6px;
      border: 1px solid rgba(255,255,255,0.1);
      background: linear-gradient(135deg, rgba(129,140,248,0.9), rgba(192,132,252,0.9));
      color: #fff;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.2s ease;
      box-shadow: 0 2px 8px rgba(129,140,248,0.25);
    `;
    
    acceptBtn.addEventListener("mouseover", () => {
      acceptBtn.style.transform = "translateY(-1px)";
      acceptBtn.style.boxShadow = "0 4px 12px rgba(129,140,248,0.4)";
      acceptBtn.style.background = "linear-gradient(135deg, #818cf8, #c084fc)";
    });
    acceptBtn.addEventListener("mouseout", () => {
      acceptBtn.style.transform = "none";
      acceptBtn.style.boxShadow = "0 2px 8px rgba(129,140,248,0.25)";
      acceptBtn.style.background = "linear-gradient(135deg, rgba(129,140,248,0.9), rgba(192,132,252,0.9))";
    });
    acceptBtn.addEventListener("active", () => {
      acceptBtn.style.transform = "scale(0.98)";
    });

    acceptBtn.addEventListener("click", () => {
      applyCorrection(el, correctedText);
      removeTooltip();
    });
    tooltip.appendChild(acceptBtn);

    // Dismiss button
    const dismissBtn = document.createElement("button");
    dismissBtn.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6L6 18M6 6l12 12"/></svg>`;
    dismissBtn.style.cssText = `
      position: absolute;
      top: 8px;
      right: 8px;
      background: rgba(255,255,255,0.05);
      border: none;
      border-radius: 4px;
      color: #a1a1aa;
      width: 22px;
      height: 22px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      transition: all 0.2s ease;
    `;
    dismissBtn.addEventListener("mouseover", () => {
      dismissBtn.style.background = "rgba(255,255,255,0.1)";
      dismissBtn.style.color = "#fff";
    });
    dismissBtn.addEventListener("mouseout", () => {
      dismissBtn.style.background = "rgba(255,255,255,0.05)";
      dismissBtn.style.color = "#a1a1aa";
    });
    dismissBtn.addEventListener("click", () => removeTooltip());
    tooltip.appendChild(dismissBtn);

    // Inject styles for keyframes if not exists
    if (!document.getElementById("__typo-corrector-styles")) {
      const style = document.createElement("style");
      style.id = "__typo-corrector-styles";
      style.textContent = `
        @keyframes pulse {
          0%, 100% { opacity: 1; transform: scale(1); }
          50% { opacity: 0.6; transform: scale(0.8); }
        }
      `;
      document.head.appendChild(style);
    }

    document.body.appendChild(tooltip);

    // Position near the element
    const rect = el.getBoundingClientRect();
    tooltip.style.top = `${window.scrollY + rect.bottom + 8}px`;
    tooltip.style.left = `${window.scrollX + rect.left + 4}px`;

    // Trigger animation in next frame
    requestAnimationFrame(() => {
      tooltip.style.opacity = "1";
      tooltip.style.transform = "translateY(0) scale(1)";
      tooltip.style.pointerEvents = "auto";
    });
  }

  // ── Apply correction to the element ────────────────────
  function applyCorrection(el, correctedText) {
    if (el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
      el.value = correctedText;
      el.dispatchEvent(new Event("input", { bubbles: true }));
    } else {
      el.innerText = correctedText;
      el.dispatchEvent(new Event("input", { bubbles: true }));
    }
  }

  // ── Remove tooltip ────────────────────────────────────
  function removeTooltip(immediate = false) {
    const existing = document.getElementById("__typo-corrector-tooltip");
    if (!existing) return;

    if (immediate) {
      existing.remove();
      return;
    }

    // Animate out
    existing.style.pointerEvents = "none";
    existing.style.opacity = "0";
    existing.style.transform = "translateY(4px) scale(0.98)";
    
    // Remove after animation completes
    setTimeout(() => {
      if (existing.parentNode) existing.remove();
    }, 300);
  }

  function esc(str) {
    const d = document.createElement("div");
    d.textContent = str;
    return d.innerHTML;
  }
})();
