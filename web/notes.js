/* Alo Đài — Sổ tay du học sinh (100% Offline Notes & Todo, localStorage alodai_notes_v1, 0 emoji) */
(function () {
  "use strict";

  const STORAGE_KEY = "alodai_notes_v1";

  const CATEGORIES = [
    { id: "giay-to", label: "Giấy tờ", cls: "ncat-peach" },
    { id: "hoc-tap", label: "Học tập", cls: "ncat-taro" },
    { id: "doi-song", label: "Đời sống", cls: "ncat-matcha" },
    { id: "lam-them", label: "Làm thêm", cls: "ncat-sky" },
    { id: "khac", label: "Khác", cls: "ncat-butter" },
  ];

  const DHS_TEMPLATES = [
    {
      id: "tpl-arc",
      type: "todo",
      category: "giay-to",
      pinned: false,
      title: "Gia hạn thẻ cư trú ARC (trước hạn 30 ngày)",
      body: "Chuẩn bị: hộ chiếu, thẻ ARC cũ, giấy xác nhận sinh viên (在學證明), ảnh thẻ, lệ phí gia hạn.",
    },
    {
      id: "tpl-work-permit",
      type: "todo",
      category: "lam-them",
      pinned: false,
      title: "Xin / gia hạn giấy phép làm thêm (Work Permit)",
      body: "Nộp online trên cổng EZ Work Taiwan, nhớ kiểm tra thời hạn mỗi học kỳ trước khi đi làm.",
    },
    {
      id: "tpl-nhi",
      type: "todo",
      category: "doi-song",
      pinned: false,
      title: "Đóng bảo hiểm y tế NHI / tiền điện nước",
      body: "Cầm giấy báo ra 7-ELEVEN hoặc FamilyMart quét mã vạch đóng tiền đúng hạn.",
    },
    {
      id: "tpl-address",
      type: "note",
      category: "doi-song",
      pinned: true,
      title: "Địa chỉ KTX / nhà trọ (tiếng Trung)",
      body: "Ghi địa chỉ tiếng Trung + số phòng + mã bưu điện vào đây để bấm sao chép nhanh khi đặt đồ ăn hoặc gọi xe.",
    },
    {
      id: "tpl-trash",
      type: "note",
      category: "doi-song",
      pinned: false,
      title: "Lịch đổ rác khu trọ & giờ xe rác",
      body: "Nhớ mua túi rác chuyên dụng (專用垃圾袋) ở Đài Bắc/Tân Bắc và phân loại rác tái chế (資源回收).",
    },
  ];

  const ICONS = {
    notebook:
      '<path d="M2 6h4"/><path d="M2 10h4"/><path d="M2 14h4"/><path d="M2 18h4"/><rect width="16" height="20" x="4" y="2" rx="2"/><path d="M9.5 8h5"/><path d="M9.5 12H16"/><path d="M9.5 16H14"/>',
    plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
    search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    check: '<polyline points="20 6 9 17 4 12"/>',
    pin: '<line x1="12" x2="12" y1="17" y2="22"/><path d="M5 17h14v-1.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V6h1a2 2 0 0 0 0-4H8a2 2 0 0 0 0 4h1v4.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24Z"/>',
    copy: '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
    trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
    calendar: '<rect width="18" height="18" x="3" y="4" rx="2" ry="2"/><line x1="16" x2="16" y1="2" y2="6"/><line x1="8" x2="8" y1="2" y2="6"/><line x1="3" x2="21" y1="10" y2="10"/>',
    chevronDown: '<path d="m6 9 6 6 6-6"/>',
    chevronRight: '<path d="m9 18 6-6-6-6"/>',
    sparkle:
      '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>',
    sliders: '<line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="18" y2="18"/>',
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

  function stripAccents(str) {
    return String(str || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/đ/g, "d")
      .replace(/Đ/g, "D")
      .toLowerCase();
  }

  function getTodayIso() {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  function addDaysIso(days) {
    const d = new Date();
    d.setHours(12, 0, 0, 0);
    d.setDate(d.getDate() + Number(days || 0));
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  function parseIsoLocalMidnight(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || "").trim());
    if (!m) return null;
    return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), 0, 0, 0, 0);
  }

  function getDueBadge(dueDate) {
    if (!dueDate) return null;
    const target = parseIsoLocalMidnight(dueDate);
    if (!target) return null;
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 0, 0, 0, 0);
    const diffDays = Math.round((target.getTime() - today.getTime()) / 86400000);
    if (diffDays < 0) {
      return { label: `Quá hạn ${Math.abs(diffDays)} ngày`, cls: "due-overdue", urgency: 1, diffDays };
    }
    if (diffDays === 0) {
      return { label: "Hôm nay", cls: "due-today", urgency: 2, diffDays };
    }
    if (diffDays === 1) {
      return { label: "Ngày mai", cls: "due-tomorrow", urgency: 3, diffDays };
    }
    const dd = String(target.getDate()).padStart(2, "0");
    const mm = String(target.getMonth() + 1).padStart(2, "0");
    return { label: `${dd}/${mm}`, cls: "due-upcoming", urgency: 4, diffDays };
  }

  function getCategoryMeta(catId) {
    return CATEGORIES.find((c) => c.id === catId) || CATEGORIES[CATEGORIES.length - 1];
  }

  function loadNotes() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return [];
      const arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr : [];
    } catch {
      return [];
    }
  }

  function saveNotes(list) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(list || []));
    } catch {}
  }

  function makeId() {
    return `n_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
  }

  function createNote(patch) {
    const notes = loadNotes();
    const isNote = patch && patch.type === "note";
    const steps = !isNote && Array.isArray(patch && patch.steps)
      ? patch.steps
          .filter((s) => s && String(s.text || "").trim())
          .map((s) => ({
            id: s.id || `st_${Math.random().toString(36).slice(2, 8)}`,
            text: String(s.text).trim(),
            done: Boolean(s.done),
          }))
      : [];
    const item = {
      id: makeId(),
      type: isNote ? "note" : "todo",
      title: String((patch && patch.title) || "").trim(),
      body: String((patch && patch.body) || "").trim(),
      category: CATEGORIES.some((c) => c.id === (patch && patch.category)) ? patch.category : "khac",
      dueDate: !isNote && patch && patch.dueDate ? String(patch.dueDate).trim() : "",
      steps,
      pinned: Boolean(patch && patch.pinned),
      done: isNote ? false : Boolean(patch && patch.done),
      createdAt: Date.now(),
      updatedAt: Date.now(),
    };
    if (!item.title) return null;
    notes.unshift(item);
    saveNotes(notes);
    return item;
  }

  function updateNote(id, patch) {
    const notes = loadNotes();
    const idx = notes.findIndex((n) => n.id === id);
    if (idx < 0) return null;
    notes[idx] = Object.assign({}, notes[idx], patch, { updatedAt: Date.now() });
    saveNotes(notes);
    return notes[idx];
  }

  function deleteNoteById(id) {
    const notes = loadNotes();
    const idx = notes.findIndex((n) => n.id === id);
    if (idx < 0) return null;
    const removed = notes.splice(idx, 1)[0];
    saveNotes(notes);
    return { item: removed, index: idx };
  }

  function restoreDeletedNote(record) {
    if (!record || !record.item) return;
    const notes = loadNotes().filter((n) => n.id !== record.item.id);
    const pos = Math.min(Math.max(0, record.index || 0), notes.length);
    notes.splice(pos, 0, record.item);
    saveNotes(notes);
  }

  function clearCompletedTodos() {
    const notes = loadNotes().filter((n) => !(n.type === "todo" && n.done));
    saveNotes(notes);
  }

  function sortActiveNotes(items) {
    return items.slice().sort((a, b) => {
      // 1. Pinned first
      if (Boolean(a.pinned) !== Boolean(b.pinned)) return a.pinned ? -1 : 1;
      // 2. Due urgency: overdue (1) -> today (2) -> tomorrow (3) -> upcoming (4) -> no dueDate (5)
      const da = getDueBadge(a.dueDate);
      const db = getDueBadge(b.dueDate);
      const ua = da ? da.urgency : 5;
      const ub = db ? db.urgency : 5;
      if (ua !== ub) return ua - ub;
      if (da && db && da.diffDays !== db.diffDays) return da.diffDays - db.diffDays;
      // 3. Newest created first
      return (b.createdAt || 0) - (a.createdAt || 0);
    });
  }

  function getNotesSummary() {
    const all = loadNotes();
    const activeTodos = all.filter((n) => n.type === "todo" && !n.done);
    const activeNotes = all.filter((n) => n.type === "note");
    const activeAll = sortActiveNotes([...activeTodos, ...activeNotes]);
    let overdueCount = 0;
    let todayCount = 0;
    activeAll.forEach((item) => {
      const badge = getDueBadge(item.dueDate);
      if (badge && badge.urgency === 1) overdueCount += 1;
      else if (badge && badge.urgency === 2) todayCount += 1;
    });
    return {
      totalCount: all.length,
      openTodosCount: activeTodos.length,
      notesCount: activeNotes.length,
      overdueCount,
      todayCount,
      previewItems: activeAll.slice(0, 2),
    };
  }

  // ---- Home Summary Card ----
  function renderHomeSummaryInto(slot, ctx) {
    if (!slot) return;
    const sum = getNotesSummary();
    const badges = [];
    if (sum.overdueCount > 0) {
      badges.push(`<span class="notes-home-pill pill-overdue">Quá hạn ${sum.overdueCount}</span>`);
    }
    if (sum.todayCount > 0) {
      badges.push(`<span class="notes-home-pill pill-today">Hôm nay ${sum.todayCount}</span>`);
    }

    const countText =
      sum.openTodosCount > 0 || sum.notesCount > 0
        ? `${sum.openTodosCount} việc chưa xong • ${sum.notesCount} ghi chú`
        : "Sổ tay cá nhân offline";

    const previewHtml = sum.previewItems.length
      ? `<div class="notes-home-preview">
          ${sum.previewItems
            .map((item) => {
              const due = item.type === "todo" ? getDueBadge(item.dueDate) : null;
              return `
                <div class="notes-home-preview-row">
                  <span class="notes-home-dot ${item.pinned ? "is-pin" : ""}"></span>
                  <span class="notes-home-preview-title">${escapeHtml(item.title)}</span>
                  ${due ? `<span class="note-due-tag ${due.cls}">${escapeHtml(due.label)}</span>` : ""}
                </div>
              `;
            })
            .join("")}
        </div>`
      : `<div class="notes-home-empty">Ghi hạn thẻ ARC, bài tập, địa chỉ nhà...</div>`;

    slot.innerHTML = `
      <div id="btn-open-notes" class="notes-home-card" role="button" tabindex="0" aria-label="Mở Sổ tay và Ghi chú">
        <div class="notes-home-top">
          <div class="notes-home-left">
            <span class="notes-home-ic">${svgIcon("notebook", "ic-sm")}</span>
            <div>
              <div class="notes-home-title">Sổ tay & Ghi chú</div>
              <div class="notes-home-meta">
                <span id="home-notes-count">${escapeHtml(countText)}</span>
                ${badges.join("")}
              </div>
            </div>
          </div>
          <button type="button" id="btn-home-add-note" class="notes-home-add-btn" aria-label="Thêm ghi chú mới" title="Thêm mới">
            ${svgIcon("plus", "ic-sm")}
          </button>
        </div>
        ${previewHtml}
      </div>
    `;

    const card = document.getElementById("btn-open-notes");
    const addBtn = document.getElementById("btn-home-add-note");
    if (addBtn) {
      addBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        if (ctx && ctx.onOpenNotesCreate) ctx.onOpenNotesCreate();
      });
    }
    if (card) {
      const openView = () => {
        if (ctx && ctx.onOpenNotes) ctx.onOpenNotes();
      };
      card.addEventListener("click", openView);
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openView();
        }
      });
    }
  }

  // ---- View State ----
  const ui = {
    activeTab: "todo", // "todo" | "note"
    category: "all",
    search: "",
    showCompleted: false,
    editingId: null,
  };

  function formatNoteTimestamp(ts) {
    try {
      const d = new Date(ts || Date.now());
      const hh = String(d.getHours()).padStart(2, "0");
      const mm = String(d.getMinutes()).padStart(2, "0");
      const dd = String(d.getDate()).padStart(2, "0");
      const mo = String(d.getMonth() + 1).padStart(2, "0");
      return `${hh}:${mm} · ${dd}/${mo}`;
    } catch {
      return "";
    }
  }

  let undoRecord = null;
  let undoTimer = null;
  let activeCallbacks = null;

  function showUndoToast(record) {
    undoRecord = record;
    if (undoTimer) clearTimeout(undoTimer);
    const toast = document.getElementById("notes-undo-toast");
    if (!toast) return;
    toast.classList.remove("hidden");
    undoTimer = setTimeout(() => {
      toast.classList.add("hidden");
      undoRecord = null;
    }, 4000);
  }

  function hideUndoToast() {
    if (undoTimer) clearTimeout(undoTimer);
    undoTimer = null;
    const toast = document.getElementById("notes-undo-toast");
    if (toast) toast.classList.add("hidden");
  }

  function filterNotes(items) {
    const q = (ui.search || "").trim();
    const nq = stripAccents(q);
    return items.filter((item) => {
      if (item.type !== ui.activeTab) return false;
      if (ui.activeTab === "todo" && ui.category !== "all" && item.category !== ui.category) return false;
      if (!q) return true;
      const hay = stripAccents(`${item.title} ${item.body || ""} ${getCategoryMeta(item.category).label}`);
      return hay.includes(nq) || item.title.includes(q) || (item.body || "").includes(q);
    });
  }

  function renderNoteCardHtml(item) {
    const cat = getCategoryMeta(item.category);
    const isTodo = item.type === "todo";
    const due = isTodo ? getDueBadge(item.dueDate) : null;
    const isDone = isTodo && Boolean(item.done);
    const steps = isTodo && Array.isArray(item.steps) ? item.steps : [];
    const doneSteps = steps.filter((s) => s.done).length;

    if (!isTodo) {
      // Clean Notepad card: Title + 2-3 line preview (preserves line breaks) + timestamp + compact Pin & Copy
      const timeText = formatNoteTimestamp(item.updatedAt || item.createdAt);
      return `
        <article class="note-card is-notepad ${item.pinned ? "is-pinned" : ""}" data-note-id="${escapeHtml(item.id)}">
          <div class="note-card-row">
            <div class="note-card-body" data-note-view="${escapeHtml(item.id)}" role="button" tabindex="0">
              <div class="notepad-title-row">
                <div class="note-card-title">${escapeHtml(item.title)}</div>
                ${item.pinned ? `<span class="note-pin-tag">Đã ghim</span>` : ""}
              </div>
              ${item.body ? `<div class="notepad-preview">${escapeHtml(item.body)}</div>` : `<div class="notepad-preview is-empty">Chưa có nội dung...</div>`}
              <div class="notepad-footer-meta">${escapeHtml(timeText)}</div>
            </div>
            <div class="note-card-actions">
              <button type="button" class="note-act-btn ${item.pinned ? "is-active" : ""}" data-note-pin="${escapeHtml(item.id)}" aria-label="${item.pinned ? "Bỏ ghim" : "Ghim lên đầu"}" title="Ghim">
                ${svgIcon("pin", "ic-xs")}
              </button>
              <button type="button" class="note-act-btn" data-note-copy="${escapeHtml(item.id)}" aria-label="Sao chép nhanh ghi chú" title="Sao chép">
                ${svgIcon("copy", "ic-xs")}
              </button>
            </div>
          </div>
        </article>
      `;
    }

    // Distinct "Việc cần làm" card: circular tick + due tag + inline interactive checklist sub-steps
    const checklistHtml = steps.length
      ? `<div class="note-steps-list">
          ${steps
            .map(
              (st) => `
            <button type="button" class="note-step-row ${st.done ? "is-done" : ""}" data-step-toggle="${escapeHtml(item.id)}::${escapeHtml(st.id)}">
              <span class="note-step-box">${st.done ? svgIcon("check", "ic-xs") : ""}</span>
              <span class="note-step-text">${escapeHtml(st.text)}</span>
            </button>
          `
            )
            .join("")}
        </div>`
      : "";

    return `
      <article class="note-card is-todo ${isDone ? "is-done" : ""} ${item.pinned ? "is-pinned" : ""}" data-note-id="${escapeHtml(item.id)}">
        <div class="note-card-row">
          <button type="button" class="note-check-btn ${isDone ? "checked" : ""}" data-note-toggle="${escapeHtml(item.id)}" aria-label="${isDone ? "Bỏ đánh dấu hoàn thành" : "Đánh dấu hoàn thành"}">
            ${isDone ? svgIcon("check", "ic-xs") : ""}
          </button>
          <div class="note-card-body" data-note-edit="${escapeHtml(item.id)}" role="button" tabindex="0">
            <div class="note-card-title">${escapeHtml(item.title)}</div>
            ${item.body ? `<div class="note-card-excerpt">${escapeHtml(item.body)}</div>` : ""}
            <div class="note-card-tags">
              <span class="note-cat-chip ${cat.cls}">${escapeHtml(cat.label)}</span>
              ${due && !isDone ? `<span class="note-due-tag ${due.cls}">${svgIcon("calendar", "ic-xs")} ${escapeHtml(due.label)}</span>` : ""}
              ${steps.length ? `<span class="note-step-pill">${doneSteps}/${steps.length} bước</span>` : ""}
              ${item.pinned ? `<span class="note-pin-tag">Đã ghim</span>` : ""}
            </div>
          </div>
          <div class="note-card-actions">
            <button type="button" class="note-act-btn ${item.pinned ? "is-active" : ""}" data-note-pin="${escapeHtml(item.id)}" aria-label="${item.pinned ? "Bỏ ghim" : "Ghim lên đầu"}" title="Ghim">
              ${svgIcon("pin", "ic-xs")}
            </button>
            <button type="button" class="note-act-btn" data-note-copy="${escapeHtml(item.id)}" aria-label="Sao chép nhanh" title="Sao chép">
              ${svgIcon("copy", "ic-xs")}
            </button>
            <button type="button" class="note-act-btn note-act-del" data-note-delete="${escapeHtml(item.id)}" aria-label="Xóa ghi chú" title="Xóa">
              ${svgIcon("trash", "ic-xs")}
            </button>
          </div>
        </div>
        ${checklistHtml}
      </article>
    `;
  }

  function renderNotesListsInPlace() {
    const subEl = document.getElementById("notes-view-sub");
    const progressSlot = document.getElementById("notes-progress-slot");
    const activeSlot = document.getElementById("notes-active-list");
    const doneSlot = document.getElementById("notes-completed-section");
    const clrBtn = document.getElementById("btn-notes-search-clear");
    const todoOnlyWrap = document.getElementById("notes-todo-controls");
    const noteOnlyWrap = document.getElementById("notes-note-controls");
    const tplBtn = document.getElementById("btn-open-dhs-templates");
    const tabTodoCountEl = document.getElementById("tab-todo-count");
    const tabNoteCountEl = document.getElementById("tab-note-count");
    if (!activeSlot || !doneSlot) return;

    const isTodoTab = ui.activeTab === "todo";
    if (clrBtn) clrBtn.classList.toggle("hidden", !(ui.search || "").length);
    if (todoOnlyWrap) todoOnlyWrap.classList.toggle("hidden", !isTodoTab);
    if (noteOnlyWrap) noteOnlyWrap.classList.toggle("hidden", isTodoTab);
    if (tplBtn) tplBtn.classList.toggle("hidden", !isTodoTab);

    document.querySelectorAll("[data-notes-tab]").forEach((btn) => {
      const isAct = btn.getAttribute("data-notes-tab") === ui.activeTab;
      btn.classList.toggle("active", isAct);
      btn.setAttribute("aria-selected", String(isAct));
    });

    const all = loadNotes();
    const allTodos = all.filter((n) => n.type === "todo");
    const doneTodosCount = allTodos.filter((n) => n.done).length;
    const sum = getNotesSummary();

    if (tabTodoCountEl) {
      tabTodoCountEl.textContent = sum.openTodosCount > 0 ? String(sum.openTodosCount) : "";
      tabTodoCountEl.classList.toggle("hidden", sum.openTodosCount === 0);
    }
    if (tabNoteCountEl) {
      tabNoteCountEl.textContent = sum.notesCount > 0 ? String(sum.notesCount) : "";
      tabNoteCountEl.classList.toggle("hidden", sum.notesCount === 0);
    }

    if (progressSlot) {
      if (isTodoTab && allTodos.length > 0) {
        const pct = Math.round((doneTodosCount / allTodos.length) * 100);
        progressSlot.innerHTML = `
          <div class="notes-progress-box">
            <div class="notes-progress-meta">
              <span>Tiến độ việc cần làm</span>
              <strong>Đã xong ${doneTodosCount}/${allTodos.length} việc</strong>
            </div>
            <div class="notes-progress-track" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100">
              <div class="notes-progress-fill" style="width: ${pct}%"></div>
            </div>
          </div>
        `;
      } else {
        progressSlot.innerHTML = "";
      }
    }

    if (subEl) {
      const parts = [`${sum.openTodosCount} việc chưa xong`, `${sum.notesCount} ghi chú`];
      const alerts = [];
      if (sum.overdueCount > 0) alerts.push(`<span class="notes-sub-alert is-overdue">Quá hạn ${sum.overdueCount}</span>`);
      if (sum.todayCount > 0) alerts.push(`<span class="notes-sub-alert is-today">Hôm nay ${sum.todayCount}</span>`);
      subEl.innerHTML = `${escapeHtml(parts.join(" • "))}${alerts.length ? " " + alerts.join(" ") : ""}`;
    }

    const filtered = filterNotes(all);
    const activeItems = sortActiveNotes(filtered.filter((n) => !(n.type === "todo" && n.done)));
    const doneItems = isTodoTab
      ? filtered
          .filter((n) => n.type === "todo" && n.done)
          .sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0))
      : [];

    if (!activeItems.length && !doneItems.length) {
      activeSlot.innerHTML = `
        <div class="notes-empty-card">
          <img src="./icon.svg" alt="Alo Đài" width="52" height="52" class="translate-empty-logo">
          <div class="translate-empty-title">${
            ui.search || (isTodoTab && ui.category !== "all")
              ? "Không tìm thấy mục nào"
              : isTodoTab
              ? "Chưa có việc cần làm nào"
              : "Chưa có ghi chú nào"
          }</div>
          <p class="translate-empty-desc">${
            ui.search || (isTodoTab && ui.category !== "all")
              ? "Thử đổi từ khóa hoặc chọn nhóm 'Tất cả' nha."
              : isTodoTab
              ? "Thêm nhanh việc cần làm phía trên hoặc chạm 'Mẫu DHS' để tạo gợi ý chuẩn du học sinh Đài Loan."
              : "Bấm '+ Viết ghi chú mới' để lưu địa chỉ KTX, mật khẩu Wi-Fi hay thông tin cần xem lại nhanh."
          }</p>
        </div>
      `;
    } else if (!activeItems.length) {
      activeSlot.innerHTML = `<div class="notes-all-done-hint">Tuyệt vời! Bạn đã hoàn thành hết việc trong mục này.</div>`;
    } else {
      activeSlot.innerHTML = activeItems.map(renderNoteCardHtml).join("");
    }

    if (isTodoTab && doneItems.length > 0) {
      doneSlot.innerHTML = `
        <div class="notes-done-wrap">
          <div class="notes-done-head">
            <button type="button" id="btn-notes-toggle-done" class="notes-done-toggle" aria-expanded="${ui.showCompleted}">
              ${svgIcon(ui.showCompleted ? "chevronDown" : "chevronRight", "ic-sm")}
              <span>Đã hoàn thành (${doneItems.length})</span>
            </button>
            ${
              ui.showCompleted
                ? `<button type="button" id="btn-notes-clear-done" class="notes-clear-done-btn">Dọn mục đã xong</button>`
                : ""
            }
          </div>
          ${ui.showCompleted ? `<div class="notes-done-list">${doneItems.map(renderNoteCardHtml).join("")}</div>` : ""}
        </div>
      `;
    } else {
      doneSlot.innerHTML = "";
    }

    bindListInteractions(activeSlot);
    bindListInteractions(doneSlot);

    const toggleDoneBtn = document.getElementById("btn-notes-toggle-done");
    if (toggleDoneBtn) {
      toggleDoneBtn.addEventListener("click", () => {
        ui.showCompleted = !ui.showCompleted;
        renderNotesListsInPlace();
      });
    }
    const clearDoneBtn = document.getElementById("btn-notes-clear-done");
    if (clearDoneBtn) {
      clearDoneBtn.addEventListener("click", () => {
        clearCompletedTodos();
        ui.showCompleted = false;
        renderNotesListsInPlace();
      });
    }
  }

  function bindListInteractions(container) {
    if (!container) return;
    container.querySelectorAll("[data-note-toggle]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const id = btn.getAttribute("data-note-toggle");
        const cur = loadNotes().find((n) => n.id === id);
        if (!cur) return;
        updateNote(id, { done: !cur.done });
        renderNotesListsInPlace();
      });
    });

    container.querySelectorAll("[data-note-edit]").forEach((el) => {
      el.addEventListener("click", () => {
        const id = el.getAttribute("data-note-edit");
        openNoteEditor(id);
      });
    });

    container.querySelectorAll("[data-note-view]").forEach((el) => {
      el.addEventListener("click", () => {
        const id = el.getAttribute("data-note-view");
        openNoteViewer(id);
      });
    });

    container.querySelectorAll("[data-note-pin]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const id = btn.getAttribute("data-note-pin");
        const cur = loadNotes().find((n) => n.id === id);
        if (!cur) return;
        updateNote(id, { pinned: !cur.pinned });
        renderNotesListsInPlace();
      });
    });

    container.querySelectorAll("[data-step-toggle]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const raw = btn.getAttribute("data-step-toggle") || "";
        const [noteId, stepId] = raw.split("::");
        const cur = loadNotes().find((n) => n.id === noteId);
        if (!cur || !Array.isArray(cur.steps)) return;
        const nextSteps = cur.steps.map((s) => (s.id === stepId ? Object.assign({}, s, { done: !s.done }) : s));
        const allStepsDone = nextSteps.length > 0 && nextSteps.every((s) => s.done);
        updateNote(noteId, { steps: nextSteps, done: allStepsDone });
        renderNotesListsInPlace();
      });
    });

    container.querySelectorAll("[data-note-copy]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const id = btn.getAttribute("data-note-copy");
        const cur = loadNotes().find((n) => n.id === id);
        if (!cur) return;
        const txt = cur.body ? `${cur.title}\n${cur.body}` : cur.title;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).catch(() => {});
        }
        const prevHtml = btn.innerHTML;
        btn.classList.add("is-copied");
        btn.innerHTML = btn.classList.contains("note-copy-pill")
          ? `${svgIcon("check", "ic-xs")} <span>Đã chép</span>`
          : svgIcon("check", "ic-xs");
        setTimeout(() => {
          btn.classList.remove("is-copied");
          btn.innerHTML = prevHtml;
        }, 1400);
      });
    });

    container.querySelectorAll("[data-note-delete]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const id = btn.getAttribute("data-note-delete");
        const removed = deleteNoteById(id);
        if (removed) {
          renderNotesListsInPlace();
          showUndoToast(removed);
        }
      });
    });
  }

  function openNoteViewer(noteId) {
    const bodyEl = document.getElementById("note-viewer-body");
    const titleEl = document.getElementById("note-viewer-heading");
    const metaEl = document.getElementById("note-viewer-meta");
    if (!bodyEl) return;

    const item = loadNotes().find((n) => n.id === noteId);
    if (!item) return;

    if (titleEl) titleEl.textContent = item.title;
    if (metaEl) {
      metaEl.textContent = `Cập nhật lúc ${formatNoteTimestamp(item.updatedAt || item.createdAt)}${item.pinned ? " • Đã ghim" : ""}`;
    }

    bodyEl.innerHTML = `
      <div class="note-viewer-scroll">
        <div id="note-viewer-content" class="note-viewer-content">${
          item.body ? escapeHtml(item.body) : `<span class="note-viewer-empty">Chưa có nội dung chi tiết. Bấm "Chỉnh sửa" để thêm nhé.</span>`
        }</div>
      </div>
      <div class="note-viewer-footer">
        <button type="button" id="btn-viewer-copy" class="btn-pill btn-soft note-viewer-btn">
          ${svgIcon("copy", "ic-xs")} <span>Sao chép</span>
        </button>
        <button type="button" id="btn-viewer-edit" class="btn-pill btn-primary note-viewer-btn">
          Chỉnh sửa
        </button>
        <button type="button" id="btn-viewer-delete" class="btn-pill btn-soft note-viewer-btn note-viewer-del">
          ${svgIcon("trash", "ic-xs")} Xóa
        </button>
      </div>
    `;

    const copyBtn = document.getElementById("btn-viewer-copy");
    if (copyBtn) {
      copyBtn.addEventListener("click", () => {
        const txt = item.body ? `${item.title}\n${item.body}` : item.title;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).catch(() => {});
        }
        copyBtn.classList.add("is-copied");
        copyBtn.innerHTML = `${svgIcon("check", "ic-xs")} <span>Đã chép</span>`;
        setTimeout(() => {
          copyBtn.classList.remove("is-copied");
          copyBtn.innerHTML = `${svgIcon("copy", "ic-xs")} <span>Sao chép</span>`;
        }, 1500);
      });
    }

    const editBtn = document.getElementById("btn-viewer-edit");
    if (editBtn) {
      editBtn.addEventListener("click", () => {
        bodyEl.innerHTML = "";
        openNoteEditor(item.id, "note", { replaceModal: true });
      });
    }

    const delBtn = document.getElementById("btn-viewer-delete");
    if (delBtn) {
      delBtn.addEventListener("click", () => {
        bodyEl.innerHTML = "";
        const removed = deleteNoteById(item.id);
        if (activeCallbacks && activeCallbacks.onCloseModal) activeCallbacks.onCloseModal();
        if (removed) {
          renderNotesListsInPlace();
          showUndoToast(removed);
        }
      });
    }

    if (activeCallbacks && activeCallbacks.onOpenViewerModal) {
      activeCallbacks.onOpenViewerModal();
    }
  }

  function openNoteEditor(editId, defaultType, opts) {
    const bodyEl = document.getElementById("note-editor-body");
    const titleHeaderEl = document.getElementById("note-editor-heading");
    if (!bodyEl) return;

    const existing = editId ? loadNotes().find((n) => n.id === editId) : null;
    ui.editingId = existing ? existing.id : null;

    let selType = existing ? existing.type : defaultType === "note" ? "note" : defaultType === "todo" ? "todo" : ui.activeTab;
    let selCat = existing ? existing.category : ui.category !== "all" ? ui.category : "giay-to";
    let selDue = existing && existing.type === "todo" ? existing.dueDate || "" : "";
    let selPin = existing ? Boolean(existing.pinned) : false;
    let draftSteps =
      existing && Array.isArray(existing.steps)
        ? existing.steps.map((s) => ({ id: s.id, text: s.text, done: Boolean(s.done) }))
        : [];

    const todayIso = getTodayIso();
    const tomorrowIso = addDaysIso(1);
    const nextWeekIso = addDaysIso(7);

    bodyEl.innerHTML = `
      <div class="note-editor-scroll">
        <div class="note-type-seg" role="radiogroup" aria-label="Chọn loại">
          <button type="button" class="note-seg-btn ${selType === "todo" ? "active" : ""}" data-edit-type="todo">Việc cần làm</button>
          <button type="button" class="note-seg-btn ${selType === "note" ? "active" : ""}" data-edit-type="note">Ghi chú</button>
        </div>

        <div class="fb-field">
          <label class="fb-label" for="note-edit-title">Tiêu đề *</label>
          <input id="note-edit-title" class="fb-contact-input" type="text" maxlength="140" value="${escapeHtml(existing ? existing.title : "")}">
        </div>

        <div class="fb-field">
          <label id="note-detail-label" class="fb-label" for="note-edit-detail">Ghi chú thêm (tùy chọn)</label>
          <textarea id="note-edit-detail" class="fb-textarea" rows="2" maxlength="1200">${escapeHtml(existing ? existing.body : "")}</textarea>
        </div>

        <div id="note-cat-section" class="fb-field">
          <div class="fb-label">Nhóm</div>
          <div class="fb-type-chips">
            ${CATEGORIES.map(
              (c) => `<button type="button" class="fb-type-chip ${c.id === selCat ? "active" : ""}" data-edit-cat="${c.id}">${escapeHtml(c.label)}</button>`
            ).join("")}
          </div>
        </div>

        <div id="note-due-section" class="fb-field">
          <div class="fb-label">Hạn chót (tùy chọn)</div>
          <div class="note-due-row">
            <input id="note-edit-due" class="fb-contact-input note-due-input" type="date" value="${escapeHtml(selDue)}">
            <button type="button" id="btn-note-clear-due" class="btn-pill btn-sm btn-soft ${selDue ? "" : "hidden"}">Bỏ ngày</button>
          </div>
          <div class="note-quick-dates">
            <button type="button" class="note-date-chip" data-quick-due="${todayIso}">Hôm nay</button>
            <button type="button" class="note-date-chip" data-quick-due="${tomorrowIso}">Ngày mai</button>
            <button type="button" class="note-date-chip" data-quick-due="${nextWeekIso}">Tuần sau</button>
          </div>
        </div>

        <div id="note-checklist-section" class="fb-field">
          <div class="fb-label">Các bước cần làm (Checklist - tùy chọn)</div>
          <div class="note-step-add-row">
            <input id="note-step-input" class="fb-contact-input note-step-input" type="text" maxlength="100" placeholder="VD: Hộ chiếu, Ảnh thẻ 2 inch...">
            <button type="button" id="btn-note-add-step" class="notes-quick-plus" aria-label="Thêm bước" title="Thêm bước">
              ${svgIcon("plus", "ic-sm")}
            </button>
          </div>
          <div id="note-edit-steps-list" class="note-edit-steps-list"></div>
        </div>

        <div class="setting-toggle-row note-pin-row">
          <div>
            <div class="fb-label">Ghim lên đầu danh sách</div>
            <div class="setting-hint">Hiện nổi bật trên đầu sổ tay và thẻ Trang chủ.</div>
          </div>
          <input type="checkbox" id="note-edit-pin" class="toggle-checkbox" ${selPin ? "checked" : ""}>
        </div>

        <p id="note-mode-hint" class="note-mode-hint hidden">
          Ghi chú không có ô tick hoàn thành và có nút Sao chép nhanh ngoài danh sách.
        </p>
      </div>

      <div class="note-editor-footer">
        <div id="note-edit-error" class="fb-status hidden" role="alert"></div>
        <button type="button" id="btn-note-save" class="btn-pill btn-primary btn-full fb-submit-btn">Lưu việc cần làm</button>
      </div>
    `;

    const titleInput = document.getElementById("note-edit-title");
    const detailLabel = document.getElementById("note-detail-label");
    const detailInput = document.getElementById("note-edit-detail");
    const catSection = document.getElementById("note-cat-section");
    const dueSection = document.getElementById("note-due-section");
    const checklistSection = document.getElementById("note-checklist-section");
    const modeHintEl = document.getElementById("note-mode-hint");
    const saveBtn = document.getElementById("btn-note-save");
    const dueInput = document.getElementById("note-edit-due");
    const clearDueBtn = document.getElementById("btn-note-clear-due");
    const errEl = document.getElementById("note-edit-error");
    const stepInput = document.getElementById("note-step-input");
    const stepsListEl = document.getElementById("note-edit-steps-list");

    const syncDueClear = () => {
      if (clearDueBtn && dueInput) clearDueBtn.classList.toggle("hidden", !dueInput.value);
    };

    const renderDraftSteps = () => {
      if (!stepsListEl) return;
      if (!draftSteps.length) {
        stepsListEl.innerHTML = "";
        return;
      }
      stepsListEl.innerHTML = draftSteps
        .map(
          (st, idx) => `
          <div class="note-edit-step-chip">
            <span>${escapeHtml(st.text)}</span>
            <button type="button" class="note-edit-step-del" data-del-step="${idx}" aria-label="Xóa bước">${svgIcon("x", "ic-xs")}</button>
          </div>
        `
        )
        .join("");
      stepsListEl.querySelectorAll("[data-del-step]").forEach((btn) => {
        btn.addEventListener("click", () => {
          draftSteps.splice(Number(btn.getAttribute("data-del-step")), 1);
          renderDraftSteps();
        });
      });
    };

    const addDraftStep = () => {
      if (!stepInput) return;
      const v = stepInput.value.trim();
      if (!v) return;
      draftSteps.push({ id: `st_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`, text: v, done: false });
      stepInput.value = "";
      renderDraftSteps();
    };

    const applyModeUI = () => {
      const isTodo = selType === "todo";
      if (titleHeaderEl) {
        titleHeaderEl.textContent = existing
          ? isTodo
            ? "Sửa việc cần làm"
            : "Sửa ghi chú"
          : isTodo
          ? "Tạo việc cần làm"
          : "Tạo ghi chú mới";
      }
      if (saveBtn) {
        saveBtn.textContent = isTodo ? "Lưu việc cần làm" : "Lưu ghi chú";
      }
      if (titleInput) {
        titleInput.placeholder = isTodo
          ? "VD: Gia hạn thẻ ARC, Nộp bài tập, Mua thẻ EasyCard..."
          : "VD: Địa chỉ KTX tiếng Trung, Mật khẩu Wi-Fi, Lịch đổ rác...";
      }
      if (detailLabel) {
        detailLabel.textContent = isTodo ? "Ghi chú thêm (tùy chọn)" : "Nội dung";
      }
      if (detailInput) {
        detailInput.rows = isTodo ? 2 : 7;
        detailInput.classList.toggle("is-tall-note", !isTodo);
        detailInput.placeholder = isTodo
          ? "Ghi thêm giấy tờ cần mang, địa điểm, lưu ý nhỏ..."
          : "Dán địa chỉ tiếng Trung, mật khẩu Wi-Fi, số tài khoản, hoặc bất kỳ ghi chú tự do nào...";
      }
      if (catSection) catSection.classList.toggle("hidden", !isTodo);
      if (dueSection) dueSection.classList.toggle("hidden", !isTodo);
      if (checklistSection) checklistSection.classList.toggle("hidden", !isTodo);
      if (modeHintEl) modeHintEl.classList.toggle("hidden", true);
    };

    bodyEl.querySelectorAll("[data-edit-type]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selType = btn.getAttribute("data-edit-type") || "todo";
        bodyEl.querySelectorAll("[data-edit-type]").forEach((b) => b.classList.toggle("active", b === btn));
        applyModeUI();
      });
    });

    bodyEl.querySelectorAll("[data-edit-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selCat = btn.getAttribute("data-edit-cat") || "khac";
        bodyEl.querySelectorAll("[data-edit-cat]").forEach((b) => b.classList.toggle("active", b === btn));
      });
    });

    bodyEl.querySelectorAll("[data-quick-due]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selDue = btn.getAttribute("data-quick-due") || "";
        if (dueInput) dueInput.value = selDue;
        syncDueClear();
      });
    });

    if (dueInput) {
      dueInput.addEventListener("change", () => {
        selDue = dueInput.value;
        syncDueClear();
      });
    }
    if (clearDueBtn) {
      clearDueBtn.addEventListener("click", () => {
        selDue = "";
        if (dueInput) dueInput.value = "";
        syncDueClear();
      });
    }

    document.getElementById("btn-note-add-step").addEventListener("click", addDraftStep);
    if (stepInput) {
      stepInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          addDraftStep();
        }
      });
    }

    saveBtn.addEventListener("click", () => {
      const titleVal = (titleInput.value || "").trim();
      const bodyVal = (detailInput.value || "").trim();
      const pinVal = Boolean(document.getElementById("note-edit-pin").checked);
      const isTodo = selType === "todo";
      // Also capture any typed but unsubmitted step text
      if (isTodo && stepInput && stepInput.value.trim()) {
        addDraftStep();
      }
      const dueVal = isTodo ? (dueInput ? dueInput.value : selDue) : "";
      const stepsVal = isTodo ? draftSteps : [];

      if (!titleVal) {
        if (errEl) {
          errEl.textContent = "Bạn hãy nhập tiêu đề nhé.";
          errEl.classList.remove("hidden");
        }
        return;
      }
      if (ui.editingId) {
        updateNote(ui.editingId, {
          type: selType,
          title: titleVal,
          body: bodyVal,
          category: selCat,
          dueDate: dueVal,
          steps: stepsVal,
          pinned: pinVal,
          done: isTodo ? existing.done : false,
        });
      } else {
        createNote({
          type: selType,
          title: titleVal,
          body: bodyVal,
          category: selCat,
          dueDate: dueVal,
          steps: stepsVal,
          pinned: pinVal,
        });
      }
      const viewerBody = document.getElementById("note-viewer-body");
      if (viewerBody) viewerBody.innerHTML = "";
      ui.editingId = null;
      ui.activeTab = selType;
      if (activeCallbacks && activeCallbacks.onCloseModal) activeCallbacks.onCloseModal();
      renderNotesListsInPlace();
      if (activeCallbacks && activeCallbacks.onNotesChanged) activeCallbacks.onNotesChanged();
    });

    applyModeUI();
    renderDraftSteps();

    if (activeCallbacks && activeCallbacks.onOpenEditorModal) {
      activeCallbacks.onOpenEditorModal(opts || {});
    }
  }

  function openTemplatesSheet() {
    const bodyEl = document.getElementById("note-templates-body");
    if (!bodyEl) return;

    bodyEl.innerHTML = `
      <p class="setting-hint" style="margin-top:0">Chạm 1 lần để thêm vào sổ tay của bạn (có thể chỉnh sửa ngày hạn hoặc nội dung sau).</p>
      <div class="note-tpl-list">
        ${DHS_TEMPLATES.map((tpl, idx) => {
          const cat = getCategoryMeta(tpl.category);
          return `
            <button type="button" class="note-tpl-item" data-add-tpl="${idx}">
              <div class="note-tpl-main">
                <div class="note-tpl-title">${escapeHtml(tpl.title)}</div>
                <div class="note-tpl-meta">
                  <span class="note-cat-chip ${cat.cls}">${escapeHtml(cat.label)}</span>
                  <span class="note-tpl-kind">${tpl.type === "todo" ? "Việc cần làm" : "Ghi chú"}</span>
                  ${tpl.pinned ? `<span class="note-pin-tag">Ghim sẵn</span>` : ""}
                </div>
              </div>
              <span class="note-tpl-plus">${svgIcon("plus", "ic-sm")}</span>
            </button>
          `;
        }).join("")}
      </div>
    `;

    bodyEl.querySelectorAll("[data-add-tpl]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-add-tpl"));
        const tpl = DHS_TEMPLATES[idx];
        if (!tpl) return;
        createNote({
          type: tpl.type,
          category: tpl.category,
          pinned: tpl.pinned,
          title: tpl.title,
          body: tpl.body,
        });
        if (activeCallbacks && activeCallbacks.onCloseModal) activeCallbacks.onCloseModal();
        renderNotesListsInPlace();
      });
    });

    if (activeCallbacks && activeCallbacks.onOpenTemplatesModal) {
      activeCallbacks.onOpenTemplatesModal();
    }
  }

  function renderNotesView(main, callbacks) {
    if (!main) return;
    activeCallbacks = callbacks || {};

    main.innerHTML = `
      <div class="notes-view-head">
        <div>
          <h1 class="greeting-title">Sổ tay du học sinh</h1>
          <p id="notes-view-sub" class="greeting-sub"></p>
        </div>
      </div>

      <div id="notes-mode-tabs" class="notes-mode-tabs" role="tablist" aria-label="Chọn chế độ Sổ tay">
        <button type="button" class="notes-mode-tab ${ui.activeTab === "todo" ? "active" : ""}" data-notes-tab="todo" role="tab" aria-selected="${ui.activeTab === "todo"}">
          <span>Việc cần làm</span>
          <span id="tab-todo-count" class="notes-tab-badge hidden"></span>
        </button>
        <button type="button" class="notes-mode-tab ${ui.activeTab === "note" ? "active" : ""}" data-notes-tab="note" role="tab" aria-selected="${ui.activeTab === "note"}">
          <span>Ghi chú</span>
          <span id="tab-note-count" class="notes-tab-badge hidden"></span>
        </button>
      </div>

      <div class="notes-toolbar">
        <div class="search-wrap notes-search-wrap">
          <span class="search-icon">${svgIcon("search", "ic-sm")}</span>
          <input id="notes-search-input" class="search-input" type="search" placeholder="Tìm ghi chú, việc cần làm..." autocomplete="off">
          <button id="btn-notes-search-clear" type="button" class="search-clear ${ui.search.length ? "" : "hidden"}" aria-label="Xóa tìm kiếm">${svgIcon("x", "ic-sm")}</button>
        </div>
        <button type="button" id="btn-open-dhs-templates" class="btn-pill btn-soft notes-tpl-btn ${ui.activeTab === "todo" ? "" : "hidden"}">
          ${svgIcon("sparkle", "ic-xs")} Mẫu DHS
        </button>
      </div>

      <div id="notes-progress-slot"></div>

      <div id="notes-todo-controls" class="notes-todo-controls ${ui.activeTab === "todo" ? "" : "hidden"}">
        <div class="notes-quick-add">
          <input id="notes-quick-input" class="notes-quick-input" type="text" maxlength="140" placeholder="Thêm việc cần làm nhanh..." autocomplete="off">
          <button type="button" id="btn-notes-quick-add" class="notes-quick-plus" aria-label="Thêm nhanh" title="Thêm nhanh">
            ${svgIcon("plus", "ic-sm")}
          </button>
          <button type="button" id="btn-notes-open-editor" class="btn-pill btn-sm btn-soft notes-detail-btn">Chi tiết</button>
        </div>

        <div class="notes-cat-chips" role="tablist" aria-label="Lọc theo nhóm">
          <button type="button" class="filter-chip ${ui.category === "all" ? "active" : ""}" data-notes-cat="all">Tất cả</button>
          ${CATEGORIES.map(
            (c) => `<button type="button" class="filter-chip ${ui.category === c.id ? "active" : ""}" data-notes-cat="${c.id}">${escapeHtml(c.label)}</button>`
          ).join("")}
        </div>
      </div>

      <div id="notes-note-controls" class="notes-note-controls ${ui.activeTab === "note" ? "" : "hidden"}">
        <button type="button" id="btn-notes-new-note" class="btn-pill btn-primary btn-full notes-new-note-btn">
          ${svgIcon("plus", "ic-sm")} Viết ghi chú mới
        </button>
      </div>

      <div id="notes-active-list" class="notes-list"></div>
      <div id="notes-completed-section"></div>
    `;

    const searchEl = document.getElementById("notes-search-input");
    const searchClr = document.getElementById("btn-notes-search-clear");
    if (searchEl) {
      searchEl.value = ui.search;
      searchEl.addEventListener("input", (e) => {
        ui.search = e.target.value;
        renderNotesListsInPlace();
      });
    }
    if (searchClr) {
      searchClr.addEventListener("click", () => {
        ui.search = "";
        if (searchEl) {
          searchEl.value = "";
          searchEl.focus();
        }
        renderNotesListsInPlace();
      });
    }

    const quickInput = document.getElementById("notes-quick-input");
    const doQuickAdd = () => {
      if (!quickInput) return;
      const val = quickInput.value.trim();
      if (!val) return;
      createNote({
        type: "todo",
        title: val,
        category: ui.category !== "all" ? ui.category : "khac",
      });
      quickInput.value = "";
      renderNotesListsInPlace();
    };
    document.getElementById("btn-notes-quick-add").addEventListener("click", doQuickAdd);
    if (quickInput) {
      quickInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          doQuickAdd();
        }
      });
    }

    document.getElementById("btn-notes-open-editor").addEventListener("click", () => openNoteEditor(null, "todo"));
    document.getElementById("btn-notes-new-note").addEventListener("click", () => openNoteEditor(null, "note"));
    document.getElementById("btn-open-dhs-templates").addEventListener("click", openTemplatesSheet);

    main.querySelectorAll("[data-notes-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        ui.activeTab = btn.getAttribute("data-notes-tab") === "note" ? "note" : "todo";
        renderNotesListsInPlace();
      });
    });

    main.querySelectorAll("[data-notes-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        ui.category = btn.getAttribute("data-notes-cat") || "all";
        main.querySelectorAll("[data-notes-cat]").forEach((b) => {
          b.classList.toggle("active", b === btn);
        });
        renderNotesListsInPlace();
      });
    });

    const undoBtn = document.getElementById("btn-notes-undo");
    if (undoBtn && !undoBtn.dataset.bound) {
      undoBtn.dataset.bound = "1";
      undoBtn.addEventListener("click", () => {
        if (undoRecord) {
          restoreDeletedNote(undoRecord);
          undoRecord = null;
          hideUndoToast();
          renderNotesListsInPlace();
        }
      });
    }

    renderNotesListsInPlace();
  }

  window.ALODAI_NOTES = {
    STORAGE_KEY,
    CATEGORIES,
    DHS_TEMPLATES,
    getTodayIso,
    addDaysIso,
    getDueBadge,
    loadNotes,
    saveNotes,
    createNote,
    updateNote,
    deleteNoteById,
    getNotesSummary,
    renderHomeSummaryInto,
    renderNotesView,
    openNoteEditor,
    openNoteViewer,
    openTemplatesSheet,
  };
})();
