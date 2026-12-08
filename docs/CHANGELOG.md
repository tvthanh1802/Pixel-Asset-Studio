## V7300 RC — Git sample library and AI art direction

- 13 verified CC0 image references from two pinned Git sources; source hashes, author and license provenance.
- Vision-based asset design drafts and existing Muse Factory reference + grid workflow, explicit review before sending.

# V7200 — VFX Studio

- Kết nối local Pixelfx (244 hiệu ứng tại commit đã kiểm thử), không sao chép thư viện vào repo.
- Render A/B, preset Bright Cozy, AI vision đề xuất tham số đã kiểm tra, giữ nguồn gốc và seed.
- Xuất PNG atlas alpha chính xác, Aseprite JSON, Godot SpriteFrames + pivot/attribution; tạo bộ 5 palette.
- Kiểm tra animation kỹ thuật và hiển thị cảnh báo; không tự duyệt thẩm mỹ hoặc sửa game.

# V7100 — Muse Task API & Dashboard

- Tích hợp giao thức task local từ lib.zip do chủ dự án cung cấp, lưu intent trước POST, Task ID sau phản hồi.
- Tạm dừng polling, khôi phục qua GET, xác nhận thủ công task thất bại, không tự gửi lại yêu cầu chưa xác định.
- Kiểm tra một ảnh kết quả, URL media local, kích thước và định dạng; lưu trước tách lưới.
- Giao diện native phong cách dashboard, sidebar navy, thẻ trạng thái, cột Gateway và Copy ID.
- Giữ ComfyUI, prompt, tham chiếu, QC và quy trình xuất hiện tại.

# V7000 — Production Center & Visual QA

- Trung tâm sản xuất, tận dụng Game Bible, Reference Studio, Character Studio và kiểm kê Godot.
- AI vision theo ô, phản hồi JSON có kiểm tra và cache gắn với hash ảnh; chỉ tư vấn.
- Tách nền phẳng/căn sprite có xem trước và undo; ứng viên sửa từng ô, không ghi đè bản đã duyệt.
- Tham chiếu nhận diện nhân vật theo revision. Giữ queue và cơ chế khôi phục cũ.

---

# V6400 — AI Reference Studio

- 8 ảnh tham chiếu gốc Bright Cozy theo loại asset, tạo bằng AI; riêng ảnh chân dung dùng minh họa anime.
- Ảnh riêng theo loại, xem trước lưới, tự chọn và lưu checksum cho job Muse mới.
- Đính kèm hai ảnh với vai trò tách biệt; kiểm tra bố cục kỹ thuật, giữ ảnh khi tách lỗi.
- Không thay đổi job đã đăng ký.

---

# V6300 — Sắp xếp mã nguồn

- Gom module theo chức năng trong `src/`, bỏ hậu tố phiên bản khỏi tên module.
- Gộp nhóm prompt và xử lý ảnh, chia sẻ checksum SHA-256.
- Giữ launcher, dữ liệu và định dạng workspace.
- CLI hiện tại: `python -m src.release.verify`, `python -m src.quality.smoke`. Mẫu nằm trong `examples/`.

---

# Pixel Asset Studio — V6100.0 RC
Công cụ desktop sản xuất atlas PixelFantasy theo danh sách đã định nghĩa. Python 3.11+, Pillow, Tkinter. Không lưu key, không quản lý tài khoản hoặc vượt giới hạn dịch vụ.

## Windows
Clone repo, cài Python với Tk, chạy START.cmd. Nếu dùng Muse Gateway, chạy Gateway 1413 trước, lấy key từ Connect. Trong CMD tại thư mục repo:
```cmd
set "MUSE_GATEWAY_KEY=YOUR_GATEWAY_KEY"
START.cmd
```
Dùng API local được mô tả trong Muse-ChatGPT-Web; không cần key nếu nhập ảnh có sẵn. Chỉ sử dụng dịch vụ và tài khoản được cấp phép. Mỗi lượt chạy tuần tự, dừng khi lỗi/hạn mức, không tự retry. Nếu kết nối bị ngắt sau khi gửi yêu cầu, kiểm tra kết quả ở Gateway trước khi chạy lại.

## Quy trình
1. Nhập example-plan.json hoặc một kế hoạch JSON tự tạo.
2. Chọn sheet, tạo một ảnh hoặc chạy hàng đợi. Có thể nhập ảnh tải về tên bất kỳ bằng nút Nhập ảnh có sẵn: sheet đang chọn là ID liên kết.
3. Atlas phải chia đều theo rows/cols, ưu tiên đúng tỷ lệ từng ô; cắt theo thứ tự từ trái sang phải, trên xuống dưới; resize nearest-neighbor. Kiểm tra thủ công từng ô, nền, nội dung, màu và quyền sử dụng trước khi duyệt. AI không bảo đảm sinh đúng layout.
4. Xuất Godot: chọn thư mục chứa project.godot. Mặc định các đường dẫn mẫu nằm dưới assets/sprites/generated/ (thư mục mới, không ghi đè sprite đang dùng). Hỗ trợ assets/sprites/ và assets/tilesets/. Godot tự import PNG; không tự sửa scene.
5. Registry SQLite lưu trạng thái. workspace/review/<sheet-id>/ chứa atlas và từng PNG; chỉ sheet đã duyệt mới xuất. Nếu file đích khác nội dung, xuất bị từ chối. Không chạy hai instance cùng workspace.

## Định dạng kế hoạch
Mảng JSON gồm các sheet: id, rows, cols, width, height, cells (mỗi ô gồm name và path). width/height là kích thước PNG đích, không phải kích thước ảnh nguồn. ID không đổi; nếu chỉnh prompt/map hãy tạo ID và đường dẫn phiên bản mới. Xem example-plan.json. Không tự suy đoán tên ảnh tải về. Kế hoạch mẫu 4 atlas, 16 asset.

## Roadmap
- V0.1: registry, prompt, import, batch tuần tự, atlas slicer, preview, duyệt và xuất không ghi đè.
- V0.2: chỉnh mapping từng ô, crop/padding, tạo catalog hàng trăm vật phẩm, lọc/truy vấn, retry có xác nhận.
- V0.3: nền trong suốt, kiểm tra bảng màu, phát hiện trùng, preview animation.
- V0.4: tileset terrain mapping, atlas metadata, Godot SpriteFrames.
- V1.0: quy trình sản xuất hàng nghìn frame/asset, kiểm thử tích hợp và quản lý phiên bản.

## Test
```cmd
python -m unittest discover -s tests -v
```
Kiểm thử local không cần Gateway. Muse thật và giao diện Windows cần xác nhận trên máy người dùng.

