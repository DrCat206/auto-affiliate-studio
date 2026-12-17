from pathlib import Path

from studio.models import DraftContent, DraftRecord, Product, PublishResult
from studio.queue_store import QueueStore
from studio.telegram_bot import build_approval_keyboard, handle_decision, parse_add_command


def _setup_store_with_pending(tmp_path: Path) -> tuple[QueueStore, DraftRecord]:
    csv_path = tmp_path / "products.csv"
    csv_path.write_text(
        "id,title,affiliate_url,price_vnd,image_url,category,notes\n"
        "sp001,Đèn LED Treo Màn Hình,https://shope.ee/1,429000,,Decor góc làm việc,Chống chói\n",
        encoding="utf-8",
    )
    store = QueueStore(csv_path, tmp_path / "state.json")
    product = store.get_next_unprocessed()
    assert product is not None
    draft = DraftRecord(
        draft_id="draft_sp001",
        product=product,
        content=DraftContent(
            slug="den-led-treo-man-hinh",
            pin_title="Đèn LED Treo Màn Hình",
            pin_subtitle="Gọn đẹp",
            pin_description="Mô tả",
            blog_title="Review Đèn LED",
            blog_intro="Intro",
            blog_bullets=["Gọn"],
            blog_verdict="Nên mua",
            hashtags=["#decor"],
        ),
        pin_image_path=str(tmp_path / "pin.png"),
        status="pending",
    )
    store.save_draft(draft)
    return store, draft


def test_build_approval_keyboard_has_three_vietnamese_actions() -> None:
    keyboard = build_approval_keyboard("draft_sp001")
    buttons = [btn for row in keyboard.inline_keyboard for btn in row]
    callback_data = [btn.callback_data for btn in buttons]
    assert callback_data == [
        "approve:draft_sp001",
        "regen:draft_sp001",
        "reject:draft_sp001",
    ]


def test_handle_decision_approve_publishes_once_and_ignores_duplicate(tmp_path: Path) -> None:
    store, _ = _setup_store_with_pending(tmp_path)
    publish_calls = 0

    def fake_publish(draft: DraftRecord) -> tuple[str, PublishResult]:
        nonlocal publish_calls
        publish_calls += 1
        return "https://demo.github.io/posts/a.html", PublishResult(ok=True, pin_id="pin_42", dry_run=True)

    def fake_regen(draft: DraftRecord) -> DraftRecord:
        raise AssertionError("Không được gọi regen khi approve")

    msg1 = handle_decision("approve", "draft_sp001", store, fake_publish, fake_regen)
    msg2 = handle_decision("approve", "draft_sp001", store, fake_publish, fake_regen)

    assert publish_calls == 1
    assert "Đã đăng thành công" in msg1
    assert "đã được xử lý trước đó" in msg2
    saved = store.get_draft("draft_sp001")
    assert saved is not None
    assert saved.status == "published"


def test_handle_decision_reject_marks_rejected_without_publishing(tmp_path: Path) -> None:
    store, _ = _setup_store_with_pending(tmp_path)

    def fake_publish(draft: DraftRecord) -> tuple[str, PublishResult]:
        raise AssertionError("Không được đăng khi reject")

    def fake_regen(draft: DraftRecord) -> DraftRecord:
        raise AssertionError("Không được regen khi reject")

    msg = handle_decision("reject", "draft_sp001", store, fake_publish, fake_regen)
    assert "Đã bỏ qua" in msg
    saved = store.get_draft("draft_sp001")
    assert saved is not None
    assert saved.status == "rejected"


def test_handle_decision_regen_replaces_draft_content(tmp_path: Path) -> None:
    store, draft = _setup_store_with_pending(tmp_path)

    def fake_publish(d: DraftRecord) -> tuple[str, PublishResult]:
        raise AssertionError("Không được đăng khi regen")

    def fake_regen(d: DraftRecord) -> DraftRecord:
        updated_content = DraftContent(
            slug="den-led-phien-ban-2",
            pin_title="Phiên Bản Mới Hấp Dẫn Hơn",
            pin_subtitle="Gọn đẹp hơn",
            pin_description="Mô tả mới",
            blog_title="Review Mới",
            blog_intro="Intro mới",
            blog_bullets=["Mới 1"],
            blog_verdict="Rất đáng mua",
            hashtags=["#decor"],
        )
        new_draft = DraftRecord(
            draft_id=d.draft_id,
            product=d.product,
            content=updated_content,
            pin_image_path=d.pin_image_path,
            status="pending",
        )
        store.save_draft(new_draft)
        return new_draft

    msg = handle_decision("regen", draft.draft_id, store, fake_publish, fake_regen)
    assert "Đã tạo lại bản nháp mới" in msg
    saved = store.get_draft(draft.draft_id)
    assert saved is not None
    assert saved.content.pin_title == "Phiên Bản Mới Hấp Dẫn Hơn"
    assert saved.status == "pending"


def test_parse_add_command_extracts_fields() -> None:
    parsed = parse_add_command("Đèn Bàn Học | https://go.isclix.com/abc | 199000 | Sáng dịu mắt")
    assert parsed == {
        "title": "Đèn Bàn Học",
        "affiliate_url": "https://go.isclix.com/abc",
        "price_vnd": "199000",
        "notes": "Sáng dịu mắt",
    }
    assert parse_add_command("thiếu link") is None
