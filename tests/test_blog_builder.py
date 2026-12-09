from pathlib import Path

from studio.blog_builder import publish_blog_post
from studio.models import DraftContent, DraftRecord, Product

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"


def _make_draft(tmp_path: Path, title: str = "Đèn LED Treo Màn Hình") -> DraftRecord:
    pin_png = tmp_path / "draft_sp001.png"
    pin_png.write_bytes(b"\x89PNG\r\n\x1a\nfake")
    product = Product(
        id="sp001",
        title=title,
        affiliate_url="https://shope.ee/my-aff-link",
        price_vnd="429000",
        category="Decor góc làm việc",
    )
    content = DraftContent(
        slug="den-led-treo-man-hinh",
        pin_title="Đèn LED Treo Màn Hình",
        pin_subtitle="Sáng đẹp, gọn gàng",
        pin_description="Mô tả Pinterest",
        blog_title=f"Review {title}",
        blog_intro="Rất tiện cho góc làm việc nhỏ.",
        blog_bullets=["Không tốn chỗ", "3 chế độ sáng"],
        blog_verdict="Nên mua cho người hay làm việc tối.",
        hashtags=["#decor", "#shopee"],
        template_name="pin_review.html",
    )
    return DraftRecord(
        draft_id="draft_sp001",
        product=product,
        content=content,
        pin_image_path=str(pin_png),
        status="published",
    )


def test_publish_blog_post_creates_post_and_index_with_shopee_cta(tmp_path: Path) -> None:
    site_dir = tmp_path / "site"
    draft = _make_draft(tmp_path)

    blog_url, image_public_url = publish_blog_post(
        draft=draft,
        all_published=[draft],
        site_dir=site_dir,
        templates_dir=TEMPLATES_DIR,
        base_url="https://demo.github.io/studio",
    )

    assert blog_url == "https://demo.github.io/studio/posts/den-led-treo-man-hinh.html"
    assert image_public_url == "https://demo.github.io/studio/assets/den-led-treo-man-hinh.png"

    post_file = site_dir / "posts" / "den-led-treo-man-hinh.html"
    index_file = site_dir / "index.html"
    asset_file = site_dir / "assets" / "den-led-treo-man-hinh.png"
    assert post_file.exists()
    assert index_file.exists()
    assert asset_file.exists()

    post_html = post_file.read_text(encoding="utf-8")
    assert "https://shope.ee/my-aff-link" in post_html
    assert 'rel="nofollow sponsored noopener"' in post_html
    assert "429.000đ" in post_html

    index_html = index_file.read_text(encoding="utf-8")
    assert "posts/den-led-treo-man-hinh.html" in index_html


def test_publish_blog_post_escapes_special_characters(tmp_path: Path) -> None:
    site_dir = tmp_path / "site"
    draft = _make_draft(tmp_path, title='Kệ <script>alert("x")</script> & Gỗ')

    publish_blog_post(
        draft=draft,
        all_published=[draft],
        site_dir=site_dir,
        templates_dir=TEMPLATES_DIR,
        base_url="https://demo.github.io/studio",
    )

    post_html = (site_dir / "posts" / "den-led-treo-man-hinh.html").read_text(encoding="utf-8")
    assert "<script>alert" not in post_html
    assert "&lt;script&gt;" in post_html