## V0.2–V0.6 (incremental)
- Catalog tự động: 196 mục gợi ý, 49 atlas (items/farming/nature/tools). Đây là danh sách sản xuất, chưa phải ảnh đã tạo; lọc theo ID/trạng thái.
- Sprite Animation: tạo kế hoạch 4 hướng, 4 frame mặc định, 16×32; xem animation từng hướng.
- Character Portrait: 8 biểu cảm, 96×96; mô tả nhân vật dùng lại cho mọi ô trong sheet. Chưa hỗ trợ gửi ảnh tham chiếu tự động.
- Tileset: 16 biến thể địa hình 16×16; cần kiểm tra khả năng ghép cạnh trong Godot, chưa tạo terrain bitmask tự động.
- Chỉnh ô / QC: xem từng ô, nhập tọa độ crop tuyệt đối từ atlas gốc, xóa nền liên thông viền theo màu góc trái (tùy chọn, không dùng cho nền phức tạp), sửa lại từ atlas gốc. Cảnh báo ô đục, trùng pixel, trống; kiểm tra nội dung thủ công.
- Ảnh khác tỷ lệ ô được căn giữa, giữ tỷ lệ và padding trong suốt, có cảnh báo. Ảnh không chia hết lưới vẫn cần chỉnh nguồn trước khi nhập.
- Xuất metadata JSON chứa res://, hàng/cột, kích thước, FPS và frame; phiên bản V0.9 sinh SpriteFrames .tres khi xuất animation. Có nút xuất tất cả sheet đã duyệt.

## V0.7–V0.9
- Catalog mở rộng: 1.088 mục (bao gồm frame), 152 sheet, không thay đổi ID catalog V0.6.
- Phiên bản mới: clone kế hoạch với ID và đường dẫn hậu tố riêng, không ghi đè bản cũ.
- QC trước duyệt và xuất: kiểm tra tồn tại, kích thước, alpha không rỗng. Cảnh báo trùng/nền đục vẫn cần người dùng đánh giá.
- Xuất cùng metadata JSON và SpriteFrames .tres Godot 4 cho animation, có 4 hướng, FPS và thứ tự frame; lưu tại assets/sprites/generated/metadata. Kéo resource vào AnimatedSprite2D trong Godot. Chưa chạy kiểm chứng importer Godot thực tế.
- Catalog là kế hoạch sản xuất chứ không phải ảnh đã tạo. Chỉ chạy số lượng yêu cầu phù hợp với quyền sử dụng và hạn mức.

## V1.0 UI refresh
- Bright Cozy theme, sidebar grouped by workflow, metric cards counting planned cells by status.
- Resizable library/inspector panes, search by ID or cell name, status filter, scrollable library.
- Inspector tabs: atlas preview, prompt, row/column and exact Godot output paths.
- Context-sensitive approve/export buttons, disabled editing during batch, progress feedback, safe close while a request is running.
- Existing SQLite workspace unchanged. No new dependencies. Windows visual layout and live Muse/Godot integration still require a real-machine check.

## V1.1–V1.3
- Gallery phân trang 12 atlas, tìm theo ID, nền caro và mở lựa chọn trong thư viện.
- Smart Sprite Slicer: xem lưới nguồn, kéo chuột khoanh vùng, chọn ô đích, xem lại sprite đã xử lý.
- Tùy chọn xóa nền viền, cắt lề alpha, giảm bảng màu 8–128 màu không dithering, giữ alpha và kích thước đích. Undo/redo một bước mỗi ô, atlas gốc không đổi.
- Chưa có tự nhận diện vật thể, chỉnh mapping kéo thả, xử lý AI xóa nền phức tạp hoặc lịch sử nhiều bước. GUI Windows cần kiểm thử trực tiếp.

## V1.4–V1.6
- Hồ sơ nhân vật: lưu tên, mô tả, bảng màu và ảnh tham chiếu local, lập portrait + walk từ cùng mô tả. Ảnh tham chiếu chưa gửi qua API.
- Ghép bản đồ: chọn tileset đã có ảnh, tô lưới 8×8, cảnh báo cạnh pixel khác nhau (chỉ tham khảo); xuất TileSet .tres gồm từng tile độc lập, chưa thiết lập terrain/collision.
- Timeline: chỉnh FPS 1–30, đổi thứ tự frame theo hoán vị, xem 4 hướng và onion skin, GIF, lưu thứ tự cho SpriteFrames. Chưa có timeline kéo thả hoặc nhân bản frame. Windows và Godot importer thực tế chưa kiểm chứng.

## V1.7–V2.0 — Asset Factory
- Factory catalog: 755 sheet, 10.256 ô asset/frame, gồm catalog cũ, 60 hồ sơ vai trò nhân vật, chân dung, 8 kiểu animation và địa hình theo biome. Đây là kế hoạch, không phải ảnh đã tạo.
- Hàng đợi chỉ lấy sheet pending trong danh sách đang lọc; chọn số sheet cho mỗi lượt (mặc định tối đa 10). Dừng sau ảnh hiện tại; lỗi dừng lượt chạy, không tự thử lại.
- Sidebar cuộn được; giữ nguyên workspace SQLite.
- Kiểm tra dự án Godot: chọn thư mục chứa project.godot, xem số đường dẫn tồn tại, thiếu, xung đột với ảnh review; có thể lưu JSON. Không sửa dự án. Đường dẫn đã có nhưng chưa có ảnh review chỉ được ghi nhận là tồn tại, chưa xác minh nội dung.
- ComfyUI local: chạy ComfyUI tại 127.0.0.1:8188; chuẩn bị model và workflow tạo atlas của bạn. Đặt đúng một marker `{{PROMPT}}` trong positive prompt, xuất workflow dạng API JSON (không phải JSON giao diện), cấu hình Save Image trả đúng một ảnh. Trong Studio chọn ComfyUI, bấm Workflow và chọn JSON, sau đó chạy sheet. Ảnh được xử lý qua cùng pipeline import/QC như Muse. Không cần khóa Muse ở chế độ local. Workflow và model cần được kiểm tra thực tế; timeout không hủy job trên ComfyUI, hãy xem history trước khi thử lại.

## V2.1–V2.5 — Art Production
- Nhập sprite không đều: PNG nền trong suốt, phát hiện vùng alpha liên thông 4 hướng, sắp theo y rồi x; số vùng phải khớp số ô kế hoạch. Không nhận dạng tên/đối tượng, không tự tách vật thể chạm nhau; kiểm tra mapping trước khi duyệt.
- Smart Sprite Slicer: khoanh vùng phát hiện, chọn vùng và ô đích, có thể dùng xóa nền viền. Atlas gốc giữ nguyên. Với nguồn không đều, luôn chọn vùng rõ ràng khi chỉnh lại.
- Bảng màu / Style QC: lưu palette HEX RGB chung tại workspace/palette.json, mặc định 16 màu Bright Cozy. Báo tỷ lệ pixel gần palette (khoảng cách RGB <=30), không phải đánh giá phong cách bằng AI. Có tùy chọn ép màu trong editor, giữ alpha và undo.
- Ghép lớp nhân vật: nhập PNG base/trang phục/tóc/phụ kiện cùng kích thước, đổi thứ tự lớp, xem trước và lưu PNG. Lớp phải khớp tọa độ và frame từ trước; chưa tự sinh trang phục hoặc rig.
- Kiểm thử Python không cần Muse/ComfyUI; kiểm tra GUI Windows và Godot thực tế vẫn cần chạy trên máy người dùng.

