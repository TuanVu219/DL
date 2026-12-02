"""Playwright E2E tests for 100% Offline Notes & Todo (Sổ tay du học sinh) on 360x800 and 390x844."""

from __future__ import annotations

import http.server
import json
import threading
from pathlib import Path

import pytest

WEB_ROOT = Path("web").resolve()
SUBPATH = "/DL"

MOCK_WEATHER = {
    "latitude": 25.0261,
    "longitude": 121.5275,
    "timezone": "Asia/Taipei",
    "current": {"temperature_2m": 24.0, "weather_code": 1, "is_day": 1},
    "daily": {
        "time": ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07"],
        "weather_code": [1, 0, 2, 3, 51, 61, 45],
        "temperature_2m_max": [26, 27, 25, 24, 22, 21, 23],
        "temperature_2m_min": [19, 20, 18, 18, 17, 16, 17],
        "precipitation_probability_max": [10, 10, 20, 30, 50, 70, 20],
    },
}


class _SubpathHandler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        if clean == SUBPATH:
            clean = SUBPATH + "/"
        if not clean.startswith(SUBPATH + "/"):
            return str(WEB_ROOT / "__FORBIDDEN_ROOT_PATH__")
        rel = clean[len(SUBPATH) + 1 :]
        if not rel or rel.endswith("/"):
            rel = rel + "index.html"
        return str(WEB_ROOT / rel)

    def log_message(self, format: str, *args) -> None:
        pass


