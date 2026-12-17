from pathlib import Path

from studio.models import DraftContent, DraftRecord, Product
from studio.queue_store import QueueStore


def test_pick_evergreen_campaign_creates_new_angle_when_queue_exhausted(tmp_path: Path) -> None:
    from studio.autopilot import build_evergreen_product

    csv_path = tmp_path / "products.csv"
    csv_path.write_text(
        "id,title,affiliate_url,price_vnd,image_url,category,notes\n"
        "sp001,Mẫu cũ,https://shope.ee/sample-old,100000,,Decor,Sample\n"
        "sp004,Voucher Highlands Coffee Mua 1 Tặng 1,https://shorten.asia/NhmUssyC,,,Săn Deal & Voucher,Lấy mã Zalo\n",
        encoding="utf-8",
    )
    store = QueueStore(csv_path, tmp_path / "state.json")
    for p in store.load_products():
        store.save_draft(
            DraftRecord(
                draft_id=f"draft_{p.id}",
                product=p,
                content=DraftContent(
                    slug=f"slug-{p.id}",
                    pin_title="t",
                    pin_subtitle="s",
                    pin_description="d",
                    blog_title="b",
                    blog_intro="i",
                    blog_bullets=["x"],
                    blog_verdict="v",
                    hashtags=["#deal"],
                ),
                pin_image_path="x.png",
                status="published",
            )
        )

    assert store.get_next_unprocessed() is None

    # Autopilot phải tự ưu tiên link thật (bỏ qua link sample) và tạo 1 góc nội dung mới
    next_prod = build_evergreen_product(store, day_index=0)
    assert next_prod is not None
    assert next_prod.affiliate_url == "https://shorten.asia/NhmUssyC"
    assert next_prod.id.startswith("auto_")
    assert "Highlands" in next_prod.title


def test_build_evergreen_product_rotates_angles_by_day_index(tmp_path: Path) -> None:
    from studio.autopilot import build_evergreen_product

    csv_path = tmp_path / "products.csv"
    csv_path.write_text(
        "id,title,affiliate_url,price_vnd,image_url,category,notes\n"
        "sp004,Voucher Highlands Coffee,https://shorten.asia/NhmUssyC,,,Săn Deal & Voucher,Lấy mã Zalo\n",
        encoding="utf-8",
    )
    store = QueueStore(csv_path, tmp_path / "state.json")
    p0 = build_evergreen_product(store, day_index=0)
    p1 = build_evergreen_product(store, day_index=1)
    assert p0 is not None and p1 is not None
    assert p0.notes != p1.notes
