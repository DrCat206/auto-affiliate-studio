from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes
from telegram.request import HTTPXRequest

from studio.models import DraftRecord, Product, PublishResult
from studio.queue_store import QueueStore

PublisherFn = Callable[[DraftRecord], tuple[str, PublishResult]]
RegenFn = Callable[[DraftRecord], DraftRecord]
GenerateNextFn = Callable[[], DraftRecord | None]
AddAndGenerateFn = Callable[[dict[str, str]], DraftRecord]
MakeVideoFn = Callable[[DraftRecord], Path]


def parse_add_command(raw_args: str) -> dict[str, str] | None:
    parts = [p.strip() for p in raw_args.split("|")]
    if len(parts) < 2 or not parts[0] or not parts[1].startswith(("http://", "https://")):
        return None
    return {
        "title": parts[0],
        "affiliate_url": parts[1],
        "price_vnd": parts[2] if len(parts) > 2 else "",
        "notes": parts[3] if len(parts) > 3 else "",
    }


def build_approval_keyboard(draft_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ Duyệt & Đăng", callback_data=f"approve:{draft_id}"),
                InlineKeyboardButton("🔄 Viết lại", callback_data=f"regen:{draft_id}"),
            ],
            [
                InlineKeyboardButton("❌ Bỏ qua", callback_data=f"reject:{draft_id}"),
            ],
        ]
    )


def build_post_publish_keyboard(draft_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🎬 Tạo Video Shorts / TikTok", callback_data=f"video:{draft_id}"),
            ]
        ]
    )


def format_preview_caption(draft: DraftRecord) -> str:
    bullets = "\n".join(f"• {b}" for b in draft.content.blog_bullets[:3])
    tags = " ".join(draft.content.hashtags[:5])
    text = (
        f"🆕 <b>Bản nháp chờ duyệt</b> ({draft.draft_id})\n"
        f"📦 <b>{draft.product.title}</b>\n\n"
        f"📌 <b>Pin:</b> {draft.content.pin_title}\n"
        f"📝 <b>Blog:</b> {draft.content.blog_title}\n\n"
        f"{bullets}\n\n"
        f"🔗 Link Affiliate: {draft.product.affiliate_url}\n"
        f"{tags}"
    )
    return text[:1000]


def handle_decision(
    action: str,
    draft_id: str,
    store: QueueStore,
    publisher_fn: PublisherFn,
    regen_fn: RegenFn,
) -> str:
    draft = store.get_draft(draft_id)
    if draft is None:
        return f"⚠️ Không tìm thấy bản nháp {draft_id}."

    if action == "approve":
        locked = store.transition_status(draft_id, expected="pending", target="approved")
        if locked is None:
            return f"ℹ️ Bản nháp {draft_id} đã được xử lý trước đó (trạng thái: {draft.status})."
        try:
            blog_url, pub_result = publisher_fn(locked)
            store.transition_status(
                draft_id,
                expected="approved",
                target="published",
                blog_url=blog_url,
                pin_id=pub_result.pin_id,
                youtube_url=pub_result.youtube_url,
            )
            mode = " [DRY-RUN]" if pub_result.dry_run else ""
            pin_line = f"\n📌 Pin ID: {pub_result.pin_id}" if pub_result.pin_id else ""
            yt_line = ""
            if pub_result.youtube_url:
                yt_tag = " [DRY-RUN]" if pub_result.youtube_dry_run else ""
                yt_line = f"\n🎬 YouTube Shorts{yt_tag}: {pub_result.youtube_url}"
            return (
                f"✅ Đã đăng thành công{mode}!\n"
                f"🌐 Blog: {blog_url}"
                f"{pin_line}"
                f"{yt_line}"
            )
        except Exception as exc:
            store.transition_status(draft_id, expected="approved", target="pending")
            return f"❌ Lỗi khi đăng {draft_id}: {exc}"

    if action == "reject":
        rejected = store.transition_status(draft_id, expected="pending", target="rejected")
        if rejected is None:
            return f"ℹ️ Bản nháp {draft_id} đã được xử lý trước đó (trạng thái: {draft.status})."
        return f"❌ Đã bỏ qua bản nháp {draft_id}."

    if action == "regen":
        if draft.status != "pending":
            return f"ℹ️ Bản nháp {draft_id} không còn ở trạng thái chờ duyệt ({draft.status})."
        new_draft = regen_fn(draft)
        return f"🔄 Đã tạo lại bản nháp mới cho {new_draft.draft_id}: {new_draft.content.pin_title}"

    return f"⚠️ Hành động không hợp lệ: {action}"


