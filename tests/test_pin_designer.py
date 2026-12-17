import asyncio
import struct
from pathlib import Path

from studio.models import DraftContent, Product
from studio.pin_designer import render_pin_html, render_pin_image

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"


def _sample_product(title: str = "Đèn LED Treo Màn Hình", image_url: str = "") -> Product:
    return Product(
        id="sp001",
        title=title,
        affiliate_url="https://shope.ee/sample",
        price_vnd="429000",
        image_url=image_url,
        category="Decor góc làm việc",
        notes="3 chế độ ánh sáng",
    )


def _sample_content(pin_title: str = "Đèn LED Treo Màn Hình Gọn Gàng") -> DraftContent:
    return DraftContent(
        slug="den-led-treo-man-hinh",
        pin_title=pin_title,
        pin_subtitle="Góc làm việc sáng đẹp, bảo vệ mắt mỗi tối",
        pin_description="Giải pháp chiếu sáng bàn làm việc tối giản.",
        blog_title="Review Đèn LED Treo Màn Hình",
        blog_intro="Rất tiện cho bàn nhỏ.",
        blog_bullets=["Tiết kiệm không gian", "3 chế độ màu", "Không chói màn hình"],
        blog_verdict="Đáng mua.",
        hashtags=["#decor", "#goclamviec"],
        template_name="pin_review.html",
    )


def _read_png_dimensions(png_path: Path) -> tuple[int, int]:
    data = png_path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def test_render_pin_html_escapes_html_injection() -> None:
    product = _sample_product(title='Đèn <script>alert("xss")</script> & Decor')
    content = _sample_content(pin_title='<img src=x onerror=alert(1)> Siêu Gọn')
    html = render_pin_html(product, content, TEMPLATES_DIR)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "<img src=x onerror=alert(1)>" not in html
    assert "&lt;img src=x onerror=alert(1)&gt;" in html


def test_render_pin_html_handles_missing_image_url_with_fallback() -> None:
    html = render_pin_html(_sample_product(image_url=""), _sample_content(), TEMPLATES_DIR)
    assert "visual-fallback" in html
    assert "Decor góc làm việc" in html


def test_render_pin_image_creates_1000x1500_png(tmp_path: Path) -> None:
    out_png = tmp_path / "pin_sp001.png"
    result = render_pin_image(_sample_product(), _sample_content(), out_png, TEMPLATES_DIR)
    assert result == out_png
    assert out_png.exists()
    assert _read_png_dimensions(out_png) == (1000, 1500)


def test_render_pin_image_works_inside_running_asyncio_loop_via_to_thread(tmp_path: Path) -> None:
    out_png = tmp_path / "pin_async.png"

    async def _run() -> Path:
        return await asyncio.to_thread(
            render_pin_image, _sample_product(), _sample_content(), out_png, TEMPLATES_DIR
        )

    result = asyncio.run(_run())
    assert result == out_png
    assert _read_png_dimensions(out_png) == (1000, 1500)
