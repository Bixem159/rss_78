# rss_78

Tự động tạo nhiều file RSS 2.0 (`feeds/<ten_kenh>.xml`) từ các kênh Telegram công khai bằng **GitHub Actions** (chạy mỗi 20 phút, không cần thư viện ngoài).

## Thêm kênh Telegram mới
Mở file **`channels.txt`** và thêm 1 username mỗi dòng (không cần dấu `@`), ví dụ:
```text
quantin
kenh_khac
```
GitHub Actions sẽ tự tạo file `feeds/<ten_kenh>.xml` tương ứng.

## Link RSS trực tiếp
- `quantin`: `https://raw.githubusercontent.com/Bixem159/rss_78/main/feeds/quantin.xml`
- Kênh khác: `https://raw.githubusercontent.com/Bixem159/rss_78/main/feeds/<ten_kenh>.xml`
