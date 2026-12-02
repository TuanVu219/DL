/* Alo Đài — Direct Feedback & Correction Module (Google Apps Script -> Google Sheets, 30s anti-spam cooldown) */
(function () {
  "use strict";

  const FEEDBACK_ENDPOINT_URL =
    "https://script.google.com/macros/s/AKfycbyoOm4Ua82LGOeALE8EmiK1nubIWDgE3Pundyias8SZkFeOn1B_3AR-xVaeq4mzb65Z3g/exec";
  const APP_VERSION = "alodai-pwa-v23";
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
  ];

  const ICONS = {
    wifiOff:
      '<line x1="2" x2="22" y1="2" y2="22"/><path d="M8.5 16.5a5 5 0 0 1 7 0"/><path d="M2 8.82a15 15 0 0 1 4.17-2.65"/><path d="M10.66 5c4.01-.36 8.14.9 11.34 3.76"/><path d="M16.85 11.25a10 10 0 0 1 2.22 1.68"/><path d="M5 13a10 10 0 0 1 5.24-2.76"/><line x1="12" x2="12.01" y1="20" y2="20"/>',
    tag: '<path d="M12 2H2v10l9.29 9.29c.94.94 2.48.94 3.42 0l6.58-6.58c.94-.94.94-2.48 0-3.42L12 2Z"/><path d="M7 7h.01"/>',
    send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
    checkCircle: '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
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
    el.style.height = `${Math.min(180, Math.max(82, el.scrollHeight))}px`;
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

  function renderFeedbackForm(container, context, onClose) {
    if (!container) return;
    const hasSpecificContext = Boolean(context && context.contextLabel && context.contextLabel !== "Góp ý chung");
    const contextLabel = hasSpecificContext ? String(context.contextLabel) : "Góp ý chung";
    const originalContent = String((context && context.originalContent) || "");
    let selectedType = hasSpecificContext
      ? FEEDBACK_TYPES[0].id
      : String((context && context.defaultType) || FEEDBACK_TYPES[0].id);
    let sending = false;

    const getPlaceholder = (typeId) => {
      const found = FEEDBACK_TYPES.find((t) => t.id === typeId);
      return found ? found.placeholder : FEEDBACK_TYPES[0].placeholder;
    };

    const offline = !navigator.onLine;

    container.innerHTML = `
      ${
        offline
          ? `<div id="fb-offline-banner" class="fb-offline-banner" role="status">
              ${svgIcon("wifiOff", "ic-sm")}
              <span>Đang mất mạng — kết nối mạng để gửi góp ý nha</span>
            </div>`
          : ""
      }

      ${
        hasSpecificContext
          ? `<div id="fb-context-box" class="fb-context-box">
              <div class="fb-context-label">${svgIcon("tag", "ic-xs")} Đang góp ý cho: <strong>${escapeHtml(contextLabel)}</strong></div>
              ${originalContent ? `<div class="fb-context-orig">${escapeHtml(originalContent)}</div>` : ""}
            </div>`
          : ""
      }

      <div class="fb-field">
        <div class="fb-label">Loại góp ý</div>
        <div class="fb-type-chips" role="radiogroup" aria-label="Chọn loại góp ý">
          ${FEEDBACK_TYPES.map(
            (t) =>
              `<button type="button" class="fb-type-chip ${t.id === selectedType ? "active" : ""}" data-fb-type="${escapeHtml(t.id)}">${escapeHtml(t.label)}</button>`
          ).join("")}
        </div>
      </div>

      <div class="fb-field">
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
      </div>

      <div class="fb-field">
        <input
          id="fb-contact"
          class="fb-contact-input"
          type="text"
          maxlength="120"
          placeholder="Threads / Email nếu muốn mình nhắn lại (không bắt buộc)"
          aria-label="Liên hệ tùy chọn"
        >
      </div>

      <div id="fb-status" class="fb-status hidden" role="alert"></div>

      <button type="button" id="btn-fb-submit" class="btn-pill btn-primary btn-full fb-submit-btn" ${offline ? "disabled" : ""}>
        ${svgIcon("send", "ic-sm")}
        <span>Gửi góp ý</span>
      </button>
    `;

    const msgEl = container.querySelector("#fb-message");
    const countEl = container.querySelector("#fb-char-count");
    const contactEl = container.querySelector("#fb-contact");
    const statusEl = container.querySelector("#fb-status");
    const submitBtn = container.querySelector("#btn-fb-submit");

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

    container.querySelectorAll("[data-fb-type]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedType = btn.getAttribute("data-fb-type") || FEEDBACK_TYPES[0].id;
        container.querySelectorAll("[data-fb-type]").forEach((b) => {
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
          contextLabel,
          originalContent,
          message: msgEl ? msgEl.value : "",
          contact: contactEl ? contactEl.value : "",
        });
        setSubmitLoading(false);
        if (res.ok) {
          container.innerHTML = `
            <div class="fb-thankyou-card" role="status">
              <img src="./icon.svg" alt="Alo Đài" class="fb-thankyou-logo" width="56" height="56">
              <div class="fb-thankyou-badge">${svgIcon("checkCircle", "ic-sm")} Đã gửi thành công</div>
              <h3 class="fb-thankyou-title">Cảm ơn bạn nhiều nha!</h3>
              <p class="fb-thankyou-desc">Góp ý của bạn đã được lưu lại. Nhờ có bạn mà Alo Đài ngày càng chuẩn giọng Đài và dễ dùng hơn đó.</p>
              <button type="button" id="btn-fb-done" class="btn-pill btn-primary btn-full">Xong</button>
            </div>
          `;
          const doneBtn = container.querySelector("#btn-fb-done");
          if (doneBtn && onClose) doneBtn.addEventListener("click", onClose);
        } else {
          showStatus(res.error || "Chưa gửi được góp ý, bạn thử lại nha.");
        }
      });
    }
  }

  window.ALODAI_FEEDBACK = {
    FEEDBACK_ENDPOINT_URL,
    APP_VERSION,
    COOLDOWN_KEY,
    COOLDOWN_MS,
    FEEDBACK_TYPES,
    getRemainingCooldownMs,
    submitFeedback,
    renderFeedbackForm,
  };
})();
