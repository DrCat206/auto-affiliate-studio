from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from studio.models import DraftContent, Product


def format_vnd(price_raw: str) -> str:
    digits = "".join(ch for ch in str(price_raw) if ch.isdigit())
    if not digits:
        return ""
    return f"{int(digits):,}đ".replace(",", ".")


def render_pin_html(product: Product, content: DraftContent, templates_dir: Path) -> str:
    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template_name = content.template_name
    if not (templates_dir / template_name).exists():
        template_name = "pin_review.html"
    template = env.get_template(template_name)
    return template.render(
        product=product,
        content=content,
        formatted_price=format_vnd(product.price_vnd),
    )


def _launch_browser(playwright):
    # Thử dùng Chromium tích hợp; nếu chưa tải thì dùng Microsoft Edge hoặc Chrome sẵn có trên Windows
    for kwargs in (
        {"headless": True},
        {"headless": True, "channel": "msedge"},
        {"headless": True, "channel": "chrome"},
    ):
        try:
            return playwright.chromium.launch(**kwargs)
        except Exception:
            continue
    raise RuntimeError(
        "Không tìm thấy trình duyệt Chromium/Edge/Chrome. Hãy chạy: playwright install chromium"
    )


def render_pin_image(
    product: Product,
    content: DraftContent,
    output_path: Path,
    templates_dir: Path,
) -> Path:
    from playwright.sync_api import sync_playwright

    html = render_pin_html(product, content, templates_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = _launch_browser(p)
        try:
            page = browser.new_page(viewport={"width": 1000, "height": 1500})
            page.set_content(html, wait_until="networkidle")
            page.screenshot(path=str(output_path), type="png", full_page=False)
        finally:
            browser.close()

    return output_path