## V2.6–V3.0 — World & Item Studio
- World Studio: chọn tileset đã nhập, tô map 8×8, Auto ghép cạnh theo tổng sai lệch RGBA (greedy, có thể lặp tile). Không phải terrain bitmask Godot hoặc nhận dạng địa hình.
- Collision: đánh dấu loại tile chặn, xem overlay, lưu trong sheet review trước duyệt. Khi xuất, TileSet .tres có physics layer 0 và polygon hình chữ nhật toàn ô. Không thay đổi scene cũ; importer Godot 4 chưa kiểm chứng thực tế.
- Preview di chuyển: phím mũi tên, nhân vật mẫu hình tròn không đi qua ô chặn; xuất map JSON độc lập với danh sách source và collision. Không phải game runtime hay TileMap scene.
- Item Database: ID, tên, loại, độ hiếm, giá nguyên, icon path lấy từ atlas hoặc nhập tay. Lưu workspace/items.json, xuất JSON; chưa nối tự động vào C# inventory. Kiểm tra icon đã xuất trước khi tích hợp.
- Catalog và dữ liệu cũ giữ nguyên; collision chỉ chỉnh được khi review. Để sửa bản đã xuất, tạo revision.

## V3.1–V3.5 — Production Studio
- Prompt / Style: 3 preset phong cách gốc Bright Cozy, Mistwood, Ancient Mine; template seasonal/building/interior. Tạo hoặc sửa preset theo ID, lưu workspace/prompt_library.json. Prompt vẫn có ràng buộc lưới và mapping từng ô; xem prompt mẫu trước khi lập pack.
- Asset pack: nhập ID bộ (ASCII tối đa 28 ký tự), chọn loại, style, template, danh sách 1–100 đối tượng. Mỗi đối tượng có một sheet 2×2; đường dẫn riêng assets/sprites/generated/packs/<pack>/<kind>/; kế hoạch mới không gửi yêu cầu AI. Tab thống kê pack, mở bộ trong thư viện.
- Seasonal Studio: 4 biến thể xuân/hạ/thu/đông, 32×32; Building Studio: 4 mùa 64×64; Interior: 4 biến thể vật liệu 32×32. Prompt yêu cầu nhất quán hình dáng và phối cảnh, không đảm bảo model tạo đúng; vẫn cần QC.
- Preset được chụp vào spec lúc lập kế hoạch. Sửa preset không đổi job đã có. Dùng pack ID mới nếu muốn thay phong cách, hoặc revision cho từng sheet. Catalog 755 sheet cũ không đổi.

## V3.6–V4.0 — Production Pipeline
- Production Studio có thêm Creature (32×32, 4 hướng × 4 frame walk, SpriteFrames), VFX (64×64, 4 frame anticipation/build/peak/fade), UI (32×32, normal/hover/pressed/disabled). VFX và UI xuất PNG + manifest, chưa tự tạo shader hoặc theme Godot. Prompt library cũ tự bổ sung template mới, giữ preset đã sửa.
- Project Manager: workspace default giữ nguyên thư mục workspace/; dự án riêng tại projects/<id>/, bao gồm SQLite, atlas, palette, item DB và preset riêng. Chuyển khi không chạy hàng đợi; mỗi lần mở app bắt đầu ở default. Không tự di chuyển dữ liệu hoặc thay đổi dự án Godot.
- Đóng gói ZIP: chọn toàn bộ hoặc một pack, chỉ lấy sheet approved/exported, kiểm tra ảnh trước khi xuất, giữ cấu trúc res:// tương ứng, kèm JSON metadata, SpriteFrames/TileSet nếu phù hợp và asset-package.json chứa SHA-256. Không ghi đè ZIP và không đổi trạng thái sheet. Không chứa model, khóa API hoặc dữ liệu tài khoản. Chưa tự giải nén vào game; người dùng kiểm tra xung đột trước khi chép.
- Windows GUI, model thực tế và Godot importer vẫn cần kiểm thử trên máy người dùng.

## V4.1–V5.0 — Stability release candidate
- Dashboard/lịch sử: tổng asset đã tạo, thanh tiến độ, 100 lượt chạy gần nhất, job state, attempts, lỗi và thời điểm. Thư viện phân trang 100 sheet; batch lấy trang đang hiển thị, bộ lọc tìm trên toàn catalog. Giao diện chia toolbar hai hàng.
- Hàng đợi SQLite trong workspace: lưu batch và thứ tự trước khi gửi, mỗi job ghi trạng thái/lần thử. Sau crash, kết quả đã nhập được nhận lại; job đang chạy thành uncertain. Bấm Tiếp tục để chạy phần pending của batch gần nhất sau khi kiểm tra provider. Không tự retry, không tự chuyển tài khoản. ComfyUI cần chọn lại workflow sau khởi động. Khóa OS ngăn hai instance cùng thư mục app.
- Hồ sơ nhân vật: xem lại thumbnail tham chiếu local, prompt dùng mô tả; không tự gửi ảnh tham chiếu đến provider. QC cảnh báo vùng nội dung nhỏ và chạm mép, vẫn cần duyệt thủ công.
- Sao lưu/khôi phục: ZIP gồm SQLite snapshot, PNG/JSON review và hồ sơ, preset, palette, item DB; SHA-256, giới hạn giải nén 4 GiB, chỉ khôi phục workspace mới, không ghi đè. Không bao gồm khóa API/Chrome/model. Thực hiện khi hàng đợi dừng.
- Build Windows: chạy BUILD_EXE.cmd (Python 3.11+, PyInstaller); test trước build, tạo dist/PixelAssetStudio/PixelAssetStudio.exe dạng onedir. Giữ nguyên cả thư mục onedir. Dữ liệu đặt cạnh EXE; sao lưu dữ liệu cũ và khôi phục/chuyển thủ công nếu cần. Chưa build EXE trên Windows hoặc kiểm chứng GUI/provider/Godot thực tế.

## V5.1–V6.0 — Asset Production RC
- Gallery: thumbnail theo trang, lọc trạng thái. Download Inbox: chọn thư mục, gợi ý mapping khi tên file là chính xác sheet ID hoặc sheetID__suffix; nếu tên ngẫu nhiên hoặc trùng thì chọn ID thủ công, xem ảnh và xác nhận trước khi nhập. Không xóa/đổi tên file tải. Không tự đoán nội dung.
- Pixel Editor: chọn ô review, vẽ từng pixel, tẩy alpha, lưu và hoàn tác bằng Smart Slicer. Atlas nguồn không đổi. Nhập ảnh tách ô được stage trước khi ghi để lỗi ô trống không để lại các ô đã xử lý dở.
- Animation timeline: thumbnail frame, chọn và di chuyển trái/phải, giữ thứ tự chung 4 hướng. Atlas được quản lý theo sheet/pack; không tự đóng gói texture atlas lớn.
- ComfyUI reference: đặt ảnh của bạn trong thư mục input của ComfyUI, dùng workflow API có LoadImage.image = {{REFERENCE}} và positive prompt = {{PROMPT}}. Chọn tên ảnh bằng nút Ảnh tham chiếu. Chỉ hỗ trợ một ảnh local mỗi lượt, workflow phải thực sự sử dụng node đó (ví dụ image conditioning). Không upload tự động, không gửi ảnh tham chiếu sang Muse. Cần kiểm tra model/workflow thực tế.
- QC toàn dự án: kiểm tra kích thước, alpha, lỗi file, trùng pixel chính xác giữa sheet, xuất JSON. Cảnh báo trùng có thể hợp lệ (frame idle); chưa đánh giá semantic bằng AI.
- Liên kết game Godot: lưu thư mục chứa project.godot riêng mỗi workspace, xác nhận khi xuất. Không sửa scene/code game, không ghi đè tài nguyên khác nội dung. game-link.json là thiết lập local, không chuyển trong backup. V6.0 vẫn là RC cho tới khi Windows/provider/Godot được nghiệm thu thực tế.

