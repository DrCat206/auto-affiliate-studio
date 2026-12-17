from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from studio.models import DraftRecord, YouTubePublishResult

YOUTUBE_UPLOAD_SCOPE = ["https://www.googleapis.com/auth/youtube.upload"]


def build_youtube_metadata(draft: DraftRecord, blog_url: str) -> dict[str, Any]:
    raw_title = draft.content.pin_title.strip()
    suffix = " #Shorts"
    max_base = 100 - len(suffix)
    title = raw_title if "#shorts" in raw_title.lower() else f"{raw_title[:max_base].strip()}{suffix}"

    tags_list = [h.lstrip("#") for h in draft.content.hashtags[:8] if h.lstrip("#")]
    if "Shorts" not in tags_list:
        tags_list.append("Shorts")

    hashtags_line = " ".join(draft.content.hashtags[:6])
    description = (
        f"{draft.content.pin_description}\n\n"
        f"👉 Link ưu đãi chính hãng: {draft.product.affiliate_url}\n"
        f"📝 Xem bài review chi tiết: {blog_url}\n\n"
        f"{hashtags_line} #Shorts"
    ).strip()

    return {
        "snippet": {
            "title": title[:100],
            "description": description[:4800],
            "tags": tags_list,
            "categoryId": "26",  # Howto & Style
            "defaultLanguage": "vi",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }


def authorize_youtube(client_secrets_path: Path, token_path: Path) -> Path:
    if not client_secrets_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy {client_secrets_path}. Hãy tải file OAuth Client JSON từ Google Cloud Console."
        )
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(str(client_secrets_path), YOUTUBE_UPLOAD_SCOPE)
    creds = flow.run_local_server(port=0)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json(), encoding="utf-8")
    return token_path


def _build_youtube_service(token_path: Path) -> Any:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials.from_authorized_user_file(str(token_path), YOUTUBE_UPLOAD_SCOPE)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_path.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def publish_youtube_short(
    draft: DraftRecord,
    video_path: Path,
    blog_url: str,
    token_path: Path,
    dry_run: bool,
    dry_run_dir: Path,
    youtube_service: Any | None = None,
) -> YouTubePublishResult:
    if not video_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file video để upload YouTube: {video_path}")

    metadata = build_youtube_metadata(draft, blog_url=blog_url)

    if dry_run or (youtube_service is None and not token_path.exists()):
        dry_run_dir.mkdir(parents=True, exist_ok=True)
        out_file = dry_run_dir / f"{draft.draft_id}_youtube.json"
        out_file.write_text(
            json.dumps(
                {"video_path": str(video_path), "metadata": metadata},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        vid_id = f"dry-run-yt-{draft.draft_id}"
        return YouTubePublishResult(
            ok=True,
            video_id=vid_id,
            video_url="",
            dry_run=True,
            payload_path=str(out_file),
        )

    from googleapiclient.http import MediaFileUpload

    service = youtube_service or _build_youtube_service(token_path)
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True)
    response = (
        service.videos()
        .insert(part="snippet,status", body=metadata, media_body=media)
        .execute()
    )
    video_id = str(response.get("id", ""))
    video_url = f"https://youtube.com/shorts/{video_id}" if video_id else ""
    return YouTubePublishResult(
        ok=bool(video_id),
        video_id=video_id,
        video_url=video_url,
        dry_run=False,
    )
