# Hướng Dẫn Đăng Ký Các Tài Khoản Miễn Phí (0 Đồng — AccessTrade Việt Nam)

Toàn bộ hệ thống **Auto Affiliate Studio** chỉ dùng các gói miễn phí chính thống. Bạn làm lần lượt 5 bước sau (tổng cộng khoảng 15 phút):

---

## Bước 1: Đăng ký AccessTrade Việt Nam (không cần giấy tờ chứng từ thuế lúc đăng ký)
1. Truy cập **AccessTrade Publisher**: https://pub2.accesstrade.vn/ (hoặc https://accesstrade.vn/ → bấm **Đăng ký Publisher**).
2. Đăng ký miễn phí bằng **Email + Số điện thoại** (chỉ mất 2 phút, **không bắt buộc tải giấy tờ mã số thuế**).
3. Vào mục **Chiến dịch (Campaigns)** → tìm và bấm **Đăng ký chiến dịch** cho các sàn thương mại điện tử: **Lazada**, **Tiki**, **Shopee** (qua AccessTrade), hoặc **Điện Máy Xanh**.
4. Khi muốn tạo link kiếm tiền cho một sản phẩm bất kỳ (ví dụ đèn LED, kệ màn hình trên Lazada/Tiki/Shopee):
   * Copy link gốc của sản phẩm.
   * Vào mục **Công cụ → Product Link** trên AccessTrade → dán link gốc → bấm **Tạo link rút gọn** (dạng `https://go.isclix.com/...`).
   * Dán link rút gọn đó vào cột `affiliate_url` trong file `data/products.csv`.
5. *Thanh toán:* Khi có doanh thu đủ hạn mức rút, bạn mới cần xác minh CCCD và thêm tài khoản ngân hàng Việt Nam để nhận tiền (AccessTrade tự xử lý khấu trừ thuế theo quy định).

---

## Bước 2: Lấy Gemini API Key (AI viết bài miễn phí)
1. Truy cập **Google AI Studio**: https://aistudio.google.com/apikey
2. Đăng nhập tài khoản Google → bấm **Create API Key** (miễn phí Free Tier, đủ tạo hàng chục bài mỗi ngày).
3. Copy key dán vào `GEMINI_API_KEY=...` trong file `.env`.

---

## Bước 3: Tạo Bot Telegram duyệt 1 chạm (Miễn phí)
1. Mở Telegram, tìm **@BotFather** → gõ `/newbot` → đặt tên bot (ví dụ `AutoAffiliateBot`).
2. Copy **HTTP API Token** dán vào `TELEGRAM_BOT_TOKEN=...` trong `.env`.
3. Tìm bot **@userinfobot** trên Telegram, bấm Start để lấy **Id** (dãy số của riêng bạn) → dán vào `TELEGRAM_CHAT_ID=...` trong `.env`.
4. Quay lại nhắn `/start` cho con bot bạn vừa tạo để nó có quyền gửi tin nhắn cho bạn.

---

## Bước 4: Bật Blog tĩnh miễn phí bằng GitHub Pages
1. Tạo 1 repository công khai (Public) trên GitHub (ví dụ: `auto-affiliate-studio`).
2. Push thư mục `site/` lên GitHub → vào **Settings → Pages → Source: Deploy from a branch** (hoặc dùng Cloudflare Pages kết nối repo GitHub, chọn thư mục xuất bản là `site`).
3. Lấy địa chỉ web miễn phí dạng `https://<ten-ban>.github.io/auto-affiliate-studio` dán vào `SITE_BASE_URL=...` trong `.env`.

---

## Bước 5: Kết nối Pinterest Business API (Miễn phí)
1. Chuyển tài khoản Pinterest sang **Business Account** (miễn phí trong phần Cài đặt).
2. Tạo 1 Board cho ngách của bạn (ví dụ: `Decor Góc Làm Việc & Đồ Gia Dụng Thông Minh`).
3. Truy cập https://developers.pinterest.com/ → tạo App miễn phí để lấy `PINTEREST_ACCESS_TOKEN` và `PINTEREST_BOARD_ID`.
4. Dán vào `.env` và đổi `DRY_RUN=false` khi sẵn sàng đăng thật.

*(Lưu ý: Trong lúc chờ Pinterest duyệt App, bạn cứ giữ `DRY_RUN=true` — hệ thống vẫn tạo ảnh Pin, gửi Telegram duyệt và xuất bản Blog bình thường!)*

---

## Bước 6: Tự động đăng YouTube Shorts (Miễn phí — Google Cloud OAuth2)
1. Vào **Google Cloud Console**: https://console.cloud.google.com/ → tạo 1 Project mới miễn phí.
2. Vào **APIs & Services → Library** → tìm **YouTube Data API v3** → bấm **Enable**.
3. Vào **APIs & Services → Credentials → Create Credentials → OAuth client ID** (chọn loại **Desktop app**) → bấm **Download JSON**.
4. Đổi tên file vừa tải thành `youtube_client_secret.json` và chép vào thư mục `data/youtube_client_secret.json` của dự án.
5. Chạy lệnh sau **1 lần duy nhất** để đăng nhập kênh YouTube của bạn:
   ```powershell
   .\.venv\Scripts\python.exe -m studio.pipeline auth-youtube
   ```
6. Đổi `DRY_RUN=false` trong `.env`. Từ lúc này, hễ bạn bấm **✅ Duyệt & Đăng** trên Telegram, hệ thống tự động thực thi **TẤT CẢ**: đăng Blog + đẩy GitHub Pages + đăng Pinterest + dựng video 9:16 giọng AI tiếng Việt + tự upload thẳng lên **YouTube Shorts**!

---

## Cách chạy hằng ngày
1. Copy `.env.example` thành `.env` và điền các key ở trên.
2. Dán danh sách sản phẩm + link AccessTrade vào `data/products.csv`.
3. Mở 1 cửa sổ terminal chạy bot duyệt:
   ```powershell
   .\.venv\Scripts\python.exe -m studio.pipeline run-bot
   ```
4. Tạo bài mới & gửi lên Telegram chờ duyệt:
   ```powershell
   .\.venv\Scripts\python.exe -m studio.pipeline generate-next
   ```
