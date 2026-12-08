# Pixel Asset Studio — hướng dẫn sử dụng và nghiệm thu

## V7300 — Kho mẫu Git
- Mở Kho mẫu Git trên sidebar (hoặc trong AI Asset Factory). 13 PNG gốc từ 2 kho Git được đóng gói, xem hình và tác giả/giấy phép ngay cả khi offline.
- Chọn mẫu, loại asset đích, số mô tả 1–25, brief Game Bible, Muse Chat hoặc 9Router có hỗ trợ vision. AI đọc ảnh và đề xuất thiết kế mới; chỉ gửi khi xác nhận.
- Chọn Chuyển đề xuất + mẫu vào Factory hoặc Chỉ dùng ảnh tham chiếu. Kiểm tra danh sách, prompt, mapping rồi Chạy lượt mới; Factory dùng Muse, kèm mẫu và lưới đích.
- Mẫu lưu theo digest, có file provenance bên cạnh trong workspace references. Không đổi job đã đăng ký; muốn tạo biến thể mới đổi pack/ID. Chưa đảm bảo AI vẽ chuẩn grid/nét; duyệt QA trước khi xuất Godot. Sprite sheet nhân vật chỉ là tham chiếu, không tự tạo animation đúng frame.
- Nguồn: Kenney qua bill2432/kenney-2d-mirror (giấy phép trong ZIP gốc) và Pixel-Boy + AAA qua pixel-boy/NinjaAdventure (CC0 theo trang asset pack tác giả). Commit, đường dẫn, SHA256 ghi trong catalog.json. Không chạy code từ các kho mẫu.
 
## V7200 — VFX Studio

- Cài Git và Node.js 18+, chạy INSTALL_PIXELFX.cmd ở thư mục dự án. Chọn thư mục pixelfx đã cài (chỉ chạy checkout đáng tin cậy). Mở VFX Studio trên sidebar.
- Tìm hiệu ứng theo ID/category. Chọn preset Harvest Ember, Leyline Water/Wood, Moonlight hoặc Golden Harvest. Render A/B so sánh gốc và biến thể cùng seed/FPS; thay palette, glow, scale, tốc độ playback, riêng campfire có chiều cao ngọn lửa.
- Nút AI cải tiến gửi contact sheet và brief trò chơi sang Muse Chat/9Router sau xác nhận. Dùng model hỗ trợ ảnh. AI chỉ đề xuất JSON giới hạn, không sửa code. Render lại để kiểm tra.
- Xem animation, kiểm tra frame rỗng/trùng, biên, kết thúc và vòng lặp. QC là kiểm tra kỹ thuật, không đảm bảo thẩm mỹ. Hiệu ứng phụ thuộc actor có thể mang silhouette dummy; xem trước với nhân vật của bạn.
- Xuất PNG + Aseprite JSON hoặc Godot SpriteFrames vào assets/sprites/vfx/TÊN. Giữ tên mới, không ghi đè. Đọc PIVOT.txt để đặt anchor (centered=false, nearest). Không sửa scene game. Bộ 5 palette tạo ứng viên ở thư mục review, không xuất game tự động.
- Mã upstream checkout theo commit 5294518ce7c72e48b6100a744596e0acf57f2826; MIT, giữ license/notice trong mỗi pack xuất. Không dùng font Patch.
- Kiểm thử thực tế tùy chọn: set PIXELFX_TEST_ROOT=đường_dẫn_pixelfx rồi chạy RELEASE_CHECK.cmd.


## V7100 — Muse Task API và giao diện mới

