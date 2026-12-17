from pathlib import Path

from studio.models import DraftContent, DraftRecord, Product, PublishResult
from studio.pipeline import execute_cloud_action
from studio.queue_store import QueueStore


def _make_store(tmp_path: Path) -> QueueStore:
    csv_path = tmp_path / "products.csv"
    csv_path.write_text(
        "id,title,affiliate_url,price_vnd,image_url,category,notes\n"
        "sp004,Voucher Highlands Coffee,https://shorten.asia/NhmUssyC,,,Săn Deal,Lấy mã Zalo\n",
        encoding="utf-8",
    )
    store = QueueStore(csv_path, tmp_path / "state.json")
    product = store.load_products()[0]
    store.save_draft(
        DraftRecord(
            draft_id="draft_sp004",
            product=product,
            content=DraftContent(
                slug="voucher-highlands",
                pin_title="Voucher Highlands Mua 1 Tặng 1",
                pin_subtitle="Miễn phí qua Zalo",
                pin_description="Mô tả",
                blog_title="Cách Lấy Mã Highlands",
                blog_intro="Intro",
                blog_bullets=["Miễn phí"],
                blog_verdict="Nên dùng",
                hashtags=["#highlands"],
            ),
            pin_image_path=str(tmp_path / "pin.png"),
            status="pending",
        )
    )
    return store


def test_execute_cloud_action_approve_publishes_and_returns_message(tmp_path: Path) -> None:
    store = _make_store(tmp_path)

    def fake_pub(draft: DraftRecord) -> tuple[str, PublishResult]:
        return (
            "https://drcat206.github.io/auto-affiliate-studio/posts/voucher-highlands.html",
            PublishResult(
                ok=True,
                pin_id="",
                dry_run=False,
                youtube_url="https://youtube.com/shorts/xyz123",
                youtube_dry_run=False,
                video_path=str(tmp_path / "draft_sp004.mp4"),
            ),
        )

    reply, new_draft, video_path = execute_cloud_action(
        action="approve",
        draft_id="draft_sp004",
        store=store,
        publisher_fn=fake_pub,
        regen_fn=lambda d: d,
        autopilot_fn=lambda: None,
    )
    assert "Đã đăng thành công" in reply
    assert "https://youtube.com/shorts/xyz123" in reply
    assert new_draft is None
    assert video_path == str(tmp_path / "draft_sp004.mp4")


def test_execute_cloud_action_next_triggers_autopilot(tmp_path: Path) -> None:
    store = _make_store(tmp_path)
    existing = store.get_draft("draft_sp004")
    assert existing is not None

    reply, new_draft, video_path = execute_cloud_action(
        action="next",
        draft_id="",
        store=store,
        publisher_fn=lambda d: ("", PublishResult(ok=True, pin_id="")),
        regen_fn=lambda d: d,
        autopilot_fn=lambda: existing,
    )
    assert "Đã tạo bản nháp" in reply
    assert new_draft is existing
    assert video_path == ""
