# Hướng Dẫn Bật Chế Độ Chạy Đám Mây 24/7 (0 Đồng — Tắt Hẳn Laptop Vẫn Chạy)

Làm đúng **3 bước (mất ~5 phút, hoàn toàn miễn phí)** là bạn có thể tắt laptop cả tháng, chỉ cần cầm điện thoại bấm **✅ Duyệt & Đăng** trên Telegram!

---

## Bước 1: Dán 4 bí mật vào GitHub Repository Secrets (2 phút)
1. Mở: `https://github.com/DrCat206/auto-affiliate-studio/settings/secrets/actions`
2. Bấm **New repository secret** và tạo lần lượt **4 secret** sau (copy từ file `.env` và `data/youtube_token.json` trên máy bạn):
   * `GEMINI_API_KEY` → giá trị `GEMINI_API_KEY` trong `.env`
   * `TELEGRAM_BOT_TOKEN` → giá trị `TELEGRAM_BOT_TOKEN` trong `.env`
   * `TELEGRAM_CHAT_ID` → giá trị `TELEGRAM_CHAT_ID` trong `.env`
   * `YOUTUBE_TOKEN_JSON` → mở file `data/youtube_token.json` trên máy bạn, copy **toàn bộ nội dung JSON** dán vào đây.

*(Từ ngay sau Bước 1 này, máy chủ GitHub đã tự động tạo bài + gửi ảnh về Telegram lúc **19:00 hằng ngày** kể cả khi laptop tắt!)*

---

## Bước 2: Tạo 1 GitHub Token để nút bấm Telegram gọi được GitHub Actions (1 phút)
1. Mở: https://github.com/settings/tokens/new (đang đăng nhập nick **DrCat206**).
2. Đặt Note: `telegram-cloud-worker`, Expiration: `No expiration` (hoặc 1 năm), tích chọn duy nhất ô **`repo`** → bấm **Generate token** → copy chuỗi `ghp_...` lại.

---

## Bước 3: Dán Cloudflare Worker miễn phí & nối Webhook Telegram (2 phút)
1. Đăng ký/đăng nhập miễn phí tại https://dash.cloudflare.com/ (không cần thẻ ngân hàng).
2. Vào **Workers & Pages → Create → Create Worker** → đặt tên `auto-affiliate-bot` → bấm **Deploy**.
3. Bấm **Edit code** → xóa code mẫu, dán toàn bộ nội dung file `cloudflare-worker/worker.js` vào → bấm **Deploy**.
4. Vào tab **Settings → Variables and Secrets** của Worker đó, thêm 4 biến (chọn **Secret** cho token):
   * `TELEGRAM_BOT_TOKEN` = token bot Telegram của bạn
   * `TELEGRAM_CHAT_ID` = ID Telegram của bạn
   * `GITHUB_PAT` = chuỗi `ghp_...` vừa tạo ở Bước 2
   * `GITHUB_REPO` = `DrCat206/auto-affiliate-studio`
5. Copy địa chỉ Worker của bạn (dạng `https://auto-affiliate-bot.<ten>.workers.dev`) rồi mở 1 tab trình duyệt dán link sau để nối Telegram (thay 2 chỗ chữ in hoa):
   ```text
   https://api.telegram.org/bot<TELEGRAM_BOT_TOKEN>/setWebhook?url=<WORKER_URL>
   ```
   Trình duyệt hiện `{"ok":true,"description":"Webhook was set"}` là **HOÀN TẤT 100%**!

*(Lưu ý: Sau khi nối Webhook 24/7 xong, bạn tắt bot chạy trên laptop đi để tránh trùng lệnh nhé — từ đó mọi thứ chạy hoàn toàn trên mây 24/7!)*