## V6.1–V7.0 — Game Asset Production Suite RC
- Game Design → Asset: đọc Markdown/TXT, nhận các dòng có cấu trúc `- ASSET | greenhaven | building | forge | bright_cozy`. Loại: seasonal/building/interior/creature/vfx/ui; style theo library. Chỉ lập kế hoạch sau xác nhận, không phân tích văn xuôi tự do bằng AI.
- Asset Dependencies: quét literal res:// trong .tscn/.tres/.cs/.gd/.godot của game liên kết, báo tài nguyên thiếu và thiếu chưa có sheet, danh sách file tham chiếu. Không nhận đường dẫn động, UID, chuỗi có khoảng trắng; bỏ qua addons, thư mục ẩn, file >4 MiB. Không sửa game.
- Texture Atlas Packer: đóng gói sprite approved/exported theo trang PNG 256–4096, padding 1 pixel, tọa độ x/y/w/h và path trong atlas.json, ZIP không ghi đè. Không scale/rotate; chưa sinh AtlasTexture resource hoặc sửa scene game.
- Pixel Editor có tô vùng cùng RGBA; Character Layer Studio bật/tắt lớp để xem biến thể; Map Composer preview nhiều tile cùng kích thước và vật thể/nhân vật/công trình theo vị trí chân, xuất PNG, chưa tạo TileMap runtime.
- QC bảng màu toàn dự án: thống kê tỷ lệ pixel gần palette theo sheet, xuất JSON; chỉ là chỉ số màu, không đánh giá ngữ nghĩa/chất lượng nghệ thuật.
- V7.0 cần nghiệm thu Windows và Godot thật; test Python chạy trên fixture, không phải audit repo PixelFantasy thật.

## V7.1–V8.0 — Professional Asset Studio RC
- Menu sidebar theo nhóm có thể thu gọn/mở lại, Dashboard/Gallery truy cập nhanh, phân trang giữ nguyên. Gallery lọc trạng thái và category, hiển thị số ô. Tiến độ batch có thanh xác định và n/tổng, chỉ cập nhật khi lưu thành công.
- Pixel Editor: undo tối đa 20 nét trong phiên chỉnh, click phải lấy màu RGB, tô vùng, tẩy alpha; không sửa atlas gốc. Animation preview: cache frame trong RAM, phát/tạm dừng và xem frame đã chọn.
- Map Composer: lưu/mở map JSON bản 1 với đường dẫn asset, lưới nền và vị trí vật thể. Tải lại từ workspace, không tự tạo Godot scene; UI vẫn 8×8, một lớp vật thể trên nền. 
- Texture Atlas Packer có tùy chọn ZIP Godot: PNG tại assets/sprites/generated/atlases, AtlasTexture .tres trỏ vào trang và rectangle, filter_clip bật. Không sửa scene hiện hữu. Kiểm tra xung đột trước khi giải nén; các gói atlas dùng cùng root, không giải nén đè lên gói khác. Godot importer chưa chạy thật.
- Báo cáo sản xuất JSON tổng hợp số sheet/cell theo trạng thái, số job theo state, QC và palette. Benchmark fixture catalog 755 sheet/10.256 ô: load khoảng 0,09 giây và phân trang trung bình 9,5 ms (20 lượt, không gồm GUI, không phải benchmark Windows).
- V8.0 vẫn là RC, kiểm thử Python đạt nhưng GUI Windows, EXE, model AI và Godot importer cần nghiệm thu trực tiếp.

## V8.1–V9.0 — Intelligent Asset Factory RC
- Provider Prompt Builder: bổ sung hướng dẫn theo loại asset và Muse/ComfyUI, giữ mapping lưới. Tab prompt hiển thị đúng nội dung gửi provider. Không thay đổi spec cũ hoặc tự gửi thêm yêu cầu.
- Character Identity: trường nhận diện cố định trong hồ sơ (tóc/mắt/dáng/phụ kiện), chọn action; chụp mô tả vào plan mới. Không tự đổi sheet đã tồn tại, dùng revision khi cần. Nhận diện bằng prompt không bảo đảm khuôn mặt giống tuyệt đối.
- Smart Normalizer: thử trước/sau từng ô review, xóa nền liên thông viền theo ngưỡng màu, ngưỡng alpha, trim, palette, căn chân; không upscale sprite nhỏ. Lưu thủ công, undo qua Smart Slicer. Không phải AI segmentation.
- QC gần trùng: dHash 64 bit, Hamming <=4, cùng kích thước, giữa sheet; tối đa 500 cặp, báo truncated. Cảnh báo tham khảo, màu/đối tượng khác có thể cùng hash.
- Revision Compare: xem atlas gốc hai phiên bản trong cùng họ; không ghi đè. Bổ sung preset Greenhaven, Meadow, Aether Ruins.
- Asset sẵn sàng: sheet approved/exported + QC cơ bản + kiểm tra xung đột PNG ở thư mục game; chưa xác nhận metadata hoặc chạy Godot importer. Xuất JSON.
- V9.0 là RC, kiểm thử Windows/provider/Godot thực tế vẫn cần nghiệm thu.

## V10.0 RC
- Bộ kế hoạch PixelFantasy gốc gồm 50 atlas, 260 ô cho làng, đồng cỏ, rừng, mỏ, di tích và UI.
- Kiểm tra xuất PNG + JSON + TRES trước khi xuất; phát hiện ID trùng không phân biệt hoa thường.
- Test kết nối TCP local, bộ test giả lập Muse/ComfyUI và quy trình xuất Godot.
- Build EXE vào thư mục phiên bản riêng và tùy chọn PIXEL_STUDIO_HOME để giữ workspace.
- Xem [USER_GUIDE.md](USER_GUIDE.md), chạy RELEASE_CHECK.cmd. Chưa nghiệm thu Windows, Godot hoặc provider thật.

## V11.0 — Asset Director
- Kế hoạch → Asset Director V11: mở example-director.md, chỉnh yêu cầu và xem trước.
- Định dạng: `ASSET | P0/P1/P2 | pack | type | subject | style`.
- P0 thiết yếu, P1 mở rộng, P2 hoàn thiện. Hàng đợi Director chạy theo thứ tự ưu tiên.
- Hỗ trợ seasonal, building, interior, creature, vfx, ui, animation, portrait, tileset. Animation/portrait dùng `name:detail`.
- Kiểm tra xung đột với registry; yêu cầu giống nhau chỉ tạo một sheet, giữ ưu tiên cao nhất; không ghi đè sheet cũ.
- Xuất JSON tương thích registry hoặc nhập & chạy hàng đợi hiện hành (có xác nhận, bỏ qua sheet đã có kết quả).
- Đây là trình biên dịch yêu cầu có cấu trúc, không phải LLM đọc tự do toàn bộ tài liệu game. Không tự gửi thiết kế sang dịch vụ.
- EXE V11: dist/v11/PixelAssetStudio. 45 kiểm thử local; Windows/Godot/provider thật chưa nghiệm thu.