async def send_draft_for_approval(bot_token: str, chat_id: str, draft: DraftRecord) -> None:
    request = HTTPXRequest(connect_timeout=20.0, read_timeout=30.0, write_timeout=30.0)
    bot = Bot(token=bot_token, request=request)
    img_path = Path(draft.pin_image_path)
    keyboard = build_approval_keyboard(draft.draft_id)
    caption = format_preview_caption(draft)
    with img_path.open("rb") as photo_file:
        await bot.send_photo(
            chat_id=chat_id,
            photo=photo_file,
            caption=caption,
            parse_mode="HTML",
            reply_markup=keyboard,
        )


def run_approval_bot(
    bot_token: str,
    allowed_chat_id: str,
    store: QueueStore,
    publisher_fn: PublisherFn,
    regen_fn: RegenFn,
    generate_next_fn: GenerateNextFn | None = None,
    add_and_generate_fn: AddAndGenerateFn | None = None,
    make_video_fn: MakeVideoFn | None = None,
) -> None:
    if not bot_token:
        raise ValueError("Thiếu TELEGRAM_BOT_TOKEN trong file .env")

    def _is_authorized(chat_id: int | str) -> bool:
        return not allowed_chat_id or str(chat_id) == str(allowed_chat_id)

    async def _send_preview(chat_id: int, bot: Bot, draft: DraftRecord) -> None:
        with Path(draft.pin_image_path).open("rb") as photo_file:
            await bot.send_photo(
                chat_id=chat_id,
                photo=photo_file,
                caption=format_preview_caption(draft),
                parse_mode="HTML",
                reply_markup=build_approval_keyboard(draft.draft_id),
            )

    async def on_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.effective_chat or not _is_authorized(update.effective_chat.id):
            return
        await update.message.reply_text(
            "🤖 <b>Auto Affiliate Studio — Lệnh nhanh:</b>\n\n"
            "• <code>/next</code> — AI tự tạo bài + ảnh Pin cho sản phẩm tiếp theo\n"
            "• <code>/add Tên SP | Link AccessTrade | Giá | Ghi chú</code> — Thêm sản phẩm mới từ điện thoại & tạo bài ngay\n"
            "• <code>/stats</code> — Xem thống kê kho sản phẩm & bài đã đăng\n"
            "• Bấm <b>🎬 Tạo Video Shorts / TikTok</b> sau khi duyệt để nhận video 9:16 có giọng đọc AI tiếng Việt!",
            parse_mode="HTML",
        )

    async def on_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.effective_chat or not _is_authorized(update.effective_chat.id):
            return
        s = store.get_stats()
        await update.message.reply_text(
            f"📊 <b>Thống kê hệ thống</b>\n"
            f"• Tổng sản phẩm trong kho: <b>{s['total_products']}</b>\n"
            f"• Chưa tạo bài: <b>{s['unprocessed']}</b>\n"
            f"• Đang chờ duyệt: <b>{s['pending']}</b>\n"
            f"• Đã xuất bản: <b>{s['published']}</b>\n"
            f"• Đã bỏ qua: <b>{s['rejected']}</b>",
            parse_mode="HTML",
        )

    async def on_next(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.effective_chat or not _is_authorized(update.effective_chat.id):
            return
        if generate_next_fn is None:
            await update.message.reply_text("⚠️ Chức năng /next chưa được cấu hình.")
            return
        await update.message.reply_text("⏳ Đang nhờ AI viết bài & thiết kế ảnh Pin 1000×1500...")
        try:
            draft = await asyncio.to_thread(generate_next_fn)
            if draft is None:
                await update.message.reply_text("ℹ️ Kho sản phẩm đã xử lý hết. Dùng lệnh /add để thêm sản phẩm mới nhé!")
                return
            await _send_preview(update.effective_chat.id, context.bot, draft)
        except Exception as exc:
            await update.message.reply_text(f"❌ Lỗi khi tạo bản nháp: {exc}")

    async def on_add(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.effective_chat or not _is_authorized(update.effective_chat.id):
            return
        raw = " ".join(context.args) if context.args else ""
        parsed = parse_add_command(raw)
        if parsed is None:
            await update.message.reply_text(
                "⚠️ Sai cú pháp. Hãy gửi theo mẫu:\n"
                "<code>/add Tên sản phẩm | https://go.isclix.com/... | 199000 | Ghi chú ngắn</code>",
                parse_mode="HTML",
            )
            return
        if add_and_generate_fn is None:
            await update.message.reply_text("⚠️ Chức năng /add chưa được cấu hình.")
            return
        await update.message.reply_text("⏳ Đã lưu sản phẩm! Đang nhờ AI viết bài & vẽ ảnh Pin...")
        try:
            draft = await asyncio.to_thread(add_and_generate_fn, parsed)
            await _send_preview(update.effective_chat.id, context.bot, draft)
        except Exception as exc:
            await update.message.reply_text(f"❌ Lỗi khi tạo bài cho sản phẩm mới: {exc}")

    async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        if query is None or not query.data:
            return
        if not _is_authorized(query.message.chat_id):
            await query.answer("Bạn không có quyền duyệt trên bot này.", show_alert=True)
            return

        await query.answer("Đang xử lý...")
        parts = query.data.split(":", 1)
        if len(parts) != 2:
            return
        action, draft_id = parts

        if action == "video":
            if make_video_fn is None:
                await query.message.reply_text("⚠️ Bộ dựng video chưa được cấu hình.")
                return
            draft = store.get_draft(draft_id)
            if draft is None:
                await query.message.reply_text(f"⚠️ Không tìm thấy bản nháp {draft_id}.")
                return
            await query.message.reply_text("🎬 Đang tạo giọng đọc AI tiếng Việt & dựng video dọc 9:16 (mất ~10-15 giây)...")
            try:
                video_path = await asyncio.to_thread(make_video_fn, draft)
                caption = (
                    f"🎬 <b>Video Shorts / TikTok sẵn sàng!</b>\n"
                    f"📌 {draft.content.pin_title}\n"
                    f"{' '.join(draft.content.hashtags[:5])}"
                )
                with video_path.open("rb") as vid_file:
                    await context.bot.send_video(
                        chat_id=query.message.chat_id,
                        video=vid_file,
                        caption=caption[:1000],
                        parse_mode="HTML",
                        supports_streaming=True,
                    )
            except Exception as exc:
                await query.message.reply_text(f"❌ Lỗi khi dựng video: {exc}")
            return

        reply = await asyncio.to_thread(handle_decision, action, draft_id, store, publisher_fn, regen_fn)

        if action == "regen":
            updated = store.get_draft(draft_id)
            if updated is not None:
                await query.message.reply_text(reply)
                await _send_preview(query.message.chat_id, context.bot, updated)
                return

        markup = build_post_publish_keyboard(draft_id) if action == "approve" and "Đã đăng thành công" in reply else None
        await query.edit_message_caption(caption=reply, reply_markup=markup)

        # Nếu luồng 1 chạm vừa tự dựng xong file video .mp4 thì gửi luôn video sang Telegram để tiện đăng thêm TikTok
        if action == "approve" and "Đã đăng thành công" in reply:
            auto_mp4 = Path(store.products_csv).parent / "videos" / f"{draft_id}.mp4"
            if auto_mp4.exists():
                draft_now = store.get_draft(draft_id)
                title_line = draft_now.content.pin_title if draft_now else draft_id
                with auto_mp4.open("rb") as vid_file:
                    await context.bot.send_video(
                        chat_id=query.message.chat_id,
                        video=vid_file,
                        caption=f"🎬 Video 9:16 đã tự dựng xong cho: {title_line}",
                        supports_streaming=True,
                    )

    request = HTTPXRequest(connect_timeout=20.0, read_timeout=60.0, write_timeout=60.0)
    app = Application.builder().token(bot_token).request(request).build()
    app.add_handler(CommandHandler("start", on_help))
    app.add_handler(CommandHandler("help", on_help))
    app.add_handler(CommandHandler("stats", on_stats))
    app.add_handler(CommandHandler("next", on_next))
    app.add_handler(CommandHandler("add", on_add))
    app.add_handler(CallbackQueryHandler(on_callback))
    print("🤖 Telegram Approval Bot đang chạy (hỗ trợ /add, /next, /stats, và dựng Video Shorts)...")
    app.run_polling()
