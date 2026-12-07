---
title: Thiết kế pipeline Việt hóa game đa nền tảng với Tauri v2, Python & Gemini AI
date: 2026-08-22
tags: tauri, ai, python
summary: Cấu trúc pipeline dịch tự động nhiều tựa game — bảo vệ biến định dạng, đồng bộ thuật ngữ bằng glossary và luôn tạo backup an toàn trước khi ghi đè file gốc.
---

Dịch thủ công hàng chục nghìn chuỗi hội thoại và giao diện game mất hàng tháng, nhưng nếu đưa thẳng toàn bộ file XML/JSON cho LLM dịch tự do thì rất dễ hỏng cú pháp, lệch đại từ xưng hô hoặc mất biến nội suy (`%s`, `{0}`, `<color=...>`).

## Kiến trúc 4 bước an toàn

Khi xây dựng **Multi-Game Localization Tool**, toàn bộ quy trình được tách thành 4 lớp độc lập:

1. **Game Adapter / Parser**: Mỗi tựa game chỉ cần một adapter nhỏ để trích xuất cặp `(key, source_text, context)` và đóng gói ngược lại đúng định dạng gốc.
2. **Placeholder Guard**: Tạm khóa toàn bộ token kỹ thuật thành mã đánh dấu bất biến trước khi gửi dịch, rồi xác thực 100% token còn nguyên vẹn sau khi nhận kết quả.
3. **Glossary & Batch Context**: Đính kèm bảng thuật ngữ (tên riêng, địa danh, chỉ số game) vào từng batch để hàng nghìn dòng giữ chung một văn phong.
4. **Atomic Backup & Patch**: Luôn sao lưu bản gốc có timestamp trước khi ghi file đã dịch để có thể hoàn tác chỉ bằng một cú click.

```python
# Kiểm tra toàn vẹn placeholder sau mỗi batch dịch AI
import re

TOKEN_RE = re.compile(r"(\{\d+\}|%[sd]|<[^>]+>)")

def verify_tokens(source: str, translated: str) -> bool:
    return sorted(TOKEN_RE.findall(source)) == sorted(TOKEN_RE.findall(translated))
```

## Tại sao kết hợp Tauri v2 + Python?

- **Tauri v2 + React** mang lại giao diện desktop nhẹ, đa nền tảng, hiển thị bảng dịch hàng nghìn dòng mượt mà.
- **Python** xử lý linh hoạt đủ loại định dạng file game (XML, binary table, JSON, CSV) và gọi batch API nhanh gọn.

> Tự động hóa bằng AI không thay thế khâu biên tập cuối cùng, nhưng giúp rút 90% công đoạn nặng nhọc để người dịch tập trung vào chất lượng câu chữ.
