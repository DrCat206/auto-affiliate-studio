from __future__ import annotations

from datetime import datetime, timezone

from studio.models import Product
from studio.queue_store import QueueStore

EVERGREEN_ANGLES = (
    "Góc nhìn: Mẹo tiết kiệm cho dân văn phòng đi làm hằng ngày",
    "Góc nhìn: Cách săn ưu đãi cực hời dành riêng cho học sinh sinh viên",
    "Góc nhìn: Gợi ý combo đi cùng nhóm bạn hoặc người yêu dịp cuối tuần",
    "Góc nhìn: Hướng dẫn lấy ưu đãi nhanh trong 10 giây cực dễ cho người mới",
    "Góc nhìn: So sánh chi phí khi mua giá gốc và khi áp dụng mã giảm giá",
    "Góc nhìn: Top lý do ai hay uống cà phê / mua sắm nên lưu sẵn link này",
    "Góc nhìn: Deal hời đầu tuần giúp khởi động năng lượng mà không đau ví",
    "Góc nhìn: Bí quyết tận dụng ưu đãi Thứ 3 và Thứ 5 ít người để ý",
)


def _is_real_affiliate_url(url: str) -> bool:
    lower = url.strip().lower()
    if not lower.startswith(("http://", "https://")):
        return False
    return "sample-" not in lower and "example.com" not in lower


def build_evergreen_product(
    store: QueueStore,
    day_index: int | None = None,
) -> Product | None:
    products = store.load_products()
    real_products = [p for p in products if _is_real_affiliate_url(p.affiliate_url)]
    pool = real_products or products
    if not pool:
        return None

    now = datetime.now(timezone.utc)
    idx = day_index if day_index is not None else now.timetuple().tm_yday
    base = pool[idx % len(pool)]
    angle = EVERGREEN_ANGLES[idx % len(EVERGREEN_ANGLES)]
    stamp = now.strftime("%Y%m%d_%H%M%S")

    return Product(
        id=f"auto_{base.id}_{stamp}",
        title=base.title,
        affiliate_url=base.affiliate_url,
        price_vnd=base.price_vnd,
        image_url=base.image_url,
        category=base.category,
        notes=f"{base.notes} | {angle}".strip(" |"),
    )
