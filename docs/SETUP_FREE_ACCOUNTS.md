# Hướng Dẫn Đăng Ký Các Tài Khoản Miễn Phí (0 Đồng)

Toàn bộ hệ thống **Auto Affiliate Studio** chỉ dùng các gói miễn phí chính thống. Bạn làm lần lượt 5 bước sau (tổng cộng khoảng 15–20 phút):

---

## Bước 1: Đăng ký Shopee Affiliate (để nhận hoa hồng)
1. Truy cập **Shopee Affiliate Program**: https://affiliate.shopee.vn/
2. Đăng nhập bằng tài khoản Shopee cá nhân của bạn → điền thông tin cơ bản (có thể chọn kênh chia sẻ là Pinterest / YouTube / Blog).
3. Chờ Shopee duyệt (thường 1–3 ngày làm việc).
4. Khi được duyệt: mỗi lần thấy sản phẩm hay thuộc ngách **Đồ gia dụng thông minh / Decor góc làm việc**, bạn bấm **Lấy link Affiliate** rồi dán vào file `data/products.csv` của dự án.

*(Gợi ý thêm: bạn cũng có thể đăng ký **AccessTrade** tại https://accesstrade.vn/ hoàn toàn miễn phí để lấy thêm chiến dịch Shopee/Lazada/Tiki).*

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

## Cách chạy hằng ngày
1. Copy `.env.example` thành `.env` và điền các key ở trên.
2. Thêm danh sách sản phẩm Shopee vào `data/products.csv`.
3. Mở 1 cửa sổ terminal chạy bot duyệt (chỉ cần để chạy nền hoặc chạy khi bạn muốn duyệt):
   ```powershell
   .\.venv\Scripts\python.exe -m studio.pipeline run-bot
   ```
4. Tạo bài mới & gửi lên Telegram chờ duyệt:
   ```powershell
   .\.venv\Scripts\python.exe -m studio.pipeline generate-next
   ```
   *(Bạn có thể hẹn giờ lệnh này chạy tự động mỗi ngày bằng Windows Task Scheduler hoặc GitHub Actions miễn phí!)*
