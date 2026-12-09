from __future__ import annotations

import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from studio.models import DraftRecord
from studio.pin_designer import format_vnd


def publish_blog_post(
    draft: DraftRecord,
    all_published: list[DraftRecord],
    site_dir: Path,
    templates_dir: Path,
    base_url: str,
) -> tuple[str, str]:
    posts_dir = site_dir / "posts"
    assets_dir = site_dir / "assets"
    posts_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    slug = draft.content.slug
    src_img = Path(draft.pin_image_path)
    dest_img = assets_dir / f"{slug}.png"
    if src_img.exists():
        shutil.copy2(src_img, dest_img)

    clean_base = base_url.rstrip("/")
    blog_url = f"{clean_base}/posts/{slug}.html"
    image_public_url = f"{clean_base}/assets/{slug}.png"

    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )

    post_html = env.get_template("blog_post.html").render(
        draft=draft,
        formatted_price=format_vnd(draft.product.price_vnd),
        image_public_url=image_public_url,
    )
    (posts_dir / f"{slug}.html").write_text(post_html, encoding="utf-8")

    # Đảm bảo bài vừa đăng xuất hiện trên trang chủ và không bị trùng slug
    merged: dict[str, DraftRecord] = {draft.content.slug: draft}
    for item in all_published:
        if item.content.slug not in merged:
            merged[item.content.slug] = item

    index_html = env.get_template("blog_index.html").render(posts=list(merged.values()))
    (site_dir / "index.html").write_text(index_html, encoding="utf-8")

    return blog_url, image_public_url