## V20.0 RC — Production Release
- Xuất game → Production Release V20: kiểm tra toàn bộ hoặc từng pack. Chặn nếu có sheet chưa duyệt, thiếu PNG, sai kích thước, metadata lỗi hoặc xung đột đích Godot khi đã chọn dự án.
- Xuất báo cáo JSON và danh mục CSV; catalog có bộ lọc ở tầng logic.
- ZIP release có phiên bản, manifest SHA-256 và báo cáo nghiệm thu. Kiểm tra ZIP mà không giải nén; không ghi đè ZIP cũ.
- Đóng gói từng ảnh, không giữ toàn bộ PNG trong RAM.
- 48 test local, gồm catalog 755 atlas / 10.256 ô dự kiến và kiểm tra ZIP bị sửa.
- Bản này nhảy từ V11 đến V20 RC; không tuyên bố các tính năng V12–V19 trong roadmap đã hoàn thành. Windows/Godot/provider thực tế cần nghiệm thu.
- BUILD_EXE.cmd: dist/v20/PixelAssetStudio; PIXEL_STUDIO_HOME giữ workspace.

## V30.0 RC — Release Center
- Xuất game → Release Center V30: so sánh hai ZIP đã kiểm tra SHA-256, liệt kê added/removed/changed/unchanged.
- Kiểm tra dự án Godot: new/identical/conflict/unsafe. Chỉ stage file mới vào thư mục riêng ngoài game; không ghi đè, không xóa asset, không tự áp dụng thay đổi.
- Lưu báo cáo JSON và biên bản nghiệm thu thủ công 7 mục. PASS thủ công không thay thế test thực tế.
- Build EXE: dist/v30/PixelAssetStudio. V20 ZIP và workspace hiện hữu vẫn tương thích.
- Nhảy trực tiếp V20 → V30 RC, không tuyên bố đã triển khai toàn bộ roadmap V21–V29. Chưa gọi Stable trước nghiệm thu Windows, Godot và provider thật.

## V40.0 RC — Unified Asset Studio
- WORKSPACE → Unified Studio V40: danh mục tập trung, tìm nhiều từ theo ID/tên/path, lọc pack/loại/trạng thái, phân trang 50 atlas.
- Xem trước atlas, mapping PNG, prompt theo provider đang chọn; mở đúng sheet trong workspace để tạo/chỉnh/duyệt.
- Điều hướng nhanh Asset Director, kiểm tra sẵn sàng Godot, Production Release và Release Center.
- Index chỉ đọc registry hiện tại, không thay đổi schema hoặc tạo lại ảnh. Kiểm thử 755 atlas / 10.256 ô kế hoạch.
- Build EXE vào dist/v40; giữ PIXEL_STUDIO_HOME để tái sử dụng workspace.
- V40 là RC nâng từ V30; không tuyên bố toàn bộ roadmap V31–V39 hoàn thành. Chưa nghiệm thu GUI Windows/Godot/provider thật.

## V50.0 RC — AI Game Asset Factory
- WORKSPACE → AI Asset Factory V50: lọc theo pack, loại và từ khóa; chọn 1–100 atlas mỗi lượt (mặc định 10).
- Xem trước số yêu cầu và số ô; sắp xếp theo thứ tự registry hoặc số ô nhỏ/lớn.
- Không chọn sheet đã có ảnh hoặc đã từng gửi yêu cầu; kiểm tra lịch sử trước khi dùng chức năng tiếp tục thủ công hiện có.
- Xuất kế hoạch JSON, xác nhận lượt chạy qua pipeline Muse/ComfyUI hiện có. Không tự retry hoặc chuyển tài khoản khi lỗi.
- 57 test local. Build EXE dist/v50; tương thích registry V40.
- Nhảy trực tiếp từ V40 đến V50 RC; các tính năng riêng V41–V49 chưa triển khai đầy đủ. Windows/Godot/provider thật chưa nghiệm thu.

## V1000.0 RC — Workspace Health
- WORKSPACE → Workspace Health V1000: kiểm tra SQLite, ID, đường dẫn, PNG thiếu/hỏng/sai kích thước, review/job không liên kết.
- Báo cáo nguồn gốc kỹ thuật gồm digest ảnh đầu vào, checksum PNG hiện tại và lịch sử job/provider (không phải chứng nhận bản quyền hay bằng chứng ảnh do model cụ thể tạo).
- Không sửa hoặc xóa dữ liệu tự động. Cảnh báo job từng thử và file còn sót ở sheet pending.
- Kiểm thử xuyên suốt: nhập ảnh giả lập → duyệt → backup → restore → ZIP release → verify → staging Godot. 60 test local.
- Build EXE dist/v1000; giữ PIXEL_STUDIO_HOME để dùng workspace cũ.
- Nâng trực tiếp từ V50; không tuyên bố các phiên bản trung gian đã triển khai. Windows, Godot và provider thật chưa nghiệm thu.

## V1001.0 RC — Smart Grid Slicer
- Xử lý → Smart Grid Slicer: chọn sheet pending và ảnh nguồn, chỉnh lề X/Y và khe X/Y theo pixel.
- Xem trước vùng cắt đánh số theo thứ tự hàng/cột. Chặn lưới không chia đều hoặc ô trống; tùy chọn trim alpha có thể thay đổi điểm neo.
- Chỉ nhập sau khi xác nhận mapping; giữ pipeline review/approve/export hiện có. Không tự nhận diện danh tính sprite.
- 63 test local; EXE dist/v1001. Chưa nghiệm thu GUI Windows.

## V1002.0 RC — Character Consistency
- Studio → Character Consistency: dùng hồ sơ nhân vật sẵn có, chọn nhiều hành động và chân dung 8 biểu cảm.
- Snapshot mô tả, palette và nhận diện cố định được nhúng vào từng prompt. Thay đổi hồ sơ tạo revision riêng, không ghi đè ảnh đã có.
- Chọn 2–8 frame mỗi hướng; biến thể frame có ID và path riêng.
- Đây là cơ chế đồng bộ mô tả, không đảm bảo AI giữ mặt giống tuyệt đối; ảnh tham chiếu vẫn lưu local.
- 66 test local; EXE dist/v1002; GUI Windows và chất lượng ảnh thật chưa nghiệm thu.

## V1010.0 RC — Production Gate
- Xuất game → Production Gate V1010: kết hợp kiểm tra toàn workspace, chất lượng pack, đích Godot và 7 mục nghiệm thu người dùng.
- Xuất báo cáo JSON; chỉ đóng gói RC nếu kiểm tra local đạt và không có cảnh báo trong phạm vi pack.
- Nhãn release_ready yêu cầu local đạt, đích Godot đã kiểm tra và tất cả mục nghiệm thu được người dùng xác nhận. Không phải chứng nhận tự động.
- 68 test local; EXE dist/v1010. Nhảy từ V1002; không tuyên bố V1003–V1009 đã hoàn thành. Windows/Godot/provider thật chưa nghiệm thu.

## V1020.0 RC — Independent Release Verifier
- Xuất game → Release Verifier V1020: kiểm tra SHA-256, mapping JSON, kích thước PNG, ô trống, resource bị thiếu/trùng và PNG/TRES không có metadata.
- Đối chiếu tất cả file trong ZIP với Godot đã cài đặt; không sửa hoặc giải nén.
- CLI: `python verify_v1020.py pack.zip --project "D:\\PixelFantasy"` (bỏ --project nếu chỉ kiểm tra ZIP).
- 70 test local; EXE dist/v1020. Không thay thế kiểm tra cú pháp/khả năng chạy TRES trong Godot thật. Nâng trực tiếp từ V1010; chưa triển khai toàn bộ mục V1011–V1019.

