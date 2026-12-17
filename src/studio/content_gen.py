from __future__ import annotations

import json
import re
import time
import unicodedata
from typing import Any

from studio.models import DraftContent, Product

ALLOWED_TEMPLATES = ("pin_review.html", "pin_list.html", "pin_compare.html")
REQUIRED_FIELDS = (
    "pin_title",
    "pin_subtitle",
    "pin_description",
    "blog_title",
    "blog_intro",
    "blog_bullets",
    "blog_verdict",
    "hashtags",
)


def slugify_vi(text: str, max_len: int = 60) -> str:
    replaced = text.replace("đ", "d").replace("Đ", "d")
    normalized = unicodedata.normalize("NFKD", replaced)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_only).strip("-")
    if len(slug) > max_len:
        cut = slug[:max_len]
        if "-" in cut:
            cut = cut.rsplit("-", 1)[0]
        slug = cut.strip("-")
    return slug or "san-pham"


def normalize_hashtag(tag: str) -> str:
    replaced = tag.replace("đ", "d").replace("Đ", "d")
    normalized = unicodedata.normalize("NFKD", replaced)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii").lower()
    clean = re.sub(r"[^a-z0-9]+", "", ascii_only)
    return f"#{clean}" if clean else ""


def _strip_code_fences(raw_text: str) -> str:
    text = raw_text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else text


def _build_prompt(product: Product) -> str:
    return (
        "Bạn là biên tập viên nội dung tiếng Việt chuyên về ngách Đồ gia dụng thông minh & "
        "Decor góc làm việc / nhà cửa tối giản.\n"
        "Hãy viết nội dung review chân thực, tự nhiên, hữu ích (KHÔNG giật tít lố, KHÔNG nói quá sự thật) "
        "cho sản phẩm sau và CHỈ trả về JSON hợp lệ (không thêm lời giải thích):\n\n"
        f"- Tên sản phẩm: {product.title}\n"
        f"- Danh mục: {product.category}\n"
        f"- Giá tham khảo (VND): {product.price_vnd}\n"
        f"- Ghi chú nổi bật: {product.notes}\n\n"
        "Cấu trúc JSON bắt buộc:\n"
        "{\n"
        '  "pin_title": "Tiêu đề ngắn gọn <= 65 ký tự để in lên ảnh Pinterest",\n'
        '  "pin_subtitle": "Dòng phụ <= 90 ký tự nêu lợi ích chính",\n'
        '  "pin_description": "Mô tả 2-3 câu tự nhiên cho Pinterest có từ khóa tìm kiếm",\n'
        '  "blog_title": "Tiêu đề bài blog chuẩn SEO tiếng Việt",\n'
        '  "blog_intro": "Đoạn mở bài 2-3 câu đánh trúng nhu cầu người đọc",\n'
        '  "blog_bullets": ["3 đến 5 điểm nổi bật ngắn gọn, rõ ràng"],\n'
        '  "blog_verdict": "Kết luận ngắn gọn ai nên mua / ai không cần mua",\n'
        '  "hashtags": ["#decor", "#dogiadungthongminh", "..."],\n'
        '  "template_name": "pin_review.html hoặc pin_list.html hoặc pin_compare.html"\n'
        "}\n"
    )


def _parse_response(raw_text: str) -> DraftContent:
    cleaned = _strip_code_fences(raw_text)
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("Phản hồi AI không phải JSON object")

    missing = [key for key in REQUIRED_FIELDS if key not in data or not data[key]]
    if missing:
        raise ValueError(f"Thiếu trường bắt buộc trong JSON AI: {', '.join(missing)}")

    bullets = data["blog_bullets"]
    hashtags = data["hashtags"]
    if not isinstance(bullets, list) or not isinstance(hashtags, list):
        raise ValueError("blog_bullets và hashtags phải là danh sách")

    template_name = str(data.get("template_name", "pin_review.html")).strip()
    if template_name not in ALLOWED_TEMPLATES:
        template_name = "pin_review.html"

    blog_title = str(data["blog_title"]).strip()
    return DraftContent(
        slug=slugify_vi(blog_title),
        pin_title=str(data["pin_title"]).strip(),
        pin_subtitle=str(data["pin_subtitle"]).strip(),
        pin_description=str(data["pin_description"]).strip(),
        blog_title=blog_title,
        blog_intro=str(data["blog_intro"]).strip(),
        blog_bullets=[str(b).strip() for b in bullets if str(b).strip()],
        blog_verdict=str(data["blog_verdict"]).strip(),
        hashtags=[nt for h in hashtags if (nt := normalize_hashtag(str(h)))],
        template_name=template_name,
    )


def generate_draft_content(
    product: Product,
    api_key: str,
    model: str = "gemini-3.5-flash-lite",
    client: Any | None = None,
    max_retries: int = 3,
    retry_delay_seconds: float = 2.0,
) -> DraftContent:
    if client is None:
        if not api_key:
            raise ValueError("Thiếu GEMINI_API_KEY trong file .env")
        from google import genai

        client = genai.Client(api_key=api_key)

    prompt = _build_prompt(product)
    last_error: Exception | None = None

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
            )
            raw_text = getattr(response, "text", "") or ""
            return _parse_response(raw_text)
        except Exception as exc:
            last_error = exc
            if attempt + 1 < max_retries:
                time.sleep(retry_delay_seconds * (attempt + 1))

    if isinstance(last_error, ValueError):
        raise last_error
    raise RuntimeError(f"Không thể sinh nội dung AI sau {max_retries} lần thử: {last_error}") from last_error
