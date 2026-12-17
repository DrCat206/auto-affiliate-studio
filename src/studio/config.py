from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    project_root: Path
    products_csv: Path
    state_json: Path
    drafts_dir: Path
    videos_dir: Path
    dry_run_dir: Path
    templates_dir: Path
    site_dir: Path
    gemini_api_key: str
    gemini_model: str
    telegram_bot_token: str
    telegram_chat_id: str
    site_base_url: str
    pinterest_access_token: str
    pinterest_board_id: str
    dry_run: bool
    auto_git_push: bool
    auto_video_and_youtube: bool
    enable_pinterest: bool
    youtube_client_secrets: Path
    youtube_token_json: Path

    @classmethod
    def from_env(cls, project_root: Path | None = None, env_path: Path | None = None) -> Settings:
        root = (project_root or Path.cwd()).resolve()
        load_dotenv(env_path or (root / ".env"), override=False)

        dry_run_raw = os.getenv("DRY_RUN", "true").strip().lower()
        dry_run = dry_run_raw in {"1", "true", "yes", "on"}
        auto_push_raw = os.getenv("AUTO_GIT_PUSH", "false").strip().lower()
        auto_git_push = auto_push_raw in {"1", "true", "yes", "on"}
        auto_video_raw = os.getenv("AUTO_VIDEO_AND_YOUTUBE", "true").strip().lower()
        auto_video_and_youtube = auto_video_raw in {"1", "true", "yes", "on"}
        enable_pin_raw = os.getenv("ENABLE_PINTEREST", "false").strip().lower()
        enable_pinterest = enable_pin_raw in {"1", "true", "yes", "on"}

        return cls(
            project_root=root,
            products_csv=root / "data" / "products.csv",
            state_json=root / "data" / "state.json",
            drafts_dir=root / "data" / "drafts",
            videos_dir=root / "data" / "videos",
            dry_run_dir=root / "data" / "dry_run",
            templates_dir=root / "templates",
            site_dir=root / "site",
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite",
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "").strip(),
            site_base_url=os.getenv("SITE_BASE_URL", "https://example.github.io/auto-affiliate-studio").strip().rstrip("/"),
            pinterest_access_token=os.getenv("PINTEREST_ACCESS_TOKEN", "").strip(),
            pinterest_board_id=os.getenv("PINTEREST_BOARD_ID", "").strip(),
            dry_run=dry_run,
            auto_git_push=auto_git_push,
            auto_video_and_youtube=auto_video_and_youtube,
            enable_pinterest=enable_pinterest,
            youtube_client_secrets=root / "data" / "youtube_client_secret.json",
            youtube_token_json=root / "data" / "youtube_token.json",
        )