## V1100.0 RC — Pixel Art Prompt Lab
- Xử lý → Pixel Art Prompt Lab: xem prompt theo provider, checksum và cảnh báo kích thước/lưới.
- Quy chuẩn riêng cho animation, portrait, tileset, building, interior, creature, seasonal, UI và VFX; không ép chân dung anime thành sprite pixel nhỏ.
- Prompt preview và adapter Muse/ComfyUI dùng cùng hàm; không ghi đè ảnh đã tạo.
- 72 test local; EXE dist/v1100. Chất lượng ảnh AI thực tế chưa kiểm chứng; không tuyên bố toàn bộ V1030–V1090 hoàn thành.

## V1200.0 RC — Animation Timing Studio
- Xử lý → Animation Timing V1200: chọn hướng, xem playback theo thứ tự timeline, chỉnh FPS và hệ số thời lượng từng frame (0.25–8).
- Lưu timing chỉ khi sheet ở review; GIF preview không ghi đè file cũ. SpriteFrames TRES dùng hệ số duration, mặc định 1.0 tương thích sheet cũ.
- 74 test local; EXE dist/v1200. Godot runtime và GUI Windows cần nghiệm thu. Nâng trực tiếp từ V1100, chưa hoàn thành toàn bộ V1110–V1190.

## V2000.0 RC — Godot Integration Studio

- Xuất game → Godot Integration V2000: chọn thư mục có project.godot, quét tham chiếu tài nguyên tĩnh và phân loại theo bước cần xử lý.
- Chọn các PNG thiếu chưa có kế hoạch, đặt kích thước 1–512 px, xác nhận để tạo sheet pending với đúng đường dẫn game.
- Không ghi đè game, không tạo ảnh tự động, không suy đoán nội dung/kích thước. Sheet đã có kế hoạch được tái sử dụng thay vì lập lại.
- Xuất báo cáo JSON; tài nguyên ngoài phạm vi PNG hợp lệ được xử lý thủ công. Không phát hiện đầy đủ tham chiếu động, UID, addon hoặc file nhị phân.
- Build Windows: BUILD_EXE.cmd → dist/v2000/PixelAssetStudio.

## V3000.0 RC — Production Control

- Xuất game → Production Control V3000: nhóm tham chiếu Godot theo thư mục nguồn, xem tiến độ file và trạng thái sản xuất.
- Ưu tiên sheet pending có nhiều file nguồn tham chiếu nhất, rồi số PNG thiếu; lọc theo thư mục và chọn tối đa 100 sheet/lượt.
- Sheet đã xuất hiện trong lịch sử hàng đợi không tự xếp lại; dùng hàng đợi cũ để kiểm tra/tiếp tục. Xem trước, xác nhận trước khi chạy qua provider hiện có.
- Tổng toàn dự án đếm đường dẫn duy nhất; một asset dùng chung có thể xuất hiện trong nhiều thư mục. Đây là tham chiếu tĩnh, không phải bản đồ runtime.
- Báo cáo JSON không ghi đè file; tạo kế hoạch PNG chưa có sheet bằng Godot Integration V2000.
- Build Windows: BUILD_EXE.cmd → dist/v3000/PixelAssetStudio.

## V10000.0 RC — Asset Acceptance

- Xuất game → Asset Acceptance V10000: đối chiếu SHA-256 của sprite PNG và metadata JSON/TRES theo định dạng xuất hiện có với file đã cài trong game.
- Phân loại khớp, thiếu, khác nội dung, đường dẫn không an toàn, nguồn lỗi, sheet chưa duyệt và tham chiếu tĩnh thiếu. Không tự sửa/ghi đè.
- Lọc, tìm kiếm, phân trang 100 dòng và xuất JSON chứa hash kỳ vọng/thực tế. Các dòng lỗi có thể cùng nói về một tài nguyên.
- Đạt kiểm tra tĩnh chỉ khi có file khớp, không có lỗi hoặc sheet chưa hoàn thành và không có file quét bị bỏ qua. Không xác nhận chất lượng mỹ thuật, runtime Godot, tham chiếu động hay UID.
- Build Windows: BUILD_EXE.cmd → dist/v10000/PixelAssetStudio.

## V30000.0 RC — Godot Editor Bridge

- Xuất game → Godot Editor Bridge V30000: xuất ZIP addon và catalog JSON riêng.
- Giải nén ZIP vào thư mục gốc game (không ghi đè addon đã có), bật Pixel Asset Bridge trong Project Settings → Plugins.
- Trong dock Pixel Assets, Load catalog, chọn JSON đã xuất. Catalog phải cùng tên project; đây là kiểm tra đơn giản, không phải định danh duy nhất.
- Tìm kiếm, lọc lỗi, phân trang 100 asset, bấm đúp để chuyển tới FileSystem. Trạng thái hash là snapshot khi xuất; trạng thái thiếu file được kiểm tra lại khi hiển thị. Xuất catalog mới sau thay đổi.
- Addon chỉ chạy trong editor, không sửa scene/gameplay, không dùng mạng. Đã kiểm tra khởi động addon và nạp catalog mẫu bằng Godot 4.7.2 headless; chưa nghiệm thu thao tác GUI trên Windows.
- Build Windows: BUILD_EXE.cmd → dist/v30000/PixelAssetStudio.

## V100000.0 RC — Production Suite / Asset Library

- Xử lý → Asset Library V100000: xem từng cell thay vì chỉ sheet, thumbnail nearest-neighbor, tìm tên/sheet/đường dẫn, lọc pack/loại/trạng thái.
- 24 asset/trang, chỉ đọc ảnh trang đang xem; giải phóng thumbnail khi đổi trang. Danh mục là snapshot, làm mới khi dữ liệu đổi.
- Sao chép đường dẫn res:// và xuất JSON toàn bộ kết quả lọc (không ghi đè). Đây là catalog thư viện, không thay cho catalog addon Godot V30000.
- Giữ nguyên mọi workflow trước; không tự tạo ảnh, gửi API hay chỉnh file game.
- Build Windows: BUILD_EXE.cmd → dist/v100000/PixelAssetStudio.

## V1000000.0 RC — Unified Production Suite

- Kế hoạch → Production Suite V1000000: điều hướng tới thư viện, kiểm tra Godot, lập lượt sản xuất, nghiệm thu và editor bridge; thống kê theo pack.
- Lưu snapshot schema 2 có SHA-256 cho file review hiện có, so sánh hai catalog theo đường dẫn: thêm, bỏ, thay đổi metadata/hash.
- Hỗ trợ catalog thư viện schema 1 (không so sánh hash); không dùng catalog lọc như toàn dự án trừ khi cùng phạm vi. Hash null nghĩa là chưa có/không đọc được nguồn, không chứng nhận chất lượng.
- Diff phân trang 100, xuất JSON không ghi đè; không thay đổi file game.
- Build Windows: BUILD_EXE.cmd → dist/v1000000/PixelAssetStudio.

## V101.0 RC — Navigation refresh

- Quy ước phiên bản mới: V101, V102, V103... thay cho số phiên bản quá dài. V101 nối tiếp V1000000; không đổi schema, module hay dữ liệu.
- Ctrl+K hoặc Tìm chức năng trên sidebar: tìm mọi mục điều hướng hiện có theo tên/nhóm, hỗ trợ tiếng Việt không dấu.
- Dùng phím lên/xuống, Enter, Esc. Không mở chức năng trong khi đang chạy hàng đợi hoặc cửa sổ modal.
- Bỏ số phiên bản cũ trên tên menu/cửa sổ; lịch sử README vẫn giữ nguyên.
- Build Windows: BUILD_EXE.cmd → dist/v101/PixelAssetStudio.

