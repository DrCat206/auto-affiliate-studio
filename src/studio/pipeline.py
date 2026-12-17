from __future__ import annotations

import argparse
import asyncio
import subprocess
import sys
from pathlib import Path

from studio.autopilot import build_evergreen_product
from studio.blog_builder import publish_blog_post
from studio.config import Settings
from studio.content_gen import generate_draft_content
from studio.models import DraftContent, DraftRecord, Product, PublishResult
from studio.pin_designer import render_pin_image
from studio.pinterest_pub import publish_pin
from studio.queue_store import QueueStore
from studio.telegram_bot import handle_decision, run_approval_bot, send_draft_for_approval
from studio.video_builder import render_short_video
from studio.youtube_pub import authorize_youtube, publish_youtube_short


def create_draft_for_product(
    product: Product,
    settings: Settings,
    store: QueueStore,
    draft_id: str | None = None,
) -> DraftRecord:
    content = generate_draft_content(
        product=product,
        api_key=settings.gemini_api_key,
        model=settings.gemini_model,
    )
    final_id = draft_id or f"draft_{product.id}"
    pin_path = settings.drafts_dir / f"{final_id}.png"
    render_pin_image(product, content, pin_path, settings.templates_dir)
    draft = DraftRecord(
        draft_id=final_id,
        product=product,
        content=content,
        pin_image_path=str(pin_path),
        status="pending",
    )
    store.save_draft(draft)
    return draft


def auto_push_site_to_git(project_root: Path, slug: str) -> None:
    """Tự động commit & push thư mục site/ lên GitHub Pages nếu có remote origin."""
    remote = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        cwd=str(project_root),
        capture_output=True,
        text=True,
    )
    if remote.returncode != 0:
        return
    subprocess.run(["git", "add", "site/"], cwd=str(project_root), check=False)
    subprocess.run(
        ["git", "commit", "-m", f"publish: {slug}"],
        cwd=str(project_root),
        capture_output=True,
        check=False,
    )
    subprocess.run(["git", "push"], cwd=str(project_root), capture_output=True, check=False)


def publish_approved_draft(
    draft: DraftRecord,
    settings: Settings,
    store: QueueStore,
) -> tuple[str, PublishResult]:
    blog_url, image_public_url = publish_blog_post(
        draft=draft,
        all_published=store.list_published(),
        site_dir=settings.site_dir,
        templates_dir=settings.templates_dir,
        base_url=settings.site_base_url,
    )
    if settings.auto_git_push:
        auto_push_site_to_git(settings.project_root, draft.content.slug)

    if settings.enable_pinterest:
        pub_result = publish_pin(
            draft=draft,
            blog_url=blog_url,
            image_public_url=image_public_url,
            access_token=settings.pinterest_access_token,
            board_id=settings.pinterest_board_id,
            dry_run=settings.dry_run,
            dry_run_dir=settings.dry_run_dir,
        )
    else:
        pub_result = PublishResult(ok=True, pin_id="", dry_run=False)

    youtube_url = ""
    youtube_dry_run = False
    video_path_str = ""
    if settings.auto_video_and_youtube:
        out_mp4 = settings.videos_dir / f"{draft.draft_id}.mp4"
        render_short_video(draft, out_mp4)
        video_path_str = str(out_mp4)
        yt_res = publish_youtube_short(
            draft=draft,
            video_path=out_mp4,
            blog_url=blog_url,
            token_path=settings.youtube_token_json,
            dry_run=settings.dry_run,
            dry_run_dir=settings.dry_run_dir,
        )
        youtube_url = yt_res.video_url or yt_res.video_id
        youtube_dry_run = yt_res.dry_run

    combined = PublishResult(
        ok=pub_result.ok,
        pin_id=pub_result.pin_id,
        dry_run=pub_result.dry_run,
        payload_path=pub_result.payload_path,
        youtube_url=youtube_url,
        youtube_dry_run=youtube_dry_run,
        video_path=video_path_str,
    )
    return blog_url, combined


