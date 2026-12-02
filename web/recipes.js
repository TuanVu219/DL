/* Alo Đài — Bếp Việt ở Đài (30 offline Vietnamese recipes + Taiwan supermarket grocery checklist) */
(function () {
  "use strict";

  const STORAGE_CHECKS_KEY = "alodai_recipe_checks_v1";

  const CATEGORY_CHIPS = [
    { id: "all", label: "Tất cả" },
    { id: "mon-man", label: "Món mặn" },
    { id: "mon-canh", label: "Món canh" },
    { id: "mon-xao-rau", label: "Món xào / rau" },
    { id: "nhanh-noi-com", label: "Nhanh / Nồi cơm" },
  ];

  const ICONS = {
    search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    check: '<polyline points="20 6 9 17 4 12"/>',
    maximize: '<polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" x2="14" y1="3" y2="10"/><line x1="3" x2="10" y1="21" y2="14"/>',
    sparkle: '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>',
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

  function stripAccents(str) {
    return String(str || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/đ/g, "d")
      .replace(/Đ/g, "D")
      .toLowerCase();
  }

  function loadChecks() {
    try {
      const raw = localStorage.getItem(STORAGE_CHECKS_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch {
      return {};
    }
  }

  function saveChecks(map) {
    try {
      localStorage.setItem(STORAGE_CHECKS_KEY, JSON.stringify(map));
    } catch {}
  }

  function filterRecipes(recipes, state) {
    const q = (state.recipeSearch || "").trim();
    const nq = stripAccents(q);
    return recipes.filter((r) => {
      if (state.recipeCategory && state.recipeCategory !== "all" && r.category !== state.recipeCategory) {
        return false;
      }
      if (state.recipeRiceCookerOnly && !(r.equipment || []).includes("Nồi cơm điện")) {
        return false;
      }
      if (!q) return true;
      const hay = stripAccents(
        [
          r.name,
          r.taiwanTip || "",
          ...(r.equipment || []),
          ...(r.ingredients || []).flatMap((ing) => [ing.vi, ing.zh, ing.pinyin, ing.note || ""]),
        ].join(" ")
      );
      return hay.includes(nq) || (r.ingredients || []).some((ing) => String(ing.zh || "").includes(q));
    });
  }

  function renderRecipesGridInto(container, recipes, state, onOpenRecipe) {
    const filtered = filterRecipes(recipes, state);
    const clr = document.getElementById("btn-recipe-clear");
    if (clr) clr.classList.toggle("hidden", !(state.recipeSearch || "").length);

    if (!filtered.length) {
      container.innerHTML = `
        <div class="empty-state">
          <div><strong>Chưa tìm thấy món phù hợp</strong></div>
          <div class="greeting-sub">Thử từ khóa khác như: trứng, đậu hũ, rau muống, 雞蛋...</div>
        </div>
      `;
      return;
    }

    container.innerHTML = `
      <div class="section-label">Tìm thấy ${filtered.length} món dễ nấu</div>
      <div class="recipe-grid">
        ${filtered
          .map(
            (r) => `
          <button type="button" class="recipe-card" data-open-recipe="${escapeHtml(r.slug)}">
            <div class="recipe-card-img-wrap">
              <img class="recipe-card-img" src="${escapeHtml(r.image)}" alt="${escapeHtml(r.name)}" loading="lazy" width="320" height="200">
              <span class="recipe-time-pill">${svgIcon("clock", "ic-xs")} ${r.timeMinutes} phút</span>
            </div>
            <div class="recipe-card-body">
              <div class="recipe-card-title">${escapeHtml(r.name)}</div>
              <div class="recipe-card-meta">${escapeHtml((r.equipment || []).join(" • "))}</div>
            </div>
          </button>
        `
          )
          .join("")}
      </div>
    `;

    container.querySelectorAll("[data-open-recipe]").forEach((btn) => {
      btn.addEventListener("click", () => onOpenRecipe(btn.getAttribute("data-open-recipe")));
    });
  }

  function renderRecipesList(main, ctx) {
    const { recipes, state, onOpenRecipe, onFilterChange } = ctx;
    const rawQuery = state.recipeSearch || "";

    main.innerHTML = `
      <div class="recipes-header-block">
        <h1 class="greeting-title">Bếp Việt</h1>
        <p class="greeting-sub">30 món dễ nấu • Nguyên liệu Đài Loan</p>
      </div>

      <div class="search-wrap">
        <span class="search-icon">${svgIcon("search", "ic-sm")}</span>
        <input id="recipe-search-input" class="search-input" type="search" placeholder="Tìm tên món hoặc nguyên liệu (trứng, 雞蛋)..." autocomplete="off">
        <button id="btn-recipe-clear" type="button" class="search-clear ${rawQuery.length ? "" : "hidden"}" aria-label="Xóa">${svgIcon("x", "ic-sm")}</button>
      </div>

      <div class="chip-row" role="tablist" aria-label="Lọc nhóm món ăn">
        ${CATEGORY_CHIPS.map(
          (c) =>
            `<button type="button" class="filter-chip ${state.recipeCategory === c.id ? "active" : ""}" data-recipe-cat="${c.id}">${escapeHtml(c.label)}</button>`
        ).join("")}
        <button type="button" class="filter-chip ${state.recipeRiceCookerOnly ? "active-matcha" : ""}" id="btn-filter-rice-cooker">Nồi cơm điện</button>
      </div>

      <div id="recipes-grid-slot"></div>
    `;

    const input = document.getElementById("recipe-search-input");
    const gridSlot = document.getElementById("recipes-grid-slot");
    input.value = rawQuery;
    input.addEventListener("input", (e) => {
      state.recipeSearch = e.target.value;
      renderRecipesGridInto(gridSlot, recipes, state, onOpenRecipe);
    });

    document.getElementById("btn-recipe-clear").addEventListener("click", () => {
      state.recipeSearch = "";
      input.value = "";
      renderRecipesGridInto(gridSlot, recipes, state, onOpenRecipe);
      input.focus();
    });

    main.querySelectorAll("[data-recipe-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.recipeCategory = btn.getAttribute("data-recipe-cat");
        onFilterChange();
      });
    });

    document.getElementById("btn-filter-rice-cooker").addEventListener("click", () => {
      state.recipeRiceCookerOnly = !state.recipeRiceCookerOnly;
      onFilterChange();
    });

    renderRecipesGridInto(gridSlot, recipes, state, onOpenRecipe);
  }

  function renderRecipeDetail(main, ctx) {
    const { recipe, onShowIngredient } = ctx;
    if (!recipe) return;

    const allChecks = loadChecks();
    const checkedSet = new Set(allChecks[recipe.slug] || []);

    const renderIngredientsHtml = () =>
      (recipe.ingredients || [])
        .map((ing, idx) => {
          const isChecked = checkedSet.has(idx);
          return `
            <div class="ingredient-row ${isChecked ? "is-checked" : ""}" data-ing-row="${idx}">
              <button type="button" class="ingredient-check-btn" data-toggle-ing="${idx}" aria-pressed="${isChecked}" aria-label="Đánh dấu đã mua ${escapeHtml(ing.vi)}">
                <span class="ing-checkbox ${isChecked ? "checked" : ""}">${isChecked ? svgIcon("check", "ic-xs") : ""}</span>
                <div class="ing-main">
                  <div class="ing-vi-line">
                    <span class="ing-vi">${escapeHtml(ing.vi)}</span>
                    <span class="ing-amount">${escapeHtml(ing.amount)}</span>
                  </div>
                  <div class="ing-zh-line">
                    <span class="ing-zh" lang="zh-Hant-TW">${escapeHtml(ing.zh)}</span>
                    <span class="ing-pinyin">${escapeHtml(ing.pinyin)}</span>
                  </div>
                  ${ing.note ? `<div class="ing-note">${escapeHtml(ing.note)}</div>` : ""}
                </div>
              </button>
              <button type="button" class="btn-pill btn-sm btn-soft ing-show-btn" data-show-ing="${idx}">Đưa xem</button>
            </div>
          `;
        })
        .join("");

    main.innerHTML = `
      <div class="recipe-hero-card">
        <img class="recipe-hero-img" src="${escapeHtml(recipe.image)}" alt="${escapeHtml(recipe.name)}" width="640" height="400">
        <div class="recipe-hero-info">
          <h1 class="recipe-detail-title">${escapeHtml(recipe.name)}</h1>
          <div class="recipe-meta-pills">
            <span class="chip-badge chip-badge-matcha">${recipe.timeMinutes} phút</span>
            <span class="chip-badge">${escapeHtml(recipe.servings)}</span>
            <span class="chip-badge">${escapeHtml((recipe.equipment || []).join(" / "))}</span>
            <span class="chip-badge">${escapeHtml(recipe.difficulty)}</span>
          </div>
        </div>
      </div>

      ${
        recipe.taiwanTip
          ? `<div class="recipe-tip-box">
              <div class="recipe-tip-title">${svgIcon("sparkle", "ic-sm")} Mẹo mua đồ ở Đài Loan</div>
              <div class="recipe-tip-text">${escapeHtml(recipe.taiwanTip)}</div>
            </div>`
          : ""
      }

      <div class="recipe-section-head">
        <div class="section-label">Nguyên liệu đi siêu thị</div>
        <button type="button" class="btn-pill btn-sm btn-primary" id="btn-show-all-ingredients">
          ${svgIcon("maximize", "ic-xs")} Đưa xem cả danh sách
        </button>
      </div>
      <div class="recipe-checklist-hint">Chạm vào từng nguyên liệu để gạch đã mua khi đi siêu thị.</div>
      <div id="ingredient-list" class="ingredient-list">${renderIngredientsHtml()}</div>

      <div class="section-label">Các bước chế biến</div>
      <ol class="recipe-steps">
        ${(recipe.steps || [])
          .map(
            (st, idx) => `
          <li class="recipe-step-card">
            <span class="recipe-step-num">${idx + 1}</span>
            <div class="recipe-step-text">${escapeHtml(st)}</div>
          </li>
        `
          )
          .join("")}
      </ol>

      <div class="report-subtle-row">
        <button type="button" id="btn-recipe-feedback" class="btn-report-subtle">
          ${svgIcon("message", "ic-xs")} Báo sai / Góp ý món này
        </button>
      </div>
    `;

    const listEl = document.getElementById("ingredient-list");

    const bindIngredientEvents = () => {
      listEl.querySelectorAll("[data-toggle-ing]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const idx = Number(btn.getAttribute("data-toggle-ing"));
          if (checkedSet.has(idx)) checkedSet.delete(idx);
          else checkedSet.add(idx);
          const updated = loadChecks();
          updated[recipe.slug] = Array.from(checkedSet);
          saveChecks(updated);
          listEl.innerHTML = renderIngredientsHtml();
          bindIngredientEvents();
        });
      });

      listEl.querySelectorAll("[data-show-ing]").forEach((btn) => {
        btn.addEventListener("click", (e) => {
          e.stopPropagation();
          const idx = Number(btn.getAttribute("data-show-ing"));
          const ing = (recipe.ingredients || [])[idx];
          if (!ing) return;
          onShowIngredient({
            zh: ing.zh,
            pinyin: ing.pinyin,
            vi: `${ing.vi} (${ing.amount}) — Xin hỏi nguyên liệu này ở đâu?`,
          });
        });
      });
    };

    bindIngredientEvents();

    document.getElementById("btn-show-all-ingredients").addEventListener("click", () => {
      const remaining = (recipe.ingredients || []).filter((_, idx) => !checkedSet.has(idx));
      const items = remaining.length ? remaining : recipe.ingredients || [];
      onShowIngredient({
        zh: items.map((i) => i.zh).join("、"),
        pinyin: items.map((i) => i.pinyin).join(" · "),
        vi: `Danh sách đi chợ (${recipe.name}): ${items.map((i) => `${i.vi} (${i.amount})`).join(", ")}`,
        isList: true,
      });
    });

    const recipeFbBtn = document.getElementById("btn-recipe-feedback");
    if (recipeFbBtn && ctx.onOpenFeedback) {
      recipeFbBtn.addEventListener("click", () => {
        ctx.onOpenFeedback({
          contextLabel: `Bếp Việt — ${recipe.name}`,
          originalContent: recipe.name,
        });
      });
    }
  }

  window.ALODAI_RECIPES = {
    renderRecipesList,
    renderRecipeDetail,
  };
})();