## V120.0 RC — Production diagnostics

- Kế hoạch → Production Diagnostics: kiểm tra SQLite, dung lượng trống, cấu hình provider và thống kê 50 batch gần nhất; xuất JSON không ghi đè.
- Test cổng local là TCP, không kiểm tra quyền hay hạn mức. Báo cáo không chứa giá trị khóa, workflow, prompt hoặc lỗi thô từ provider.
- Trước khi gửi batch, kiểm tra toàn bộ sheet, cấu hình provider và thư mục review còn dữ liệu. Nếu lỗi, dừng trước khi gửi bất kỳ yêu cầu nào.
- V120 nối tiếp V101; không tuyên bố đã triển khai toàn bộ roadmap V102–V119. Windows: BUILD_EXE.cmd → dist/v120/PixelAssetStudio.

## V200.0 RC — Production Self-test

- Kế hoạch → Production Self-test: chạy quy trình mẫu có ảnh tổng hợp, không gọi AI. Mọi file nằm trong thư mục tạm và không thay đổi workspace/game thật.
- Kiểm tra kế hoạch, hàng đợi, nhập ảnh, duyệt, xuất Godot, ZIP release, snapshot, addon/catalog, backup/restore và phát hiện file game bị thay đổi.
- Xuất báo cáo JSON, hoặc chạy `python smoke_v200.py`; RELEASE_CHECK.cmd tự chạy bài smoke.
- Không thay cho nghiệm thu GUI Windows, Godot runtime hoặc tạo ảnh AI thật. V200 nối trực tiếp V120, không tuyên bố đã thực hiện hết roadmap trung gian.
- Build Windows: BUILD_EXE.cmd → dist/v200/PixelAssetStudio.

## V300.0 RC — Existing Asset Import

- Xử lý → Nhập asset từ Godot: quét PNG trong assets/sprites và assets/tilesets, xem kích thước và trạng thái, nhập tối đa 100 file/lượt.
- Mỗi PNG là một sheet 1×1 giữ kích thước, đường dẫn và byte PNG gốc. Không tự cắt atlas, không tự duyệt hay chỉnh game.
- Bỏ qua đường dẫn không hợp lệ, PNG rỗng/lớn hơn 512 px, file đã đăng ký. Kiểm tra hash lại trước khi nhập; không ghi đè kết quả cũ.
- V300 nối trực tiếp V200, chưa thực hiện toàn bộ roadmap trung gian. Windows build dist/v300/PixelAssetStudio.

## V400.0 RC — Sprite Sheet Import

- Xử lý → Nhập Sprite Sheet: nhập PNG/JPEG/WebP có sẵn, đặt số hàng/cột, lề và khoảng cách, xem lưới và đường dẫn xuất trước khi nhập.
- Chế độ sprites hoặc animation: mỗi hàng là một track, mỗi cột là một frame; tên track tùy chỉnh, FPS 1–30.
- Giữ kích thước ô gốc (1–512 px), từ chối ô trong suốt hoàn toàn/lưới không chia đều/ID hoặc đường dẫn trùng. Hash kiểm tra lại trước khi nhập.
- Nhập vào review, duyệt rồi xuất theo pipeline hiện có, animation xuất SpriteFrames .tres cho Godot. Không sửa ảnh nguồn hoặc tự ghi đè game.
- V400 nối trực tiếp V300; chưa gồm toàn bộ roadmap trung gian. Build Windows: BUILD_EXE.cmd → dist/v400/PixelAssetStudio.

## V1000.0 RC — Production Hub

