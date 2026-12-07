---
title: Kết hợp AI Code Review & SpotBugs vào quy trình SVN / Git hằng ngày
date: 2026-10-18
tags: tooling, ai, desktop
summary: Thiết kế giao diện desktop thực dụng cho đội ngũ dùng song song SVN và Git — tự động hóa diff review, kiểm tra tĩnh và ghi log mà không phá vỡ thói quen dev.
---

Nhiều dự án doanh nghiệp vẫn vận hành song song **Subversion (SVN)** và **Git**. Trong khi hệ sinh thái Git có hàng chục client hiện đại, thao tác hằng ngày với SVN thường rời rạc giữa nhiều cửa sổ rời và bước kiểm tra thủ công dễ sót lỗi.

## Ba điểm nghẽn thường gặp nhất

- **Diff dài khó rà lỗi logic nhỏ**: Đọc hàng trăm dòng thay đổi trước khi commit dễ bỏ qua null-check, resource leak hoặc sai quy ước đặt tên.
- **Chạy static analysis chậm nhịp**: Mở công cụ phân tích tĩnh (như SpotBugs) tách rời khỏi màn hình commit khiến nhiều người bỏ qua bước kiểm tra.
- **Viết commit message & đối chiếu task lặp lại**: Chuyển qua lại giữa bảng công việc, log revision và trình quản lý mã nguồn làm đứt mạch tập trung.

## Cách tổ chức pipeline trong Honey Badger

Thay vì nhồi AI vào mọi nút bấm, chỉ đặt AI đúng vào **hai điểm tiết kiệm thời gian thật**:

1. **Tóm tắt & kiểm tra diff trước commit**: Gửi phần thay đổi đã lọc (bỏ file sinh tự động, lockfile, binary) cùng ngữ cảnh rule nội bộ để gợi ý cảnh báo sớm.
2. **Kết hợp tín hiệu tất định (SpotBugs) với nhận xét ngữ nghĩa (AI)**: Công cụ phân tích tĩnh bắt lỗi cấu trúc chắc chắn; AI giải thích nguyên nhân và đề xuất cách sửa gọn theo đúng ngữ cảnh đoạn code.

```ts
// Luôn lọc diff trước khi đưa vào AI review để giữ độ nhiễu thấp và phản hồi nhanh
export function filterReviewableFiles(files: ChangedFile[]): ChangedFile[] {
  return files.filter(
    (f) => !f.isBinary && f.changedLines <= 800 && !IGNORED_PATTERNS.some((re) => re.test(f.path))
  );
}
```

## Bài học rút ra

Công cụ dev tốt nên **im lặng khi mọi thứ ổn** và **chỉ lên tiếng đúng chỗ có rủi ro**. Giảm số lần chuyển cửa sổ thường mang lại hiệu quả thực tế cao hơn nhiều so với việc thêm tính năng phức tạp.
