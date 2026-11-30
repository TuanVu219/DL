/* Alo Đài — Static Offline-First PWA (Zero backend, zero tracking, zero external APIs) */
(function () {
  "use strict";

  const STORAGE_SETTINGS_KEY = "alodai_settings_v1";
  const STORAGE_REVIEWS_KEY = "alodai_reviews_v1";

  const CATEGORY_META = {
    "khan-cap": { name: "Khẩn cấp", emoji: "🚨", css: "cat-emergency", desc: "119, 110, 1955, tai nạn, lạc đường" },
    "kham-benh": { name: "Y tế / Khám bệnh", emoji: "🏥", css: "cat-medical", desc: "Đăng ký khám, triệu chứng, hiệu thuốc, tâm lý" },
    "cong-viec": { name: "Công việc", emoji: "💼", css: "cat-disabled", desc: "Sắp ra mắt" },
    "nha-o": { name: "Nhà ở", emoji: "🏠", css: "cat-disabled", desc: "Sắp ra mắt" },
    "giao-thong": { name: "Giao thông", emoji: "🚇", css: "cat-disabled", desc: "Sắp ra mắt" },
    "an-uong": { name: "Ăn uống", emoji: "🍜", css: "cat-disabled", desc: "Sắp ra mắt" },
  };

  const SUB_LABELS = {
    "goi-119-110": "Gọi 119 / 110",
    "tai-nan-bi-thuong": "Tai nạn / Bị thương",
    "bi-lac-het-pin": "Bị lạc / Hết pin",
    "mat-giay-to-do": "Mất giấy tờ / đồ",
    "bi-quay-roi-xam-hai": "Quấy rối / Xâm hại",
    "ep-lam-viec-giu-giay-to-1955": "Giữ giấy tờ / 1955",
    "hoa-hoan-dong-dat-bao": "Cháy / Động đất / Bão",
    "tru-an-van-phong-vn": "Trú ẩn / Hỗ trợ",
    "dang-ky-kham-bhyt": "Đăng ký khám / BHYT",
    "chuyen-khoa": "Chuyên khoa",
    "trieu-chung-bo-phan": "Triệu chứng & Bộ phận",
    "sot-ho-cam-di-ung": "Sốt / Ho / Dị ứng",
    "thoi-gian-muc-do-benh-nen": "Thời gian / Bệnh nền",
    "phu-nu-thai-san": "Phụ nữ / Thai sản",
    "di-ung-thuoc-thuc-an": "Dị ứng thuốc / thức ăn",
    "hoi-bac-si": "Hỏi bác sĩ",
    "nhan-thuoc-hieu-thuoc": "Nhận thuốc / Hiệu thuốc",
    "giay-kham-nhap-vien-thanh-toan": "Giấy khám / Nhập viện",
    "suc-khoe-tinh-than": "Sức khỏe tinh thần",
  };

  const SLOT_LABELS = {
    body_part: "Chọn bộ phận cơ thể",
    place: "Chọn địa điểm",
    duration: "Chọn thời gian",
    food: "Chọn món ăn",
    date: "Chọn ngày",
    number: "Chọn số lượng",
    appliance: "Chọn thiết bị",
  };

  const state = {
    phrases: [],
    emergency: null,
    routing: null,
    slots: {},
    view: "home", // "home" | "category" | "detail" | "emergency"
    activeCategory: null,
    activeSub: "all",
    activePhraseId: null,
    selectedSlots: {}, // { slotName: slotKey }
    searchQuery: "",
    reviewMode: new URLSearchParams(window.location.search).get("review") === "1",
    settings: loadSettings(),
    reviews: loadReviews(),
    currentShowData: null,
  };

  function loadSettings() {
    const defaults = { numberOneReading: "yao", fontScale: "normal", autoSpeak: false };
    try {
      const raw = localStorage.getItem(STORAGE_SETTINGS_KEY);
      return raw ? Object.assign({}, defaults, JSON.parse(raw)) : defaults;
    } catch {
      return defaults;
    }
  }

  function saveSettings() {
    try {
      localStorage.setItem(STORAGE_SETTINGS_KEY, JSON.stringify(state.settings));
    } catch {}
    document.documentElement.setAttribute("data-font-scale", state.settings.fontScale || "normal");
  }

  function loadReviews() {
    try {
      const raw = localStorage.getItem(STORAGE_REVIEWS_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch {
      return {};
    }
  }

  function saveReviews() {
    try {
      localStorage.setItem(STORAGE_REVIEWS_KEY, JSON.stringify(state.reviews));
    } catch {}
    updateReviewProgress();
  }

  function stripAccents(str) {
    return String(str || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/đ/g, "d")
      .replace(/Đ/g, "D")
      .toLowerCase();
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // Adjust phone-digit '1' reading (yāo/iao -> yī/i) when user selects numberOneReading="yi"
  function applyNumberOneReading(text, kind) {
    if (!text || state.settings.numberOneReading !== "yi") return text;
    if (kind === "pinyin") {
      return text.replace(/\byāo\b/g, "yī").replace(/\bYāo\b/g, "Yī");
    }
    if (kind === "viread") {
      return text.replace(/\biao\b/g, "i");
    }
    return text;
  }

  // Always resolve a phrase so {slot} NEVER appears in rendered UI
  function resolvePhraseView(phrase, slotSelection) {
    if (!phrase.slots || phrase.slots.length === 0 || !phrase.slotVariants || phrase.slotVariants.length === 0) {
      return {
        vi: phrase.vi,
        zh: phrase.zh,
        pinyin: applyNumberOneReading(phrase.pinyinSpoken || phrase.pinyin, "pinyin"),
        pinyinStd: applyNumberOneReading(phrase.pinyin, "pinyin"),
        viRead: applyNumberOneReading(phrase.viRead, "viread"),
        viReadWarn: phrase.viReadWarn || [],
      };
    }

    const chosen = slotSelection || {};
    let match = phrase.slotVariants.find((v) =>
      phrase.slots.every((s) => v.slotValues && v.slotValues[s] === chosen[s])
    );
    if (!match) match = phrase.slotVariants[0];

    return {
      vi: match.vi,
      zh: match.zh,
      pinyin: applyNumberOneReading(match.pinyinSpoken || match.pinyin, "pinyin"),
      pinyinStd: applyNumberOneReading(match.pinyin, "pinyin"),
      viRead: applyNumberOneReading(match.viRead, "viread"),
      viReadWarn: match.viReadWarn || [],
    };
  }

  function initDefaultSlots(phrase) {
    const sel = {};
    if (phrase.slots && phrase.slots.length && phrase.slotVariants && phrase.slotVariants.length) {
      Object.assign(sel, phrase.slotVariants[0].slotValues || {});
    }
    return sel;
  }

  function speakZhTW(zhText, slow) {
    if (!("speechSynthesis" in window)) {
      alert("Trình duyệt này chưa hỗ trợ đọc giọng nói (speechSynthesis).");
      return;
    }
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(zhText);
      utter.lang = "zh-TW";
      utter.rate = slow ? 0.62 : 0.95;
      const voices = window.speechSynthesis.getVoices() || [];
      const twVoice =
        voices.find((v) => v.lang && v.lang.toLowerCase() === "zh-tw") ||
        voices.find((v) => v.lang && v.lang.toLowerCase().startsWith("zh-hant"));
      if (twVoice) utter.voice = twVoice;
      window.speechSynthesis.speak(utter);
    } catch {}
  }

  function buildReportUrl(phrase, resolved) {
    const base = (window.ALODAI_CONFIG && window.ALODAI_CONFIG.reportFeedbackBaseUrl) || "mailto:?subject=";
    const subject = encodeURIComponent(`[Alo Đài] Góp ý câu ${phrase.id}`);
    const body = encodeURIComponent(
      `ID: ${phrase.id}\nTiếng Việt: ${resolved.vi}\nTiếng Trung: ${resolved.zh}\nGóp ý sửa: `
    );
    if (base.startsWith("mailto:")) {
      return `${base}${subject}&body=${body}`;
    }
    const sep = base.includes("?") ? "&" : "?";
    return `${base}${sep}id=${encodeURIComponent(phrase.id)}`;
  }

  function getHotlineMap() {
    const map = {};
    if (state.emergency && Array.isArray(state.emergency.hotlines)) {
      state.emergency.hotlines.forEach((h) => {
        if (h.number && h.number.value) {
          map[h.number.value] = h;
        }
      });
    }
    return map;
  }

  function renderHotlineCard(route, hotlineMap) {
    const emg = hotlineMap[route.hotline];
    const verifiedHours = emg && emg.hours && emg.hours.value ? emg.hours.value : null;
    const verifiedLangs =
      emg && emg.supportedLanguages && Array.isArray(emg.supportedLanguages.value) && emg.supportedLanguages.value.length
        ? emg.supportedLanguages.value.join(", ")
        : null;

    const metaParts = [];
    if (verifiedHours) metaParts.push(`🕒 ${escapeHtml(verifiedHours)}`);
    if (verifiedLangs) metaParts.push(`🌐 Ngôn ngữ đã xác minh: ${escapeHtml(verifiedLangs)}`);

    return `
      <div class="hotline-card">
        <div class="hotline-top">
          <div>
            <div class="hotline-name">${escapeHtml(route.labelVi)}</div>
            <span class="pill pill-teal">${escapeHtml(route.scope)}</span>
          </div>
          <a class="hotline-num" href="tel:${escapeHtml(route.hotline)}" aria-label="Gọi ${escapeHtml(route.hotline)}">📞 ${escapeHtml(route.hotline)}</a>
        </div>
        <div class="hotline-desc">${escapeHtml(route.whenToUseVi)}</div>
        ${metaParts.length ? `<div class="hotline-meta">${metaParts.join(" • ")}</div>` : ""}
      </div>
    `;
  }

  function renderPhraseRow(phrase) {
    const res = resolvePhraseView(phrase, initDefaultSlots(phrase));
    const badges = [];
    if (phrase.sub === "suc-khoe-tinh-than") badges.push(`<span class="pill pill-danger">🚨 Tâm lý / 119 & 1925</span>`);
    if (phrase.slots && phrase.slots.length) badges.push(`<span class="pill pill-slot">🧩 Chọn từ ghép</span>`);
    if (phrase.reviewed === false) badges.push(`<span class="pill pill-warn">⏳ Chờ người Đài duyệt</span>`);
    if (state.reviewMode && state.reviews[phrase.id]) {
      const rv = state.reviews[phrase.id];
      badges.push(
        rv.status === "ok"
          ? `<span class="pill pill-teal">✓ Đã chấm: Tự nhiên</span>`
          : `<span class="pill pill-danger">✎ Đã đánh dấu: Cần sửa</span>`
      );
    }
    return `
      <button class="phrase-row-card" data-open-phrase="${escapeHtml(phrase.id)}">
        <div class="phrase-row-vi">${escapeHtml(res.vi)}</div>
        <div class="phrase-row-zh" lang="zh-Hant-TW">${escapeHtml(res.zh)}</div>
        <div class="phrase-row-viread">🗣️ ${escapeHtml(res.viRead)}</div>
        ${badges.length ? `<div class="badge-row">${badges.join("")}</div>` : ""}
      </button>
    `;
  }

  function renderHome() {
    const main = document.getElementById("main-view");
    const q = state.searchQuery.trim();
    const counts = {};
    state.phrases.forEach((p) => {
      counts[p.category] = (counts[p.category] || 0) + 1;
    });

    let searchHtml = "";
    if (q) {
      const nq = stripAccents(q);
      const hits = state.phrases.filter((p) => {
        const hay = stripAccents([p.vi, p.zh, p.pinyin, p.viRead, ...(p.tags || [])].join(" "));
        return hay.includes(nq);
      });
      searchHtml = `
        <div class="section-title">Kết quả tìm kiếm (${hits.length} câu)</div>
        <div class="phrase-list">
          ${hits.length ? hits.map(renderPhraseRow).join("") : `<p class="hotline-desc">Không tìm thấy câu phù hợp với "${escapeHtml(q)}".</p>`}
        </div>
      `;
    } else {
      const catCards = Object.entries(CATEGORY_META)
        .map(([slug, meta]) => {
          const n = counts[slug] || 0;
          const disabled = n === 0;
          return `
            <button class="cat-card ${meta.css}" ${disabled ? "disabled" : `data-open-cat="${slug}"`}>
              <span class="cat-emoji">${meta.emoji}</span>
              <span class="cat-name">${escapeHtml(meta.name)}</span>
              <span class="cat-count">${disabled ? "Sắp ra mắt" : `${n} câu giao tiếp`}</span>
            </button>
          `;
        })
        .join("");

      searchHtml = `
        <div class="section-title">Chủ đề giao tiếp</div>
        <div class="cat-grid">${catCards}</div>
      `;
    }

    main.innerHTML = `
      <button class="btn-emergency-hero" id="btn-open-emergency">
        <div>
          <span class="emergency-hero-title">🚨 Khẩn cấp — Số gọi & Câu cầu cứu</span>
          <span class="emergency-hero-sub">119 Cấp cứu • 110 Cảnh sát • 1955 Lao động • 1925 Tâm lý</span>
        </div>
        <span class="emergency-hero-badge">Mở ngay</span>
      </button>

      <div class="search-wrap">
        <input id="search-input" class="search-input" type="search" placeholder="🔍 Tìm bằng tiếng Việt (vd: đau bụng, mất hộ chiếu, 119)..." value="${escapeHtml(q)}">
        ${q ? `<button id="btn-clear-search" class="search-clear" aria-label="Xóa tìm kiếm">✕</button>` : ""}
      </div>

      ${searchHtml}
    `;

    document.getElementById("btn-open-emergency").addEventListener("click", () => {
      state.view = "emergency";
      render();
    });
    const searchInput = document.getElementById("search-input");
    searchInput.addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      renderHome();
      const el = document.getElementById("search-input");
      if (el) {
        el.focus();
        el.setSelectionRange(el.value.length, el.value.length);
      }
    });
    const clearBtn = document.getElementById("btn-clear-search");
    if (clearBtn) {
      clearBtn.addEventListener("click", () => {
        state.searchQuery = "";
        renderHome();
      });
    }
    bindCommonListEvents(main);
  }

  function renderEmergencyHub() {
    const main = document.getElementById("main-view");
    const hotlineMap = getHotlineMap();
    const routes = (state.routing && state.routing.routes) || [];
    const emgPhrases = state.phrases.filter((p) => p.category === "khan-cap");

    main.innerHTML = `
      <div class="crisis-banner">
        <div>🚨 Nguy hiểm ngay lập tức: gọi 119 (Cấp cứu / Cháy) hoặc 110 (Cảnh sát)</div>
        <div class="crisis-links">
          <a class="btn btn-sm btn-danger" href="tel:119">📞 Gọi 119</a>
          <a class="btn btn-sm btn-danger" href="tel:110">📞 Gọi 110</a>
          <a class="btn btn-sm btn-outline" href="tel:112">📞 112 (Không sóng)</a>
        </div>
      </div>

      <div class="section-title">Chọn số đường dây theo tình huống</div>
      <div class="phrase-list">
        ${routes.map((r) => renderHotlineCard(r, hotlineMap)).join("")}
      </div>

      <div class="section-title">Câu giao tiếp Khẩn cấp (${emgPhrases.length} câu)</div>
      <button class="btn btn-primary btn-full" data-open-cat="khan-cap">Xem toàn bộ ${emgPhrases.length} câu Khẩn cấp →</button>
    `;
    bindCommonListEvents(main);
  }

  function renderCategory() {
    const main = document.getElementById("main-view");
    const cat = state.activeCategory;
    const meta = CATEGORY_META[cat] || { name: cat, emoji: "📘" };
    const catPhrases = state.phrases.filter((p) => p.category === cat);
    const subs = Array.from(new Set(catPhrases.map((p) => p.sub)));

    // Put mental health (2.11) first in medical chips so it's easy to reach
    subs.sort((a, b) => (a === "suc-khoe-tinh-than" ? -1 : b === "suc-khoe-tinh-than" ? 1 : 0));

    const filtered =
      state.activeSub === "all" ? catPhrases : catPhrases.filter((p) => p.sub === state.activeSub);

    const hotlineMap = getHotlineMap();
    const relevantRoutes = ((state.routing && state.routing.routes) || []).filter((r) =>
      cat === "khan-cap" ? ["119", "110", "112", "1955", "113"].includes(r.hotline) : ["119", "1925"].includes(r.hotline)
    );

    main.innerHTML = `
      <div class="section-title">${meta.emoji} ${escapeHtml(meta.name)} (${filtered.length} câu)</div>

      <div class="chip-row">
        <button class="chip ${state.activeSub === "all" ? "active" : ""}" data-sub="all">Tất cả (${catPhrases.length})</button>
        ${subs
          .map(
            (s) =>
              `<button class="chip ${s === "suc-khoe-tinh-than" ? "chip-urgent" : ""} ${state.activeSub === s ? "active" : ""}" data-sub="${escapeHtml(s)}">${escapeHtml(SUB_LABELS[s] || s)}</button>`
          )
          .join("")}
      </div>

      ${
        state.activeSub === "suc-khoe-tinh-than"
          ? `<div class="crisis-banner">
              <div>🚨 Nguy hiểm ngay: gọi 119</div>
              <div class="crisis-links">
                <a class="btn btn-sm btn-danger" href="tel:119">📞 Gọi 119</a>
                <a class="btn btn-sm btn-primary" href="tel:1925">📞 Gọi 1925 (Tư vấn tâm lý)</a>
              </div>
            </div>`
          : ""
      }

      <div class="phrase-list">
        ${filtered.map(renderPhraseRow).join("")}
      </div>

      ${
        relevantRoutes.length
          ? `<div class="section-title">Số hỗ trợ theo tình huống</div>
             <div class="phrase-list">${relevantRoutes.map((r) => renderHotlineCard(r, hotlineMap)).join("")}</div>`
          : ""
      }
    `;

    main.querySelectorAll("[data-sub]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeSub = btn.getAttribute("data-sub");
        renderCategory();
      });
    });
    bindCommonListEvents(main);
  }

  function renderDetail() {
    const main = document.getElementById("main-view");
    const phrase = state.phrases.find((p) => p.id === state.activePhraseId);
    if (!phrase) {
      state.view = "home";
      render();
      return;
    }

    const res = resolvePhraseView(phrase, state.selectedSlots);
    const reportUrl = buildReportUrl(phrase, res);
    const hotlineMap = getHotlineMap();

    // Slot selector HTML
    let slotsHtml = "";
    if (phrase.slots && phrase.slots.length) {
      const groups = phrase.slots
        .map((slotName) => {
          const items = (state.slots && state.slots[slotName]) || [];
          const curVal = state.selectedSlots[slotName];
          return `
            <div>
              <div class="slot-group-label">🧩 ${escapeHtml(SLOT_LABELS[slotName] || slotName)}</div>
              <div class="slot-chips">
                ${items
                  .map(
                    (item) =>
                      `<button class="slot-chip ${curVal === item.key ? "active" : ""}" data-slot-name="${escapeHtml(slotName)}" data-slot-key="${escapeHtml(item.key)}">${escapeHtml(item.vi)} (${escapeHtml(item.zh)})</button>`
                  )
                  .join("")}
              </div>
            </div>
          `;
        })
        .join("");
      slotsHtml = `<div class="slot-box">${groups}</div>`;
    }

    // Mental health 2.11 mandatory crisis banner
    const isMentalHealth = phrase.sub === "suc-khoe-tinh-than";
    const crisisHtml = isMentalHealth
      ? `<div class="crisis-banner">
          <div>🚨 Nguy hiểm ngay: gọi 119</div>
          <div class="crisis-links">
            ${(phrase.routing || ["119", "1925"])
              .filter((num) => hotlineMap[num])
              .map(
                (num) =>
                  `<a class="btn btn-sm ${num === "119" ? "btn-danger" : "btn-primary"}" href="tel:${escapeHtml(num)}">📞 Gọi ${escapeHtml(num)}</a>`
              )
              .join("")}
          </div>
        </div>`
      : "";

    // Unreviewed fixed banner
    const unreviewedHtml =
      phrase.reviewed === false
        ? `<div class="unreviewed-banner">
            <span>⏳ <strong>Câu này đang chờ người Đài duyệt</strong></span>
            <a class="btn btn-sm btn-outline" href="${escapeHtml(reportUrl)}" target="_blank" rel="noopener">Báo câu chưa tự nhiên</a>
          </div>`
        : "";

    // Replies (clearly separated as the other person's possible replies)
    const repliesHtml =
      phrase.replies && phrase.replies.length
        ? `<section class="replies-box" aria-label="Người kia có thể trả lời">
            <div class="replies-title">💬 Người kia có thể trả lời <span class="pill pill-teal">Vai: Người Đài / Bác sĩ</span></div>
            ${phrase.replies
              .map(
                (r, idx) => `
                <div class="reply-item">
                  <div>
                    <div class="reply-zh" lang="zh-Hant-TW">${escapeHtml(r.zh)}</div>
                    <div class="reply-pinyin">${escapeHtml(applyNumberOneReading(r.pinyin, "pinyin"))}</div>
                    <div class="reply-vi">${escapeHtml(r.vi)}</div>
                  </div>
                  <button class="icon-btn" data-speak-reply="${idx}" aria-label="Nghe câu trả lời">🔊</button>
                </div>`
              )
              .join("")}
          </section>`
        : "";

    // Review Mode (?review=1) panel
    let reviewPanelHtml = "";
    if (state.reviewMode) {
      const rv = state.reviews[phrase.id] || { status: "", rating: "", correctedZh: "", note: "" };
      const alts = phrase.zhAlternatives || [];
      reviewPanelHtml = `
        <section class="review-panel" aria-label="Khung duyệt cho người Đài">
          <div class="review-panel-title">📝 Đánh giá câu (${escapeHtml(phrase.id)})</div>
          ${
            alts.length
              ? `<div>
                  <div class="setting-label">Phương án khác (chạm để chọn vào ô sửa):</div>
                  <div class="phrase-list">
                    ${alts.map((a) => `<button type="button" class="alt-chip" data-pick-alt="${escapeHtml(a)}">${escapeHtml(a)}</button>`).join("")}
                  </div>
                </div>`
              : `<div class="setting-hint">Chưa có phương án khác (zhAlternatives).</div>`
          }
          <div class="review-btn-row">
            <button type="button" id="rv-btn-ok" class="review-toggle-btn ${rv.status === "ok" ? "active-ok" : ""}">✓ Tự nhiên</button>
            <button type="button" id="rv-btn-fix" class="review-toggle-btn ${rv.status === "fix" ? "active-fix" : ""}">✎ Cần sửa</button>
          </div>
          <div>
            <label class="setting-label" for="rv-rating">Độ tự nhiên (1–5)</label>
            <select id="rv-rating" class="input-select">
              <option value="">-- Chọn điểm --</option>
              ${[5, 4, 3, 2, 1].map((n) => `<option value="${n}" ${String(rv.rating) === String(n) ? "selected" : ""}>${n} / 5</option>`).join("")}
            </select>
          </div>
          <div>
            <label class="setting-label" for="rv-corrected">Câu tiếng Trung sửa lại (nếu cần)</label>
            <input id="rv-corrected" class="input-text" type="text" placeholder="Nhập câu tự nhiên kiểu Đài Loan..." value="${escapeHtml(rv.correctedZh || "")}">
          </div>
          <div>
            <label class="setting-label" for="rv-note">Ghi chú thêm</label>
            <input id="rv-note" class="input-text" type="text" placeholder="Ví dụ: khẩu ngữ Đài Loan hay nói..." value="${escapeHtml(rv.note || "")}">
          </div>
        </section>
      `;
    }

    main.innerHTML = `
      ${unreviewedHtml}
      ${crisisHtml}

      <article class="detail-card">
        <div class="detail-vi">${escapeHtml(res.vi)}</div>
        <div class="detail-zh" lang="zh-Hant-TW">${escapeHtml(res.zh)}</div>
        <div class="detail-pinyin">${escapeHtml(res.pinyin)}</div>

        <div class="detail-viread-box">
          <div class="detail-viread-label">Cách đọc bồi gần đúng (${state.settings.numberOneReading === "yi" ? "1 = yī" : "1 = yāo"})</div>
          <div class="detail-viread">${escapeHtml(res.viRead)}</div>
          ${
            res.viReadWarn && res.viReadWarn.length
              ? `<ul class="detail-warn-list">${res.viReadWarn.slice(0, 3).map((w) => `<li>${escapeHtml(w)}</li>`).join("")}</ul>`
              : ""
          }
        </div>

        ${slotsHtml}

        <div class="action-bar">
          <button id="btn-show-full" class="btn btn-primary btn-show-full">📱 Đưa cho họ xem (Toàn màn hình)</button>
          <button id="btn-speak-normal" class="btn btn-speak">🔊 Đọc (zh-TW)</button>
          <button id="btn-speak-slow" class="btn btn-outline">🐢 Đọc chậm</button>
        </div>
      </article>

      ${repliesHtml}
      ${reviewPanelHtml}
    `;

    // Bind detail events
    document.getElementById("btn-show-full").addEventListener("click", () => openShowModal(res));
    document.getElementById("btn-speak-normal").addEventListener("click", () => speakZhTW(res.zh, false));
    document.getElementById("btn-speak-slow").addEventListener("click", () => speakZhTW(res.zh, true));

    main.querySelectorAll("[data-slot-name]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const sName = btn.getAttribute("data-slot-name");
        const sKey = btn.getAttribute("data-slot-key");
        state.selectedSlots[sName] = sKey;
        renderDetail();
      });
    });

    main.querySelectorAll("[data-speak-reply]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-speak-reply"));
        const rep = phrase.replies[idx];
        if (rep) speakZhTW(rep.zh, false);
      });
    });

    if (state.reviewMode) {
      const updateRev = (patch) => {
        const cur = state.reviews[phrase.id] || { status: "", rating: "", correctedZh: "", note: "" };
        state.reviews[phrase.id] = Object.assign({}, cur, patch, { updatedAt: new Date().toISOString() });
        saveReviews();
      };
      document.getElementById("rv-btn-ok").addEventListener("click", () => {
        updateRev({ status: "ok", rating: state.reviews[phrase.id]?.rating || "5" });
        renderDetail();
      });
      document.getElementById("rv-btn-fix").addEventListener("click", () => {
        updateRev({ status: "fix" });
        renderDetail();
      });
      document.getElementById("rv-rating").addEventListener("change", (e) => updateRev({ rating: e.target.value }));
      document.getElementById("rv-corrected").addEventListener("input", (e) => updateRev({ correctedZh: e.target.value }));
      document.getElementById("rv-note").addEventListener("input", (e) => updateRev({ note: e.target.value }));
      main.querySelectorAll("[data-pick-alt]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const val = btn.getAttribute("data-pick-alt");
          updateRev({ status: "fix", correctedZh: val });
          renderDetail();
        });
      });
    }
  }

  function bindCommonListEvents(container) {
    container.querySelectorAll("[data-open-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeCategory = btn.getAttribute("data-open-cat");
        state.activeSub = "all";
        state.view = "category";
        render();
      });
    });
    container.querySelectorAll("[data-open-phrase]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pid = btn.getAttribute("data-open-phrase");
        const phrase = state.phrases.find((p) => p.id === pid);
        if (!phrase) return;
        state.activePhraseId = pid;
        state.selectedSlots = initDefaultSlots(phrase);
        state.view = "detail";
        render();
      });
    });
  }

  function openShowModal(res) {
    state.currentShowData = res;
    document.getElementById("show-modal-zh").textContent = res.zh;
    document.getElementById("show-modal-pinyin").textContent = res.pinyin;
    document.getElementById("show-modal-vi").textContent = res.vi;
    document.getElementById("show-modal").classList.remove("hidden");
    if (state.settings.autoSpeak) {
      speakZhTW(res.zh, false);
    }
  }

  function closeShowModal() {
    document.getElementById("show-modal").classList.add("hidden");
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }

  function updateReviewProgress() {
    const toolbar = document.getElementById("review-toolbar");
    if (!state.reviewMode) {
      toolbar.classList.add("hidden");
      return;
    }
    toolbar.classList.remove("hidden");
    const done = Object.keys(state.reviews).filter((id) => state.reviews[id] && state.reviews[id].status).length;
    document.getElementById("review-progress").textContent = `Đã duyệt: ${done} / ${state.phrases.length} câu`;
  }

  function csvEscape(val) {
    const s = String(val == null ? "" : val);
    return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  }

  function downloadFile(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function exportReviewCSV() {
    const cols = ["id", "vi", "zh", "tự nhiên(1-5)", "cần sửa", "câu sửa", "ghi chú"];
    const lines = [cols.map(csvEscape).join(",")];
    state.phrases.forEach((p) => {
      const rv = state.reviews[p.id];
      if (!rv || (!rv.status && !rv.correctedZh && !rv.note && !rv.rating)) return;
      lines.push(
        [
          p.id,
          p.vi,
          p.zh,
          rv.rating || "",
          rv.status === "fix" ? "có" : rv.status === "ok" ? "không" : "",
          rv.correctedZh || "",
          rv.note || "",
        ]
          .map(csvEscape)
          .join(",")
      );
    });
    downloadFile("alodai_review_export.csv", "\uFEFF" + lines.join("\r\n"), "text/csv;charset=utf-8;");
  }

  function exportReviewJSON() {
    const payload = {
      exportedAt: new Date().toISOString(),
      reviewerType: "native_tw",
      reviews: state.reviews,
    };
    downloadFile("alodai_review_export.json", JSON.stringify(payload, null, 2), "application/json;charset=utf-8;");
  }

  function render() {
    const backBtn = document.getElementById("btn-back");
    backBtn.classList.toggle("hidden", state.view === "home");
    updateReviewProgress();
    window.scrollTo({ top: 0, behavior: "instant" });

    if (state.view === "home") renderHome();
    else if (state.view === "emergency") renderEmergencyHub();
    else if (state.view === "category") renderCategory();
    else if (state.view === "detail") renderDetail();
  }

  function setupGlobalControls() {
    document.getElementById("btn-home").addEventListener("click", () => {
      state.view = "home";
      render();
    });
    document.getElementById("btn-back").addEventListener("click", () => {
      if (state.view === "detail" && state.activeCategory) state.view = "category";
      else state.view = "home";
      render();
    });

    // Show modal controls
    document.getElementById("btn-show-close").addEventListener("click", closeShowModal);
    document.getElementById("btn-show-speak").addEventListener("click", () => {
      if (state.currentShowData) speakZhTW(state.currentShowData.zh, false);
    });
    document.getElementById("btn-show-slow").addEventListener("click", () => {
      if (state.currentShowData) speakZhTW(state.currentShowData.zh, true);
    });

    // Settings modal controls
    const settingsModal = document.getElementById("settings-modal");
    const numOneEl = document.getElementById("setting-number-one");
    const fontEl = document.getElementById("setting-font-scale");
    const autoSpeakEl = document.getElementById("setting-auto-speak");
    const toggleReviewBtn = document.getElementById("btn-toggle-review-mode");

    const syncSettingsUI = () => {
      numOneEl.value = state.settings.numberOneReading;
      fontEl.value = state.settings.fontScale;
      autoSpeakEl.checked = Boolean(state.settings.autoSpeak);
      toggleReviewBtn.textContent = state.reviewMode ? "Tắt chế độ duyệt" : "Mở chế độ duyệt (?review=1)";
    };

    document.getElementById("btn-settings").addEventListener("click", () => {
      syncSettingsUI();
      settingsModal.classList.remove("hidden");
    });
    document.getElementById("btn-settings-close").addEventListener("click", () => settingsModal.classList.add("hidden"));
    settingsModal.addEventListener("click", (e) => {
      if (e.target === settingsModal) settingsModal.classList.add("hidden");
    });

    numOneEl.addEventListener("change", (e) => {
      state.settings.numberOneReading = e.target.value;
      saveSettings();
      render();
    });
    fontEl.addEventListener("change", (e) => {
      state.settings.fontScale = e.target.value;
      saveSettings();
    });
    autoSpeakEl.addEventListener("change", (e) => {
      state.settings.autoSpeak = e.target.checked;
      saveSettings();
    });
    toggleReviewBtn.addEventListener("click", () => {
      state.reviewMode = !state.reviewMode;
      const url = new URL(window.location.href);
      if (state.reviewMode) url.searchParams.set("review", "1");
      else url.searchParams.delete("review");
      window.history.replaceState({}, "", url.toString());
      settingsModal.classList.add("hidden");
      render();
    });

    document.getElementById("btn-export-csv").addEventListener("click", exportReviewCSV);
    document.getElementById("btn-export-json").addEventListener("click", exportReviewJSON);

    // Offline indicator
    const updateOnline = () => {
      document.getElementById("offline-pill").classList.toggle("hidden", navigator.onLine);
    };
    window.addEventListener("online", updateOnline);
    window.addEventListener("offline", updateOnline);
    updateOnline();
  }

  async function boot() {
    saveSettings();
    setupGlobalControls();

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("./sw.js").catch(() => {});
    }

    try {
      const [phrasesResp, emgResp, routeResp, slotsResp] = await Promise.all([
        fetch("./data/phrases.json"),
        fetch("./data/emergency.json"),
        fetch("./data/emergency_routing.json"),
        fetch("./data/slots.json"),
      ]);
      const phrasesData = await phrasesResp.json();
      state.phrases = phrasesData.phrases || [];
      state.emergency = await emgResp.json();
      state.routing = await routeResp.json();
      const slotsData = await slotsResp.json();
      state.slots = slotsData.slots || {};
      render();
    } catch (err) {
      document.getElementById("main-view").innerHTML = `
        <div class="crisis-banner">Không tải được dữ liệu cục bộ. Vui lòng mở ứng dụng qua máy chủ tĩnh (HTTP/HTTPS).</div>
      `;
    }
  }

  boot();
})();
