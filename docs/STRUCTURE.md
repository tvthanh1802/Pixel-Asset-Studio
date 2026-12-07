# Cấu trúc mã nguồn V6300

- `app.py`: điểm khởi chạy cho START.cmd và PyInstaller.
- `src/core/`: SQLite, hàng đợi, danh mục, workspace, sao lưu.
- `src/ai/`: Game Bible, prompt, provider, tham chiếu và ảnh tải về.
- `src/factory/`: lập kế hoạch, pack, nhân vật, chia batch.
- `src/processing/`: xử lý ảnh, tách atlas, animation, palette.
- `src/quality/`: kiểm tra kỹ thuật, kiểm kê, nghiệm thu và smoke test.
- `src/godot/`: tích hợp, xuất asset, preview.
- `src/release/`: đóng gói, so sánh, xác minh bản xuất.
- `src/ui/`: giao diện Tkinter; mỗi màn hình có module riêng.
- `examples/`: tài liệu và kế hoạch mẫu.
- `tests/`: kiểm thử; `docs/`: tài liệu.

Module dùng tên theo chức năng, không theo phiên bản. Phiên bản ứng dụng
được đặt tại `src/__init__.py`. Không đổi schema dự án, ID asset hay
đường dẫn workspace; `PIXEL_STUDIO_HOME` vẫn hoạt động.

## Kiểm thử và CLI

Chạy từ thư mục chứa app.py:

```cmd
python -m unittest discover -s tests -v
python -m src.release.environment
python -m src.quality.smoke
python -m src.release.verify pack.zip
```

Các lệnh START.cmd, RELEASE_CHECK.cmd và BUILD_EXE.cmd không đổi tên.
Các tên module cũ trong lịch sử phát triển là tên ở phiên bản tương ứng.