def run_demo_local(settings: Settings) -> None:
    """Chạy thử trọn luồng (Pin PNG + Blog tĩnh + Dry-Run Pinterest) không cần API key."""
    store = QueueStore(settings.products_csv, settings.state_json)
    products = store.load_products()
    if not products:
        raise RuntimeError(f"Không có sản phẩm nào trong {settings.products_csv}")

    product = products[0]
    sample_content = DraftContent(
        slug="den-led-treo-man-hinh-chong-choi-baseus",
        pin_title="Đèn LED Treo Màn Hình Gọn Gàng Cho Góc Máy",
        pin_subtitle="3 chế độ sáng bảo vệ mắt, không chiếm diện tích bàn",
        pin_description=(
            "Nâng cấp góc làm việc tối giản với đèn LED treo màn hình chống chói. "
            "Ánh sáng đều, không phản chiếu lên màn hình, cực hợp bàn nhỏ."
        ),
        blog_title="Review Đèn LED Treo Màn Hình Chống Chói Baseus: Có Đáng Mua?",
        blog_intro=(
            "Nếu bạn thường làm việc hoặc học buổi tối mà ngại đèn bàn truyền thống chiếm chỗ "
            "và gây lóa màn hình, đèn LED treo màn hình là món nâng cấp gọn gàng nhất."
        ),
        blog_bullets=[
            "Kẹp thẳng lên cạnh trên màn hình — giải phóng 100% mặt bàn làm việc",
            "3 chế độ nhiệt độ màu (ấm / trung tính / trắng) chỉnh mượt tùy nhu cầu",
            "Ánh sáng chiếu bất đối xứng xuống bàn phím, không gây chói màn hình",
        ],
        blog_verdict=(
            "Rất đáng đầu tư trong tầm giá ~429k cho dân văn phòng, lập trình viên và sinh viên "
            "hay ngồi máy tính buổi tối."
        ),
        hashtags=["#decorgoclamviec", "#dogiadungthongminh", "#setupbanlamviec", "#shopee"],
        template_name="pin_review.html",
    )

    pin_path = settings.drafts_dir / "demo_sp001.png"
    render_pin_image(product, sample_content, pin_path, settings.templates_dir)
    draft = DraftRecord(
        draft_id="demo_sp001",
        product=product,
        content=sample_content,
        pin_image_path=str(pin_path),
        status="published",
    )
    blog_url, image_public_url = publish_blog_post(
        draft=draft,
        all_published=[draft],
        site_dir=settings.site_dir,
        templates_dir=settings.templates_dir,
        base_url=settings.site_base_url,
    )
    pub_result = publish_pin(
        draft=draft,
        blog_url=blog_url,
        image_public_url=image_public_url,
        access_token="",
        board_id="demo_board",
        dry_run=True,
        dry_run_dir=settings.dry_run_dir,
    )
    print(f"✅ Demo Pin PNG: {pin_path}")
    print(f"✅ Demo Blog HTML: {settings.site_dir / 'posts' / (sample_content.slug + '.html')}")
    print(f"✅ Demo Index HTML: {settings.site_dir / 'index.html'}")
    print(f"✅ Demo Pinterest Dry-Run JSON: {pub_result.payload_path}")


def execute_cloud_action(
    action: str,
    draft_id: str,
    store: QueueStore,
    publisher_fn,
    regen_fn,
    autopilot_fn,
) -> tuple[str, DraftRecord | None, str]:
    """Chạy 1 hành động Telegram độc lập (stateless) cho GitHub Actions 24/7."""
    if action == "next":
        draft = autopilot_fn()
        if draft is None:
            return "ℹ️ Chưa có sản phẩm nào trong kho.", None, ""
        return f"🆕 Đã tạo bản nháp {draft.draft_id}", draft, ""

    if action == "stats":
        s = store.get_stats()
        msg = (
            f"📊 Thống kê hệ thống (Cloud 24/7)\n"
            f"• Tổng sản phẩm: {s['total_products']}\n"
            f"• Đang chờ duyệt: {s['pending']}\n"
            f"• Đã xuất bản: {s['published']}\n"
            f"• Đã bỏ qua: {s['rejected']}"
        )
        return msg, None, ""

    video_path_box: list[str] = []

    def _wrapped_pub(d: DraftRecord) -> tuple[str, PublishResult]:
        blog_url, res = publisher_fn(d)
        if res.video_path:
            video_path_box.append(res.video_path)
        return blog_url, res

    reply = handle_decision(action, draft_id, store, _wrapped_pub, regen_fn)
    if action == "regen":
        return reply, store.get_draft(draft_id), ""
    return reply, None, (video_path_box[0] if video_path_box else "")