@pytest.mark.parametrize("width,height", [(360, 800), (390, 844)])
def test_notes_offline_flow_templates_undo_and_persistence_playwright(width: int, height: int) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _SubpathHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()

    try:
        with sync_api.sync_playwright() as p:
            browser = None
            for ch in ("msedge", "chrome"):
                try:
                    browser = p.chromium.launch(channel=ch, headless=True)
                    break
                except Exception:
                    continue
            if browser is None:
                pytest.skip("No Chromium/Edge channel available for Playwright")

            ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=2)
            page = ctx.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.wait_for_selector("#btn-open-notes")

            # 1. Verify Home summary card fits inside viewport with zero horizontal overflow
            card_box = page.evaluate("""() => {
                const r = document.getElementById('btn-open-notes').getBoundingClientRect();
                return { left: r.left, right: r.right, width: r.width };
            }""")
            assert card_box["left"] >= 0 and card_box["right"] <= width + 1.0, f"Home notes card overflowed {width}: {card_box}"

            # 2. Open Notes view -> quick-add a todo
            page.locator("#btn-open-notes").click()
            page.wait_for_selector("#notes-quick-input")
            page.locator("#notes-quick-input").fill("Mua thẻ EasyCard mới")
            page.locator("#btn-notes-quick-add").click()
            assert page.locator("#notes-active-list .note-card").count() == 1

            # 3. Open Create modal -> verify Todo mode vs Note mode distinction + Save button visibility & z-index
            page.locator("#btn-notes-open-editor").click()
            page.wait_for_selector("#note-editor-modal:not(.hidden)")
            assert page.locator("#note-editor-heading").inner_text().strip() == "Tạo việc cần làm"
            assert page.locator("#btn-note-save").inner_text().strip() == "Lưu việc cần làm"
            assert page.locator("#note-due-section:not(.hidden)").count() == 1
            assert page.locator("#note-checklist-section:not(.hidden)").count() == 1

            # Verify Save button is inside viewport and modal sits above .bottom-nav (z-index)
            modal_layout = page.evaluate("""() => {
                const modal = document.getElementById('note-editor-modal');
                const nav = document.getElementById('bottom-nav');
                const saveBtn = document.getElementById('btn-note-save').getBoundingClientRect();
                return {
                    modalZ: Number(getComputedStyle(modal).zIndex || 0),
                    navZ: Number(getComputedStyle(nav).zIndex || 0),
                    saveBottom: saveBtn.bottom,
                    saveTop: saveBtn.top,
                };
            }""")
            assert modal_layout["modalZ"] > modal_layout["navZ"], f"Modal z-index not above bottom-nav: {modal_layout}"
            assert modal_layout["saveBottom"] <= height + 1.0, f"Save button clipped below {height}: {modal_layout}"

            # Switch to "Ghi chú" tab -> cat, dueDate & checklist MUST be hidden, button text -> "Lưu ghi chú"
            page.locator("[data-edit-type='note']").click()
            assert page.locator("#note-editor-heading").inner_text().strip() == "Tạo ghi chú mới"
            assert page.locator("#btn-note-save").inner_text().strip() == "Lưu ghi chú"
            assert page.locator("#note-cat-section.hidden").count() == 1
            assert page.locator("#note-due-section.hidden").count() == 1
            assert page.locator("#note-checklist-section.hidden").count() == 1
            assert "Địa chỉ KTX" in (page.locator("#note-edit-title").get_attribute("placeholder") or "")

            # Switch back to "Việc cần làm" -> create Todo with 2 checklist sub-steps, due Today, and Pinned
            page.locator("[data-edit-type='todo']").click()
            page.locator("#note-edit-title").fill("Nộp hồ sơ học bổng")
            page.locator("#note-edit-detail").fill("Phòng sinh viên quốc tế trước 17h")
            page.locator("[data-edit-cat='giay-to']").click()
            page.locator(".note-date-chip", has_text="Hôm nay").click()
            page.locator("#note-step-input").fill("Hộ chiếu")
            page.locator("#btn-note-add-step").click()
            page.locator("#note-step-input").fill("Ảnh thẻ 2 inch")
            page.locator("#btn-note-add-step").click()
            page.locator("#note-edit-pin").check()
            page.locator("#btn-note-save").click()
            page.wait_for_selector("#note-editor-modal", state="hidden")

            # Pinned item must appear FIRST with "Hôm nay" badge & "0/2 bước" checklist
            first_card = page.locator("#notes-active-list .note-card").first
            first_card_txt = first_card.inner_text()
            assert "Nộp hồ sơ học bổng" in first_card_txt
            assert "Hôm nay" in first_card_txt
            assert "Giấy tờ" in first_card_txt
            assert "0/2 bước" in first_card_txt
            assert "Đã xong 0/2 việc" in page.locator("#notes-progress-slot").inner_text()

            # Tick 1st checklist sub-step -> "1/2 bước"
            first_card.locator("[data-step-toggle]").first.click()
            assert "1/2 bước" in page.locator("#notes-active-list .note-card").first.inner_text()

            # Also create an Overdue todo (yesterday) to verify "Quá hạn" badge
            yesterday_iso = page.evaluate("() => window.ALODAI_NOTES.addDaysIso(-2)")
            page.locator("#btn-notes-open-editor").click()
            page.wait_for_selector("#note-editor-modal:not(.hidden)")
            page.locator("#note-edit-title").fill("Trả sách thư viện")
            page.locator("[data-edit-cat='hoc-tap']").click()
            page.locator("#note-edit-due").fill(yesterday_iso)
            page.locator("#btn-note-save").click()
            page.wait_for_selector("#note-editor-modal", state="hidden")
            assert "Quá hạn 2 ngày" in page.locator("#notes-active-list").inner_text()

            # 4. Filter by category ("Giấy tờ") & search keyword
            page.locator("[data-notes-cat='giay-to']").click()
            assert page.locator("#notes-active-list .note-card").count() == 1
            page.locator("[data-notes-cat='all']").click()
            assert page.locator("#notes-active-list .note-card").count() == 3

            page.locator("#notes-search-input").fill("thư viện")
            assert page.locator("#notes-active-list .note-card").count() == 1
            page.locator("#btn-notes-search-clear").click()
            assert page.locator("#notes-active-list .note-card").count() == 3

            # 5. Tick 1 todo done -> moves to collapsed "Đã hoàn thành (1)" & updates Home count
            page.locator("[data-note-toggle]").first.click()
            assert page.locator("#notes-active-list .note-card").count() == 2
            assert "Đã hoàn thành (1)" in page.locator("#notes-completed-section").inner_text()

            # Navigate back to Home -> verify Home card shows "2 việc chưa xong"
            page.go_back()
            page.wait_for_selector("#home-notes-count")
            assert "2 việc chưa xong" in page.locator("#home-notes-count").inner_text()

            # 6. Re-open Notes -> delete 1 item -> Undo toast appears -> click "Hoàn tác" restores it
            page.locator("#btn-open-notes").click()
            page.wait_for_selector("#notes-active-list .note-card")
            before_del = page.locator("#notes-active-list .note-card").count()
            page.locator("[data-note-delete]").first.click()
            page.wait_for_selector("#notes-undo-toast:not(.hidden)")
            assert page.locator("#notes-active-list .note-card").count() == before_del - 1

            page.locator("#btn-notes-undo").click()
            page.wait_for_selector("#notes-undo-toast", state="hidden")
            assert page.locator("#notes-active-list .note-card").count() == before_del

            # 7. Add 1 item from "Mẫu DHS" -> reload page -> verify 100% persistence in localStorage
            page.locator("#btn-open-dhs-templates").click()
            page.wait_for_selector("#note-templates-modal:not(.hidden)")
            page.locator("[data-add-tpl='0']").click()
            page.wait_for_selector("#note-templates-modal", state="hidden")
            assert "Gia hạn thẻ cư trú ARC" in page.locator("#notes-active-list").inner_text()

            page.reload(wait_until="networkidle")
            page.wait_for_selector("#home-notes-count")
            assert "3 việc chưa xong" in page.locator("#home-notes-count").inner_text()
            saved_len = page.evaluate("() => JSON.parse(localStorage.getItem('alodai_notes_v1') || '[]').length")
            assert saved_len == 4

            # 8. Switch to "Ghi chú" tab -> verify strict separation, Notepad form, Read-only Viewer, Edit & Reload persistence
            page.locator("#btn-open-notes").click()
            page.wait_for_selector("#notes-mode-tabs")
            assert page.locator("[data-notes-tab='todo'].active").count() == 1
            assert page.locator("#notes-active-list .note-card.is-todo").count() == 3

            page.locator("[data-notes-tab='note']").click()
            assert page.locator("[data-notes-tab='note'].active").count() == 1
            assert page.locator("#notes-todo-controls.hidden").count() == 1
            assert page.locator("#notes-active-list .note-card").count() == 0  # Todos must NOT show in Ghi chú tab!

            page.locator("#btn-notes-new-note").click()
            page.wait_for_selector("#note-editor-modal:not(.hidden)")
            assert page.locator("#note-cat-section.hidden").count() == 1
            assert page.locator("#note-due-section.hidden").count() == 1
            assert page.locator("#note-checklist-section.hidden").count() == 1
            page.locator("#note-edit-title").fill("Địa chỉ KTX NTNU")
            page.locator("#note-edit-detail").fill("Dòng 1: 106 台北市大安區\nDòng 2: Phòng 402B")
            page.locator("#btn-note-save").click()
            page.wait_for_selector("#note-editor-modal", state="hidden")

            assert page.locator("#notes-active-list .note-card.is-notepad").count() == 1
            assert "Địa chỉ KTX NTNU" in page.locator("#notes-active-list").inner_text()

            # Click note card -> Read-only Viewer opens with Sao chép, Chỉnh sửa, Xóa -> click Chỉnh sửa -> update & reload
            page.locator("[data-note-view]").first.click()
            page.wait_for_selector("#note-viewer-modal:not(.hidden)")
            assert "Phòng 402B" in page.locator("#note-viewer-content").inner_text()
            assert page.locator("#btn-viewer-copy").count() == 1
            assert page.locator("#btn-viewer-edit").count() == 1
            assert page.locator("#btn-viewer-delete").count() == 1

            page.locator("#btn-viewer-edit").click()
            page.wait_for_selector("#note-editor-modal:not(.hidden)")
            page.locator("#note-edit-detail").fill("Dòng 1: 106 台北市大安區\nDòng 2: Phòng 505A")
            page.locator("#btn-note-save").click()
            page.wait_for_selector("#note-editor-modal", state="hidden")

            page.reload(wait_until="networkidle")
            page.locator("#btn-open-notes").click()
            page.locator("[data-notes-tab='note']").click()
            assert "Phòng 505A" in page.locator("#notes-active-list").inner_text()
            assert not errors, f"Console/page errors: {errors}"

            browser.close()
    finally:
        server.shutdown()


