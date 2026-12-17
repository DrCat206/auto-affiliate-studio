from __future__ import annotations

import asyncio
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

from studio.models import DraftRecord

DEFAULT_VI_VOICE = "vi-VN-HoaiMyNeural"
TtsFn = Callable[[str, Path], Path]


def build_narration_script(draft: DraftRecord) -> str:
    bullets = ". ".join(b.rstrip(".") for b in draft.content.blog_bullets[:3])
    parts = [
        draft.content.pin_title.rstrip(".") + ".",
        draft.content.blog_intro.rstrip(".") + ".",
        f"Điểm nổi bật: {bullets}." if bullets else "",
        draft.content.blog_verdict.rstrip(".") + ".",
        "Link sản phẩm chính hãng mình để ngay trong bio và bài viết nhé!",
    ]
    script = " ".join(p for p in parts if p).strip()
    return script[:700]


def synthesize_speech_vi(
    text: str,
    output_mp3: Path,
    voice: str = DEFAULT_VI_VOICE,
) -> Path:
    import edge_tts

    output_mp3.parent.mkdir(parents=True, exist_ok=True)

    async def _run() -> None:
        communicate = edge_tts.Communicate(text=text, voice=voice, rate="+6%")
        await communicate.save(str(output_mp3))

    asyncio.run(_run())
    return output_mp3


def render_short_video(
    draft: DraftRecord,
    output_mp4: Path,
    tts_fn: TtsFn | None = None,
) -> Path:
    img_path = Path(draft.pin_image_path)
    if not img_path.exists():
        raise FileNotFoundError(f"Không tìm thấy ảnh Pin để dựng video: {img_path}")

    script = build_narration_script(draft)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="short_vid_") as tmp_dir:
        audio_mp3 = Path(tmp_dir) / "voice.mp3"
        (tts_fn or synthesize_speech_vi)(script, audio_mp3)

        # Tạo nền mờ 1080x1920 từ ảnh Pin và đặt ảnh Pin sắc nét ở giữa (tỷ lệ dọc 9:16 chuẩn TikTok/Shorts)
        filter_complex = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=24:6[bg];"
            "[0:v]scale=1020:-2:force_original_aspect_ratio=decrease[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]"
        )

        cmd = [
            "ffmpeg",
            "-y",
            "-loop", "1",
            "-i", str(img_path),
            "-i", str(audio_mp3),
            "-filter_complex", filter_complex,
            "-map", "[v]",
            "-map", "1:a:0",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-tune", "stillimage",
            "-r", "24",
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            "-movflags", "+faststart",
            str(output_mp4),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg dựng video lỗi: {result.stderr[-400:]}")

    return output_mp4
