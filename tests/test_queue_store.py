import json
from pathlib import Path

from studio.models import DraftContent, DraftRecord, Product
from studio.queue_store import QueueStore


def _write_sample_csv(csv_path: Path) -> None:
    csv_path.write_text(
        "id,title,affiliate_url,price_vnd,image_url,category,notes\n"
        "sp001,Đèn LED Treo Màn Hình,https://shope.ee/1,429000,,Decor góc làm việc,Chống chói\n"
        "sp002,Kệ Nâng Màn Hình Gỗ,https://shope.ee/2,185000,,Decor góc làm việc,Gọn bàn\n",
        encoding="utf-8",
    )


def _sample_content(slug: str = "den-led-treo-man-hinh") -> DraftContent:
    return DraftContent(
        slug=slug,
        pin_title="Đèn LED Treo Màn Hình Đáng Mua",
        pin_subtitle="Góc làm việc sáng đẹp, không chói mắt",
        pin_description="Giải pháp chiếu sáng bàn làm việc tối giản.",
        blog_title="Review Đèn LED Treo Màn Hình Chống Chói",
        blog_intro="Nếu bạn hay làm việc tối, đây là món đồ nâng cấp góc máy rõ rệt nhất.",
        blog_bullets=["Không chiếm diện tích bàn", "3 chế độ màu ánh sáng", "Giá hợp lý"],
        blog_verdict="Rất đáng đầu tư cho dân văn phòng và học sinh sinh viên.",
        hashtags=["#decor", "#goclamviec", "#shopee"],
        template_name="pin_review.html",
    )


def test_get_next_unprocessed_skips_already_tracked_products(tmp_path: Path) -> None:
    csv_path = tmp_path / "products.csv"
    state_path = tmp_path / "state.json"
    _write_sample_csv(csv_path)

    store = QueueStore(csv_path, state_path)
    first = store.get_next_unprocessed()
    assert first is not None
    assert first.id == "sp001"

    draft = DraftRecord(
        draft_id="draft_sp001",
        product=first,
        content=_sample_content(),
        pin_image_path=str(tmp_path / "sp001.png"),
        status="pending",
    )
    store.save_draft(draft)

    second = store.get_next_unprocessed()
    assert second is not None
    assert second.id == "sp002"


def test_transition_status_is_idempotent_prevents_double_publish(tmp_path: Path) -> None:
    csv_path = tmp_path / "products.csv"
    state_path = tmp_path / "state.json"
    _write_sample_csv(csv_path)

    store = QueueStore(csv_path, state_path)
    prod = store.get_next_unprocessed()
    assert prod is not None
    draft = DraftRecord(
        draft_id="draft_sp001",
        product=prod,
        content=_sample_content(),
        pin_image_path=str(tmp_path / "sp001.png"),
        status="pending",
    )
    store.save_draft(draft)

    first_transition = store.transition_status(
        "draft_sp001",
        expected="pending",
        target="published",
        blog_url="https://example.com/posts/den-led.html",
        pin_id="pin_123",
    )
    assert first_transition is not None
    assert first_transition.status == "published"
    assert first_transition.pin_id == "pin_123"

    # Clicking Approve a second time must return None and not overwrite
    duplicate_transition = store.transition_status(
        "draft_sp001",
        expected="pending",
        target="published",
        pin_id="pin_999",
    )
    assert duplicate_transition is None
    saved = store.get_draft("draft_sp001")
    assert saved is not None
    assert saved.pin_id == "pin_123"


def test_atomic_save_preserves_valid_json(tmp_path: Path) -> None:
    csv_path = tmp_path / "products.csv"
    state_path = tmp_path / "state.json"
    _write_sample_csv(csv_path)

    store = QueueStore(csv_path, state_path)
    prod = store.get_next_unprocessed()
    assert prod is not None
    store.save_draft(
        DraftRecord(
            draft_id="draft_sp001",
            product=prod,
            content=_sample_content(),
            pin_image_path="out.png",
            status="published",
            blog_url="https://example.com/posts/a.html",
        )
    )

    raw = json.loads(state_path.read_text(encoding="utf-8"))
    assert "drafts" in raw
    assert "draft_sp001" in raw["drafts"]
    assert len(store.list_published()) == 1


def test_add_product_appends_to_csv_with_auto_id_and_stats(tmp_path: Path) -> None:
    csv_path = tmp_path / "products.csv"
    state_path = tmp_path / "state.json"
    _write_sample_csv(csv_path)

    store = QueueStore(csv_path, state_path)
    added = store.add_product(
        title="Giá Đỡ Laptop Nhôm Gấp Gọn",
        affiliate_url="https://go.isclix.com/sample-laptop",
        price_vnd="129000",
        notes="Nâng cao màn hình chống mỏi cổ",
    )
    assert added.id == "sp003"
    assert len(store.load_products()) == 3
    stats = store.get_stats()
    assert stats == {"total_products": 3, "unprocessed": 3, "pending": 0, "published": 0, "rejected": 0}
