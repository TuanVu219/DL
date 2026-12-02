/* Alo Đài — 2-Layer Vietnamese ↔ Taiwan Traditional Chinese Translator (AI Worker + Google/MyMemory fallback + Taiwan term normalizer) */
(function () {
  "use strict";

  const TRANSLATE_WORKER_URL = "https://alodai-translate.supersaza219.workers.dev";
  const GOOGLE_GTX_BASE = "https://translate.googleapis.com/translate_a/single";
  const MYMEMORY_BASE = "https://api.mymemory.translated.net/get";
  const HISTORY_KEY = "alodai_translate_history";
  const MAX_HISTORY = 20;
  const MAX_CHARS = 500;
  const WORKER_TIMEOUT_MS = 6000;

  const QUICK_SUGGESTIONS = [
    "Ít đường, ít đá, mang về",
    "Cho mình 1 túi nilon",
    "Quán này có nhận thẻ không?",
    "Gần đây có trạm MRT không?",
  ];

  // Mainland China -> Taiwan Traditional Chinese term normalizer (synced with scripts/taiwan_lint.py)
  const TAIWAN_TERM_MAP = [
    ["捲心菜", "高麗菜"],
    ["西紅柿", "番茄"],
    ["公交車", "公車"],
    ["出租車", "計程車"],
    ["服務員", "店員"],
    ["摩托車", "機車"],
    ["土豆", "馬鈴薯"],
    ["包菜", "高麗菜"],
    ["地鐵", "捷運"],
    ["外賣", "外送"],
    ["粉絲", "冬粉"],
    ["肉末", "豬絞肉"],
    ["生抽", "醬油"],
    ["老抽", "醬油膏"],
    ["軟件", "軟體"],
    ["視頻", "影片"],
    ["菠蘿", "鳳梨"],
    ["酸奶", "優格"],
  ];

  const ICONS = {
    swap: '<path d="m16 3 4 4-4 4"/><path d="M20 7H4"/><path d="m8 21-4-4 4-4"/><path d="M4 17h16"/>',
    mic: '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" x2="12" y1="19" y2="22"/>',
    x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    maximize: '<polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" x2="14" y1="3" y2="10"/><line x1="3" x2="10" y1="21" y2="14"/>',
    volume: '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>',
    copy: '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
    check: '<polyline points="20 6 9 17 4 12"/>',
    sparkle: '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>',
    clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    wifiOff: '<line x1="2" x2="22" y1="2" y2="22"/><path d="M8.5 16.5a5 5 0 0 1 7 0"/><path d="M2 8.82a15 15 0 0 1 4.17-2.65"/><path d="M10.66 5c4.01-.36 8.14.9 11.34 3.76"/><path d="M16.85 11.25a10 10 0 0 1 2.22 1.68"/><path d="M5 13a10 10 0 0 1 5.24-2.76"/><line x1="12" x2="12.01" y1="20" y2="20"/>',
    trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
    message: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  };

  function svgIcon(name, cls) {
    return `<svg class="ic ${cls || ""}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ""}</svg>`;
  }

  function escapeHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function normalizeTaiwanTerms(zh) {
    let out = String(zh || "");
    for (let i = 0; i < TAIWAN_TERM_MAP.length; i += 1) {
      const [from, to] = TAIWAN_TERM_MAP[i];
      if (out.includes(from)) {
        out = out.split(from).join(to);
      }
    }
    return out;
  }

  function loadHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      if (!raw) return [];
      const arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr.slice(0, MAX_HISTORY) : [];
    } catch {
      return [];
    }
  }

  function saveHistory(list) {
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify((list || []).slice(0, MAX_HISTORY)));
    } catch {}
  }

  function addHistoryItem(entry) {
    if (!entry || !entry.source || !entry.translated) return loadHistory();
    const list = loadHistory().filter(
      (item) => !(item.source === entry.source && item.direction === entry.direction)
    );
    list.unshift({
      id: Date.now(),
      direction: entry.direction,
      source: entry.source,
      translated: entry.translated,
      pinyin: entry.pinyin || "",
      docBoi: entry.docBoi || "",
      note: entry.note || "",
      layer: entry.layer || 1,
      badge: entry.badge || (entry.layer === 1 ? "Chuẩn Đài" : "Dịch nhanh"),
    });
    const trimmed = list.slice(0, MAX_HISTORY);
    saveHistory(trimmed);
    return trimmed;
  }

  function clearHistory() {
    try {
      localStorage.removeItem(HISTORY_KEY);
    } catch {}
  }

  async function callLayer1Worker(text, direction) {
    const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = ctrl ? setTimeout(() => ctrl.abort(), WORKER_TIMEOUT_MS) : null;
    try {
      const resp = await fetch(TRANSLATE_WORKER_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, direction }),
        signal: ctrl ? ctrl.signal : undefined,
        cache: "no-store",
      });
      if (!resp.ok) throw new Error(`Worker HTTP ${resp.status}`);
      const json = await resp.json();
      const translated = String((json && json.translated) || "").trim();
      if (!translated) throw new Error("Empty Worker translation");
      return {
        ok: true,
        layer: 1,
        badge: "Chuẩn Đài",
        direction,
        source: text,
        translated,
        pinyin: String((json && json.pinyin) || "").trim(),
        docBoi: String((json && json.docBoi) || "").trim(),
        note: String((json && json.note) || "").trim(),
      };
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  async function callLayer2Google(text, direction) {
    const sl = direction === "vi-zh" ? "vi" : "zh-TW";
    const tl = direction === "vi-zh" ? "zh-TW" : "vi";
    const url = `${GOOGLE_GTX_BASE}?client=gtx&sl=${encodeURIComponent(sl)}&tl=${encodeURIComponent(tl)}&dt=t&dt=rm&q=${encodeURIComponent(text)}`;
    const resp = await fetch(url, { cache: "no-store" });
    if (!resp.ok) throw new Error(`Google gtx HTTP ${resp.status}`);
    const data = await resp.json();
    if (!Array.isArray(data) || !Array.isArray(data[0])) {
      throw new Error("Invalid gtx payload");
    }
    const segs = data[0];
    let translated = "";
    let pinyin = "";
    segs.forEach((seg) => {
      if (Array.isArray(seg)) {
        if (typeof seg[0] === "string") translated += seg[0];
        if (direction === "vi-zh" && typeof seg[2] === "string" && seg[2].trim()) {
          pinyin = pinyin ? `${pinyin} ${seg[2].trim()}` : seg[2].trim();
        } else if (direction === "zh-vi" && typeof seg[3] === "string" && seg[3].trim()) {
          pinyin = pinyin ? `${pinyin} ${seg[3].trim()}` : seg[3].trim();
        }
      }
    });
    translated = translated.trim();
    if (!translated) throw new Error("Empty gtx translation");
    if (direction === "vi-zh") {
      translated = normalizeTaiwanTerms(translated);
    }
    return {
      ok: true,
      layer: 2,
      badge: "Dịch nhanh",
      direction,
      source: text,
      translated,
      pinyin: pinyin.trim(),
      docBoi: "",
      note: "",
    };
  }

  async function callLayer2MyMemory(text, direction) {
    const pair = direction === "vi-zh" ? "vi|zh-TW" : "zh-TW|vi";
    const url = `${MYMEMORY_BASE}?q=${encodeURIComponent(text)}&langpair=${encodeURIComponent(pair)}`;
    const resp = await fetch(url, { cache: "no-store" });
    if (!resp.ok) throw new Error(`MyMemory HTTP ${resp.status}`);
    const json = await resp.json();
    let translated = String((json && json.responseData && json.responseData.translatedText) || "").trim();
    if (!translated) throw new Error("Empty MyMemory translation");
    if (direction === "vi-zh") {
      translated = normalizeTaiwanTerms(translated);
    }
    return {
      ok: true,
      layer: 2,
      badge: "Dịch nhanh",
      direction,
      source: text,
      translated,
      pinyin: "",
      docBoi: "",
      note: "",
    };
  }

  async function translateText(rawText, direction) {
    const text = String(rawText || "").trim().slice(0, MAX_CHARS);
    if (!text) return { ok: false, error: "Bạn hãy nhập câu cần dịch nhé." };
    const dir = direction === "zh-vi" ? "zh-vi" : "vi-zh";

    // Layer 1: Cloudflare AI Worker (Taiwan-native phrasing, pinyin, docBoi, note)
    try {
      return await callLayer1Worker(text, dir);
    } catch {}

    // Layer 2a: Google Translate gtx + Taiwan term normalizer
    try {
      return await callLayer2Google(text, dir);
    } catch {}

    // Layer 2b: MyMemory API + Taiwan term normalizer
    try {
      return await callLayer2MyMemory(text, dir);
    } catch {}

    return {
      ok: false,
      offline: !navigator.onLine,
      error: !navigator.onLine
        ? "Đang mất mạng — bạn có thể xem lại các câu đã dịch bên dưới hoặc dùng 340+ câu giao tiếp offline."
        : "Tạm thời chưa kết nối được máy chủ dịch. Bạn thử bấm Dịch ngay lại sau vài giây nhé.",
    };
  }

  // Local UI state for Translate view (persists cleanly across re-renders)
  const ui = {
    direction: "vi-zh",
    input: "",
    loading: false,
    result: null,
    error: "",
    listening: false,
    swapSpin: false,
  };

  let activeRecognition = null;

  function getSpeechRecognitionCtor() {
    return window.SpeechRecognition || window.webkitSpeechRecognition || null;
  }

  function autoResizeTextarea(el) {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(180, Math.max(58, el.scrollHeight))}px`;
  }

  function renderResultSlot(ctx) {
    const slot = document.getElementById("translate-result-slot");
    if (!slot) return;

    if (ui.error) {
      slot.innerHTML = `
        <div class="translate-error-card" role="alert">
          <div>${escapeHtml(ui.error)}</div>
        </div>
      `;
      return;
    }

    if (!ui.result) {
      slot.innerHTML = `
        <div class="translate-empty-card">
          <img src="./icon.svg" alt="Alo Đài" class="translate-empty-logo" width="54" height="54">
          <div class="translate-empty-title">Xin chào! Bạn muốn nói gì nè?</div>
          <p class="translate-empty-desc">Gõ hoặc bấm mic để nói, Alo Đài dịch chuẩn giọng Đài cho bạn nha</p>
        </div>
      `;
      return;
    }

    const r = ui.result;
    const isToZh = r.direction === "vi-zh";
    const badgeCls = r.layer === 1 ? "translate-badge-ai" : "translate-badge-fast";
    const badgeLabel = r.badge || (r.layer === 1 ? "Chuẩn Đài" : "Dịch nhanh");
    const targetLangLabel = isToZh ? "Trung Phồn thể (Đài Loan)" : "Tiếng Việt";

    slot.innerHTML = `
      <div class="translate-result-card">
        <div class="translate-result-top">
          <span class="translate-result-lang">${targetLangLabel}</span>
          <span class="translate-badge ${badgeCls}">${escapeHtml(badgeLabel)}</span>
        </div>

        <div class="translate-result-text ${isToZh ? "is-zh" : ""}" ${isToZh ? 'lang="zh-Hant-TW"' : ""}>${escapeHtml(r.translated)}</div>

        ${
          r.docBoi
            ? `<div class="viread-box translate-docboi-box">
                <div class="viread-label">Cách đọc bồi</div>
                <div class="viread-text">${escapeHtml(r.docBoi)}</div>
              </div>`
            : ""
        }

        ${r.pinyin ? `<div class="translate-result-pinyin">${escapeHtml(r.pinyin)}</div>` : ""}

        ${
          r.note
            ? `<div class="translate-note-box">
                <span class="translate-note-ic">${svgIcon("sparkle", "ic-xs")}</span>
                <span>${escapeHtml(r.note)}</span>
              </div>`
            : ""
        }

        <div class="translate-result-actions">
          <button type="button" id="btn-translate-show" class="btn-pill btn-primary translate-show-btn">
            ${svgIcon("maximize", "ic-sm")}
            Đưa cho họ xem
          </button>
          <button type="button" id="btn-translate-speak" class="icon-btn-pill btn-soft translate-round-btn" aria-label="Nghe phát âm" title="Nghe phát âm">
            ${svgIcon("volume", "ic-sm")}
          </button>
          <button type="button" id="btn-translate-copy" class="icon-btn-pill btn-soft translate-round-btn" aria-label="Sao chép bản dịch" title="Sao chép">
            ${svgIcon("copy", "ic-sm")}
          </button>
        </div>

        <div class="translate-report-row">
          <button type="button" id="btn-translate-feedback" class="btn-report-subtle">
            ${svgIcon("message", "ic-xs")} Báo sai / Góp ý bản dịch
          </button>
        </div>
      </div>
    `;

    const showBtn = document.getElementById("btn-translate-show");
    if (showBtn && ctx.onShowModal) {
      showBtn.addEventListener("click", () => {
        ctx.onShowModal({
          zh: isToZh ? r.translated : r.source,
          pinyin: r.pinyin || "",
          vi: isToZh ? r.source : r.translated,
        });
      });
    }

    const speakBtn = document.getElementById("btn-translate-speak");
    if (speakBtn && ctx.onSpeak) {
      speakBtn.addEventListener("click", () => {
        ctx.onSpeak(r.translated, isToZh ? "zh-TW" : "vi-VN");
      });
    }

    const copyBtn = document.getElementById("btn-translate-copy");
    if (copyBtn) {
      copyBtn.addEventListener("click", () => {
        const textToCopy = r.translated;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(textToCopy).catch(() => {});
        } else {
          const ta = document.createElement("textarea");
          ta.value = textToCopy;
          ta.style.position = "fixed";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          try { document.execCommand("copy"); } catch {}
          document.body.removeChild(ta);
        }
        copyBtn.classList.add("is-copied");
        copyBtn.innerHTML = `${svgIcon("check", "ic-sm")}<span class="copy-done-txt">Đã chép</span>`;
        setTimeout(() => {
          copyBtn.classList.remove("is-copied");
          copyBtn.innerHTML = svgIcon("copy", "ic-sm");
        }, 1600);
      });
    }

    const fbBtn = document.getElementById("btn-translate-feedback");
    if (fbBtn && ctx.onOpenFeedback) {
      fbBtn.addEventListener("click", () => {
        const dirText = isToZh ? "Việt → Đài" : "Đài → Việt";
        ctx.onOpenFeedback({
          contextLabel: `Dịch (${dirText} · ${badgeLabel})`,
          originalContent: `${r.source} → ${r.translated}`,
        });
      });
    }
  }

  function renderHistorySlot(ctx) {
    const slot = document.getElementById("translate-history-slot");
    if (!slot) return;
    const list = loadHistory();
    if (!list.length) {
      slot.innerHTML = "";
      return;
    }

    slot.innerHTML = `
      <div class="translate-history-head">
        <h2 class="section-title translate-history-title">${svgIcon("clock", "ic-xs")} Mới dịch gần đây</h2>
        <button type="button" id="btn-translate-clear-history" class="translate-clear-hist-btn">
          ${svgIcon("trash", "ic-xs")} Xóa hết
        </button>
      </div>
      <div class="translate-history-list">
        ${list
          .map(
            (item, idx) => `
          <button type="button" class="translate-history-item" data-hist-idx="${idx}">
            <div class="translate-hist-top">
              <span class="translate-hist-src">${escapeHtml(item.source)}</span>
              <span class="translate-hist-dir">${item.direction === "vi-zh" ? "Việt → Đài" : "Đài → Việt"}</span>
            </div>
            <div class="translate-hist-dst ${item.direction === "vi-zh" ? "is-zh" : ""}" ${item.direction === "vi-zh" ? 'lang="zh-Hant-TW"' : ""}>${escapeHtml(item.translated)}</div>
          </button>
        `
          )
          .join("")}
      </div>
    `;

    const clearAllBtn = document.getElementById("btn-translate-clear-history");
    if (clearAllBtn) {
      clearAllBtn.addEventListener("click", () => {
        clearHistory();
        renderHistorySlot(ctx);
      });
    }

    slot.querySelectorAll("[data-hist-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-hist-idx"));
        const picked = list[idx];
        if (!picked) return;
        ui.direction = picked.direction || "vi-zh";
        ui.input = picked.source || "";
        ui.result = picked;
        ui.error = "";
        renderTranslateView(document.getElementById("main-view"), ctx);
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    });
  }

  function updateSubmitButtonState() {
    const btn = document.getElementById("btn-translate-go");
    const clearBtn = document.getElementById("btn-translate-clear");
    const countEl = document.getElementById("translate-char-count");
    if (clearBtn) clearBtn.classList.toggle("hidden", !ui.input.length);
    if (countEl) countEl.textContent = `${ui.input.length}/${MAX_CHARS}`;
    if (!btn) return;
    btn.disabled = ui.loading || !ui.input.trim().length;
    if (ui.loading) {
      btn.innerHTML = `<span class="typing-dots" aria-label="Đang dịch"><span></span><span></span><span></span></span>`;
    } else {
      btn.textContent = "Dịch ngay";
    }
  }

  async function runTranslate(ctx) {
    const clean = ui.input.trim();
    if (!clean || ui.loading) return;
    ui.loading = true;
    ui.error = "";
    updateSubmitButtonState();

    const res = await translateText(clean, ui.direction);
    ui.loading = false;
    if (res && res.ok) {
      ui.result = res;
      ui.error = "";
      addHistoryItem(res);
    } else {
      ui.error = (res && res.error) || "Không thể dịch lúc này, bạn thử lại sau nhé.";
    }
    updateSubmitButtonState();
    renderResultSlot(ctx);
    renderHistorySlot(ctx);
  }

  function renderTranslateView(main, ctx) {
    if (!main) return;
    const isViToZh = ui.direction === "vi-zh";
    const hasSpeech = Boolean(getSpeechRecognitionCtor());
    const offline = !navigator.onLine;
    const placeholder = isViToZh
      ? "Gõ câu cần nói, ví dụ: Ít đường, ít đá, mang về..."
      : "Nhập hoặc dán tiếng Trung Phồn thể cần dịch sang tiếng Việt...";

    main.innerHTML = `
      <div class="translate-head">
        <h1 class="greeting-title">Dịch Việt ↔ Đài</h1>
        <p class="greeting-sub">Chuẩn giọng Đài Loan • Có cách đọc bồi dễ nói</p>
      </div>

      ${
        offline
          ? `<div id="translate-offline-banner" class="translate-offline-banner" role="status">
              <div class="translate-offline-msg">
                ${svgIcon("wifiOff", "ic-sm")}
                <span>Đang mất mạng — vẫn xem lại được các câu đã dịch bên dưới</span>
              </div>
              <button type="button" id="btn-translate-go-offline" class="btn-pill btn-sm btn-soft">Mở 340+ câu offline</button>
            </div>`
          : ""
      }

      <div class="translate-dir-bar" role="group" aria-label="Chọn chiều dịch">
        <span class="translate-dir-lang ${isViToZh ? "is-src" : ""}" id="translate-lang-left">${isViToZh ? "Tiếng Việt" : "Trung Đài Loan"}</span>
        <button type="button" id="btn-translate-swap" class="translate-swap-btn ${ui.swapSpin ? "is-spun" : ""}" aria-label="Đảo chiều dịch" title="Đảo chiều dịch">
          ${svgIcon("swap", "ic-sm")}
        </button>
        <span class="translate-dir-lang ${!isViToZh ? "is-src" : ""}" id="translate-lang-right">${isViToZh ? "Trung Đài Loan" : "Tiếng Việt"}</span>
      </div>

      <div id="translate-input-card" class="translate-input-card ${ui.listening ? "is-listening" : ""}">
        <textarea
          id="translate-input"
          class="translate-textarea ${!isViToZh ? "is-zh" : ""}"
          rows="2"
          maxlength="${MAX_CHARS}"
          placeholder="${escapeHtml(ui.listening ? "Đang nghe, bạn cứ nói đi nha..." : placeholder)}"
          aria-label="Nhập câu cần dịch"
        ></textarea>
        <div id="translate-mic-status" class="translate-mic-status ${ui.listening ? "" : "hidden"}" role="status" aria-live="polite">
          <span class="mic-status-left">
            <span class="mic-eq" aria-hidden="true"><span></span><span></span><span></span></span>
            <span class="mic-status-text">${isViToZh ? "Đang nghe tiếng Việt..." : "Đang nghe tiếng Đài..."}</span>
          </span>
          <span class="mic-stop-hint">Chạm mic để dừng</span>
        </div>
        <div class="translate-input-footer">
          <div class="translate-input-tools">
            ${
              hasSpeech
                ? `<button type="button" id="btn-translate-mic" class="translate-tool-btn ${ui.listening ? "is-listening" : ""}" aria-label="${ui.listening ? "Dừng thu âm" : "Nói bằng micro"}" title="${ui.listening ? "Bấm để dừng" : "Nói bằng micro"}">
                    ${svgIcon("mic", "ic-sm")}
                  </button>`
                : ""
            }
            <button type="button" id="btn-translate-clear" class="translate-tool-btn ${ui.input.length ? "" : "hidden"}" aria-label="Xóa chữ" title="Xóa">
              ${svgIcon("x", "ic-sm")}
            </button>
            <span id="translate-char-count" class="translate-char-count">${ui.input.length}/${MAX_CHARS}</span>
          </div>
          <button type="button" id="btn-translate-go" class="btn-pill btn-primary translate-go-btn">Dịch ngay</button>
        </div>
      </div>

      <div class="translate-quick-chips" aria-label="Gợi ý câu hay dùng">
        ${QUICK_SUGGESTIONS.map(
          (q, idx) => `<button type="button" class="quick-chip translate-suggest-chip" data-suggest-idx="${idx}">${escapeHtml(q)}</button>`
        ).join("")}
      </div>

      <div id="translate-result-slot"></div>
      <div id="translate-history-slot"></div>
    `;

    const inputEl = document.getElementById("translate-input");
    if (inputEl) {
      inputEl.value = ui.input;
      autoResizeTextarea(inputEl);
      inputEl.addEventListener("input", (e) => {
        ui.input = e.target.value;
        autoResizeTextarea(inputEl);
        updateSubmitButtonState();
      });
      inputEl.addEventListener("keydown", (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
          e.preventDefault();
          runTranslate(ctx);
        }
      });
    }

    const goOfflineBtn = document.getElementById("btn-translate-go-offline");
    if (goOfflineBtn && ctx.onGoHome) {
      goOfflineBtn.addEventListener("click", ctx.onGoHome);
    }

    const swapBtn = document.getElementById("btn-translate-swap");
    if (swapBtn) {
      swapBtn.addEventListener("click", () => {
        ui.direction = ui.direction === "vi-zh" ? "zh-vi" : "vi-zh";
        ui.swapSpin = !ui.swapSpin;
        if (ui.result && ui.result.translated) {
          const prevSrc = ui.result.source;
          ui.input = ui.result.translated;
          ui.result = {
            ...ui.result,
            direction: ui.direction,
            source: ui.result.translated,
            translated: prevSrc,
          };
        }
        ui.error = "";
        renderTranslateView(main, ctx);
      });
    }

    const clearBtn = document.getElementById("btn-translate-clear");
    if (clearBtn) {
      clearBtn.addEventListener("click", () => {
        ui.input = "";
        ui.result = null;
        ui.error = "";
        if (inputEl) {
          inputEl.value = "";
          autoResizeTextarea(inputEl);
          inputEl.focus();
        }
        updateSubmitButtonState();
        renderResultSlot(ctx);
      });
    }

    const goBtn = document.getElementById("btn-translate-go");
    if (goBtn) {
      goBtn.addEventListener("click", () => runTranslate(ctx));
    }

    const micBtn = document.getElementById("btn-translate-mic");
    const inputCard = document.getElementById("translate-input-card");
    const micStatusEl = document.getElementById("translate-mic-status");

    function setListeningUI(active) {
      ui.listening = Boolean(active);
      if (micBtn) {
        micBtn.classList.toggle("is-listening", ui.listening);
        micBtn.setAttribute("aria-label", ui.listening ? "Dừng thu âm" : "Nói bằng micro");
        micBtn.setAttribute("title", ui.listening ? "Bấm để dừng" : "Nói bằng micro");
      }
      if (inputCard) inputCard.classList.toggle("is-listening", ui.listening);
      if (micStatusEl) micStatusEl.classList.toggle("hidden", !ui.listening);
      if (inputEl) {
        inputEl.placeholder = ui.listening ? "Đang nghe, bạn cứ nói đi nha..." : placeholder;
      }
    }

    if (micBtn) {
      micBtn.addEventListener("click", () => {
        const Ctor = getSpeechRecognitionCtor();
        if (!Ctor) return;
        if (ui.listening && activeRecognition) {
          try { activeRecognition.stop(); } catch {}
          setListeningUI(false);
          return;
        }
        try {
          const rec = new Ctor();
          activeRecognition = rec;
          rec.lang = ui.direction === "vi-zh" ? "vi-VN" : "zh-TW";
          rec.interimResults = true;
          rec.maxAlternatives = 1;
          setListeningUI(true);
          rec.onresult = (ev) => {
            let finalText = "";
            let interimText = "";
            for (let i = 0; i < (ev.results ? ev.results.length : 0); i += 1) {
              const res = ev.results[i];
              const chunk = res && res[0] ? res[0].transcript : "";
              if (res && res.isFinal) finalText += chunk;
              else interimText += chunk;
            }
            const combined = (finalText + interimText).trim();
            if (combined) {
              ui.input = combined.slice(0, MAX_CHARS);
              if (inputEl) {
                inputEl.value = ui.input;
                autoResizeTextarea(inputEl);
              }
              updateSubmitButtonState();
            }
          };
          rec.onerror = () => {
            setListeningUI(false);
          };
          rec.onend = () => {
            setListeningUI(false);
          };
          rec.start();
        } catch {
          setListeningUI(false);
        }
      });
    }

    main.querySelectorAll("[data-suggest-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-suggest-idx"));
        const text = QUICK_SUGGESTIONS[idx];
        if (!text) return;
        ui.direction = "vi-zh";
        ui.input = text;
        ui.error = "";
        renderTranslateView(main, ctx);
        runTranslate(ctx);
      });
    });

    updateSubmitButtonState();
    renderResultSlot(ctx);
    renderHistorySlot(ctx);
  }

  window.ALODAI_TRANSLATE = {
    TRANSLATE_WORKER_URL,
    HISTORY_KEY,
    QUICK_SUGGESTIONS,
    TAIWAN_TERM_MAP,
    normalizeTaiwanTerms,
    translateText,
    loadHistory,
    addHistoryItem,
    clearHistory,
    renderTranslateView,
  };
})();
