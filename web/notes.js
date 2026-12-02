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
    const item = {
      id: makeId(),
      type: patch && patch.type === "note" ? "note" : "todo",
      title: String((patch && patch.title) || "").trim(),
      body: String((patch && patch.body) || "").trim(),
      category: CATEGORIES.some((c) => c.id === (patch && patch.category)) ? patch.category : "khac",
      dueDate: patch && patch.dueDate ? String(patch.dueDate).trim() : "",
      pinned: Boolean(patch && patch.pinned),
      done: Boolean(patch && patch.done),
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
      sum.openTodosCount > 0
        ? `${sum.openTodosCount} việc chưa xong`
        : sum.notesCount > 0
        ? `${sum.notesCount} ghi chú đã lưu`
        : "Sổ tay cá nhân offline";

    const previewHtml = sum.previewItems.length
      ? `<div class="notes-home-preview">
          ${sum.previewItems
            .map((item) => {
              const due = getDueBadge(item.dueDate);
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
      <div id="btn-open-notes" class="notes-home-card" role="button" tabindex="0" aria-label="Mở Sổ tay việc cần làm">
        <div class="notes-home-top">
          <div class="notes-home-left">
            <span class="notes-home-ic">${svgIcon("notebook", "ic-sm")}</span>
            <div>
              <div class="notes-home-title">Sổ tay việc cần làm</div>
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
    category: "all",
    search: "",
    showCompleted: false,
    editingId: null,
  };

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
      if (ui.category !== "all" && item.category !== ui.category) return false;
      if (!q) return true;
      const hay = stripAccents(`${item.title} ${item.body || ""} ${getCategoryMeta(item.category).label}`);
      return hay.includes(nq) || item.title.includes(q) || (item.body || "").includes(q);
    });
  }

  function renderNoteCardHtml(item) {
    const cat = getCategoryMeta(item.category);
    const due = getDueBadge(item.dueDate);
    const isTodo = item.type === "todo";
    const isDone = isTodo && Boolean(item.done);

    return `
      <article class="note-card ${isDone ? "is-done" : ""} ${item.pinned ? "is-pinned" : ""}" data-note-id="${escapeHtml(item.id)}">
        <div class="note-card-row">
          ${
            isTodo
              ? `<button type="button" class="note-check-btn ${isDone ? "checked" : ""}" data-note-toggle="${escapeHtml(item.id)}" aria-label="${isDone ? "Bỏ đánh dấu hoàn thành" : "Đánh dấu hoàn thành"}">
                  ${isDone ? svgIcon("check", "ic-xs") : ""}
                </button>`
              : `<span class="note-type-dot" title="Ghi chú">${svgIcon("notebook", "ic-xs")}</span>`
          }
          <div class="note-card-body" data-note-edit="${escapeHtml(item.id)}" role="button" tabindex="0">
            <div class="note-card-title">${escapeHtml(item.title)}</div>
            ${item.body ? `<div class="note-card-excerpt">${escapeHtml(item.body)}</div>` : ""}
            <div class="note-card-tags">
              <span class="note-cat-chip ${cat.cls}">${escapeHtml(cat.label)}</span>
              ${due && !isDone ? `<span class="note-due-tag ${due.cls}">${svgIcon("calendar", "ic-xs")} ${escapeHtml(due.label)}</span>` : ""}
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
      </article>
    `;
  }

  function renderNotesListsInPlace() {
    const subEl = document.getElementById("notes-view-sub");
    const activeSlot = document.getElementById("notes-active-list");
    const doneSlot = document.getElementById("notes-completed-section");
    const clrBtn = document.getElementById("btn-notes-search-clear");
    if (!activeSlot || !doneSlot) return;

    if (clrBtn) clrBtn.classList.toggle("hidden", !(ui.search || "").length);

    const sum = getNotesSummary();
    if (subEl) {
      const parts = [`${sum.openTodosCount} việc chưa xong`, `${sum.notesCount} ghi chú`];
      const alerts = [];
      if (sum.overdueCount > 0) alerts.push(`<span class="notes-sub-alert is-overdue">Quá hạn ${sum.overdueCount}</span>`);
      if (sum.todayCount > 0) alerts.push(`<span class="notes-sub-alert is-today">Hôm nay ${sum.todayCount}</span>`);
      subEl.innerHTML = `${escapeHtml(parts.join(" • "))}${alerts.length ? " " + alerts.join(" ") : ""}`;
    }

    const all = loadNotes();
    const filtered = filterNotes(all);
    const activeItems = sortActiveNotes(filtered.filter((n) => !(n.type === "todo" && n.done)));
    const doneItems = filtered
      .filter((n) => n.type === "todo" && n.done)
      .sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));

    if (!activeItems.length && !doneItems.length) {
      activeSlot.innerHTML = `
        <div class="notes-empty-card">
          <img src="./icon.svg" alt="Alo Đài" width="52" height="52" class="translate-empty-logo">
          <div class="translate-empty-title">${ui.search || ui.category !== "all" ? "Không tìm thấy mục nào" : "Sổ tay của bạn đang trống"}</div>
          <p class="translate-empty-desc">${
            ui.search || ui.category !== "all"
              ? "Thử đổi từ khóa hoặc chọn nhóm 'Tất cả' nha."
              : "Thêm nhanh việc cần làm phía trên hoặc chạm 'Mẫu DHS' để tạo gợi ý chuẩn du học sinh Đài Loan."
          }</p>
        </div>
      `;
    } else if (!activeItems.length) {
      activeSlot.innerHTML = `<div class="notes-all-done-hint">Tuyệt vời! Bạn đã hoàn thành hết việc trong mục này.</div>`;
    } else {
      activeSlot.innerHTML = activeItems.map(renderNoteCardHtml).join("");
    }

    if (doneItems.length > 0) {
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
        btn.classList.add("is-copied");
        btn.innerHTML = svgIcon("check", "ic-xs");
        setTimeout(() => {
          btn.classList.remove("is-copied");
          btn.innerHTML = svgIcon("copy", "ic-xs");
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

  function openNoteEditor(editId) {
    const bodyEl = document.getElementById("note-editor-body");
    const titleHeaderEl = document.getElementById("note-editor-heading");
    if (!bodyEl) return;

    const existing = editId ? loadNotes().find((n) => n.id === editId) : null;
    ui.editingId = existing ? existing.id : null;
    if (titleHeaderEl) {
      titleHeaderEl.textContent = existing ? "Chỉnh sửa ghi chú" : "Tạo ghi chú mới";
    }

    let selType = existing ? existing.type : "todo";
    let selCat = existing ? existing.category : ui.category !== "all" ? ui.category : "giay-to";
    let selDue = existing ? existing.dueDate || "" : "";
    let selPin = existing ? Boolean(existing.pinned) : false;

    const todayIso = getTodayIso();
    const tomorrowIso = addDaysIso(1);
    const nextWeekIso = addDaysIso(7);

    bodyEl.innerHTML = `
      <div class="note-type-seg" role="radiogroup" aria-label="Chọn loại">
        <button type="button" class="note-seg-btn ${selType === "todo" ? "active" : ""}" data-edit-type="todo">Việc cần làm</button>
        <button type="button" class="note-seg-btn ${selType === "note" ? "active" : ""}" data-edit-type="note">Ghi chú</button>
      </div>

      <div class="fb-field">
        <label class="fb-label" for="note-edit-title">Tiêu đề *</label>
        <input id="note-edit-title" class="fb-contact-input" type="text" maxlength="140" placeholder="VD: Gia hạn thẻ ARC, Nộp bài tập..." value="${escapeHtml(existing ? existing.title : "")}">
      </div>

      <div class="fb-field">
        <label class="fb-label" for="note-edit-detail">Nội dung chi tiết (tùy chọn)</label>
        <textarea id="note-edit-detail" class="fb-textarea" rows="3" maxlength="1200" placeholder="Ghi thêm địa chỉ, giấy tờ cần mang, lưu ý...">${escapeHtml(existing ? existing.body : "")}</textarea>
      </div>

      <div class="fb-field">
        <div class="fb-label">Nhóm</div>
        <div class="fb-type-chips">
          ${CATEGORIES.map(
            (c) => `<button type="button" class="fb-type-chip ${c.id === selCat ? "active" : ""}" data-edit-cat="${c.id}">${escapeHtml(c.label)}</button>`
          ).join("")}
        </div>
      </div>

      <div class="fb-field">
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

      <div class="setting-toggle-row note-pin-row">
        <div>
          <div class="fb-label">Ghim lên đầu danh sách</div>
          <div class="setting-hint">Hiện nổi bật trên đầu sổ tay và thẻ Trang chủ.</div>
        </div>
        <input type="checkbox" id="note-edit-pin" class="toggle-checkbox" ${selPin ? "checked" : ""}>
      </div>

      <div id="note-edit-error" class="fb-status hidden" role="alert"></div>

      <button type="button" id="btn-note-save" class="btn-pill btn-primary btn-full fb-submit-btn">
        ${existing ? "Lưu thay đổi" : "Lưu ghi chú"}
      </button>
    `;

    const dueInput = document.getElementById("note-edit-due");
    const clearDueBtn = document.getElementById("btn-note-clear-due");
    const errEl = document.getElementById("note-edit-error");

    const syncDueClear = () => {
      if (clearDueBtn && dueInput) clearDueBtn.classList.toggle("hidden", !dueInput.value);
    };

    bodyEl.querySelectorAll("[data-edit-type]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selType = btn.getAttribute("data-edit-type") || "todo";
        bodyEl.querySelectorAll("[data-edit-type]").forEach((b) => b.classList.toggle("active", b === btn));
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

    document.getElementById("btn-note-save").addEventListener("click", () => {
      const titleVal = (document.getElementById("note-edit-title").value || "").trim();
      const bodyVal = (document.getElementById("note-edit-detail").value || "").trim();
      const pinVal = Boolean(document.getElementById("note-edit-pin").checked);
      const dueVal = dueInput ? dueInput.value : selDue;
      if (!titleVal) {
        if (errEl) {
          errEl.textContent = "Bạn hãy nhập tiêu đề ghi chú nhé.";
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
          pinned: pinVal,
        });
      } else {
        createNote({
          type: selType,
          title: titleVal,
          body: bodyVal,
          category: selCat,
          dueDate: dueVal,
          pinned: pinVal,
        });
      }
      if (activeCallbacks && activeCallbacks.onCloseModal) activeCallbacks.onCloseModal();
      renderNotesListsInPlace();
    });

    if (activeCallbacks && activeCallbacks.onOpenEditorModal) {
      activeCallbacks.onOpenEditorModal();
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

      <div class="notes-toolbar">
        <div class="search-wrap notes-search-wrap">
          <span class="search-icon">${svgIcon("search", "ic-sm")}</span>
          <input id="notes-search-input" class="search-input" type="search" placeholder="Tìm ghi chú, việc cần làm..." autocomplete="off">
          <button id="btn-notes-search-clear" type="button" class="search-clear ${ui.search.length ? "" : "hidden"}" aria-label="Xóa tìm kiếm">${svgIcon("x", "ic-sm")}</button>
        </div>
        <button type="button" id="btn-open-dhs-templates" class="btn-pill btn-soft notes-tpl-btn">
          ${svgIcon("sparkle", "ic-xs")} Mẫu DHS
        </button>
      </div>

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

    document.getElementById("btn-notes-open-editor").addEventListener("click", () => openNoteEditor(null));
    document.getElementById("btn-open-dhs-templates").addEventListener("click", openTemplatesSheet);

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
    openTemplatesSheet,
  };
})();