def test_note_edit_from_viewer_updates_list_and_reopen_viewer_playwright() -> None:
    sync_api = pytest.importorskip("playwright.sync_api")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _SubpathHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()

    try:
        with sync_api.sync_playwright() as p:
            browser = None
            for ch in ("msedge", "chrome"):
                try:
                    browser = p.chromium.launch(channel=ch, headless=True)
                    break
                except Exception:
                    continue
            if browser is None:
                pytest.skip("No Chromium/Edge channel available for Playwright")

            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            page = ctx.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route(
                "https://api.open-meteo.com/v1/forecast*",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(MOCK_WEATHER)
                ),
            )

            page.goto(f"http://127.0.0.1:{port}{SUBPATH}/", wait_until="networkidle")
            page.locator("#btn-open-notes").click()
            page.locator("[data-notes-tab='note']").click()

            # 1. Create note "Đổ rác" / "Đổ rác hôm nay"
            page.locator("#btn-notes-new-note").click()
            page.wait_for_selector("#note-editor-modal:not(.hidden)")
            page.locator("#note-edit-title").fill("Đổ rác")
            page.locator("#note-edit-detail").fill("Đổ rác hôm nay")
            page.locator("#btn-note-save").click()
            page.wait_for_selector("#note-editor-modal", state="hidden")
            assert "Đổ rác hôm nay" in page.locator("#notes-active-list").inner_text()

            # 2. Open Viewer -> click "Chỉnh sửa" -> edit to long multi-line text -> click "Lưu ghi chú"
            page.locator("[data-note-view]").first.click()
            page.wait_for_selector("#note-viewer-modal:not(.hidden)")
            page.locator("#btn-viewer-edit").click()
            page.wait_for_selector("#note-editor-modal:not(.hidden)")

            new_body = "Xe rác đến lúc 20:30 thứ 2, 4, 6\nDùng túi rác xanh Đài Bắc (專用垃圾袋)\nPhân loại rác tái chế riêng"
            page.locator("#note-edit-detail").fill(new_body)
            page.locator("#btn-note-save").click()
            page.wait_for_timeout(200)

            # Both Editor AND Viewer must be closed cleanly (no stale Viewer popping back up!)
            assert page.locator("#note-editor-modal.hidden").count() == 1
            assert page.locator("#note-viewer-modal.hidden").count() == 1

            # List immediately shows new text, NOT old "Đổ rác hôm nay"
            list_txt = page.locator("#notes-active-list").inner_text()
            assert "Xe rác đến lúc 20:30" in list_txt
            assert "Đổ rác hôm nay" not in list_txt

            # Re-open Viewer -> displays fresh saved text, NOT old text
            page.locator("[data-note-view]").first.click()
            page.wait_for_selector("#note-viewer-modal:not(.hidden)")
            viewer_txt = page.locator("#note-viewer-content").inner_text()
            assert "Phân loại rác tái chế riêng" in viewer_txt
            assert "Đổ rác hôm nay" not in viewer_txt

            # Reload page -> still shows new text cleanly
            page.reload(wait_until="networkidle")
            page.locator("#btn-open-notes").click()
            page.locator("[data-notes-tab='note']").click()
            page.locator("[data-note-view]").first.click()
            page.wait_for_selector("#note-viewer-modal:not(.hidden)")
            assert "Phân loại rác tái chế riêng" in page.locator("#note-viewer-content").inner_text()
            assert "Đổ rác hôm nay" not in page.locator("#note-viewer-content").inner_text()
            assert not errors, f"Page errors: {errors}"

            browser.close()
    finally:
        server.shutdown()
