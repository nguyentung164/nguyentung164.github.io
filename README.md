# nguyentung164.github.io

Personal portfolio, landing page, and Markdown engineering notes — hosted free on GitHub Pages with pure monochrome hairline aesthetics matching `github.com/nguyentung164`.

## Viết bài / Ghi chú mới (Markdown)

Chỉ cần thêm 1 file `.md` mới vào thư mục `posts/` theo định dạng `YYYY-MM-DD-ten-bai-viet.md`:

```markdown
---
title: Tiêu đề bài viết
date: 2026-12-08
tags: rust, desktop
summary: Tóm tắt ngắn 1-2 dòng hiển thị ở danh sách bài viết.
---

Nội dung bài viết viết bằng **Markdown** bình thường...
```

Push lên `main` là GitHub Actions sẽ tự build và xuất bản lên **https://nguyentung164.github.io** trong ~15 giây (đồng thời tự cập nhật số liệu & tag release mới nhất từ GitHub hằng ngày).

## Build thử cục bộ

```bash
python scripts/build.py
# Mở dist/index.html hoặc chạy: python -m http.server -d dist 8080
```
