# quantin-rss

Tự động tạo file **`feed.xml` (RSS 2.0)** từ kênh Telegram công khai `https://t.me/s/quantin` bằng **GitHub Actions** (chạy mỗi 20 phút, không cần thư viện ngoài).

## Cách đưa lên GitHub (3 bước)
1. Tạo 1 repo public mới trên GitHub (ví dụ: `Bixem159/quantin-rss`).
2. Push thư mục này lên nhánh `main`:
   ```powershell
   git init -b main
   git add .
   git commit -m "Initial quantin RSS workflow"
   git remote add origin https://github.com/Bixem159/quantin-rss.git
   git push -u origin main
   ```
3. Vào tab **Actions** trên GitHub → chọn **Update Telegram RSS Feed** → bấm **Run workflow** lần đầu.

## Link RSS trực tiếp sau khi chạy xong
```text
https://raw.githubusercontent.com/Bixem159/quantin-rss/main/feed.xml
```
*(Đổi `Bixem159/quantin-rss` theo tên repo thực tế của bạn.)*