- Khởi động Muse Gateway local tại `127.0.0.1:1413` (bản có `POST /v1/tasks` và `GET /v1/tasks/ID`). Đặt `MUSE_GATEWAY_KEY` như trước.
- Tạo ảnh Muse gửi đúng một task cho mỗi sheet, kèm hai ảnh tham chiếu nếu có. ID và trạng thái được lưu trong SQLite trước khi bắt đầu theo dõi. Ảnh hợp lệ được lưu ngay trước bước tách.
- Bấm **Tạm dừng** để dừng theo dõi, không hủy task đang chạy trên Gateway. Khi mở lại workspace, bấm **Tiếp tục** để theo dõi ID cũ. Không đổi provider cho sheet có liên kết Muse.
- Nếu POST chưa nhận được ID và không thể xác nhận yêu cầu bị từ chối, xem Activity của Gateway, tải và nhập đúng ảnh thủ công. Không tự gửi lại yêu cầu không rõ kết quả.
- Với task failed/cancelled, chọn sheet → Xử lý → Muse Task · thử lại lỗi. Tool kiểm tra trạng thái Gateway; sau khi xác nhận đã hết lỗi/hạn mức, bạn có thể bấm Tiếp tục để tạo tác vụ mới. Không tự chuyển tài khoản, không tự retry lỗi hạn mức.
- Nếu task thành công nhưng không tải được ảnh, Tiếp tục sẽ lấy lại kết quả cùng Task ID. Link có thể hết hạn do chính sách lưu trữ của Gateway; khi đó cần khôi phục từ Media Gallery nếu còn.
- Production Center có thẻ thống kê và cột Gateway; bảng bên phải màn hình chính có Task ID và nút Copy ID. Giao diện native giữ tương thích Windows/EXE.


## Quy trình chính V7000

1. Khởi động 9Router hoặc Muse Gateway, đặt biến môi trường tương ứng như README. Muse dùng cổng 1413, 9Router dùng 20128.
2. AI Asset Factory → Game Bible: nhập GDD, chọn model, phân tích tối đa 60 asset mỗi lượt. Xem lại mô tả, hồ sơ và mapping trước khi lưu kế hoạch. Có thể dùng danh sách thủ công.
3. Lưu nháp để giữ tài liệu, danh sách, model và ảnh mẫu trong workspace; khi đóng cửa sổ có nhắc lưu. Không lưu key vào hồ sơ. Bản sao lưu workspace bao gồm bản nháp, vì vậy hãy giữ riêng nếu GDD chưa công khai.
4. Chọn Muse hoặc ComfyUI và chạy từng lượt sau khi xác nhận. Tool dừng khi gặp lỗi; không tự gửi lại.
5. Nếu đã tải ảnh nhưng bước tách thất bại, chọn sheet pending rồi dùng Xử lý → Khôi phục ảnh đã tải. Chọn Có để thử tách lại tại máy; nếu tách sai, chọn Không để lưu ảnh gốc ra file, sửa hoặc dùng nhập ảnh thủ công. Nếu nhập thành công, bản tạm trong SQLite được dọn; atlas review và PNG vẫn còn.
6. Kiểm tra kỹ ảnh, duyệt và xuất Godot. Các hướng dẫn dưới đây dành cho tính năng phụ trợ và các bản trước.

## Production Center (V7000)
- Mở Kế hoạch → Production Center V7000. Tạo kế hoạch từ Game Bible, AI Asset Factory hoặc quét tham chiếu Godot tĩnh; quét không tự biết các asset chưa được khai báo.
- Danh sách hiển thị job mới, chờ tiếp tục, ảnh cần khôi phục, chờ duyệt, ứng viên sửa, đã duyệt và đã xuất. Chọn job mới để chạy lượt có giới hạn; không gửi lại job cũ tự động.
- Kiểm tra ảnh: xem từng ô, chọn tối đa 16 ô và model hỗ trợ vision qua Muse Chat hoặc 9Router. Xác nhận gửi ảnh/mô tả; AI nhận xét pass/fail/uncertain, không tự duyệt. Kết quả cũ không còn hiệu lực nếu ảnh đã thay đổi. Model không hỗ trợ vision hoặc trả JSON lỗi thì báo lỗi, không tự đổi model hoặc gửi lại.
- Tách nền/căn sprite tĩnh: chỉ nền phẳng nối với mép, xem trước và xác nhận; có hoàn tác một bước. Tile và animation không tự căn lại để giữ cạnh và baseline.
- Tạo lại ô: chọn một ô và nhập yêu cầu sửa. Mỗi ô tối đa 2 ứng viên, tạo job 1×1 riêng. Sau khi có ảnh, mở ứng viên trong QA, xem rồi áp dụng vào đúng ô của sheet gốc còn review. Nếu ô gốc đã đổi, ứng viên cũ bị chặn. Không xuất ứng viên riêng; kiểm tra lại và duyệt sheet gốc.
- Character Consistency: chọn hồ sơ có ảnh riêng, bật đính kèm khi dùng Muse. Ảnh nhận diện và lưới được đóng băng theo revision cho mọi hướng, hành động và chân dung; không bảo đảm AI giữ chính xác mọi đặc điểm.
- Xuất đã duyệt: kiểm tra đường dẫn và không ghi đè file game khác nội dung. Cần nghiệm thu trong Godot.

