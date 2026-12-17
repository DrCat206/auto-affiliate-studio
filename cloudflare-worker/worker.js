/**
 * Cloudflare Worker (Miễn phí 100.000 lượt/ngày, chạy 24/7 không cần bật laptop)
 * Nhận nút bấm Telegram (Duyệt & Đăng / Viết lại / Bỏ qua / /next / /stats)
 * và kích hoạt GitHub Actions xử lý + đăng Blog + YouTube Shorts trên mây.
 *
 * Biến môi trường cần đặt trong Cloudflare Worker Settings -> Variables & Secrets:
 *   TELEGRAM_BOT_TOKEN  (Token con bot Telegram của bạn)
 *   TELEGRAM_CHAT_ID    (ID Telegram của riêng bạn)
 *   GITHUB_PAT          (GitHub Personal Access Token có quyền repo)
 *   GITHUB_REPO         (Mặc định: DrCat206/auto-affiliate-studio)
 */

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      return new Response("Auto Affiliate Studio Webhook 24/7 OK", { status: 200 });
    }

    const update = await request.json().catch(() => null);
    if (!update) return new Response("OK", { status: 200 });

    const allowedChatId = String(env.TELEGRAM_CHAT_ID || "");
    const repo = env.GITHUB_REPO || "DrCat206/auto-affiliate-studio";

    let action = "";
    let draftId = "";
    let chatId = "";
    let callbackQueryId = "";

    if (update.callback_query) {
      const cq = update.callback_query;
      chatId = String(cq.message?.chat?.id || "");
      callbackQueryId = cq.id;
      const parts = String(cq.data || "").split(":");
      if (parts.length === 2) {
        action = parts[0];
        draftId = parts[1];
      }
    } else if (update.message?.text) {
      chatId = String(update.message.chat?.id || "");
      const text = update.message.text.trim();
      if (text.startsWith("/next")) action = "next";
      else if (text.startsWith("/stats")) action = "stats";
    }

    if (!action || (allowedChatId && chatId !== allowedChatId)) {
      return new Response("OK", { status: 200 });
    }

    // 1. Phản hồi ngay cho Telegram khỏi bị xoay vòng
    if (callbackQueryId) {
      await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/answerCallbackQuery`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          callback_query_id: callbackQueryId,
          text: "☁️ Đã gửi lệnh lên máy chủ 24/7! Đợi ~45 giây nhé...",
        }),
      });
    } else {
      await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          chat_id: chatId,
          text: "☁️ Máy chủ 24/7 đang xử lý lệnh của bạn (~30-60 giây)...",
        }),
      });
    }

    // 2. Kích hoạt GitHub Actions chạy trên mây
    await fetch(`https://api.github.com/repos/${repo}/dispatches`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_PAT}`,
        Accept: "application/vnd.github+json",
        "User-Agent": "AutoAffiliateWorker/1.0",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        event_type: "telegram_action",
        client_payload: { action, draft_id: draftId },
      }),
    });

    return new Response("OK", { status: 200 });
  },
};
