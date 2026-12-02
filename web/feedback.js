/* Alo Đài — Dedicated Feedback & Correction Tab (Google Apps Script -> Google Sheets, 30s anti-spam cooldown) */
(function () {
  "use strict";

  const FEEDBACK_ENDPOINT_URL =
    "https://script.google.com/macros/s/AKfycbyoOm4Ua82LGOeALE8EmiK1nubIWDgE3Pundyias8SZkFeOn1B_3AR-xVaeq4mzb65Z3g/exec";
  const APP_VERSION = "alodai-pwa-v25";
  const COOLDOWN_KEY = "alodai_feedback_last_sent";
  const COOLDOWN_MS = 30000; // 30 seconds
  const MIN_LEN = 5;
  const MAX_LEN = 600;
  const TIMEOUT_MS = 10000;

  const FEEDBACK_TYPES = [
    {
      id: "Sửa từ / phát âm",
      label: "Sửa từ / phát âm",
      placeholder: "VD: Ở Đài Loan hay nói từ ... thay vì ...",
    },
    {
      id: "Đề xuất câu mới",
      label: "Đề xuất câu mới",
      placeholder: "VD: Thêm câu hỏi đường đi chợ đêm hoặc đặt đồ ăn...",
    },
    {
      id: "Đề xuất món Bếp Việt",
      label: "Đề xuất món Bếp Việt",
      placeholder: "VD: Thêm món bún chả hoặc cá kho tộ dễ nấu ở Đài...",
    },
    {
      id: "Báo lỗi app",
      label: "Báo lỗi app",
      placeholder: "VD: Bấm nút ... trên máy iPhone/Android thì bị...",
    },
    {
      id: "Khác",
      label: "Khác",
      placeholder: "VD: Góp ý giao diện, tính năng mới hoặc bất kỳ điều gì bạn muốn nhắn cho Alo Đài...",
    },
  ];

  const ICONS = {
    wifiOff:
      '<line x1="2" x2="22" y1="2" y2="22"/><path d="M8.5 16.5a5 5 0 0 1 7 0"/><path d="M2 8.82a15 15 0 0 1 4.17-2.65"/><path d="M10.66 5c4.01-.36 8.14.9 11.34 3.76"/><path d="M16.85 11.25a10 10 0 0 1 2.22 1.68"/><path d="M5 13a10 10 0 0 1 5.24-2.76"/><line x1="12" x2="12.01" y1="20" y2="20"/>',
    tag: '<path d="M12 2H2v10l9.29 9.29c.94.94 2.48.94 3.42 0l6.58-6.58c.94-.94.94-2.48 0-3.42L12 2Z"/><path d="M7 7h.01"/>',
    send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
    checkCircle: '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
    x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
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

  function getRemainingCooldownMs() {
    try {
      const raw = localStorage.getItem(COOLDOWN_KEY);
      if (!raw) return 0;
      const last = Number(raw);
      if (!Number.isFinite(last)) return 0;
      const diff = Date.now() - last;
      return diff < COOLDOWN_MS ? COOLDOWN_MS - diff : 0;
    } catch {
      return 0;
    }
  }

  function markSentNow() {
    try {
      localStorage.setItem(COOLDOWN_KEY, String(Date.now()));
    } catch {}
  }

  function autoResize(el) {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(200, Math.max(92, el.scrollHeight))}px`;
  }

  async function submitFeedback(payload) {
    if (!navigator.onLine) {
      return { ok: false, offline: true, error: "Đang mất mạng — kết nối mạng để gửi góp ý nha" };
    }
    if (getRemainingCooldownMs() > 0) {
      return { ok: false, cooldown: true, error: "Bạn mới gửi rồi, đợi chút xíu nha" };
    }
    const msg = String((payload && payload.message) || "").trim();
    if (msg.length < MIN_LEN) {
      return { ok: false, error: `Bạn nhập ít nhất ${MIN_LEN} ký tự để tụi mình hiểu rõ hơn nha.` };
    }
    if (msg.length > MAX_LEN) {
      return { ok: false, error: `Nội dung tối đa ${MAX_LEN} ký tự nha.` };
    }

    const body = {
      type: String((payload && payload.type) || FEEDBACK_TYPES[0].id),
      contextLabel: String((payload && payload.contextLabel) || "Góp ý chung"),
      originalContent: String((payload && payload.originalContent) || ""),
      message: msg,
      contact: String((payload && payload.contact) || "").trim().slice(0, 120),
      appVersion: APP_VERSION,
    };

    const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = ctrl ? setTimeout(() => ctrl.abort(), TIMEOUT_MS) : null;
    try {
      const resp = await fetch(FEEDBACK_ENDPOINT_URL, {
        method: "POST",
        headers: { "Content-Type": "text/plain;charset=utf-8" },
        redirect: "follow",
        body: JSON.stringify(body),
        signal: ctrl ? ctrl.signal : undefined,
      });
      if (!resp.ok) {
        return { ok: false, error: "Chưa gửi được lúc này, bạn thử lại sau vài giây nha." };
      }
      let json = null;
      try {
        json = await resp.json();
      } catch {}
      if (json && json.ok === false) {
        return { ok: false, error: json.error || "Chưa gửi được góp ý, bạn thử lại sau nha." };
      }
      markSentNow();
      return { ok: true, data: json || { ok: true } };
    } catch {
      return {
        ok: false,
        error: "Kết nối hơi chậm hoặc bị gián đoạn, bạn thử bấm gửi lại nha.",
      };
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  function renderFeedbackView(main, opts) {
    if (!main) return;
    let activeCtx = opts && opts.context && opts.context.contextLabel && opts.context.contextLabel !== "Góp ý chung"
      ? {
          contextLabel: String(opts.context.contextLabel),
          originalContent: String(opts.context.originalContent || ""),
        }
      : null;

    let selectedType = activeCtx ? FEEDBACK_TYPES[0].id : FEEDBACK_TYPES[0].id;
    let sending = false;

    const getPlaceholder = (typeId) => {
      const found = FEEDBACK_TYPES.find((t) => t.id === typeId);
      return found ? found.placeholder : FEEDBACK_TYPES[0].placeholder;
    };

    const renderBody = (sentSuccess) => {
      const offline = !navigator.onLine;
      const bodyHtml = sentSuccess
        ? `
          <div class="fb-thankyou-card fb-view-card" role="status">
            <img src="./icon.svg" alt="Alo Đài" class="fb-thankyou-logo" width="60" height="60">
            <div class="fb-thankyou-badge">${svgIcon("checkCircle", "ic-sm")} Đã gửi thành công</div>
            <h2 class="fb-thankyou-title">Cảm ơn bạn nhiều nha!</h2>
            <p class="fb-thankyou-desc">Góp ý của bạn đã được lưu lại. Nhờ có bạn mà Alo Đài ngày càng chuẩn giọng Đài và dễ dùng hơn mỗi ngày.</p>
            <button type="button" id="btn-fb-another" class="btn-pill btn-primary btn-full">Gửi góp ý khác</button>
          </div>
        `
        : `
          ${
            offline
              ? `<div id="fb-offline-banner" class="fb-offline-banner" role="status">
                  ${svgIcon("wifiOff", "ic-sm")}
                  <span>Đang mất mạng — kết nối mạng để gửi góp ý nha</span>
                </div>`
              : ""
          }

          ${
            activeCtx
              ? `<div id="fb-context-box" class="fb-context-box">
                  <div class="fb-context-top">
                    <div class="fb-context-label">${svgIcon("tag", "ic-xs")} Đang góp ý cho: <strong>${escapeHtml(activeCtx.contextLabel)}</strong></div>
                    <button type="button" id="btn-fb-clear-ctx" class="fb-ctx-clear-btn" aria-label="Bỏ ngữ cảnh" title="Bỏ ngữ cảnh">
                      ${svgIcon("x", "ic-xs")}
                    </button>
                  </div>
                  ${activeCtx.originalContent ? `<div class="fb-context-orig">${escapeHtml(activeCtx.originalContent)}</div>` : ""}
                </div>`
              : ""
          }

          <div class="fb-field">
            <div class="fb-label">Bạn muốn góp ý về điều gì?</div>
            <div class="fb-type-chips" role="radiogroup" aria-label="Chọn loại góp ý">
              ${FEEDBACK_TYPES.map(
                (t) =>
                  `<button type="button" class="fb-type-chip ${t.id === selectedType ? "active" : ""}" data-fb-type="${escapeHtml(t.id)}">${escapeHtml(t.label)}</button>`
              ).join("")}
            </div>
          </div>

          <div class="fb-form-card">
            <div class="fb-label-row">
              <label class="fb-label" for="fb-message">Nội dung góp ý</label>
              <span id="fb-char-count" class="fb-char-count">0/${MAX_LEN}</span>
            </div>
            <textarea
              id="fb-message"
              class="fb-textarea"
              rows="3"
              maxlength="${MAX_LEN}"
              placeholder="${escapeHtml(getPlaceholder(selectedType))}"
            ></textarea>
            <input
              id="fb-contact"
              class="fb-contact-input"
              type="text"
              maxlength="120"
              placeholder="Threads / Email nếu muốn mình nhắn lại (không bắt buộc)"
              aria-label="Liên hệ tùy chọn"
            >
            <div id="fb-status" class="fb-status hidden" role="alert"></div>
            <button type="button" id="btn-fb-submit" class="btn-pill btn-primary btn-full fb-submit-btn" ${offline ? "disabled" : ""}>
              ${svgIcon("send", "ic-sm")}
              <span>Gửi góp ý</span>
            </button>
          </div>
        `;

      main.innerHTML = `
        <div class="fb-view-head">
          <img src="./icon.svg" alt="Alo Đài" class="fb-view-logo" width="46" height="46">
          <div>
            <h1 class="greeting-title">Góp ý cho Alo Đài</h1>
            <p class="greeting-sub">Mỗi góp ý nhỏ của bạn giúp app chuẩn giọng Đài hơn mỗi ngày</p>
          </div>
        </div>
        ${bodyHtml}
      `;

      if (sentSuccess) {
        const anotherBtn = document.getElementById("btn-fb-another");
        if (anotherBtn) {
          anotherBtn.addEventListener("click", () => {
            activeCtx = null;
            if (opts && opts.onClearContext) opts.onClearContext();
            renderBody(false);
          });
        }
        return;
      }

      const clearCtxBtn = document.getElementById("btn-fb-clear-ctx");
      if (clearCtxBtn) {
        clearCtxBtn.addEventListener("click", () => {
          activeCtx = null;
          if (opts && opts.onClearContext) opts.onClearContext();
          renderBody(false);
        });
      }

      const msgEl = document.getElementById("fb-message");
      const countEl = document.getElementById("fb-char-count");
      const contactEl = document.getElementById("fb-contact");
      const statusEl = document.getElementById("fb-status");
      const submitBtn = document.getElementById("btn-fb-submit");

      const showStatus = (text) => {
        if (!statusEl) return;
        if (!text) {
          statusEl.textContent = "";
          statusEl.classList.add("hidden");
        } else {
          statusEl.textContent = text;
          statusEl.classList.remove("hidden");
        }
      };

      const setSubmitLoading = (isLoading) => {
        sending = isLoading;
        if (!submitBtn) return;
        submitBtn.disabled = isLoading || !navigator.onLine;
        if (isLoading) {
          submitBtn.innerHTML = `<span class="typing-dots" aria-label="Đang gửi"><span></span><span></span><span></span></span>`;
        } else {
          submitBtn.innerHTML = `${svgIcon("send", "ic-sm")}<span>Gửi góp ý</span>`;
        }
      };

      main.querySelectorAll("[data-fb-type]").forEach((btn) => {
        btn.addEventListener("click", () => {
          selectedType = btn.getAttribute("data-fb-type") || FEEDBACK_TYPES[0].id;
          main.querySelectorAll("[data-fb-type]").forEach((b) => {
            b.classList.toggle("active", b === btn);
          });
          if (msgEl) msgEl.placeholder = getPlaceholder(selectedType);
        });
      });

      if (msgEl) {
        msgEl.addEventListener("input", () => {
          autoResize(msgEl);
          if (countEl) countEl.textContent = `${msgEl.value.length}/${MAX_LEN}`;
          showStatus("");
        });
      }

      if (submitBtn) {
        submitBtn.addEventListener("click", async () => {
          if (sending) return;
          showStatus("");
          setSubmitLoading(true);
          const res = await submitFeedback({
            type: selectedType,
            contextLabel: activeCtx ? activeCtx.contextLabel : "Góp ý chung",
            originalContent: activeCtx ? activeCtx.originalContent : "",
            message: msgEl ? msgEl.value : "",
            contact: contactEl ? contactEl.value : "",
          });
          setSubmitLoading(false);
          if (res.ok) {
            renderBody(true);
          } else {
            showStatus(res.error || "Chưa gửi được góp ý, bạn thử lại nha.");
          }
        });
      }
    };

    renderBody(false);
  }

  window.ALODAI_FEEDBACK = {
    FEEDBACK_ENDPOINT_URL,
    APP_VERSION,
    COOLDOWN_KEY,
    COOLDOWN_MS,
    FEEDBACK_TYPES,
    getRemainingCooldownMs,
    submitFeedback,
    renderFeedbackView,
  };
})();