## Reference Studio (V6400)
- Trong AI Asset Factory hoặc Game Bible, mở Reference Studio. Có 8 mẫu Bright Cozy gốc theo nhóm asset; có thể nhập PNG/JPEG/WebP riêng theo loại. Mẫu mặc định tự chọn cho Art Direction chứa Bright Cozy, ảnh riêng theo loại ưu tiên hơn; không ép phong cách Bright Cozy vào dự án khác.
- Khi bật tự chọn và dùng Muse, job mới lưu 2 ảnh theo checksum: ảnh phong cách và lưới đúng số hàng/cột, tỷ lệ ô. Lưới xem trước hỗ trợ 1/2/3/4/8; giới hạn tạo batch hiện tại vẫn 1–4.
- Ảnh mẫu thủ công trong Game Bible ưu tiên hơn thư viện. Để chỉ gửi văn bản, bỏ ảnh mẫu thủ công và tắt tự chọn. ComfyUI không dùng tính năng này (workflow riêng vẫn hoạt động).
- Job đã đăng ký giữ nguyên các ảnh đã chốt; đổi tham chiếu chỉ áp dụng cho job mới. Không sửa hoặc gửi lại job cũ.
- Tool kiểm tra chia lưới, ô trống và cảnh báo nền đục/chạm mép khi ảnh có alpha; không thể xác nhận đúng chủ thể hoặc thẩm mỹ. Nếu tách lỗi, dùng khôi phục ảnh đã tải.

## Bắt đầu
- Cài Python 3.11+ có Tk, chạy START.cmd. Không cần API key nếu nhập PNG thủ công.
- Sao lưu dự án bằng Sao lưu / khôi phục trước khi cập nhật. Không xóa workspace cũ.
- Muốn bản nguồn và EXE cùng dùng một workspace, đặt biến môi trường `PIXEL_STUDIO_HOME` trỏ đến thư mục chứa workspace/ và projects/ hiện hữu. Mặc định vẫn dùng thư mục ứng dụng.
- Chạy BUILD_EXE.cmd để tạo bản độc lập trong dist/v7000. Không tự ghi đè bản build cũ.

## Sản xuất asset
1. Kế hoạch → PixelFantasy V10 pack. 50 atlas / 260 ô, chỉ tạo kế hoạch, không tự gửi prompt hoặc phát sinh ảnh.
2. Chọn atlas, kiểm tra prompt và mapping. Dùng Muse Gateway được cấp phép hoặc workflow ComfyUI.
3. Test kết nối chỉ kiểm tra cổng TCP local 1413/8188; không xác nhận tài khoản, API key hay khả năng tạo ảnh.
4. Chọn tạo một ảnh hoặc nhập ảnh tải về. Kiểm tra từng ô, chỉnh crop, nền, animation và bảng màu, sau đó duyệt.
5. Liên kết thư mục chứa project.godot. Asset sẵn sàng kiểm tra PNG lẫn metadata. Xuất tất cả kiểm tra trước toàn bộ sheet đã duyệt; không ghi đè file khác nội dung. Lỗi đĩa hoặc thay đổi bên ngoài trong lúc xuất vẫn có thể gây xuất dở.
6. Godot 4: mở project, đợi import PNG, thử SpriteFrames cho AnimatedSprite2D và TileSet cho TileMapLayer. Kiểm tra chuyển động, camera và collision bằng mắt.
7. Đóng gói ZIP hoặc snapshot để lưu trữ.

