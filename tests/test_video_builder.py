from pathlib import Path

from studio.models import DraftContent, DraftRecord, Product
from studio.video_builder import build_narration_script, render_short_video


def _sample_draft(tmp_path: Path) -> DraftRecord:
    pin_png = tmp_path / "pin.png"
    # Copy real 1000x1500 demo png if available, otherwise create a tiny valid PNG via ffmpeg in test
    demo_png = Path(__file__).resolve().parents[1] / "data" / "drafts" / "demo_sp001.png"
    if demo_png.exists():
        pin_png.write_bytes(demo_png.read_bytes())
    else:
        pin_png.write_bytes(b"")

    return DraftRecord(
        draft_id="draft_sp001",
        product=Product(
            id="sp001",
            title="Đèn LED Treo Màn Hình Baseus",
            affiliate_url="https://go.isclix.com/sample",
            price_vnd="429000",
        ),
        content=DraftContent(
            slug="den-led-baseus",
            pin_title="Đèn LED Treo Màn Hình Gọn Gàng",
            pin_subtitle="Bảo vệ mắt, tối giản góc làm việc",
            pin_description="Mô tả",
            blog_title="Review Đèn LED Baseus",
            blog_intro="Muốn bàn làm việc gọn gàng hơn vào ban đêm thì xem ngay món này.",
            blog_bullets=["Không chiếm chỗ trên bàn", "3 chế độ sáng dịu mắt"],
            blog_verdict="Rất đáng mua cho dân văn phòng.",
            hashtags=["#decor", "#goclamviec"],
        ),
        pin_image_path=str(pin_png),
        status="published",
    )


def test_build_narration_script_is_concise_vietnamese(tmp_path: Path) -> None:
    draft = _sample_draft(tmp_path)
    script = build_narration_script(draft)
    assert "Đèn LED Treo Màn Hình Gọn Gàng" in script
    assert "Không chiếm chỗ trên bàn" in script
    assert "Rất đáng mua" in script
    assert len(script) <= 700


def test_render_short_video_creates_valid_mp4_with_injected_tts(tmp_path: Path) -> None:
    import subprocess

    draft = _sample_draft(tmp_path)
    if not Path(draft.pin_image_path).stat().st_size:
        # Generate a 1000x1500 PNG with ffmpeg if demo_sp001.png is absent
        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x2d3a3a:s=1000x1500:d=1",
                "-frames:v", "1", draft.pin_image_path,
            ],
            check=True,
            capture_output=True,
        )

    def fake_tts(text: str, out_mp3: Path) -> Path:
        # Tạo 1.5 giây âm thanh im lặng hợp lệ bằng ffmpeg để test nhanh offline
        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                "-t", "1.5", "-q:a", "9", str(out_mp3),
            ],
            check=True,
            capture_output=True,
        )
        return out_mp3

    out_mp4 = tmp_path / "short_sp001.mp4"
    result = render_short_video(draft, out_mp4, tts_fn=fake_tts)
    assert result == out_mp4
    assert out_mp4.exists()
    assert out_mp4.stat().st_size > 10_000
