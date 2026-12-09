import json
from pathlib import Path

import httpx
import pytest

from studio.models import DraftContent, DraftRecord, Product
from studio.pinterest_pub import publish_pin


def _make_draft() -> DraftRecord:
    return DraftRecord(
        draft_id="draft_sp001",
        product=Product(
            id="sp001",
            title="Đèn LED Treo Màn Hình",
            affiliate_url="https://shope.ee/sample",
            price_vnd="429000",
        ),
        content=DraftContent(
            slug="den-led-treo-man-hinh",
            pin_title="Đèn LED Treo Màn Hình Gọn Gàng",
            pin_subtitle="Bảo vệ mắt, tối giản góc bàn",
            pin_description="Giải pháp chiếu sáng bàn làm việc tối giản.",
            blog_title="Review Đèn LED Treo Màn Hình",
            blog_intro="Intro",
            blog_bullets=["Gọn"],
            blog_verdict="Nên mua",
            hashtags=["#decor", "#shopee"],
        ),
        pin_image_path="out.png",
        status="approved",
    )


def test_publish_pin_dry_run_saves_payload_without_network(tmp_path: Path) -> None:
    result = publish_pin(
        draft=_make_draft(),
        blog_url="https://demo.github.io/studio/posts/den-led.html",
        image_public_url="https://demo.github.io/studio/assets/den-led.png",
        access_token="",
        board_id="board_123",
        dry_run=True,
        dry_run_dir=tmp_path,
    )
    assert result.ok is True
    assert result.dry_run is True
    assert result.pin_id.startswith("dry-run-")
    payload_file = Path(result.payload_path)
    assert payload_file.exists()
    data = json.loads(payload_file.read_text(encoding="utf-8"))
    assert data["link"] == "https://demo.github.io/studio/posts/den-led.html"
    assert data["media_source"]["url"] == "https://demo.github.io/studio/assets/den-led.png"


def test_publish_pin_posts_to_v5_api_and_returns_pin_id(tmp_path: Path) -> None:
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("Authorization")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(201, json={"id": "9988776655"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    result = publish_pin(
        draft=_make_draft(),
        blog_url="https://demo.github.io/studio/posts/den-led.html",
        image_public_url="https://demo.github.io/studio/assets/den-led.png",
        access_token="live_token_abc",
        board_id="board_123",
        dry_run=False,
        dry_run_dir=tmp_path,
        http_client=client,
    )
    assert result.ok is True
    assert result.dry_run is False
    assert result.pin_id == "9988776655"
    assert captured["url"] == "https://api.pinterest.com/v5/pins"
    assert captured["auth"] == "Bearer live_token_abc"
    assert captured["body"]["board_id"] == "board_123"


def test_publish_pin_raises_clear_error_on_api_failure(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"message": "Authentication failed"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(RuntimeError, match="Pinterest API lỗi 401"):
        publish_pin(
            draft=_make_draft(),
            blog_url="https://demo.github.io/studio/posts/den-led.html",
            image_public_url="https://demo.github.io/studio/assets/den-led.png",
            access_token="bad_token",
            board_id="board_123",
            dry_run=False,
            dry_run_dir=tmp_path,
            http_client=client,
        )