## Checklist Windows thực tế
- [ ] START.cmd mở giao diện, chuyển tab và truy cập workspace cũ.
- [ ] RELEASE_CHECK.cmd chạy tất cả test.
- [ ] Test kết nối với Muse đang chạy; tạo một atlas, kiểm tra trả ảnh rồi duyệt.
- [ ] Với ComfyUI, chọn workflow API có đúng một {{PROMPT}}, chạy một atlas và kiểm tra ảnh.
- [ ] Xuất vào một project Godot thử nghiệm, mở SpriteFrames/TileSet và chạy scene.
- [ ] Backup, restore vào workspace mới và đối chiếu các ảnh.
- [ ] BUILD_EXE.cmd, mở EXE, xác nhận workspace đúng, chạy lại build không xóa bản cũ.

Chỉ gọi Stable sau khi các mục thực tế đã được nghiệm thu. Không tự retry khi nhà cung cấp báo lỗi hoặc hết hạn mức.

## Asset Director V11
Mở Kế hoạch → Asset Director V11. Nạp examples/example-director.md, chọn Xem trước.
P0 là thiết yếu, P1 mở rộng, P2 hoàn thiện. Kiểm tra trạng thái new/pending/review/approved/exported/conflict.
Nhập kế hoạch chỉ thêm mục mới; Nhập & chạy hàng đợi chỉ gửi các mục chưa có ảnh sau khi xác nhận.
Nếu thiết kế thay đổi làm xung đột ID hoặc đường dẫn, dùng pack mới hoặc điều chỉnh yêu cầu; không ghi đè ảnh cũ.
Thư mục build hiện tại là dist/v11; giữ PIXEL_STUDIO_HOME nếu dùng chung workspace.

## Production Release V20 RC
Vào Xuất game → Production Release V20, chọn pack cần phát hành (hoặc Tất cả).
Chọn Godot nếu muốn kiểm tra xung đột với dự án đích. Xem báo cáo; duyệt và sửa mọi sheet bị BLOCKED.
Tạo ZIP release chỉ khi toàn bộ phạm vi đã chọn đạt gate. ZIP không sửa trạng thái sheet hay game.
Nút Kiểm tra ZIP đối chiếu checksum và đường dẫn, không giải nén. Checksum phát hiện thay đổi dữ liệu, không chứng minh tác giả.
Có thể xuất CSV danh mục và JSON báo cáo riêng. Sau khi build EXE V20, chạy checklist Windows ở trên; không xóa workspace cũ.

## Release Center V30 RC
1. Tạo ZIP từ Production Release V20.
2. Release Center V30 → So sánh 2 ZIP (chọn bản cũ rồi bản mới).
3. Kiểm tra Godot: xem các file mới, giống, xung đột và đường dẫn không an toàn.
4. Stage file mới: chọn đường dẫn thư mục mới ngoài game. Chỉ file chưa có ở game được sao chép; kể cả metadata mới cũng cần xem lại nếu nó tham chiếu asset xung đột. Không tự chép staging vào game; xem báo cáo update-report.json và backup trước khi tích hợp thủ công.
5. Tab Nghiệm thu thủ công: chọn trạng thái thực tế rồi lưu JSON.
6. BUILD_EXE.cmd xuất dist/v30; giữ PIXEL_STUDIO_HOME nếu muốn dùng chung dữ liệu.

## Unified Studio V40
Mở WORKSPACE → Unified Studio V40. Chọn pack, loại asset và trạng thái, hoặc tìm nhiều từ trong tên/đường dẫn.
Chọn atlas để xem ảnh, mapping và prompt. Mở atlas đưa bạn về màn hình chính để tạo, QC và duyệt.
Các nút dưới cùng mở Asset Director, kiểm tra sẵn sàng và công cụ phát hành. Mở lại Unified Studio để cập nhật index sau khi sửa dữ liệu.

