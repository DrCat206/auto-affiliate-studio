from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, ContextTypes
from telegram.request import HTTPXRequest

from studio.models import DraftRecord, PublishResult
from studio.queue_store import QueueStore

PublisherFn = Callable[[DraftRecord], tuple[str, PublishResult]]
RegenFn = Callable[[DraftRecord], DraftRecord]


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
        # Chuyển sang approved trước để chống bấm đúp cùng lúc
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
            )
            mode = " [DRY-RUN]" if pub_result.dry_run else ""
            return (
                f"✅ Đã đăng thành công{mode}!\n"
                f"🌐 Blog: {blog_url}\n"
                f"📌 Pin ID: {pub_result.pin_id}"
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
) -> None:
    if not bot_token:
        raise ValueError("Thiếu TELEGRAM_BOT_TOKEN trong file .env")

    async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        if query is None or not query.data:
            return
        if allowed_chat_id and str(query.message.chat_id) != str(allowed_chat_id):
            await query.answer("Bạn không có quyền duyệt trên bot này.", show_alert=True)
            return

        await query.answer("Đang xử lý...")
        parts = query.data.split(":", 1)
        if len(parts) != 2:
            return
        action, draft_id = parts
        reply = handle_decision(action, draft_id, store, publisher_fn, regen_fn)

        if action == "regen":
            updated = store.get_draft(draft_id)
            if updated is not None:
                await query.message.reply_text(reply)
                with Path(updated.pin_image_path).open("rb") as photo_file:
                    await context.bot.send_photo(
                        chat_id=query.message.chat_id,
                        photo=photo_file,
                        caption=format_preview_caption(updated),
                        parse_mode="HTML",
                        reply_markup=build_approval_keyboard(updated.draft_id),
                    )
                return

        await query.edit_message_caption(caption=reply)

    request = HTTPXRequest(connect_timeout=20.0, read_timeout=30.0, write_timeout=30.0)
    app = Application.builder().token(bot_token).request(request).build()
    app.add_handler(CallbackQueryHandler(on_callback))
    print("🤖 Telegram Approval Bot đang chạy... Nhấn Ctrl+C để dừng.")
    app.run_polling()
