# Pixel Asset Studio — V7300 RC

> 🎧 **Nghiện Truyện Đêm — Kênh YouTube của người phát triển**
>
> <a href="https://www.youtube.com/@NghienTruyenDem"><img alt="YouTube — Nghiện Truyện Đêm" src="https://img.shields.io/badge/YouTube-Nghi%E1%BB%87n%20Truy%E1%BB%87n%20%C4%90%C3%AAm-FF0000?style=for-the-badge&logo=youtube&logoColor=white"></a>
>
> **[▶ Xem kênh Nghiện Truyện Đêm và đăng ký ủng hộ](https://www.youtube.com/@NghienTruyenDem)**

Công cụ tạo asset game 2D hàng loạt: AI phân tích GDD, viết prompt, tạo sprite sheet, tách PNG và xuất Godot.

## Cài đặt (Windows)

Cài Python 3.11+ có Tkinter, clone repo và chạy `START.cmd`.

```cmd
git clone https://github.com/tvthanh1802/Pixel-Asset-Studio.git
cd Pixel-Asset-Studio
START.cmd
```

## Kết nối AI

- **Viết prompt:** 9Router (local 20128) hoặc Muse Chat (local 1413).
- **Tạo ảnh:** [Muse Gateway](https://github.com/tvthanh1802/Muse-ChatGPT-Web) hoặc ComfyUI (local 8188).
- Khởi động dịch vụ tương ứng, đặt key do Gateway của bạn cung cấp trong CMD trước khi chạy:

```cmd
set "NINEROUTER_KEY=YOUR_ROUTER_KEY"
set "MUSE_GATEWAY_KEY=YOUR_GATEWAY_KEY"
START.cmd
```

Không cần API OpenAI trực tiếp; nhập ảnh thủ công không cần key. Chỉ dùng dịch vụ được cấp phép, tôn trọng hạn mức.

## Sử dụng

1. **Production Center → Game Bible:** chọn GDD, chỉnh hồ sơ game và Art Direction.
2. Chọn AI phân tích để đề xuất asset, xem prompt và mapping; chọn Reference Studio để xem ảnh mẫu Bright Cozy và lưới tự động (Muse).
3. Lưu kế hoạch rồi chạy hàng đợi. Muse Task API tự lưu ID, trạng thái và tải ảnh về đúng sheet; Tạm dừng/Tiếp tục không gửi lại job đã có ID. Tool giữ mapping vị trí lưới và tên PNG.
4. Visual QA: kiểm tra kỹ thuật hoặc AI vision, tách nền/căn sprite, tạo lại từng ô lỗi; duyệt và xuất Godot.
5. Dùng **Lưu nháp** để tiếp tục hồ sơ/danh sách; **Khôi phục ảnh đã tải** nếu ảnh đã nhận nhưng tách lỗi. Không cần gửi lại chỉ vì lỗi tách lưới.

**V7100:** đổi giao diện dashboard và tích hợp `/v1/tasks` của Muse Gateway (cần bản Gateway có endpoint này). Nếu mất phản hồi trước khi nhận ID, kiểm tra Activity và nhập ảnh gốc thủ công; tool không tự gửi lại. Tạm dừng chỉ ngừng theo dõi tại máy, không hủy tác vụ Gateway.

## Kho mẫu Git (V7300)

13 ảnh mẫu CC0 thật từ Kenney và Pixel-Boy, đóng gói sẵn. Mở **Kho mẫu Git**, chọn mẫu, chọn Muse Chat/9Router để AI đề xuất thiết kế mới theo Game Bible, chuyển danh sách và ảnh tham chiếu vào Factory, kiểm tra mapping rồi chạy Muse. Không tự chép asset gốc vào game. [Nguồn và giấy phép](src/resources/git_samples/catalog.json).

## VFX Studio (V7200)

Chạy `INSTALL_PIXELFX.cmd` (cần Git và Node.js 18+) để cài mã nguồn MIT Pixelfx riêng, hoặc chọn checkout chính chủ đã có. VFX Studio → render A/B → preset Bright Cozy hoặc AI đề xuất tinh chỉnh → xuất PNG atlas, JSON và Godot SpriteFrames. Không thực thi code do AI sinh, không sửa thư viện gốc. [Xem ảnh so sánh render thực](docs/vfx-demo/comparison.png).

## Dữ liệu & kiểm thử

- Workspace SQLite lưu trạng thái; xuất ảnh không ghi đè file khác nội dung.
- `RELEASE_CHECK.cmd` chạy kiểm thử; `BUILD_EXE.cmd` đóng gói Windows.
- AI, hình ảnh và importer Godot vẫn cần nghiệm thu thực tế. QC kỹ thuật không thay thế duyệt ảnh bằng mắt.

[Hướng dẫn sử dụng](USER_GUIDE.md) · [Lịch sử phát triển](docs/CHANGELOG.md)

Mã nguồn chia theo chức năng trong `src/`; mẫu trong `examples/`. [Cấu trúc dự án](docs/STRUCTURE.md).