async def _send_cloud_telegram_reply(
    bot_token: str,
    chat_id: str,
    reply_text: str,
    new_draft: DraftRecord | None,
    video_path: str,
) -> None:
    from telegram import Bot
    from telegram.request import HTTPXRequest

    request = HTTPXRequest(connect_timeout=20.0, read_timeout=60.0, write_timeout=60.0)
    bot = Bot(token=bot_token, request=request)
    if new_draft is not None:
        await send_draft_for_approval(bot_token, chat_id, new_draft)
        return
    await bot.send_message(chat_id=chat_id, text=reply_text)
    if video_path and Path(video_path).exists():
        with Path(video_path).open("rb") as vid_file:
            await bot.send_video(
                chat_id=chat_id,
                video=vid_file,
                caption="🎬 Video dọc 9:16 sẵn sàng đăng thêm sang TikTok!",
                supports_streaming=True,
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Auto Affiliate Studio CLI (Giai đoạn 1)")
    parser.add_argument(
        "command",
        choices=[
            "demo-local",
            "generate-next",
            "autopilot",
            "cloud-action",
            "resend-draft",
            "publish-draft",
            "auth-youtube",
            "run-bot",
        ],
        help="Lệnh cần chạy",
    )
    parser.add_argument("--action", default="", help="Hành động cho cloud-action (approve/reject/regen/next/stats)")
    parser.add_argument("--draft-id", default="", help="Mã bản nháp khi chạy publish-draft / cloud-action")
    parser.add_argument("--no-telegram", action="store_true", help="Không gửi preview lên Telegram")
    args = parser.parse_args(argv)

    settings = Settings.from_env(project_root=Path.cwd())
    store = QueueStore(settings.products_csv, settings.state_json)

    if args.command == "demo-local":
        run_demo_local(settings)
        return 0

    if args.command == "generate-next":
        product = store.get_next_unprocessed()
        if product is None:
            print("ℹ️ Đã xử lý hết sản phẩm trong data/products.csv. Hãy thêm sản phẩm mới.")
            return 0
        draft = create_draft_for_product(product, settings, store)
        print(f"✅ Đã tạo bản nháp {draft.draft_id} -> {draft.pin_image_path}")
        if not args.no_telegram and settings.telegram_bot_token and settings.telegram_chat_id:
            asyncio.run(
                send_draft_for_approval(
                    settings.telegram_bot_token,
                    settings.telegram_chat_id,
                    draft,
                )
            )
            print("📲 Đã gửi bản xem trước lên Telegram chờ bạn duyệt 1 chạm.")
        return 0

    if args.command == "autopilot":
        product = store.get_next_unprocessed()
        if product is None or "sample-" in product.affiliate_url.lower():
            evergreen = build_evergreen_product(store)
            if evergreen is not None:
                product = evergreen
        if product is None:
            print("ℹ️ Chưa có sản phẩm nào trong data/products.csv.")
            return 0
        draft = create_draft_for_product(product, settings, store)
        print(f"🤖 Autopilot đã tạo bản nháp {draft.draft_id} -> {draft.pin_image_path}")
        if not args.no_telegram and settings.telegram_bot_token and settings.telegram_chat_id:
            asyncio.run(
                send_draft_for_approval(
                    settings.telegram_bot_token,
                    settings.telegram_chat_id,
                    draft,
                )
            )
            print("📲 Autopilot đã gửi bản xem trước sang Telegram chờ bạn bấm 1 nút duyệt.")
        return 0

    if args.command == "cloud-action":
        def _auto_one() -> DraftRecord | None:
            p = store.get_next_unprocessed()
            if p is None or "sample-" in p.affiliate_url.lower():
                evergreen = build_evergreen_product(store)
                if evergreen is not None:
                    p = evergreen
            if p is None:
                return None
            return create_draft_for_product(p, settings, store)

        reply, new_draft, video_path = execute_cloud_action(
            action=args.action.strip(),
            draft_id=args.draft_id.strip(),
            store=store,
            publisher_fn=lambda d: publish_approved_draft(d, settings, store),
            regen_fn=lambda d: create_draft_for_product(d.product, settings, store, draft_id=d.draft_id),
            autopilot_fn=_auto_one,
        )
        print(reply)
        if not args.no_telegram and settings.telegram_bot_token and settings.telegram_chat_id:
            asyncio.run(
                _send_cloud_telegram_reply(
                    settings.telegram_bot_token,
                    settings.telegram_chat_id,
                    reply,
                    new_draft,
                    video_path,
                )
            )
        return 0

    if args.command == "resend-draft":
        if not args.draft_id:
            print("❌ Vui lòng truyền --draft-id <id>", file=sys.stderr)
            return 2
        draft = store.get_draft(args.draft_id)
        if draft is None:
            print(f"⚠️ Không tìm thấy bản nháp {args.draft_id}.")
            return 1
        asyncio.run(
            send_draft_for_approval(
                settings.telegram_bot_token,
                settings.telegram_chat_id,
                draft,
            )
        )
        print(f"📲 Đã gửi lại bản nháp {draft.draft_id} lên Telegram.")
        return 0

    if args.command == "publish-draft":
        if not args.draft_id:
            print("❌ Vui lòng truyền --draft-id <id>", file=sys.stderr)
            return 2
        locked = store.transition_status(args.draft_id, expected="pending", target="approved")
        if locked is None:
            print(f"⚠️ Không thể duyệt {args.draft_id} (không tồn tại hoặc đã xử lý).")
            return 1
        blog_url, pub_result = publish_approved_draft(locked, settings, store)
        store.transition_status(
            args.draft_id,
            expected="approved",
            target="published",
            blog_url=blog_url,
            pin_id=pub_result.pin_id,
        )
        print(f"✅ Đã đăng Blog: {blog_url} | Pin ID: {pub_result.pin_id}")
        return 0

    if args.command == "auth-youtube":
        saved = authorize_youtube(settings.youtube_client_secrets, settings.youtube_token_json)
        print(f"✅ Đã xác thực YouTube thành công! Token lưu tại: {saved}")
        return 0

    if args.command == "run-bot":
        def _gen_next() -> DraftRecord | None:
            nxt = store.get_next_unprocessed()
            if nxt is None:
                return None
            return create_draft_for_product(nxt, settings, store)

        def _add_and_gen(fields: dict[str, str]) -> DraftRecord:
            prod = store.add_product(
                title=fields["title"],
                affiliate_url=fields["affiliate_url"],
                price_vnd=fields.get("price_vnd", ""),
                notes=fields.get("notes", ""),
            )
            return create_draft_for_product(prod, settings, store)

        def _make_video(draft: DraftRecord) -> Path:
            out_mp4 = settings.videos_dir / f"{draft.draft_id}.mp4"
            return render_short_video(draft, out_mp4)

        run_approval_bot(
            bot_token=settings.telegram_bot_token,
            allowed_chat_id=settings.telegram_chat_id,
            store=store,
            publisher_fn=lambda d: publish_approved_draft(d, settings, store),
            regen_fn=lambda d: create_draft_for_product(d.product, settings, store, draft_id=d.draft_id),
            generate_next_fn=_gen_next,
            add_and_generate_fn=_add_and_gen,
            make_video_fn=_make_video,
        )
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
