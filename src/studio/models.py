from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Literal

DraftStatus = Literal["pending", "approved", "rejected", "published"]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Product:
    id: str
    title: str
    affiliate_url: str
    price_vnd: str
    image_url: str = ""
    category: str = "Đồ gia dụng thông minh"
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Product:
        return cls(
            id=str(data["id"]).strip(),
            title=str(data["title"]).strip(),
            affiliate_url=str(data["affiliate_url"]).strip(),
            price_vnd=str(data.get("price_vnd", "")).strip(),
            image_url=str(data.get("image_url", "")).strip(),
            category=str(data.get("category", "Đồ gia dụng thông minh")).strip(),
            notes=str(data.get("notes", "")).strip(),
        )


@dataclass(frozen=True)
class DraftContent:
    slug: str
    pin_title: str
    pin_subtitle: str
    pin_description: str
    blog_title: str
    blog_intro: str
    blog_bullets: list[str]
    blog_verdict: str
    hashtags: list[str]
    template_name: str = "pin_review.html"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> DraftContent:
        return cls(
            slug=str(data["slug"]),
            pin_title=str(data["pin_title"]),
            pin_subtitle=str(data["pin_subtitle"]),
            pin_description=str(data["pin_description"]),
            blog_title=str(data["blog_title"]),
            blog_intro=str(data["blog_intro"]),
            blog_bullets=[str(b) for b in data.get("blog_bullets", [])],
            blog_verdict=str(data["blog_verdict"]),
            hashtags=[str(h) for h in data.get("hashtags", [])],
            template_name=str(data.get("template_name", "pin_review.html")),
        )


@dataclass
class DraftRecord:
    draft_id: str
    product: Product
    content: DraftContent
    pin_image_path: str
    status: DraftStatus = "pending"
    blog_url: str = ""
    pin_id: str = ""
    youtube_url: str = ""
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict:
        return {
            "draft_id": self.draft_id,
            "product": self.product.to_dict(),
            "content": self.content.to_dict(),
            "pin_image_path": self.pin_image_path,
            "status": self.status,
            "blog_url": self.blog_url,
            "pin_id": self.pin_id,
            "youtube_url": self.youtube_url,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> DraftRecord:
        return cls(
            draft_id=str(data["draft_id"]),
            product=Product.from_dict(data["product"]),
            content=DraftContent.from_dict(data["content"]),
            pin_image_path=str(data["pin_image_path"]),
            status=data.get("status", "pending"),
            blog_url=str(data.get("blog_url", "")),
            pin_id=str(data.get("pin_id", "")),
            youtube_url=str(data.get("youtube_url", "")),
            created_at=str(data.get("created_at", utc_now_iso())),
            updated_at=str(data.get("updated_at", utc_now_iso())),
        )


@dataclass(frozen=True)
class PublishResult:
    ok: bool
    pin_id: str
    dry_run: bool = False
    payload_path: str = ""
    youtube_url: str = ""
    youtube_dry_run: bool = False
    video_path: str = ""


@dataclass(frozen=True)
class YouTubePublishResult:
    ok: bool
    video_id: str
    video_url: str = ""
    dry_run: bool = False
    payload_path: str = ""
