/* Alo Đài — Static Offline-First PWA (Notebook + Taiwan Street-Sign UI, zero emojis, zero tracking) */
(function () {
  "use strict";

  const STORAGE_SETTINGS_KEY = "alodai_settings_v1";
  const STORAGE_REVIEWS_KEY = "alodai_reviews_v1";

  // Unified monoline SVG icon set (24x24, 1.75px stroke, zero emojis)
  const SVG_ICONS = {
    alert: '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    medical: '<rect x="3" y="4" width="18" height="16" rx="2"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/>',
    search: '<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    chevron: '<polyline points="9 18 15 12 9 6"/>',
    close: '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
    volume: '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>',
    slow: '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/>',
    screen: '<rect x="3" y="4" width="18" height="16" rx="2"/><polyline points="8 9 11 9 11 12"/><polyline points="16 15 13 15 13 12"/>',
    chat: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    phone: '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.362 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.338 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"/>',
    book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
  };

  function icon(name, cls) {
    const body = SVG_ICONS[name] || SVG_ICONS.book;
    return `<svg class="ic ${cls || ""}" viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
  }

  const CATEGORY_META = {
    "kham-benh": { name: "Y tế / Khám bệnh", icon: "medical" },
    "khan-cap": { name: "Khẩn cấp", icon: "alert" },
  };

  const UPCOMING_CATEGORIES = ["Công việc", "Nhà ở", "Giao thông", "Ăn uống"];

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
    view: "home",
    activeCategory: null,
    activeSub: "all",
    activePhraseId: null,
    selectedSlots: {},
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

  function renderHotlineRow(route, hotlineMap) {
    const emg = hotlineMap[route.hotline];
    const verifiedHours = emg && emg.hours && emg.hours.value ? emg.hours.value : null;
    const verifiedLangs =
      emg && emg.supportedLanguages && Array.isArray(emg.supportedLanguages.value) && emg.supportedLanguages.value.length
        ? emg.supportedLanguages.value.join(", ")
        : null;

    const metaParts = [];
    if (verifiedHours) metaParts.push(`Giờ hoạt động: ${escapeHtml(verifiedHours)}`);
    if (verifiedLangs) metaParts.push(`Ngôn ngữ đã xác minh: ${escapeHtml(verifiedLangs)}`);

    return `
      <div class="hotline-row">
        <div class="hotline-top">
          <div>
            <div class="hotline-name">${escapeHtml(route.labelVi)}</div>
            <span class="tag tag-neutral">${escapeHtml(route.scope)}</span>
          </div>
          <a class="hotline-call" href="tel:${escapeHtml(route.hotline)}" aria-label="Gọi ${escapeHtml(route.hotline)}">
            ${icon("phone", "ic-sm")} ${escapeHtml(route.hotline)}
          </a>
        </div>
        <div class="hotline-desc">${escapeHtml(route.whenToUseVi)}</div>
        ${metaParts.length ? `<div class="hotline-meta">${metaParts.join(" • ")}</div>` : ""}
      </div>
    `;
  }

  function renderPhraseRow(phrase) {
    const res = resolvePhraseView(phrase, initDefaultSlots(phrase));
    const tags = [];
    if (phrase.sub === "suc-khoe-tinh-than") tags.push(`<span class="tag tag-red">Tâm lý • 119 / 1925</span>`);
    if (phrase.slots && phrase.slots.length) tags.push(`<span class="tag tag-green">Có từ thay thế</span>`);
    if (phrase.reviewed === false) tags.push(`<span class="tag tag-note">Chờ người Đài duyệt</span>`);
    if (state.reviewMode && state.reviews[phrase.id]) {
      const rv = state.reviews[phrase.id];
      tags.push(
        rv.status === "ok"
          ? `<span class="tag tag-green">Đã chấm: Tự nhiên</span>`
          : `<span class="tag tag-red">Đã đánh dấu: Cần sửa</span>`
      );
    }
    return `
      <button class="phrase-row" data-open-phrase="${escapeHtml(phrase.id)}">
        <div class="phrase-row-zh" lang="zh-Hant-TW">${escapeHtml(res.zh)}</div>
        <div class="phrase-row-vi">${escapeHtml(res.vi)}</div>
        <div class="phrase-row-viread">${escapeHtml(res.viRead)}</div>
        ${tags.length ? `<div class="tag-row">${tags.join("")}</div>` : ""}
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

    let bodyHtml = "";
    if (q) {
      const nq = stripAccents(q);
      const hits = state.phrases.filter((p) => {
        const hay = stripAccents([p.vi, p.zh, p.pinyin, p.viRead, ...(p.tags || [])].join(" "));
        return hay.includes(nq);
      });
      bodyHtml = `
        <div class="section-label">Kết quả tìm kiếm (${hits.length} câu)</div>
        ${
          hits.length
            ? `<div class="notebook-list">${hits.map(renderPhraseRow).join("")}</div>`
            : `<p class="upcoming-line">Không tìm thấy câu phù hợp với "${escapeHtml(q)}".</p>`
        }
      `;
    } else {
      // Show ONLY active non-emergency categories in the notebook list (Emergency is the single top strip!)
      const activeCats = Object.entries(CATEGORY_META).filter(
        ([slug]) => slug !== "khan-cap" && (counts[slug] || 0) > 0
      );
      const rowsHtml = activeCats
        .map(
          ([slug, meta]) => `
            <button class="cat-row" data-open-cat="${slug}">
              <span class="cat-row-left">
                <span class="cat-row-icon">${icon(meta.icon, "ic-lg")}</span>
                <span class="cat-row-name">${escapeHtml(meta.name)}</span>
              </span>
              <span class="cat-row-right">
                <span>${counts[slug]} câu</span>
                ${icon("chevron", "ic-sm")}
              </span>
            </button>
          `
        )
        .join("");

      bodyHtml = `
        <div class="section-label">Chủ đề</div>
        <div class="notebook-list">${rowsHtml}</div>
        <p class="upcoming-line">Sắp có: ${UPCOMING_CATEGORIES.join(", ")}.</p>
      `;
    }

    main.innerHTML = `
      <button class="emergency-strip" id="btn-open-emergency">
        <div class="emergency-strip-left">
          ${icon("alert", "ic-lg")}
          <div>
            <div class="emergency-strip-title">Khẩn cấp</div>
            <div class="emergency-strip-nums">119 / 110 / 1955 • ${counts["khan-cap"] || 0} câu</div>
          </div>
        </div>
        ${icon("chevron", "ic-sm")}
      </button>

      <div class="search-wrap">
        <span class="search-icon">${icon("search", "ic-sm")}</span>
        <input id="search-input" class="search-input" type="search" placeholder="Tìm câu cần nói..." value="${escapeHtml(q)}">
        ${q ? `<button id="btn-clear-search" class="search-clear" aria-label="Xóa tìm kiếm">${icon("close", "ic-sm")}</button>` : ""}
      </div>

      ${bodyHtml}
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
      <div class="crisis-bar">
        <div class="crisis-bar-title">${icon("alert", "ic-sm")} Nguy hiểm ngay lập tức: gọi 119 hoặc 110</div>
        <div class="crisis-actions">
          <a class="btn btn-sm btn-danger" href="tel:119">${icon("phone", "ic-sm")} Gọi 119</a>
          <a class="btn btn-sm btn-danger" href="tel:110">${icon("phone", "ic-sm")} Gọi 110</a>
          <a class="btn btn-sm btn-outline" href="tel:112">112 (Không sóng)</a>
        </div>
      </div>

      <button class="btn btn-primary btn-full" data-open-cat="khan-cap">
        Xem toàn bộ ${emgPhrases.length} câu giao tiếp Khẩn cấp ${icon("chevron", "ic-sm")}
      </button>

      <div class="section-label">Chọn số theo tình huống</div>
      <div class="notebook-list">
        ${routes.map((r) => renderHotlineRow(r, hotlineMap)).join("")}
      </div>
    `;
    bindCommonListEvents(main);
  }

  function renderCategory() {
    const main = document.getElementById("main-view");
    const cat = state.activeCategory;
    const meta = CATEGORY_META[cat] || { name: cat, icon: "book" };
    const catPhrases = state.phrases.filter((p) => p.category === cat);
    const subs = Array.from(new Set(catPhrases.map((p) => p.sub)));

    subs.sort((a, b) => (a === "suc-khoe-tinh-than" ? -1 : b === "suc-khoe-tinh-than" ? 1 : 0));

    const filtered =
      state.activeSub === "all" ? catPhrases : catPhrases.filter((p) => p.sub === state.activeSub);

    const hotlineMap = getHotlineMap();
    const relevantRoutes = ((state.routing && state.routing.routes) || []).filter((r) =>
      cat === "khan-cap" ? ["119", "110", "112", "1955", "113"].includes(r.hotline) : ["119", "1925"].includes(r.hotline)
    );

    main.innerHTML = `
      <div class="section-label">${escapeHtml(meta.name)} (${filtered.length} câu)</div>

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
          ? `<div class="crisis-bar">
              <div class="crisis-bar-title">${icon("alert", "ic-sm")} Nguy hiểm ngay: gọi 119</div>
              <div class="crisis-actions">
                <a class="btn btn-sm btn-danger" href="tel:119">${icon("phone", "ic-sm")} Gọi 119</a>
                <a class="btn btn-sm btn-primary" href="tel:1925">${icon("phone", "ic-sm")} Gọi 1925 (Tư vấn tâm lý)</a>
              </div>
            </div>`
          : ""
      }

      <div class="notebook-list">
        ${filtered.map(renderPhraseRow).join("")}
      </div>

      ${
        relevantRoutes.length
          ? `<div class="section-label">Số hỗ trợ theo tình huống</div>
             <div class="notebook-list">${relevantRoutes.map((r) => renderHotlineRow(r, hotlineMap)).join("")}</div>`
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

    let slotsHtml = "";
    if (phrase.slots && phrase.slots.length) {
      const groups = phrase.slots
        .map((slotName) => {
          const items = (state.slots && state.slots[slotName]) || [];
          const curVal = state.selectedSlots[slotName];
          return `
            <div>
              <div class="slot-group-label">${escapeHtml(SLOT_LABELS[slotName] || slotName)}</div>
              <div class="slot-chips">
                ${items
                  .map(
                    (item) =>
                      `<button class="slot-chip ${curVal === item.key ? "active" : ""}" data-slot-name="${escapeHtml(slotName)}" data-slot-key="${escapeHtml(item.key)}">${escapeHtml(item.vi)}<span class="slot-chip-zh" lang="zh-Hant-TW"> ${escapeHtml(item.zh)}</span></button>`
                  )
                  .join("")}
              </div>
            </div>
          `;
        })
        .join("");
      slotsHtml = `<div class="slot-box">${groups}</div>`;
    }

    const isMentalHealth = phrase.sub === "suc-khoe-tinh-than";
    const crisisHtml = isMentalHealth
      ? `<div class="crisis-bar">
          <div class="crisis-bar-title">${icon("alert", "ic-sm")} Nguy hiểm ngay: gọi 119</div>
          <div class="crisis-actions">
            ${(phrase.routing || ["119", "1925"])
              .filter((num) => hotlineMap[num])
              .map(
                (num) =>
                  `<a class="btn btn-sm ${num === "119" ? "btn-danger" : "btn-primary"}" href="tel:${escapeHtml(num)}">${icon("phone", "ic-sm")} Gọi ${escapeHtml(num)}</a>`
              )
              .join("")}
          </div>
        </div>`
      : "";

    const unreviewedHtml =
      phrase.reviewed === false
        ? `<div class="unreviewed-bar">
            <span>Câu này đang chờ người Đài duyệt</span>
            <a class="unreviewed-link" href="${escapeHtml(reportUrl)}" target="_blank" rel="noopener">Báo câu chưa tự nhiên</a>
          </div>`
        : "";

    const repliesHtml =
      phrase.replies && phrase.replies.length
        ? `<section class="replies-box" aria-label="Người kia có thể trả lời">
            <div class="replies-header">
              <span class="replies-header-left">${icon("chat", "ic-sm")} Người kia có thể trả lời</span>
              <span class="tag tag-neutral">Vai: Người đối diện</span>
            </div>
            ${phrase.replies
              .map(
                (r, idx) => `
                <div class="reply-item">
                  <div>
                    <div class="reply-zh" lang="zh-Hant-TW">${escapeHtml(r.zh)}</div>
                    <div class="reply-pinyin">${escapeHtml(applyNumberOneReading(r.pinyin, "pinyin"))}</div>
                    <div class="reply-vi">${escapeHtml(r.vi)}</div>
                  </div>
                  <button class="icon-btn" data-speak-reply="${idx}" aria-label="Nghe câu trả lời">${icon("volume", "ic-sm")}</button>
                </div>`
              )
              .join("")}
          </section>`
        : "";

    let reviewPanelHtml = "";
    if (state.reviewMode) {
      const rv = state.reviews[phrase.id] || { status: "", rating: "", correctedZh: "", note: "" };
      const alts = phrase.zhAlternatives || [];
      reviewPanelHtml = `
        <section class="review-panel" aria-label="Khung duyệt cho người Đài">
          <div class="review-panel-title">Đánh giá câu (${escapeHtml(phrase.id)})</div>
          ${
            alts.length
              ? `<div>
                  <div class="setting-label">Phương án khác (chạm để điền vào ô sửa):</div>
                  <div class="slot-chips">
                    ${alts.map((a) => `<button type="button" class="alt-chip" data-pick-alt="${escapeHtml(a)}" lang="zh-Hant-TW">${escapeHtml(a)}</button>`).join("")}
                  </div>
                </div>`
              : `<div class="setting-hint">Chưa có phương án khác (zhAlternatives).</div>`
          }
          <div class="review-btn-row">
            <button type="button" id="rv-btn-ok" class="review-toggle-btn ${rv.status === "ok" ? "active-ok" : ""}">Tự nhiên</button>
            <button type="button" id="rv-btn-fix" class="review-toggle-btn ${rv.status === "fix" ? "active-fix" : ""}">Cần sửa</button>
          </div>
          <div>
            <label class="setting-label" for="rv-rating">Độ tự nhiên (1–5)</label>
            <select id="rv-rating" class="input-select">
              <option value="">-- Chọn điểm --</option>
              ${[5, 4, 3, 2, 1].map((n) => `<option value="${n}" ${String(rv.rating) === String(n) ? "selected" : ""}>${n} / 5</option>`).join("")}
            </select>
          </div>
          <div>
            <label class="setting-label" for="rv-corrected">Câu tiếng Trung sửa lại</label>
            <input id="rv-corrected" class="input-text" type="text" placeholder="Nhập câu tự nhiên kiểu Đài Loan..." value="${escapeHtml(rv.correctedZh || "")}">
          </div>
          <div>
            <label class="setting-label" for="rv-note">Ghi chú thêm</label>
            <input id="rv-note" class="input-text" type="text" placeholder="Ghi chú cho biên tập viên..." value="${escapeHtml(rv.note || "")}">
          </div>
        </section>
      `;
    }

    main.innerHTML = `
      ${unreviewedHtml}
      ${crisisHtml}

      <article class="detail-card">
        <div class="detail-zh" lang="zh-Hant-TW">${escapeHtml(res.zh)}</div>
        <div class="detail-vi">${escapeHtml(res.vi)}</div>

        <div class="detail-pron-block">
          <div class="detail-pinyin">${escapeHtml(res.pinyin)}</div>
          <div class="detail-viread-box">
            <div class="detail-viread-label">Cách đọc (${state.settings.numberOneReading === "yi" ? "1 = yī" : "1 = yāo"})</div>
            <div class="detail-viread">${escapeHtml(res.viRead)}</div>
            ${
              res.viReadWarn && res.viReadWarn.length
                ? `<ul class="detail-warn-list">${res.viReadWarn.slice(0, 3).map((w) => `<li>${escapeHtml(w)}</li>`).join("")}</ul>`
                : ""
            }
          </div>
        </div>

        ${slotsHtml}

        <div class="action-bar">
          <button id="btn-show-full" class="btn btn-primary btn-show-full">${icon("screen", "ic-sm")} Đưa cho họ xem</button>
          <button id="btn-speak-normal" class="btn btn-outline">${icon("volume", "ic-sm")} Đọc</button>
          <button id="btn-speak-slow" class="btn btn-outline">${icon("slow", "ic-sm")} Đọc chậm</button>
        </div>
      </article>

      ${repliesHtml}
      ${reviewPanelHtml}
    `;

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

    document.getElementById("btn-show-close").addEventListener("click", closeShowModal);
    document.getElementById("btn-show-speak").addEventListener("click", () => {
      if (state.currentShowData) speakZhTW(state.currentShowData.zh, false);
    });
    document.getElementById("btn-show-slow").addEventListener("click", () => {
      if (state.currentShowData) speakZhTW(state.currentShowData.zh, true);
    });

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
    } catch {
      document.getElementById("main-view").innerHTML = `
        <div class="crisis-bar">Không tải được dữ liệu cục bộ. Vui lòng mở ứng dụng qua máy chủ tĩnh (HTTP/HTTPS).</div>
      `;
    }
  }

  boot();
})();
