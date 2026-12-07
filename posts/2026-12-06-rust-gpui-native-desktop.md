---
title: Xây dựng ứng dụng desktop đa nền tảng với Rust & GPUI
date: 2026-12-06
tags: rust, gpui, desktop
summary: Ghi chú kiến trúc khi chọn GPUI cho GameVault — tối ưu tốc độ khởi động, bộ nhớ cục bộ và trải nghiệm mượt 120fps trên Windows, macOS và Linux.
---

Khi làm công cụ desktop quản lý thư viện dữ liệu lớn (nhiều ổ đĩa, quét hàng nghìn thư mục, theo dõi cập nhật liên tục), sự khác biệt giữa ứng dụng **native GPU-accelerated** và ứng dụng bọc trình duyệt lộ rõ ngay trong 5 giây đầu sử dụng.

## Vì sao chọn Rust + GPUI?

1. **Khởi động gần như tức thì**: Không cần dựng thêm một tiến trình Chromium hay parse hàng megabyte bundle JS trước khi vẽ khung hình đầu tiên.
2. **Chiếm RAM thấp & ổn định**: Phù hợp với các tiện ích chạy nền hoặc mở song song cùng game và IDE.
3. **Một codebase cho nhiều hệ điều hành**: Cùng logic lõi Rust, render trực tiếp qua GPU (DirectX / Metal / Vulkan) với bố cục flexbox quen thuộc.

> Mục tiêu không phải bỏ hẳn web stack — với ứng dụng giàu form hoặc cần tích hợp hệ sinh thái React nhanh, **Tauri v2** vẫn là lựa chọn rất cân bằng. GPUI tỏa sáng nhất khi tốc độ phản hồi và mật độ dữ liệu là ưu tiên số 1.

## Tách lớp dữ liệu & giao diện ngay từ đầu

Một nguyên tắc giúp codebase Rust desktop dễ bảo trì là tách hoàn toàn phần **quét ổ đĩa / SQLite / HTTP tracker** ra khỏi lớp view GPUI, giao tiếp qua channel bất đồng bộ:

```rust
// Giữ UI thread chỉ làm nhiệm vụ render & nhận state snapshot
pub enum LibraryEvent {
    ScanStarted { root_count: usize },
    GameIndexed(GameEntry),
    UpdateAvailable { id: String, version: String },
    ScanFinished { elapsed_ms: u128 },
}
```

Nhờ vậy, dù đang quét 4 ổ đĩa cùng lúc hay kiểm tra cập nhật nhiều nguồn song song, khung hình cuộn danh sách vẫn giữ nhịp ổn định không bị khựng.

## Kết luận ngắn

- Cần **tốc độ tuyệt đối + tiêu thụ RAM tối thiểu** → Rust + GPUI.
- Cần **UI phức tạp nhanh chóng + backend nhẹ** → Tauri v2 + React + Rust.
- Dù chọn engine nào, giữ **local-first** và tối giản thao tác luôn mang lại trải nghiệm bền vững nhất.