## AI Asset Factory V50
Vào Workspace → AI Asset Factory V50. Chọn pack, loại, từ khóa và số atlas cho lượt sản xuất.
Bấm Xem trước, kiểm tra số yêu cầu và danh sách. Chạy lượt đã xem sẽ dùng provider đã chọn ở màn hình chính, yêu cầu xác nhận trước khi gửi.
Sheet đã từng gửi nhưng chưa có ảnh được loại khỏi lượt mới; kiểm tra lịch sử nhà cung cấp trước khi dùng Tiếp tục thủ công.
Khi lỗi/hạn mức, lượt chạy dừng. Dữ liệu đã tạo được giữ lại. Duyệt ảnh rồi dùng Production Release V20 hoặc Release Center V30 để phát hành.

## Workspace Health V1000
Mở WORKSPACE → Workspace Health V1000 trước khi sản xuất hoặc phát hành. Bỏ chọn chỉ hiện cảnh báo/lỗi để xem toàn bộ atlas. Xuất báo cáo JSON để lưu checksum, lịch sử và các mục cần kiểm tra. PASS nghĩa là không phát hiện lỗi cấu trúc trong phạm vi kiểm tra, không thay thế duyệt hình ảnh hoặc kiểm tra quyền sử dụng. Không tự xóa mục review không liên kết.

## Smart Grid Slicer V1001
Chọn atlas chờ tạo → Xử lý → Smart Grid Slicer → chọn ảnh. Điều chỉnh lề ngoài đối xứng và khe giữa ô theo pixel. Bấm Xem trước; kiểm tra số thứ tự trên ảnh. Có thể bật cắt lề alpha cho vật thể độc lập, nhưng nên tắt cho animation để giữ điểm neo. Nhập atlas rồi kiểm tra từng PNG trước khi duyệt.

## Character Consistency V1002
Lưu hồ sơ ở Studio → Hồ sơ nhân vật. Mở Character Consistency, chọn nhân vật, hành động và số frame. Xem trước rồi nhập kế hoạch. Revision cố định theo mô tả; đổi mô tả sẽ tạo đường dẫn mới. Kiểm tra ảnh thực tế trước khi duyệt, không tự gửi ảnh tham chiếu.

## Production Gate V1010
Mở Xuất game → Production Gate V1010. Chọn pack và thư mục project.godot. Bấm Kiểm tra, sửa các lỗi và cảnh báo. Chỉ chọn pass ở mỗi mục nghiệm thu khi đã chạy thử thực tế. Xuất báo cáo JSON để lưu biên bản; Tạo ZIP RC chỉ kiểm tra local, không tự xác nhận stable.

## Release Verifier V1020
Xuất game → Release Verifier V1020 → Kiểm tra ZIP. Sau khi tích hợp asset thủ công vào Godot, chọn Đối chiếu Godot. Metadata PASS và installed_match=true nghĩa là PNG/mapping đạt kiểm tra và các file trong gói khớp nội dung ở đích, không xác nhận scene chạy đúng. Xuất báo cáo JSON để lưu nghiệm thu.

## Pixel Art Prompt Lab V1100
Chọn atlas → Xử lý → Pixel Art Prompt Lab. Chọn Muse hoặc ComfyUI để xem prompt chính xác tương ứng; copy hoặc xuất JSON. Cảnh báo kích thước chỉ là gợi ý, không chặn asset tùy chỉnh. Prompt mới áp dụng cho yêu cầu tạo ảnh sau khi cập nhật, không thay đổi ảnh cũ.

## Animation Timing Studio V1200
Chọn animation có ảnh → Xử lý → Animation Timing V1200. Chọn hướng, FPS và hệ số từng frame. Ví dụ FPS 8, duration 2.0 tương ứng 250ms. Lưu khi sheet đang review, trước khi duyệt. Xuất GIF hướng đang xem để kiểm tra; GIF có độ chính xác thời gian giới hạn theo định dạng. Xuất TRES qua quy trình hiện có.