- Kế hoạch → Production Hub: tổng hợp tiến độ, lỗi tĩnh từ Godot, bước tiếp theo của từng sheet, lọc theo pack/ID và trạng thái.
- Xuất sheet đủ điều kiện sau khi chọn và xác nhận; kiểm tra lại toàn bộ lựa chọn trước khi viết, giữ nguyên file khác nội dung. Báo cáo JSON không ghi đè.
- Tham khảo quy trình import Godot (https://github.com/godotengine/godot-docs/blob/master/tutorials/assets_pipeline/import_process.rst) và quy trình sprite sheet của LibreSprite (https://github.com/LibreSprite/LibreSprite). Triển khai độc lập, không sao chép mã nguồn hay giao diện.
- Đây là kiểm tra tĩnh, không chứng nhận Godot runtime. V1000 mới nối trực tiếp V400, không bao gồm toàn bộ roadmap V500–V900. Build Windows: dist/v1000/PixelAssetStudio.

## V2000.0 RC — Game Preview Sandbox

- Studio → Game Preview: chọn tileset 16×16 và animation 16×32 đã nhập ảnh, có tracks down/up/left/right.
- Bản đồ 12×12, tô tile, WASD/mũi tên, collision ô vuông, phát frame theo FPS và duration, giữ pixel nearest-neighbor.
- Lưu/mở layout JSON cùng sheet, xuất PNG pixel gốc; không ghi đè file, không chỉnh sửa dự án Godot.
- Tham khảo workflow tilemap của Godot và animation của LibreSprite; triển khai offline độc lập. Không thay thế runtime Godot. V2000 nối trực tiếp V1000; không bao gồm toàn bộ roadmap trung gian.
- Windows: BUILD_EXE.cmd → dist/v2000/PixelAssetStudio.

## V3000.0 RC — AI Asset Factory (batch-first)

- Workspace → AI Asset Factory: nhập tối đa 5.000 dòng asset_id | mô tả; chọn pack, kiểu asset, phong cách chung, lưới 1–4 và Muse/ComfyUI.
- Tạo prompt theo từng atlas, mapping tên file ổn định. Atlas đầy đủ; phần dư thành ảnh riêng, không thêm ô giả.
- Xem trước, lưu danh mục, xuất JSON chứa prompt và đường dẫn, chạy lượt mới 1–100 sheet qua hàng đợi hiện có. Job đã ghi nhận không tự đưa vào lượt mới; tiếp tục bằng nút Tiếp tục sau kiểm tra provider.
- Không tự duyệt, không ghi đè game, không tự gửi lại job lỗi. Các công cụ làm game được giữ trong nhóm nâng cao. Build Windows: dist/v3000/PixelAssetStudio.
- V3000 nối trực tiếp V2000; không khẳng định toàn bộ roadmap trung gian đã hoàn thành.

## V4000.0 RC — Premium Prompt Engine

- AI Asset Factory: bật Premium Prompt V4000 để dùng hướng dẫn riêng cho 8 loại asset; mô tả từng ô, phối cảnh, vật liệu, silhouette, ánh sáng, điểm neo, kích thước đích và nền.
- Cùng prompt được xem trước và gửi qua adapter Muse Gateway hoặc ComfyUI hiện có. Không thay đổi đăng nhập, trình duyệt, hạn mức hoặc cơ chế gửi lại.
- Prompt được chọn theo phiên bản trên spec mới; spec cũ giữ nguyên. Tắt Premium khi mở lại danh mục V3000.
- Đây là mẫu mô tả theo quy tắc, không phải AI tự phân tích game; không bảo đảm ảnh sinh ra khớp tuyệt đối. Build Windows: dist/v4000/PixelAssetStudio.

## V5000 — AI Prompt Director
- AI Asset Factory → AI viết prompt: nhập brief, chọn loại asset/phong cách, số lượng 1–5000, nhóm 1–25. Muse Chat qua local Gateway 1413, tuần tự, dừng khi lỗi.
- JSON kiểm tra số lượng, ID và mô tả; cache SQLite từng nhóm thành công. Chạy lại cùng cấu hình để khôi phục. Không tự retry.
- Xác nhận thay danh sách, sửa mô tả nếu cần, xem prompt Premium, chạy hàng đợi ảnh riêng. Không lưu key. Chưa test Muse Web trực tiếp.

## V5300 — Workflow polish
- AI Prompt Director nhớ brief và số lượng theo loại asset, mặc định 20 asset để thử nghiệm nhỏ. Không lưu key.
- Prompt/mapping chỉ đọc; chỉnh mô tả trong danh sách và xem lại trước khi chạy.
- Kiểm thử offline cache sau lỗi, trùng ID, mapping và cấu hình. Chưa nghiệm thu Muse thực tế hoặc GUI Windows.
- Build Windows: dist/v5300/PixelAssetStudio.

## V6000 — Production workflow

- AI Asset Factory → AI viết prompt → Nhập GDD (.md / .txt, tối đa 12.000 ký tự). Chọn loại asset và số lượng; Muse Chat nhận mô tả game và ràng buộc phong cách riêng cho loại asset.
- Xem trước mapping và prompt, chạy từng lượt có xác nhận, lưu tiến trình như trước. Không tự gửi lại khi lỗi mạng/hạn mức.
- Xuất game → Asset QA V6000: báo cáo từng ô về PNG, kích thước, alpha, nội dung quá nhỏ, chạm mép và trùng chính xác trong sheet. Tile đục là hợp lệ. Xuất JSON để theo dõi.
- Tạo lại có chỉnh prompt: nhập hướng sửa, tạo revision pending riêng, tối đa hai revision bổ sung trong họ qua nút này. Ảnh cũ còn nguyên; chỉ gửi Muse khi bắt đầu lượt mới.
- Dùng Smart Sprite Slicer/Visual Asset Library, công cụ kiểm tra ảnh gần giống, duyệt và xuất Godot hiện có. Không tự ghi đè asset đã xuất.
- QA kỹ thuật không chứng minh đúng chủ thể, phong cách hoặc chất lượng thẩm mỹ; chưa có AI vision QA. Kiểm thử offline không chứng minh Muse Web hoạt động thực tế.

Muse Chat cần Gateway đang chạy tại 127.0.0.1:1413 và MUSE_GATEWAY_KEY của chính Gateway (không phải OpenAI API key). Nếu chưa có Gateway/key, nhập danh sách asset_id | description trực tiếp hoặc từ TXT; không cần gọi AI phân tích. Chỉ gửi tài liệu game mà bạn có quyền sử dụng.

### 9Router cho phân tích văn bản
Khởi động 9Router như AudioStoryStudio, đặt biến môi trường `NINEROUTER_KEY` (key local); tùy chọn `NINEROUTER_URL` mặc định `http://localhost:20128/v1` và `NINEROUTER_TEXT_MODEL` mặc định `cx/gpt-5.6-sol`. Trong AI viết prompt chọn 9Router và model đang có. Tạo ảnh vẫn dùng Muse hoặc ComfyUI. Không lưu key, không tự chuyển provider khi lỗi, cache tách theo model. Model có sẵn hay không phụ thuộc cấu hình 9Router của bạn.

## V6100 — Game Bible & Intelligent Prompt Engine

1. Mở **AI Asset Factory → Game Bible** hoặc **Kế hoạch → Game Bible**. Có hồ sơ mẫu PixelFantasy (Bright Cozy, Aether, các vùng/NPC đã biết); đây không phải toàn bộ GDD chính thức.
2. Nhập đồng thời tối đa 32 tài liệu Markdown/TXT, tổng tối đa 48.000 ký tự. Nút **Từ thư mục game** bắt đầu từ dự án Godot đã liên kết và cho bạn chọn tài liệu cụ thể. Xem và chỉnh nội dung trước khi gửi.
3. Chọn 9Router hoặc Muse Chat, model, pack và số lượng tối đa 1–60. AI tóm tắt thế giới/gameplay/art direction và đề xuất asset mới theo category, group, ID, mô tả tiếng Anh. Đề xuất có thể ít hơn giới hạn; không tạo đủ chỉ để đạt chỉ tiêu. Các ID đã có trong pack không được đề xuất lại. Kiểm tra nội dung trước khi lưu hồ sơ.
4. **Lưu hồ sơ** lưu game-bible.json trong workspace (không lưu key; các tài liệu nguồn vẫn ở máy bạn). AI viết prompt theo từng loại ở cửa sổ Factory cũng dùng hồ sơ đã lưu.
5. Xem danh sách dạng `category | group | id | description`, sửa nếu cần. Tool nhóm các asset cùng loại và chủ đề; tùy loại chọn lưới tối đa 1–4, giảm lưới khi nhóm ít ảnh. Prompt đóng gói phong cách chung, phần tóm tắt game và mô tả riêng; đường dẫn xuất xác định trước.
6. Tùy chọn **Ảnh mẫu**: lưu một PNG/JPEG/WebP của bạn dưới dạng ảnh PNG tối đa 1024px, gắn mã SHA-256 vào job để tiếp tục đúng ảnh. Chọn Muse tại màn hình chính; job có ảnh mẫu dùng endpoint local /v1/chat/completions, model muse-image, với phần image_url. Job không ảnh mẫu giữ endpoint /v1/images/generations. Gateway cũ không hiểu multimodal sẽ báo lỗi; không tự chuyển sang tạo ảnh không tham chiếu. ComfyUI vẫn dùng cơ chế reference riêng.
7. **Xem trước job → Lưu hàng đợi / Chạy lượt mới**. Tạo ảnh mỗi lượt tối đa 10 job từ cửa sổ Game Bible, có xác nhận, giữ nguyên cơ chế lưu tiến trình. Các lượt sau có thể tiếp tục từ Factory hoặc bảng chính. Không tự ghi đè ảnh đã có. Lặp phân tích theo khu vực/pack để mở rộng catalog lớn.
8. Snapshot lưu hồ sơ Game Bible và ảnh tham chiếu. Duyệt kết quả, dùng QC và xuất Godot như trước.

Cần key Gateway local tương ứng (NINEROUTER_KEY hoặc MUSE_GATEWAY_KEY). Không dùng key OpenAI trực tiếp. Phần phân tích và gửi ảnh mẫu đã được kiểm thử offline bằng phản hồi giả lập, chưa chứng minh chất lượng AI hoặc tương thích với bản Gateway đang chạy của bạn.

## V6200 — Production reliability

- Lưu nháp Game Bible theo workspace, khôi phục GDD, danh sách asset, nguồn phân tích, model và ID ảnh mẫu.
- Lưu ảnh provider hợp lệ trong SQLite trước khi cắt atlas; nhận diện ảnh đã tải để ngăn gửi lại, khôi phục và xuất ảnh gốc khi lỗi tách.
- Rút gọn README, giữ lịch sử phát triển trong tài liệu này.
