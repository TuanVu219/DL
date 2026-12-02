/* Alo Đài — Warm Taro-Matcha Offline PWA (Lucide MIT icons, Boba Mascot, One-Handed UX) */
(function () {
  "use strict";

  const STORAGE_SETTINGS_KEY = "alodai_settings_v1";
  const STORAGE_REVIEWS_KEY = "alodai_reviews_v1";

  // Official Lucide (MIT License) SVG paths — zero emojis
  const LUCIDE = {
    "shield-alert": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
    stethoscope: '<path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/><path d="M8 15v1a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6v-4"/><circle cx="20" cy="10" r="2"/>',
    search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "chevron-right": '<path d="m9 18 6-6-6-6"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "volume-2": '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>',
    "maximize-2": '<polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" x2="14" y1="3" y2="10"/><line x1="3" x2="10" y1="21" y2="14"/>',
    phone: '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    bus: '<path d="M8 6v6"/><path d="M15 6v6"/><path d="M2 12h19.6"/><path d="M18 18h3s.5-1.7.8-2.8c.1-.4.2-.8.2-1.2 0-.4-.1-.8-.2-1.2l-1.4-5C20.1 6.8 19.1 6 18 6H4a2 2 0 0 0-2 2v10h3"/><circle cx="7" cy="18" r="2"/><path d="M9 18h5"/><circle cx="16" cy="18" r="2"/>',
    utensils: '<path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/>',
    "utensils-crossed": '<path d="m16 2-2.3 2.3a3 3 0 0 0 0 4.2l1.8 1.8a3 3 0 0 0 4.2 0L22 8"/><path d="M15 15 3.3 3.3a4.2 4.2 0 0 0 0 6l7.3 7.3c.7.7 2 .7 2.8 0L15 15Zm0 0 7 7"/><path d="m2.1 21.8 6.4-6.3"/><path d="m19 5-7 7"/>',
    briefcase: '<path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/><rect width="20" height="14" x="2" y="6" rx="2"/>',
    home: '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "graduation-cap": '<path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z"/><path d="M22 10v6"/><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5"/>',
    store: '<path d="m2 7 4.41-4.41A2 2 0 0 1 7.83 2h8.34a2 2 0 0 1 1.42.59L22 7"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="M15 22v-4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4"/><path d="M2 7h20"/><path d="M22 7v3a2 2 0 0 1-2 2a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 16 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 12 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 8 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 4 12a2 2 0 0 1-2-2V7"/>',
    "map-pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    check: '<polyline points="20 6 9 17 4 12"/>',
    "message-square": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  };

  function icon(name, cls) {
    return `<svg class="ic ${cls || ""}" viewBox="0 0 24 24" aria-hidden="true">${LUCIDE[name] || ""}</svg>`;
  }

  // Original flat-geometric Boba Milk Tea mascot SVG (3 colors, no copyrighted characters)
  const MASCOT_SVG = `
    <svg class="mascot-svg" viewBox="0 0 128 128" aria-hidden="true">
      <rect x="61" y="14" width="10" height="28" rx="4" transform="rotate(10 66 28)" fill="#7B61A8"/>
      <path d="M36 44 H92 L84 104 C83 110 78 114 72 114 H56 C50 114 45 110 44 104 Z" fill="#EFE6FA" stroke="#7B61A8" stroke-width="5" stroke-linejoin="round"/>
      <rect x="30" y="36" width="68" height="12" rx="6" fill="#7B61A8"/>
      <circle cx="53" cy="68" r="3.6" fill="#3B2B57"/>
      <circle cx="75" cy="68" r="3.6" fill="#3B2B57"/>
      <ellipse cx="45" cy="74" rx="5" ry="3.2" fill="#FFD9C9"/>
      <ellipse cx="83" cy="74" rx="5" ry="3.2" fill="#FFD9C9"/>
      <path d="M58 74 Q64 80 70 74" fill="none" stroke="#3B2B57" stroke-width="3.2" stroke-linecap="round"/>
      <circle cx="53" cy="100" r="5" fill="#7B61A8"/>
      <circle cx="65" cy="102" r="5" fill="#7B61A8"/>
      <circle cx="76" cy="99" r="5" fill="#7B61A8"/>
    </svg>
  `;

  // 6 one-tap common situations mapped directly to real existing phrase IDs in phrases.json
  const QUICK_SITUATIONS = [
    { label: "Đau bụng", id: "med-003-005" },
    { label: "Đăng ký khám", id: "med-001-001" },
    { label: "Mất ví & thẻ cư trú", id: "emg-001-006" },
    { label: "Sốt và ho", id: "med-004-001" },
    { label: "Bị lạc đường", id: "emg-003-001" },
    { label: "Gọi 1955", id: "emg-001-008" },
  ];

  const CATEGORY_META = {
    "khan-cap": { name: "Khẩn cấp", icon: "shield-alert", circle: "cat-circle-red", cardCls: "cat-card-emergency", chipActive: "active" },
    "kham-benh": { name: "Y tế / Khám bệnh", icon: "stethoscope", circle: "cat-circle-matcha", cardCls: "", chipActive: "active-matcha" },
    "cong-viec": { name: "Công việc", icon: "briefcase", circle: "cat-circle-peach", cardCls: "", chipActive: "active" },
    "nha-o": { name: "Nhà ở", icon: "home", circle: "cat-circle-butter", cardCls: "", chipActive: "active" },
    "giao-thong": { name: "Giao thông", icon: "bus", circle: "cat-circle-sky", cardCls: "", chipActive: "active" },
    "an-uong": { name: "Ăn uống", icon: "utensils", circle: "cat-circle-pink", cardCls: "", chipActive: "active" },
    "sinh-vien": { name: "Sinh viên", icon: "graduation-cap", circle: "cat-circle-indigo", cardCls: "", chipActive: "active" },
    "cua-hang-tien-loi": { name: "Cửa hàng tiện lợi", icon: "store", circle: "cat-circle-teal", cardCls: "", chipActive: "active" },
  };

  const UPCOMING_CANDIDATES = [
    { slug: "cong-viec", name: "Công việc" },
    { slug: "nha-o", name: "Nhà ở" },
    { slug: "giao-thong", name: "Giao thông" },
    { slug: "an-uong", name: "Ăn uống" },
  ];

  const SUB_LABELS = {
    "goi-119-110": "Gọi 119 / 110",
    "tai-nan-bi-thuong": "Tai nạn / Bị thương",
    "bi-lac-het-pin": "Bị lạc / Hết pin",
    "mat-giay-to-do": "Mất giấy tờ / đồ",
    "bi-quay-roi-xam-hai": "Quấy rối / Xâm hại",
    "ep-lam-viec-giu-giay-to-1955": "Giữ giấy tờ / 1955",
    "hoa-hoan-dong-dat-bao": "Cháy / Động đất / Bão",
    "tru-an-van-phong-vn": "Trú ẩn / Hỗ trợ",
    "dang-ky-kham-bhyt": "Đăng ký khám",
    "chuyen-khoa": "Chuyên khoa",
    "trieu-chung-bo-phan": "Triệu chứng",
    "sot-ho-cam-di-ung": "Sốt / Ho / Dị ứng",
    "thoi-gian-muc-do-benh-nen": "Thời gian / Bệnh nền",
    "phu-nu-thai-san": "Phụ nữ / Thai sản",
    "di-ung-thuoc-thuc-an": "Dị ứng thuốc",
    "hoi-bac-si": "Hỏi bác sĩ",
    "nhan-thuoc-hieu-thuoc": "Hiệu thuốc",
    "giay-kham-nhap-vien-thanh-toan": "Giấy khám / Nhập viện",
    "suc-khoe-tinh-than": "Sức khỏe tinh thần",
    "mrt-easycard": "MRT & EasyCard",
    "xe-buyt": "Xe buýt",
    "youbike-xe-may": "YouBike / Xe máy",
    "tau-tra-hsr": "Tàu TRA / HSR",
    "taxi-uber": "Taxi / Gọi xe",
    "hoi-duong": "Hỏi đường",
    "di-nham-quen-do": "Đi nhầm / Quên đồ",
    "san-bay-nhap-canh": "Sân bay / Nhập cảnh",
    "goi-mon-menu": "Gọi món / Menu",
    "yeu-cau-duong-da-cay": "Đường / Đá / Cay",
    "an-chay-di-ung-ton-giao": "Ăn chay / Dị ứng",
    "nguyen-lieu-dac-san": "Nguyên liệu / Đặc sản",
    "tinh-tien-mang-ve": "Tính tiền / Mang về",
    "giao-do-an": "Giao đồ ăn",
    "phan-nan-mon-an": "Phàn nàn món ăn",
    "nau-an-cho-nguyen-lieu-viet": "Nấu ăn / Đi chợ",
    "nhan-viec-phong-van": "Phỏng vấn / Nhận việc",
    "hop-dong-noi-quy": "Hợp đồng / Nội quy",
    "xin-nghi-phep-nghi-om": "Xin nghỉ phép / Ốm",
    "bang-luong-khau-tru-ung-luong": "Bảng lương / Khấu trừ",
    "tang-ca-doi-ca": "Tăng ca / Đổi ca",
    "tu-choi-viec-khac-hop-dong": "Việc khác hợp đồng",
    "tai-nan-lao-dong-bao-ho": "Tai nạn / Bảo hộ",
    "giao-tiep-quan-ly-dong-nghiep": "Quản lý / Đồng nghiệp",
    "doi-chu-chuyen-viec-1955": "Đổi chủ / 1955",
    "nha-may-cong-truong-ho-ly": "Xưởng / Hộ lý",
    "tim-nha-xem-nha": "Tìm nhà / Xem nhà",
    "gia-thue-coc-dien-nuoc": "Giá thuê / Điện nước",
    "hop-dong-thue-tra-nha": "Hợp đồng / Trả cọc",
    "bao-hu-hong": "Báo hư hỏng",
    "quen-chia-khoa": "Quên chìa khóa",
    "hang-xom-rac-phan-loai": "Hàng xóm / Đổ rác",
    "goi-hang-quan-ly-thang-may": "Gói hàng / Quản lý",
    "chuyen-nha": "Chuyển nhà",
    "thu-tuc-truong-hoc": "Thủ tục trường",
    "lop-hoc-giang-vien": "Lớp học / Giảng viên",
    "thu-vien-tu-hoc": "Thư viện / Tự học",
    "ky-tuc-xa-ban-cung-phong": "Ký túc xá / Bạn phòng",
    "doi-song-uu-dai-sv": "Đời sống / Ưu đãi SV",
    "thu-ngan-thanh-toan": "Thu ngân / Thanh toán",
    "lay-gui-hang-online": "Lấy & gửi hàng",
    "in-an-photo": "In ấn / Photo",
    "nap-the-hoa-don-dich-vu": "Nạp thẻ / Hóa đơn",
    "do-an-nhanh-ca-phe": "Đồ ăn / Cà phê",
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
    view: "home", // "home" | "category" | "detail" | "emergency" | "search"
    activeCategory: null,
    activeSub: "all",
    activePhraseId: null,
    selectedSlots: {},
    searchQuery: "",
    reviewMode: new URLSearchParams(window.location.search).get("review") === "1",
    settings: loadSettings(),
    reviews: loadReviews(),
    currentShowData: null,
    currentDetailResolved: null,
    weather: null,
    weatherLoading: false,
    recipes: [],
    activeRecipeSlug: null,
    recipeCategory: "all",
    recipeRiceCookerOnly: false,
    recipeSearch: "",
    feedbackContext: null,
    activeModal: null, // null | "show" | "weather" | "weather-location" | "settings"
    historyDepth: 0,
    previousView: "home",
  };

  function buildHistoryState(depth) {
    return {
      alodai: true,
      depth: typeof depth === "number" ? depth : state.historyDepth,
      view: state.view,
      activeCategory: state.activeCategory,
      activeSub: state.activeSub,
      activePhraseId: state.activePhraseId,
      searchQuery: state.searchQuery,
      previousView: state.previousView,
      activeRecipeSlug: state.activeRecipeSlug,
      recipeCategory: state.recipeCategory,
      recipeRiceCookerOnly: state.recipeRiceCookerOnly,
      recipeSearch: state.recipeSearch,
      feedbackContext: state.feedbackContext,
      modal: state.activeModal,
    };
  }

  function currentKeepUrl() {
    return window.location.pathname + window.location.search;
  }

  function replaceHistoryState() {
    try {
      window.history.replaceState(buildHistoryState(state.historyDepth), "", currentKeepUrl());
    } catch {}
  }

  function pushHistoryState() {
    state.historyDepth += 1;
    try {
      window.history.pushState(buildHistoryState(state.historyDepth), "", currentKeepUrl());
    } catch {}
  }

  function closeAllModalsDOM() {
    ["show-modal", "weather-modal", "weather-location-modal", "settings-modal", "note-editor-modal", "note-viewer-modal", "note-templates-modal"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.classList.add("hidden");
    });
    if ("speechSynthesis" in window) {
      try { window.speechSynthesis.cancel(); } catch {}
    }
  }

  function syncModalsDOM() {
    const map = {
      show: "show-modal",
      weather: "weather-modal",
      "weather-location": "weather-location-modal",
      settings: "settings-modal",
      "note-editor": "note-editor-modal",
      "note-viewer": "note-viewer-modal",
      "note-templates": "note-templates-modal",
    };
    Object.entries(map).forEach(([name, id]) => {
      const el = document.getElementById(id);
      if (!el) return;
      const shouldShow = state.activeModal === name;
      const wasVisible = !el.classList.contains("hidden");
      el.classList.toggle("hidden", !shouldShow);
      if (name === "show" && wasVisible && !shouldShow && "speechSynthesis" in window) {
        try { window.speechSynthesis.cancel(); } catch {}
      }
    });
  }

  function openModalState(name) {
    if (state.activeModal !== name) {
      state.activeModal = name;
      pushHistoryState();
    }
    syncModalsDOM();
  }

  function replaceModalState(name) {
    if (!state.activeModal) {
      openModalState(name);
      return;
    }
    state.activeModal = name;
    replaceHistoryState();
    syncModalsDOM();
  }

  function navigateTo(patch, opts) {
    const fromPopState = Boolean(opts && opts.fromPopState);
    if (patch && patch.view === "detail" && state.view !== "detail") {
      state.previousView = state.view;
    }
    if (patch) Object.assign(state, patch);
    state.activeModal = null;
    closeAllModalsDOM();
    if (!fromPopState) {
      pushHistoryState();
    }
    render();
  }

  function canGoBack() {
    return Boolean(state.activeModal) || state.view !== "home";
  }

  function goBack() {
    if (state.historyDepth > 0) {
      window.history.back();
      return;
    }
    if (state.activeModal) {
      state.activeModal = null;
      syncModalsDOM();
      return;
    }
    if (state.view === "detail") {
      const target = state.previousView === "search" ? "search" : state.activeCategory ? "category" : "home";
      state.view = target;
      render();
      return;
    }
    if (state.view === "recipe-detail") {
      state.view = "recipes";
      render();
      return;
    }
    if (state.view !== "home") {
      state.view = "home";
      render();
    }
  }

  function handlePopState(event) {
    const s = event.state;
    const prevView = state.view;
    const prevCat = state.activeCategory;
    const prevSub = state.activeSub;
    const prevPhrase = state.activePhraseId;
    const prevRecipe = state.activeRecipeSlug;

    if (s && s.alodai) {
      state.historyDepth = typeof s.depth === "number" ? s.depth : Math.max(0, state.historyDepth - 1);
      state.view = s.view || "home";
      state.activeCategory = s.activeCategory || null;
      state.activeSub = s.activeSub || "all";
      state.activePhraseId = s.activePhraseId || null;
      state.searchQuery = s.searchQuery || "";
      state.previousView = s.previousView || "home";
      state.activeRecipeSlug = s.activeRecipeSlug || null;
      state.recipeCategory = s.recipeCategory || "all";
      state.recipeRiceCookerOnly = Boolean(s.recipeRiceCookerOnly);
      state.recipeSearch = s.recipeSearch || "";
      state.feedbackContext = s.feedbackContext || null;
      state.activeModal = s.modal || null;
      // Never resurrect a stale/cleared Note Viewer sheet on popstate
      if (state.activeModal === "note-viewer") {
        const vb = document.getElementById("note-viewer-body");
        if (!vb || !vb.innerHTML.trim()) {
          state.activeModal = null;
          replaceHistoryState();
        }
      }
    } else {
      state.historyDepth = Math.max(0, state.historyDepth - 1);
      if (state.activeModal) {
        state.activeModal = null;
      } else if (state.view === "recipe-detail") {
        state.view = "recipes";
      } else if (state.view === "detail") {
        state.view = state.previousView === "search" ? "search" : state.activeCategory ? "category" : "home";
      } else {
        state.view = "home";
      }
    }

    syncModalsDOM();

    const viewChanged =
      prevView !== state.view ||
      prevCat !== state.activeCategory ||
      prevSub !== state.activeSub ||
      prevPhrase !== state.activePhraseId ||
      prevRecipe !== state.activeRecipeSlug;
    if (viewChanged) {
      if (state.view === "detail" && state.activePhraseId) {
        const phrase = state.phrases.find((p) => p.id === state.activePhraseId);
        if (phrase && (!state.selectedSlots || !Object.keys(state.selectedSlots).length)) {
          state.selectedSlots = initDefaultSlots(phrase);
        }
      }
      render();
    }
  }

  function isIOSStandalone() {
    const ua = navigator.userAgent || "";
    const isIOS = /iPhone|iPad|iPod/i.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    const isStandalone =
      window.navigator.standalone === true ||
      (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches);
    return Boolean(isIOS && isStandalone);
  }

  function isInsideHorizontalScrollerOrInput(target) {
    if (!target || typeof target.closest !== "function") return false;
    if (target.closest("input, textarea, select, [contenteditable], .chip-row")) return true;
    let el = target;
    while (el && el !== document.body && el !== document.documentElement) {
      try {
        const style = window.getComputedStyle(el);
        const ox = style && style.overflowX;
        if ((ox === "auto" || ox === "scroll") && el.scrollWidth > el.clientWidth + 2) {
          return true;
        }
      } catch {}
      el = el.parentElement;
    }
    return false;
  }

  function setupIOSStandaloneEdgeSwipe() {
    if (!isIOSStandalone()) return;
    const indicator = document.getElementById("edge-back-indicator");
    let tracking = false;
    let locked = false;
    let startX = 0;
    let startY = 0;
    let lastDx = 0;
    let lastDy = 0;

    const resetIndicator = () => {
      if (!indicator) return;
      indicator.classList.remove("dragging", "ready");
      indicator.style.transform = "translate(-52px, -50%)";
    };

    document.addEventListener(
      "touchstart",
      (e) => {
        if (!canGoBack()) return;
        if (!e.touches || e.touches.length !== 1) return;
        const t = e.touches[0];
        if (t.clientX > 28) return;
        if (isInsideHorizontalScrollerOrInput(e.target)) return;
        tracking = true;
        locked = false;
        startX = t.clientX;
        startY = t.clientY;
        lastDx = 0;
        lastDy = 0;
      },
      { passive: true }
    );

    document.addEventListener(
      "touchmove",
      (e) => {
        if (!tracking || !e.touches || e.touches.length !== 1) return;
        const t = e.touches[0];
        const dx = t.clientX - startX;
        const dy = t.clientY - startY;
        lastDx = dx;
        lastDy = dy;

        if (!locked) {
          if (Math.abs(dx) < 10 && Math.abs(dy) < 10) return;
          if (dx > 0 && dx > Math.abs(dy) * 1.5) {
            locked = true;
          } else {
            tracking = false;
            resetIndicator();
            return;
          }
        }

        if (indicator) {
          const offset = Math.min(Math.max(dx * 0.65 - 40, -40), 16);
          indicator.classList.add("dragging");
          indicator.classList.toggle("ready", dx >= 65);
          indicator.style.transform = `translate(${offset}px, -50%)`;
        }
      },
      { passive: true }
    );

    document.addEventListener(
      "touchend",
      () => {
        const shouldBack = tracking && locked && lastDx >= 65 && lastDx > Math.abs(lastDy) * 1.5;
        tracking = false;
        locked = false;
        resetIndicator();
        if (shouldBack && canGoBack()) {
          goBack();
        }
      },
      { passive: true }
    );

    document.addEventListener(
      "touchcancel",
      () => {
        tracking = false;
        locked = false;
        resetIndicator();
      },
      { passive: true }
    );
  }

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
    if (kind === "pinyin") return text.replace(/\byāo\b/g, "yī").replace(/\bYāo\b/g, "Yī");
    if (kind === "viread") return text.replace(/\biao\b/g, "i");
    return text;
  }

  function resolvePhraseView(phrase, slotSelection) {
    if (!phrase.slots || phrase.slots.length === 0 || !phrase.slotVariants || phrase.slotVariants.length === 0) {
      return {
        vi: phrase.vi,
        zh: phrase.zh,
        pinyin: applyNumberOneReading(phrase.pinyinSpoken || phrase.pinyin, "pinyin"),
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

  const TTS_RATE = {
    zhNormal: 0.80,
    zhSlow: 0.65,
    viNormal: 0.88,
    viSlow: 0.72,
    enNormal: 0.88,
    enSlow: 0.72,
  };

  function speakZhTW(zhText, slow) {
    if (!("speechSynthesis" in window)) {
      alert("Trình duyệt này chưa hỗ trợ đọc giọng nói (speechSynthesis).");
      return;
    }
    try {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(zhText);
      utter.lang = "zh-TW";
      utter.rate = slow ? TTS_RATE.zhSlow : TTS_RATE.zhNormal;
      const voices = window.speechSynthesis.getVoices() || [];
      const normLang = (v) => String((v && v.lang) || "").toLowerCase().replace(/_/g, "-");
      const twVoice =
        voices.find((v) => normLang(v) === "zh-tw") ||
        voices.find((v) => normLang(v).startsWith("zh-hant")) ||
        voices.find((v) => normLang(v).startsWith("zh"));
      if (twVoice) utter.voice = twVoice;
      window.speechSynthesis.speak(utter);
    } catch {}
  }

  function buildReportUrl(phrase, resolved) {
    const base = String((window.ALODAI_CONFIG && window.ALODAI_CONFIG.reportFeedbackBaseUrl) || "").trim();
    if (!base) return "";
    const subject = encodeURIComponent(phrase ? `[Alo Đài] Góp ý câu ${phrase.id}` : "[Alo Đài] Góp ý câu chưa tự nhiên");
    const body = encodeURIComponent(
      phrase ? `ID: ${phrase.id}\nTiếng Việt: ${resolved.vi}\nTiếng Trung: ${resolved.zh}\nGóp ý sửa: ` : "Góp ý sửa câu: "
    );
    if (base.startsWith("mailto:")) return `${base}${subject}&body=${body}`;
    const sep = base.includes("?") ? "&" : "?";
    return phrase ? `${base}${sep}id=${encodeURIComponent(phrase.id)}` : base;
  }

  function openFeedbackModal(contextOrPhrase, resolved) {
    let ctx = null;
    if (contextOrPhrase && typeof contextOrPhrase === "object") {
      if (contextOrPhrase.contextLabel && contextOrPhrase.contextLabel !== "Góp ý chung") {
        ctx = {
          contextLabel: contextOrPhrase.contextLabel,
          originalContent: contextOrPhrase.originalContent || "",
        };
      } else if (contextOrPhrase.id && resolved) {
        const catMeta = CATEGORY_META[contextOrPhrase.category];
        const catName = catMeta ? catMeta.name : contextOrPhrase.category || "Câu giao tiếp";
        ctx = {
          contextLabel: `${catName} — ${contextOrPhrase.id}`,
          originalContent: `${resolved.vi} | ${resolved.zh}`,
        };
      }
    }
    navigateTo({ view: "feedback", feedbackContext: ctx });
  }

  function getHotlineMap() {
    const map = {};
    if (state.emergency && Array.isArray(state.emergency.hotlines)) {
      state.emergency.hotlines.forEach((h) => {
        if (h.number && h.number.value) map[h.number.value] = h;
      });
    }
    return map;
  }

  // List Card: Vietnamese BIGGEST, Hanzi medium deep-taro below, pinyin/viRead hidden, 2 quick buttons right on card!
  function renderPhraseCard(phrase) {
    const res = resolvePhraseView(phrase, initDefaultSlots(phrase));
    const dot = phrase.reviewed === false ? `<span class="unreviewed-dot" title="Đang chờ người Đài duyệt"></span>` : "";
    const metaTag =
      phrase.sub === "suc-khoe-tinh-than"
        ? `<span class="chip-badge chip-badge-red">119 / 1925</span>`
        : phrase.slots && phrase.slots.length
        ? `<span class="chip-badge chip-badge-matcha">Chọn từ ghép</span>`
        : `<span></span>`;

    return `
      <div class="phrase-card">
        <button class="phrase-card-body" data-open-phrase="${escapeHtml(phrase.id)}">
          <div class="phrase-card-vi-row">
            ${dot}
            <div class="phrase-card-vi">${escapeHtml(res.vi)}</div>
          </div>
          <div class="phrase-card-zh" lang="zh-Hant-TW">${escapeHtml(res.zh)}</div>
        </button>
        <div class="phrase-card-actions">
          ${metaTag}
          <div class="phrase-card-btns">
            <button class="btn-pill btn-sm btn-primary" data-quick-show="${escapeHtml(phrase.id)}">Đưa xem</button>
            <button class="icon-btn-pill btn-sm btn-soft" data-quick-speak="${escapeHtml(phrase.id)}" aria-label="Nghe câu này">${icon("volume-2", "ic-sm")}</button>
          </div>
        </div>
      </div>
    `;
  }

  function renderCompactRouteCard(route, hotlineMap) {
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
      <div class="route-card">
        <div class="route-card-top">
          <div class="route-title">${escapeHtml(route.labelVi)}</div>
          <a class="route-call-pill" href="tel:${escapeHtml(route.hotline)}" aria-label="Gọi ${escapeHtml(route.hotline)}">
            ${icon("phone", "ic-sm")} ${escapeHtml(route.hotline)}
          </a>
        </div>
        <details class="route-details">
          <summary>Chi tiết ${icon("chevron-down", "ic-sm")}</summary>
          <div class="route-details-body">
            <div>${escapeHtml(route.whenToUseVi)}</div>
            ${metaParts.length ? `<div style="margin-top:4px;font-weight:800;color:var(--taro-deep)">${metaParts.join(" • ")}</div>` : ""}
          </div>
        </details>
      </div>
    `;
  }

  function getWeatherLocation() {
    if (window.ALODAI_WEATHER_LOCATIONS && window.ALODAI_WEATHER_LOCATIONS.getSavedLocation) {
      return window.ALODAI_WEATHER_LOCATIONS.getSavedLocation();
    }
    return { name: "Đài Bắc · NTNU", lat: 25.0261, lon: 121.5275 };
  }

  function renderWeatherLocButtonHtml(locName) {
    return `
      <button type="button" id="btn-change-weather-loc" class="weather-loc-btn" aria-label="Đổi địa điểm thời tiết">
        ${icon("map-pin", "ic-xs")}
        <span class="weather-card-loc">${escapeHtml(locName)}</span>
        ${icon("chevron-down", "ic-xs")}
      </button>
    `;
  }

  function renderWeatherCardHtml() {
    const w = state.weather;
    const api = window.ALODAI_WEATHER;
    if (!api) return "";
    const loc = getWeatherLocation();

    if (!w) {
      return `
        <div class="weather-card" id="btn-open-weather" role="button" tabindex="0" aria-label="Xem dự báo thời tiết 7 ngày tại ${escapeHtml(loc.name)}">
          <div class="weather-card-top">
            ${renderWeatherLocButtonHtml(loc.name)}
            <span class="weather-card-7d">7 ngày</span>
          </div>
          <div class="weather-offline-row">
            <span>Đang cập nhật thời tiết...</span>
          </div>
        </div>
      `;
    }

    if (!w.ok) {
      return `
        <div class="weather-card" id="btn-open-weather" role="button" tabindex="0" aria-label="Thử tải lại thời tiết tại ${escapeHtml(loc.name)}">
          <div class="weather-card-top">
            ${renderWeatherLocButtonHtml(loc.name)}
            <span class="weather-card-7d">Thử lại</span>
          </div>
          <div class="weather-offline-row">
            <span>Cần mạng để xem thời tiết</span>
          </div>
        </div>
      `;
    }

    const cur = w.current;
    const staleHtml = w.stale
      ? `<div class="weather-stale-note">Ngoại tuyến · Cập nhật lúc ${escapeHtml(w.updatedTime)}</div>`
      : "";
    return `
      <div class="weather-card" id="btn-open-weather" role="button" tabindex="0" aria-label="Xem dự báo thời tiết 7 ngày tại ${escapeHtml(loc.name)}">
        <div class="weather-card-top">
          ${renderWeatherLocButtonHtml(loc.name)}
          <span class="weather-card-7d">7 ngày</span>
        </div>
        <div class="weather-card-main">
          <div class="weather-card-left">
            ${cur.svg}
            <div>
              <div class="weather-temp-now">${cur.temp}°C</div>
              <div class="weather-temp-range">${cur.minTemp}° – ${cur.maxTemp}° · ${escapeHtml(cur.label)}</div>
            </div>
          </div>
          <div class="weather-card-right">
            <span class="weather-rain-pill">${api.DROPLET_ICON} ${cur.precipProb}% mưa</span>
            <span class="weather-advice">${escapeHtml(cur.advice)}</span>
          </div>
        </div>
        ${staleHtml}
      </div>
    `;
  }

  function updateWeatherCardInPlace() {
    const slot = document.getElementById("home-weather-slot");
    if (!slot) return;
    slot.innerHTML = renderWeatherCardHtml();
    const locBtn = document.getElementById("btn-change-weather-loc");
    if (locBtn) {
      locBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        openWeatherLocationModal();
      });
    }
    const card = document.getElementById("btn-open-weather");
    if (card) {
      const openForecast = () => {
        if (state.weather && !state.weather.ok) {
          refreshWeather(true);
        }
        openWeatherModal();
      };
      card.addEventListener("click", openForecast);
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openForecast();
        }
      });
    }
  }

  function renderWeatherModalBody() {
    const titleEl = document.getElementById("weather-modal-title");
    const metaEl = document.getElementById("weather-modal-meta");
    const bodyEl = document.getElementById("weather-modal-body");
    const api = window.ALODAI_WEATHER;
    if (!metaEl || !bodyEl || !api) return;

    const loc = getWeatherLocation();
    if (titleEl) {
      titleEl.textContent = `Thời tiết ${loc.name}`;
    }

    const w = state.weather;
    if (state.weatherLoading && (!w || !w.ok)) {
      metaEl.textContent = `${loc.name} · Đang tải...`;
      bodyEl.innerHTML = `<div class="weather-offline-row">Đang tải dự báo 7 ngày...</div>`;
      return;
    }
    if (!w || !w.ok) {
      metaEl.textContent = `${loc.name} · Không có kết nối mạng`;
      bodyEl.innerHTML = `
        <div class="weather-offline-row">
          <span>Cần mạng để xem thời tiết. Khi có mạng, chạm nút làm mới ở góc trên.</span>
        </div>
      `;
      return;
    }

    metaEl.textContent = w.stale
      ? `Ngoại tuyến · Cập nhật lúc ${w.updatedTime}`
      : `Cập nhật lúc ${w.updatedTime}`;

    bodyEl.innerHTML = w.days
      .map(
        (day, idx) => `
        <div class="weather-day-row ${idx === 0 ? "is-today" : ""}">
          <div>
            <div class="weather-day-name">${escapeHtml(day.dayTitle)}</div>
            <div class="weather-day-date">${escapeHtml(day.dateLabel)}</div>
          </div>
          <div>${day.svg}</div>
          <div class="weather-day-desc">${escapeHtml(day.label)}</div>
          <div class="weather-day-rain">${api.DROPLET_ICON} ${day.precipProb}%</div>
          <div class="weather-day-temps"><span class="weather-day-min">${day.minTemp}°</span> / ${day.maxTemp}°</div>
        </div>
      `
      )
      .join("");
  }

  let weatherLocDebounceTimer = null;
  let weatherLocAbortCtrl = null;
  let weatherLocRenderedList = [];

  function renderWeatherLocationResults(query, remoteResults) {
    const locApi = window.ALODAI_WEATHER_LOCATIONS;
    const listEl = document.getElementById("weather-loc-results");
    const clearBtn = document.getElementById("btn-weather-loc-clear");
    if (!locApi || !listEl) return;

    if (clearBtn) clearBtn.classList.toggle("hidden", !String(query || "").length);
    const activeLoc = getWeatherLocation();
    const presets = locApi.searchPresetLocations(query);
    const merged = locApi.dedupeLocations(presets, remoteResults || []);
    weatherLocRenderedList = merged;

    if (!merged.length) {
      listEl.innerHTML = `<div class="weather-offline-row">Không tìm thấy địa điểm phù hợp. Thử gõ tên thành phố (vd: Đài Trung, Taichung, NTNU)...</div>`;
      return;
    }

    listEl.innerHTML = merged
      .map((item, idx) => {
        const isActive =
          item.name === activeLoc.name ||
          (locApi.isSameCoord && locApi.isSameCoord(item, activeLoc));
        return `
          <button type="button" class="weather-loc-item ${isActive ? "is-active" : ""}" data-loc-idx="${idx}">
            <div class="weather-loc-item-main">
              <div class="weather-loc-item-name">${escapeHtml(item.name)}</div>
              ${item.sub ? `<div class="weather-loc-item-sub">${escapeHtml(item.sub)}</div>` : ""}
            </div>
            ${isActive ? `<span class="weather-loc-active-badge">${icon("check", "ic-xs")} Đang chọn</span>` : ""}
          </button>
        `;
      })
      .join("");

    listEl.querySelectorAll("[data-loc-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-loc-idx"));
        const picked = weatherLocRenderedList[idx];
        if (picked) selectWeatherLocation(picked);
      });
    });
  }

  function renderWeatherLocationQuickChips() {
    const locApi = window.ALODAI_WEATHER_LOCATIONS;
    const quickEl = document.getElementById("weather-loc-quick");
    if (!locApi || !quickEl) return;
    const activeLoc = getWeatherLocation();
    const quicks = locApi.getQuickLocations();
    quickEl.innerHTML = quicks
      .map((loc, idx) => {
        const isActive = loc.name === activeLoc.name;
        return `<button type="button" class="filter-chip ${isActive ? "active" : ""}" data-quick-loc-idx="${idx}">${escapeHtml(loc.name)}</button>`;
      })
      .join("");
    quickEl.querySelectorAll("[data-quick-loc-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-quick-loc-idx"));
        if (quicks[idx]) selectWeatherLocation(quicks[idx]);
      });
    });
  }

  function handleWeatherLocationInput(rawQuery) {
    const locApi = window.ALODAI_WEATHER_LOCATIONS;
    const remoteStatusEl = document.getElementById("weather-loc-remote-status");
    if (!locApi) return;

    if (weatherLocDebounceTimer) {
      clearTimeout(weatherLocDebounceTimer);
      weatherLocDebounceTimer = null;
    }
    if (weatherLocAbortCtrl) {
      try { weatherLocAbortCtrl.abort(); } catch {}
      weatherLocAbortCtrl = null;
    }

    // Layer 1: instant local preset filter
    renderWeatherLocationResults(rawQuery, []);

    const q = String(rawQuery || "").trim();
    if (q.length < 2 || !navigator.onLine) {
      if (remoteStatusEl) remoteStatusEl.classList.add("hidden");
      return;
    }

    // Layer 2: debounced Open-Meteo Geocoding API
    if (remoteStatusEl) {
      remoteStatusEl.textContent = "Đang tìm thêm địa điểm trực tuyến...";
      remoteStatusEl.classList.remove("hidden");
    }
    weatherLocDebounceTimer = setTimeout(async () => {
      weatherLocAbortCtrl = typeof AbortController !== "undefined" ? new AbortController() : null;
      const remotes = await locApi.searchRemoteLocations(q, weatherLocAbortCtrl ? weatherLocAbortCtrl.signal : undefined);
      const inputEl = document.getElementById("weather-loc-search");
      if (!inputEl || inputEl.value.trim() !== q) return;
      if (remoteStatusEl) remoteStatusEl.classList.add("hidden");
      renderWeatherLocationResults(inputEl.value, remotes);
    }, 350);
  }

  function selectWeatherLocation(loc) {
    const locApi = window.ALODAI_WEATHER_LOCATIONS;
    const weatherApi = window.ALODAI_WEATHER;
    if (!locApi) return;
    locApi.saveLocation(loc);
    if (weatherApi && weatherApi.clearCache) {
      weatherApi.clearCache();
    }
    state.weather = null;
    updateWeatherCardInPlace();
    renderWeatherModalBody();
    goBack();
    refreshWeather(true);
  }

  function openWeatherLocationModal() {
    const modal = document.getElementById("weather-location-modal");
    const inputEl = document.getElementById("weather-loc-search");
    const gpsStatusEl = document.getElementById("weather-loc-gps-status");
    const remoteStatusEl = document.getElementById("weather-loc-remote-status");
    if (!modal) return;
    if (inputEl) inputEl.value = "";
    if (gpsStatusEl) gpsStatusEl.classList.add("hidden");
    if (remoteStatusEl) remoteStatusEl.classList.add("hidden");
    renderWeatherLocationQuickChips();
    renderWeatherLocationResults("", []);
    openModalState("weather-location");
  }

  function openWeatherModal() {
    const modal = document.getElementById("weather-modal");
    if (!modal) return;
    renderWeatherModalBody();
    openModalState("weather");
  }

  async function refreshWeather(forceRefresh) {
    if (!window.ALODAI_WEATHER) return;
    state.weatherLoading = true;
    renderWeatherModalBody();
    try {
      state.weather = await window.ALODAI_WEATHER.loadWeather(Boolean(forceRefresh), getWeatherLocation());
    } catch {
      if (!state.weather) state.weather = { ok: false, offline: true, location: getWeatherLocation() };
    } finally {
      state.weatherLoading = false;
      updateWeatherCardInPlace();
      renderWeatherModalBody();
    }
  }

  function renderHome() {
    const main = document.getElementById("main-view");
    const counts = {};
    state.phrases.forEach((p) => {
      counts[p.category] = (counts[p.category] || 0) + 1;
    });

    // Only keep quick situations whose phrase ID exists in phrases.json
    const byId = {};
    state.phrases.forEach((p) => {
      byId[p.id] = p;
    });
    const validQuick = QUICK_SITUATIONS.filter((q) => byId[q.id]);

    // Active categories for the 2-column grid (Khẩn cấp first, next to Y tế / Khám bệnh)
    const activeCats = Object.entries(CATEGORY_META).filter(
      ([slug]) => (counts[slug] || 0) > 0
    );
    const upcomingNames = UPCOMING_CANDIDATES.filter((c) => !(counts[c.slug] > 0)).map((c) => c.name);

    main.innerHTML = `
      <div class="search-wrap">
        <span class="search-icon">${icon("search", "ic-sm")}</span>
        <input id="home-search-input" class="search-input" type="search" placeholder="Tìm câu cần nói..." value="${escapeHtml(state.searchQuery)}">
      </div>

      <div id="home-weather-slot"></div>
      <div id="home-notes-slot"></div>

      <div class="section-label">Tình huống hay gặp</div>
      <div class="quick-chips">
        ${validQuick
          .map((q) => `<button class="quick-chip" data-open-phrase="${escapeHtml(q.id)}">${escapeHtml(q.label)}</button>`)
          .join("")}
      </div>

      <div class="section-label">Chủ đề</div>
      <div class="cat-grid">
        ${activeCats
          .map(
            ([slug, meta]) => `
            <button class="cat-card ${meta.cardCls || ""}" data-open-cat="${slug}">
              <span class="cat-circle ${meta.circle}">${icon(meta.icon)}</span>
              <div class="cat-text">
                <div class="cat-name">${escapeHtml(meta.name)}</div>
                <div class="cat-count">${counts[slug]} câu</div>
              </div>
            </button>`
          )
          .join("")}
      </div>

      ${upcomingNames.length ? `<p class="upcoming-line">Sắp có: ${upcomingNames.join(", ")}.</p>` : ""}
    `;

    document.getElementById("home-search-input").addEventListener("focus", () => {
      if (state.view !== "search") navigateTo({ view: "search" });
    });
    document.getElementById("home-search-input").addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      if (state.view !== "search") navigateTo({ view: "search" });
    });
    updateWeatherCardInPlace();
    if (window.ALODAI_NOTES) {
      window.ALODAI_NOTES.renderHomeSummaryInto(document.getElementById("home-notes-slot"), {
        onOpenNotes: () => navigateTo({ view: "notes" }),
        onOpenNotesCreate: () => {
          navigateTo({ view: "notes" });
          if (window.ALODAI_NOTES) window.ALODAI_NOTES.openNoteEditor(null);
        },
      });
    }
    bindCommonEvents(main);
  }

  function updateSearchResults() {
    const resultsEl = document.getElementById("search-results");
    const clr = document.getElementById("btn-clear-search");
    if (!resultsEl) return;

    const raw = state.searchQuery || "";
    const q = raw.trim();
    const nq = stripAccents(q);
    const hits = q
      ? state.phrases.filter((p) => {
          const hay = stripAccents([p.vi, p.zh, p.pinyin, p.viRead, ...(p.tags || [])].join(" "));
          return hay.includes(nq);
        })
      : state.phrases.slice(0, 12);

    if (clr) clr.classList.toggle("hidden", raw.length === 0);

    resultsEl.innerHTML = `
      <div class="section-label">${q ? `Tìm thấy ${hits.length} câu` : "Gợi ý câu phổ biến"}</div>

      ${
        hits.length
          ? `<div class="phrase-list">${hits.map(renderPhraseCard).join("")}</div>`
          : `<div class="empty-state">
              ${MASCOT_SVG}
              <div><strong>Chưa có kết quả cho "${escapeHtml(q)}"</strong></div>
              <div class="greeting-sub">Thử từ ngắn hơn như: đau bụng, sốt, mất ví, 119...</div>
            </div>`
      }
    `;
    bindCommonEvents(resultsEl);
  }

  function renderSearch() {
    const main = document.getElementById("main-view");
    const raw = state.searchQuery || "";

    main.innerHTML = `
      <div class="search-wrap">
        <span class="search-icon">${icon("search", "ic-sm")}</span>
        <input id="search-input" class="search-input" type="search" placeholder="Tìm câu cần nói..." autocomplete="off">
        <button id="btn-clear-search" type="button" class="search-clear ${raw.length ? "" : "hidden"}" aria-label="Xóa">${icon("x", "ic-sm")}</button>
      </div>
      <div id="search-results"></div>
    `;

    const input = document.getElementById("search-input");
    input.value = raw;
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
    input.addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      updateSearchResults();
    });

    const clr = document.getElementById("btn-clear-search");
    if (clr) {
      clr.addEventListener("click", () => {
        state.searchQuery = "";
        input.value = "";
        updateSearchResults();
        input.focus();
      });
    }

    updateSearchResults();
  }

  function renderEmergencyHub() {
    const main = document.getElementById("main-view");
    const hotlineMap = getHotlineMap();
    // Exclude 112 from compact routing cards unless explicitly confirmed; focus on clear verified situations
    const routes = ((state.routing && state.routing.routes) || []).filter((r) => r.hotline !== "112");
    const emgPhrases = state.phrases.filter((p) => p.category === "khan-cap");

    main.innerHTML = `
      <div class="emergency-hero-grid">
        <a class="btn-call-huge" href="tel:119" aria-label="Gọi 119 cấp cứu và cứu hỏa">
          <span class="btn-call-huge-num">Gọi 119</span>
          <span class="btn-call-huge-lbl">Cấp cứu • Cứu hỏa</span>
        </a>
        <a class="btn-call-huge" href="tel:110" aria-label="Gọi 110 cảnh sát">
          <span class="btn-call-huge-num">Gọi 110</span>
          <span class="btn-call-huge-lbl">Cảnh sát</span>
        </a>
      </div>

      <button class="btn-pill btn-primary btn-full" data-open-cat="khan-cap">
        Xem ${emgPhrases.length} câu giao tiếp Khẩn cấp ${icon("chevron-right", "ic-sm")}
      </button>

      <div class="section-label">Chọn số theo tình huống</div>
      <div class="phrase-list">
        ${routes.map((r) => renderCompactRouteCard(r, hotlineMap)).join("")}
      </div>
    `;
    bindCommonEvents(main);
  }

  function renderCategory() {
    const main = document.getElementById("main-view");
    const cat = state.activeCategory;
    const meta = CATEGORY_META[cat] || { name: cat, chipActive: "active" };
    const catPhrases = state.phrases.filter((p) => p.category === cat);
    const subs = Array.from(new Set(catPhrases.map((p) => p.sub)));
    subs.sort((a, b) => (a === "suc-khoe-tinh-than" ? -1 : b === "suc-khoe-tinh-than" ? 1 : 0));

    const filtered = state.activeSub === "all" ? catPhrases : catPhrases.filter((p) => p.sub === state.activeSub);
    const hasUnreviewed = filtered.some((p) => p.reviewed === false);

    main.innerHTML = `
      <div class="section-label">${escapeHtml(meta.name)} • ${filtered.length} câu</div>

      ${
        hasUnreviewed
          ? `<div class="unreviewed-strip">
              <span class="unreviewed-strip-left"><span class="unreviewed-dot"></span> Câu có chấm vàng đang chờ người Đài duyệt</span>
              <button type="button" class="unreviewed-link" id="btn-cat-feedback">Góp ý</button>
            </div>`
          : ""
      }

      <div class="chip-row">
        <button class="filter-chip ${state.activeSub === "all" ? meta.chipActive : ""}" data-sub="all">Tất cả</button>
        ${subs
          .map(
            (s) =>
              `<button class="filter-chip ${s === "suc-khoe-tinh-than" ? "chip-urgent" : ""} ${
                state.activeSub === s ? (s === "suc-khoe-tinh-than" ? "active" : meta.chipActive) : ""
              }" data-sub="${escapeHtml(s)}">${escapeHtml(SUB_LABELS[s] || s)}</button>`
          )
          .join("")}
      </div>

      ${
        state.activeSub === "suc-khoe-tinh-than"
          ? `<div class="crisis-banner">
              <div class="crisis-banner-title">${icon("shield-alert", "ic-sm")} Nguy hiểm ngay: gọi 119</div>
              <div class="crisis-actions">
                <a class="btn-pill btn-sm btn-danger" href="tel:119">${icon("phone", "ic-sm")} Gọi 119</a>
                <a class="btn-pill btn-sm btn-primary" href="tel:1925">${icon("phone", "ic-sm")} Gọi 1925 (Tâm lý)</a>
              </div>
            </div>`
          : ""
      }

      <div class="phrase-list">
        ${filtered.map(renderPhraseCard).join("")}
      </div>
    `;

    main.querySelectorAll("[data-sub]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeSub = btn.getAttribute("data-sub");
        renderCategory();
      });
    });
    const catFb = document.getElementById("btn-cat-feedback");
    if (catFb) catFb.addEventListener("click", () => openFeedbackModal(null, null));
    bindCommonEvents(main);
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
    state.currentDetailResolved = res;
    const hotlineMap = getHotlineMap();

    const unreviewedHtml =
      phrase.reviewed === false
        ? `<div class="unreviewed-strip">
            <span class="unreviewed-strip-left"><span class="unreviewed-dot"></span> Câu này đang chờ người Đài duyệt</span>
            <button type="button" class="unreviewed-link" id="btn-detail-feedback">Báo chưa tự nhiên</button>
          </div>`
        : "";

    const crisisHtml =
      phrase.sub === "suc-khoe-tinh-than"
        ? `<div class="crisis-banner">
            <div class="crisis-banner-title">${icon("shield-alert", "ic-sm")} Nguy hiểm ngay: gọi 119</div>
            <div class="crisis-actions">
              ${(phrase.routing || ["119", "1925"])
                .filter((num) => hotlineMap[num])
                .map(
                  (num) =>
                    `<a class="btn-pill btn-sm ${num === "119" ? "btn-danger" : "btn-primary"}" href="tel:${escapeHtml(num)}">${icon("phone", "ic-sm")} Gọi ${escapeHtml(num)}</a>`
                )
                .join("")}
            </div>
          </div>`
        : "";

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

    const repliesHtml =
      phrase.replies && phrase.replies.length
        ? `<div class="chat-role-label">Người Đài có thể trả lời</div>
           ${phrase.replies
             .map(
               (r, idx) => `
               <div class="bubble-reply">
                 <div>
                   <div class="reply-zh" lang="zh-Hant-TW">${escapeHtml(r.zh)}</div>
                   <div class="reply-pinyin">${escapeHtml(applyNumberOneReading(r.pinyin, "pinyin"))}</div>
                   <div class="reply-vi">${escapeHtml(r.vi)}</div>
                 </div>
                 <button class="icon-btn-pill btn-sm btn-soft" data-speak-reply="${idx}" aria-label="Nghe câu trả lời">${icon("volume-2", "ic-sm")}</button>
               </div>`
             )
             .join("")}`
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
              : ""
          }
          <div class="review-btn-row">
            <button type="button" id="rv-btn-ok" class="review-toggle-btn ${rv.status === "ok" ? "active-ok" : ""}">Tự nhiên</button>
            <button type="button" id="rv-btn-fix" class="review-toggle-btn ${rv.status === "fix" ? "active-fix" : ""}">Cần sửa</button>
          </div>
          <select id="rv-rating" class="input-select" aria-label="Độ tự nhiên">
            <option value="">Độ tự nhiên (1–5)</option>
            ${[5, 4, 3, 2, 1].map((n) => `<option value="${n}" ${String(rv.rating) === String(n) ? "selected" : ""}>${n} / 5</option>`).join("")}
          </select>
          <input id="rv-corrected" class="input-text" type="text" placeholder="Câu tiếng Trung sửa lại..." value="${escapeHtml(rv.correctedZh || "")}">
          <input id="rv-note" class="input-text" type="text" placeholder="Ghi chú thêm..." value="${escapeHtml(rv.note || "")}">
        </section>
      `;
    }

    main.innerHTML = `
      ${unreviewedHtml}
      ${crisisHtml}
      ${slotsHtml}

      <div class="chat-thread">
        <div class="chat-role-label chat-role-right">Câu của bạn</div>
        <article class="bubble-user">
          <div class="bubble-user-vi">${escapeHtml(res.vi)}</div>
          <div class="bubble-user-zh" lang="zh-Hant-TW">${escapeHtml(res.zh)}</div>
          <div class="viread-box">
            <div class="viread-label">Cách đọc bồi (${state.settings.numberOneReading === "yi" ? "1 = yī" : "1 = yāo"})</div>
            <div class="viread-text">${escapeHtml(res.viRead)}</div>
          </div>
          <div class="pinyin-small">${escapeHtml(res.pinyin)}</div>
          ${
            res.viReadWarn && res.viReadWarn.length
              ? `<ul class="warn-list">${res.viReadWarn.slice(0, 2).map((w) => `<li>${escapeHtml(w)}</li>`).join("")}</ul>`
              : ""
          }
        </article>

        ${repliesHtml}
      </div>

      <div class="report-subtle-row">
        <button type="button" id="btn-phrase-report" class="btn-report-subtle">
          ${icon("message-square", "ic-xs")} Báo sai / Góp ý câu này
        </button>
      </div>

      ${reviewPanelHtml}
    `;

    main.querySelectorAll("[data-slot-name]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.selectedSlots[btn.getAttribute("data-slot-name")] = btn.getAttribute("data-slot-key");
        renderDetail();
      });
    });

    main.querySelectorAll("[data-speak-reply]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const rep = phrase.replies[Number(btn.getAttribute("data-speak-reply"))];
        if (rep) speakZhTW(rep.zh, false);
      });
    });

    const detailFb = document.getElementById("btn-detail-feedback");
    if (detailFb) detailFb.addEventListener("click", () => openFeedbackModal(phrase, res));
    const phraseReportBtn = document.getElementById("btn-phrase-report");
    if (phraseReportBtn) phraseReportBtn.addEventListener("click", () => openFeedbackModal(phrase, res));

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
          updateRev({ status: "fix", correctedZh: btn.getAttribute("data-pick-alt") });
          renderDetail();
        });
      });
    }
  }

  function bindCommonEvents(container) {
    container.querySelectorAll("[data-open-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        navigateTo({
          activeCategory: btn.getAttribute("data-open-cat"),
          activeSub: "all",
          view: "category",
        });
      });
    });
    container.querySelectorAll("[data-open-phrase]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pid = btn.getAttribute("data-open-phrase");
        const phrase = state.phrases.find((p) => p.id === pid);
        if (!phrase) return;
        navigateTo({
          activePhraseId: pid,
          selectedSlots: initDefaultSlots(phrase),
          view: "detail",
        });
      });
    });
    container.querySelectorAll("[data-quick-show]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const phrase = state.phrases.find((p) => p.id === btn.getAttribute("data-quick-show"));
        if (!phrase) return;
        openShowModal(resolvePhraseView(phrase, initDefaultSlots(phrase)));
      });
    });
    container.querySelectorAll("[data-quick-speak]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const phrase = state.phrases.find((p) => p.id === btn.getAttribute("data-quick-speak"));
        if (!phrase) return;
        speakZhTW(resolvePhraseView(phrase, initDefaultSlots(phrase)).zh, false);
      });
    });
  }

  function openShowModal(res) {
    state.currentShowData = res;
    const zhEl = document.getElementById("show-modal-zh");
    const isZh = res.isZh !== false;
    zhEl.textContent = res.zh;
    zhEl.setAttribute("lang", isZh ? "zh-Hant-TW" : res.lang || "vi");
    zhEl.classList.toggle("is-list", Boolean(res.isList));
    zhEl.classList.toggle("is-non-zh", !isZh);
    document.getElementById("show-modal-pinyin").textContent = res.pinyin || "";
    document.getElementById("show-modal-vi").textContent = res.vi || "";
    openModalState("show");
    if (state.settings.autoSpeak) speakLang(res.zh, res.lang || "zh-TW", false);
  }

  function closeShowModal() {
    goBack();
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
          p.id, p.vi, p.zh, rv.rating || "",
          rv.status === "fix" ? "có" : rv.status === "ok" ? "không" : "",
          rv.correctedZh || "", rv.note || "",
        ].map(csvEscape).join(",")
      );
    });
    downloadFile("alodai_review_export.csv", "\uFEFF" + lines.join("\r\n"), "text/csv;charset=utf-8;");
  }

  function exportReviewJSON() {
    downloadFile(
      "alodai_review_export.json",
      JSON.stringify({ exportedAt: new Date().toISOString(), reviewerType: "native_tw", reviews: state.reviews }, null, 2),
      "application/json;charset=utf-8;"
    );
  }

  function speakLang(text, lang, slow) {
    if (!("speechSynthesis" in window) || !text) return;
    try {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      const targetLang = lang || "zh-TW";
      u.lang = targetLang;
      const lower = targetLang.toLowerCase();
      if (lower.startsWith("vi")) {
        u.rate = slow ? TTS_RATE.viSlow : TTS_RATE.viNormal;
      } else if (lower.startsWith("en")) {
        u.rate = slow ? TTS_RATE.enSlow : TTS_RATE.enNormal;
      } else {
        u.rate = slow ? TTS_RATE.zhSlow : TTS_RATE.zhNormal;
      }
      const voices = window.speechSynthesis.getVoices ? window.speechSynthesis.getVoices() : [];
      const norm = (v) => String((v && v.lang) || "").toLowerCase().replace(/_/g, "-");
      const match =
        voices.find((v) => norm(v) === lower) ||
        voices.find((v) => norm(v).startsWith(lower.split("-")[0]));
      if (match) u.voice = match;
      window.speechSynthesis.speak(u);
    } catch {}
  }

  function syncBottomNav() {
    const activeTab =
      state.view === "emergency"
        ? "emergency"
        : state.view === "translate"
        ? "translate"
        : state.view === "feedback"
        ? "feedback"
        : state.view === "recipes" || state.view === "recipe-detail"
        ? "recipes"
        : "home";
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-tab") === activeTab);
    });
  }

  function render() {
    const backBtn = document.getElementById("btn-back");
    const stickyBar = document.getElementById("detail-sticky-bar");
    const main = document.getElementById("main-view");

    backBtn.classList.toggle("hidden", state.view === "home");
    stickyBar.classList.toggle("hidden", state.view !== "detail");
    main.classList.toggle("has-detail-bar", state.view === "detail");

    syncBottomNav();
    updateReviewProgress();
    window.scrollTo({ top: 0, behavior: "instant" });

    if (state.view === "home") renderHome();
    else if (state.view === "search") renderSearch();
    else if (state.view === "emergency") renderEmergencyHub();
    else if (state.view === "category") renderCategory();
    else if (state.view === "detail") renderDetail();
    else if (state.view === "feedback" && window.ALODAI_FEEDBACK) {
      window.ALODAI_FEEDBACK.renderFeedbackView(main, {
        context: state.feedbackContext,
        onClearContext: () => {
          state.feedbackContext = null;
          replaceHistoryState();
        },
      });
    } else if (state.view === "notes" && window.ALODAI_NOTES) {
      window.ALODAI_NOTES.renderNotesView(main, {
        onOpenEditorModal: (opts) =>
          opts && opts.replaceModal ? replaceModalState("note-editor") : openModalState("note-editor"),
        onOpenViewerModal: () => openModalState("note-viewer"),
        onOpenTemplatesModal: () => openModalState("note-templates"),
        onCloseModal: () => {
          closeAllModalsDOM();
          goBack();
        },
        onNotesChanged: () => {
          const homeSlot = document.getElementById("home-notes-slot");
          if (homeSlot && window.ALODAI_NOTES) {
            window.ALODAI_NOTES.renderHomeSummaryInto(homeSlot, {
              onOpenNotes: () => navigateTo({ view: "notes" }),
              onOpenNotesCreate: () => {
                navigateTo({ view: "notes" });
                if (window.ALODAI_NOTES) window.ALODAI_NOTES.openNoteEditor(null);
              },
            });
          }
        },
      });
    } else if (state.view === "translate" && window.ALODAI_TRANSLATE) {
      window.ALODAI_TRANSLATE.renderTranslateView(main, {
        onShowModal: (res) => openShowModal(res),
        onSpeak: (text, lang) => speakLang(text, lang, false),
        onGoHome: () => navigateTo({ view: "home" }),
        onOpenFeedback: (ctx) => openFeedbackModal(ctx),
      });
    } else if (state.view === "recipes" && window.ALODAI_RECIPES) {
      window.ALODAI_RECIPES.renderRecipesList(main, {
        recipes: state.recipes,
        state,
        onOpenRecipe: (slug) => navigateTo({ view: "recipe-detail", activeRecipeSlug: slug }),
        onFilterChange: () => render(),
      });
    } else if (state.view === "recipe-detail" && window.ALODAI_RECIPES) {
      const recipe = state.recipes.find((r) => r.slug === state.activeRecipeSlug);
      if (!recipe) {
        state.view = "recipes";
        render();
        return;
      }
      window.ALODAI_RECIPES.renderRecipeDetail(main, {
        recipe,
        onShowIngredient: (res) => openShowModal(res),
        onOpenFeedback: (ctx) => openFeedbackModal(ctx),
      });
    }
  }

  function setupGlobalControls() {
    document.getElementById("btn-home").addEventListener("click", () => {
      if (state.view !== "home" || state.activeModal) navigateTo({ view: "home" });
    });
    document.getElementById("btn-back").addEventListener("click", goBack);

    // Sticky detail action bar
    document.getElementById("btn-sticky-show").addEventListener("click", () => {
      if (state.currentDetailResolved) openShowModal(state.currentDetailResolved);
    });
    document.getElementById("btn-sticky-speak").addEventListener("click", () => {
      if (state.currentDetailResolved) speakZhTW(state.currentDetailResolved.zh, false);
    });
    document.getElementById("btn-sticky-slow").addEventListener("click", () => {
      if (state.currentDetailResolved) speakZhTW(state.currentDetailResolved.zh, true);
    });

    // Show modal
    document.getElementById("btn-show-close").addEventListener("click", closeShowModal);
    document.getElementById("btn-show-speak").addEventListener("click", () => {
      if (state.currentShowData) {
        speakLang(state.currentShowData.zh, state.currentShowData.lang || "zh-TW", false);
      }
    });
    document.getElementById("btn-show-slow").addEventListener("click", () => {
      if (state.currentShowData) {
        speakLang(state.currentShowData.zh, state.currentShowData.lang || "zh-TW", true);
      }
    });

    // Settings modal
    const settingsModal = document.getElementById("settings-modal");
    const numOneEl = document.getElementById("setting-number-one");
    const fontEl = document.getElementById("setting-font-scale");
    const autoSpeakEl = document.getElementById("setting-auto-speak");
    const toggleReviewBtn = document.getElementById("btn-toggle-review-mode");

    const openSettings = () => {
      numOneEl.value = state.settings.numberOneReading;
      fontEl.value = state.settings.fontScale;
      autoSpeakEl.checked = Boolean(state.settings.autoSpeak);
      toggleReviewBtn.textContent = state.reviewMode ? "Tắt chế độ duyệt" : "Mở chế độ duyệt (?review=1)";
      openModalState("settings");
    };

    document.getElementById("btn-settings-close").addEventListener("click", goBack);
    settingsModal.addEventListener("click", (e) => {
      if (e.target === settingsModal) goBack();
    });

    // Notes editor & templates bottom sheets
    const noteEditorModal = document.getElementById("note-editor-modal");
    if (noteEditorModal) {
      document.getElementById("btn-note-editor-close").addEventListener("click", goBack);
      noteEditorModal.addEventListener("click", (e) => {
        if (e.target === noteEditorModal) goBack();
      });
    }
    const noteViewerModal = document.getElementById("note-viewer-modal");
    if (noteViewerModal) {
      document.getElementById("btn-note-viewer-close").addEventListener("click", goBack);
      noteViewerModal.addEventListener("click", (e) => {
        if (e.target === noteViewerModal) goBack();
      });
    }
    const noteTplModal = document.getElementById("note-templates-modal");
    if (noteTplModal) {
      document.getElementById("btn-note-templates-close").addEventListener("click", goBack);
      noteTplModal.addEventListener("click", (e) => {
        if (e.target === noteTplModal) goBack();
      });
    }
    const headerSettingsBtn = document.getElementById("btn-header-settings");
    if (headerSettingsBtn) {
      headerSettingsBtn.addEventListener("click", openSettings);
    }

    // Bottom navigation tabs
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tab = btn.getAttribute("data-tab");
        if (tab === "feedback") {
          if (state.view !== "feedback" || state.feedbackContext || state.activeModal) {
            navigateTo({ view: "feedback", feedbackContext: null });
          }
          return;
        }
        if (state.view !== tab || state.activeModal) {
          navigateTo({ view: tab });
        }
      });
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
      window.history.replaceState(buildHistoryState(state.historyDepth), "", url.pathname + url.search);
      goBack();
      render();
    });

    document.getElementById("btn-export-csv").addEventListener("click", exportReviewCSV);
    document.getElementById("btn-export-json").addEventListener("click", exportReviewJSON);

    // Weather 7-day modal controls
    const weatherModal = document.getElementById("weather-modal");
    if (weatherModal) {
      document.getElementById("btn-weather-close").addEventListener("click", goBack);
      weatherModal.addEventListener("click", (e) => {
        if (e.target === weatherModal) goBack();
      });
      document.getElementById("btn-weather-refresh").addEventListener("click", () => {
        refreshWeather(true);
      });
      const changeLocBtn = document.getElementById("btn-weather-change-loc");
      if (changeLocBtn) {
        changeLocBtn.addEventListener("click", () => {
          openWeatherLocationModal();
        });
      }
    }

    // Weather Location Picker modal controls
    const weatherLocModal = document.getElementById("weather-location-modal");
    if (weatherLocModal) {
      document.getElementById("btn-weather-loc-close").addEventListener("click", goBack);
      weatherLocModal.addEventListener("click", (e) => {
        if (e.target === weatherLocModal) goBack();
      });
      const locInput = document.getElementById("weather-loc-search");
      const locClear = document.getElementById("btn-weather-loc-clear");
      if (locInput) {
        locInput.addEventListener("input", (e) => {
          handleWeatherLocationInput(e.target.value);
        });
      }
      if (locClear) {
        locClear.addEventListener("click", () => {
          if (locInput) {
            locInput.value = "";
            locInput.focus();
          }
          handleWeatherLocationInput("");
        });
      }
      const gpsBtn = document.getElementById("btn-weather-use-gps");
      const gpsStatus = document.getElementById("weather-loc-gps-status");
      if (gpsBtn) {
        gpsBtn.addEventListener("click", () => {
          if (!navigator.geolocation) {
            if (gpsStatus) {
              gpsStatus.textContent = "Thiết bị không hỗ trợ định vị GPS.";
              gpsStatus.classList.remove("hidden");
            }
            return;
          }
          if (gpsStatus) {
            gpsStatus.textContent = "Đang lấy vị trí hiện tại...";
            gpsStatus.classList.remove("hidden");
          }
          navigator.geolocation.getCurrentPosition(
            (pos) => {
              const lat = Number(pos.coords.latitude.toFixed(4));
              const lon = Number(pos.coords.longitude.toFixed(4));
              if (gpsStatus) gpsStatus.classList.add("hidden");
              selectWeatherLocation({ name: "Vị trí hiện tại", lat, lon });
            },
            () => {
              if (gpsStatus) {
                gpsStatus.textContent = "Không lấy được vị trí (đã từ chối quyền hoặc hết thời gian). Bạn có thể gõ tên thành phố bên trên.";
                gpsStatus.classList.remove("hidden");
              }
            },
            { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 }
          );
        });
      }
    }

    // Reload button for Service Worker update banner
    const reloadBtn = document.getElementById("btn-reload-app");
    if (reloadBtn) {
      reloadBtn.addEventListener("click", () => window.location.reload());
    }

    const updateOnline = () => {
      document.getElementById("offline-pill").classList.toggle("hidden", navigator.onLine);
    };
    window.addEventListener("online", updateOnline);
    window.addEventListener("offline", updateOnline);
    updateOnline();
  }

  function showUpdateBanner() {
    const banner = document.getElementById("update-banner");
    if (banner) banner.classList.remove("hidden");
  }

  function registerServiceWorker() {
    if (!("serviceWorker" in navigator)) return;
    const hadController = Boolean(navigator.serviceWorker.controller);
    let swReloading = false;
    navigator.serviceWorker
      .register("./sw.js", { scope: "./" })
      .then((reg) => {
        reg.addEventListener("updatefound", () => {
          const nw = reg.installing;
          if (!nw) return;
          nw.addEventListener("statechange", () => {
            if (nw.state === "installed" && navigator.serviceWorker.controller) {
              showUpdateBanner();
            }
          });
        });
        document.addEventListener("visibilitychange", () => {
          if (document.visibilityState === "visible") {
            reg.update().catch(() => {});
          }
        });
      })
      .catch(() => {});

    navigator.serviceWorker.addEventListener("controllerchange", () => {
      if (!hadController || swReloading) return;
      swReloading = true;
      window.location.reload();
    });
  }

  function loadAnalyticsIfProduction() {
    if (window.location.hostname !== "tuanvu219.github.io") return;
    try {
      const s = document.createElement("script");
      s.defer = true;
      s.src = "https://cloud.umami.is/script.js";
      s.setAttribute("data-website-id", "f5c42ff9-8d41-4378-bd9b-06925141d0fe");
      s.setAttribute("data-domains", "tuanvu219.github.io");
      s.onerror = () => {};
      document.head.appendChild(s);
    } catch {}
  }

  async function boot() {
    saveSettings();
    state.historyDepth = 0;
    replaceHistoryState();
    window.addEventListener("popstate", handlePopState);
    setupGlobalControls();
    setupIOSStandaloneEdgeSwipe();
    registerServiceWorker();
    loadAnalyticsIfProduction();
    try {
      const [phrasesResp, emgResp, routeResp, slotsResp, recipesResp] = await Promise.all([
        fetch("./data/phrases.json"),
        fetch("./data/emergency.json"),
        fetch("./data/emergency_routing.json"),
        fetch("./data/slots.json"),
        fetch("./data/recipes.json").catch(() => null),
      ]);
      const phrasesData = await phrasesResp.json();
      state.phrases = phrasesData.phrases || [];
      state.emergency = await emgResp.json();
      state.routing = await routeResp.json();
      const slotsData = await slotsResp.json();
      state.slots = slotsData.slots || {};
      if (recipesResp && recipesResp.ok) {
        const recipesData = await recipesResp.json();
        state.recipes = recipesData.recipes || [];
      }
      render();
      refreshWeather(false);
    } catch {
      document.getElementById("main-view").innerHTML = `
        <div class="crisis-banner">Không tải được dữ liệu cục bộ. Vui lòng mở qua máy chủ tĩnh (HTTP/HTTPS).</div>
      `;
    }
  }

  boot();
})();
