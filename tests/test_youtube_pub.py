import json
from pathlib import Path

from studio.models import DraftContent, DraftRecord, Product
from studio.youtube_pub import build_youtube_metadata, publish_youtube_short


def _sample_draft(tmp_path: Path) -> DraftRecord:
    return DraftRecord(
        draft_id="draft_sp004",
        product=Product(
            id="sp004",
            title="Voucher Highlands Coffee Mua 1 Tặng 1",
            affiliate_url="https://shorten.asia/NhmUssyC",
            price_vnd="",
            category="Săn Deal & Voucher",
        ),
        content=DraftContent(
            slug="voucher-highlands-mua-1-tang-1",
            pin_title="Săn Mã Highlands Mua 1 Tặng 1 Miễn Phí",
            pin_subtitle="Lấy mã nhanh qua Zalo, dùng toàn quốc",
            pin_description="Hướng dẫn nhận voucher Highlands Coffee miễn phí.",
            blog_title="Cách Lấy Mã Highlands Mua 1 Tặng 1",
            blog_intro="Mẹo uống Highlands tiết kiệm mỗi tuần.",
            blog_bullets=["Miễn phí 100%", "Áp dụng toàn quốc"],
            blog_verdict="Nên lưu ngay để dùng mỗi thứ 3 và thứ 5.",
            hashtags=["#highlands", "#sandeal", "#voucher"],
        ),
        pin_image_path=str(tmp_path / "pin.png"),
        status="approved",
    )


def test_build_youtube_metadata_includes_shorts_tag_and_affiliate_link(tmp_path: Path) -> None:
    draft = _sample_draft(tmp_path)
    meta = build_youtube_metadata(draft, blog_url="https://demo.github.io/posts/voucher.html")
    assert "#Shorts" in meta["snippet"]["title"]
    assert len(meta["snippet"]["title"]) <= 100
    assert "https://shorten.asia/NhmUssyC" in meta["snippet"]["description"]
    assert "https://demo.github.io/posts/voucher.html" in meta["snippet"]["description"]
    assert meta["status"]["privacyStatus"] == "public"


def test_publish_youtube_short_dry_run_writes_metadata_json(tmp_path: Path) -> None:
    draft = _sample_draft(tmp_path)
    video_mp4 = tmp_path / "draft_sp004.mp4"
    video_mp4.write_bytes(b"fake-mp4-bytes")

    result = publish_youtube_short(
        draft=draft,
        video_path=video_mp4,
        blog_url="https://demo.github.io/posts/voucher.html",
        token_path=tmp_path / "missing_token.json",
        dry_run=True,
        dry_run_dir=tmp_path / "dry_run",
    )
    assert result.ok is True
    assert result.dry_run is True
    assert result.video_id.startswith("dry-run-yt-")
    payload_file = Path(result.payload_path)
    assert payload_file.exists()
    saved = json.loads(payload_file.read_text(encoding="utf-8"))
    assert saved["video_path"] == str(video_mp4)
    assert "#Shorts" in saved["metadata"]["snippet"]["title"]


def test_publish_youtube_short_live_calls_youtube_insert(tmp_path: Path) -> None:
    draft = _sample_draft(tmp_path)
    video_mp4 = tmp_path / "draft_sp004.mp4"
    video_mp4.write_bytes(b"fake-mp4-bytes")
    captured: dict = {}

    class _FakeInsert:
        def execute(self) -> dict:
            return {"id": "yt_abc123XYZ"}

    class _FakeVideos:
        def insert(self, part: str, body: dict, media_body):
            captured["part"] = part
            captured["body"] = body
            return _FakeInsert()

    class _FakeYouTube:
        def videos(self):
            return _FakeVideos()

    result = publish_youtube_short(
        draft=draft,
        video_path=video_mp4,
        blog_url="https://demo.github.io/posts/voucher.html",
        token_path=tmp_path / "token.json",
        dry_run=False,
        dry_run_dir=tmp_path / "dry_run",
        youtube_service=_FakeYouTube(),
    )
    assert result.ok is True
    assert result.dry_run is False
    assert result.video_id == "yt_abc123XYZ"
    assert result.video_url == "https://youtube.com/shorts/yt_abc123XYZ"
    assert captured["part"] == "snippet,status"
