from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

from studio.models import DraftRecord, PublishResult

PINTEREST_PINS_ENDPOINT = "https://api.pinterest.com/v5/pins"


def _build_pin_payload(
    draft: DraftRecord,
    blog_url: str,
    image_public_url: str,
    board_id: str,
) -> dict[str, Any]:
    tags_text = " ".join(draft.content.hashtags[:6])
    description = f"{draft.content.pin_description}\n\n{tags_text}".strip()
    return {
        "board_id": board_id,
        "title": draft.content.pin_title[:100],
        "description": description[:500],
        "link": blog_url,
        "media_source": {
            "source_type": "image_url",
            "url": image_public_url,
        },
    }


def publish_pin(
    draft: DraftRecord,
    blog_url: str,
    image_public_url: str,
    access_token: str,
    board_id: str,
    dry_run: bool,
    dry_run_dir: Path,
    http_client: httpx.Client | None = None,
) -> PublishResult:
    payload = _build_pin_payload(draft, blog_url, image_public_url, board_id)

    if dry_run or not access_token:
        dry_run_dir.mkdir(parents=True, exist_ok=True)
        out_file = dry_run_dir / f"{draft.draft_id}.json"
        out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return PublishResult(
            ok=True,
            pin_id=f"dry-run-{draft.draft_id}",
            dry_run=True,
            payload_path=str(out_file),
        )

    if not board_id:
        raise ValueError("Thiếu PINTEREST_BOARD_ID trong file .env khi đăng thật lên Pinterest")

    close_client = http_client is None
    client = http_client or httpx.Client(timeout=30.0)
    try:
        response = client.post(
            PINTEREST_PINS_ENDPOINT,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
    finally:
        if close_client:
            client.close()

    if response.status_code not in (200, 201):
        raise RuntimeError(f"Pinterest API lỗi {response.status_code}: {response.text}")

    body = response.json()
    pin_id = str(body.get("id", ""))
    return PublishResult(ok=True, pin_id=pin_id, dry_run=False)
