# Playbook mod QoL cho một game Android mới

Tài liệu khởi động cho một session AI mới. Dùng để khảo sát game, chọn cách mod phù hợp, triển khai QoL, kiểm tra, đóng gói và bàn giao. Đây là quy trình tổng quát rút ra từ dự án hiện tại; không giả định game mới dùng Cocos, JavaScript, cùng package, cùng hot-update, cùng công cụ hay cùng chữ ký.

## 1. Mục tiêu và nguyên tắc

- Làm thay đổi nhỏ, có thể kiểm tra và hoàn tác.
- Hiểu luồng chính thức của game trước khi thêm hành vi. Ưu tiên gọi API/model nội bộ hiện có thay vì tự dựng giao thức hoặc gửi request không rõ ý nghĩa.
- Giữ nguyên bản gốc. Không ghi đè APK/APKS nguồn, manifest tải về, file trích xuất hoặc bản build đã có.
- Tắt tính năng QoL mặc định. Tôn trọng điều kiện, giới hạn tài nguyên và trạng thái server của game.
- Không tự mua, tiêu vật phẩm có giá trị, nhận thưởng hoặc đổi cảnh khi người dùng chưa yêu cầu rõ.
- Ghi rõ điều nào đã quan sát, điều nào mới là giả thuyết, điều nào đã mock-test và điều nào đã test trực tiếp.
- Không đoán lệnh build/test. Đọc chỉ dẫn repo và tìm script thực sự có trước khi chạy.

## 2. Trước khi chạm vào game

### 2.1. Đọc chỉ dẫn và tìm nguồn sự thật

1. Đọc `AGENTS.md`, README, playbook và hướng dẫn trong thư mục con.
2. Xác định file nguồn cần sửa, file sinh tự động, script build, test hiện có và nơi lưu artifact.
3. Kiểm tra `git status` trước khi sửa; không ghi đè thay đổi của người dùng.
4. Tạo workspace riêng cho game mới. Không trộn file trích xuất hoặc output của game cũ.
5. Nếu chưa có APK/APKS hoặc quyền truy cập file hợp lệ, yêu cầu người dùng cung cấp. Không đi tìm hoặc tải bản game được bảo vệ từ nguồn bên ngoài.

Ghi lại tối thiểu:

| Thuộc tính | Giá trị |
|---|---|
| Tên game / nguồn gói | `[GAME]` |
| Package / versionName / versionCode | `[PACKAGE] / [VERSION] / [CODE]` |
| Nguồn APK/APKS và SHA-256 | `[PATH] / [HASH]` |
| ABI và thiết bị test | `[ABI] / [DEVICE]` |
| Chữ ký bản đang cài | `[CERT SUBJECT + SHA-256]` |
| Engine / entry point | `[UNKNOWN UNTIL VERIFIED]` |
| Cách update từ xa | `[UNKNOWN UNTIL VERIFIED]` |
| Đường dẫn nguồn canonical | `[PATH]` |

### 2.2. Xác minh gói và môi trường

Tìm lệnh/công cụ sẵn có trong repo trước. Khi đã có Android SDK tools, các kiểm tra thường dùng gồm package/version của app cài đặt, ABI thiết bị, manifest APK và chứng thư ký. Không sao chép nguyên lệnh hoặc package của dự án mẫu; thay bằng giá trị đã xác minh.

Kiểm tra:

- APK đơn hay `.apks`/bundle nhiều split; split nào chứa game bundle và ABI nào có mặt.
- Package, version, min/target SDK, installer hiện tại và certificate fingerprint.
- Có Play Integrity, PairIP, license check, chống giả mạo, SDK đăng nhập hoặc ràng buộc package + certificate không.
- Máy test là emulator hay thiết bị thật; ABI và trạng thái root có phù hợp với phương án dự định không.
- Dữ liệu guest/account có thể mất khi uninstall hay đổi chữ ký không. Trước thao tác rủi ro, xác định phương án backup/khôi phục hợp lệ.

**Không coi cài được là chứng minh đăng nhập/tài khoản hoạt động.** APK ký bằng cert khác có thể làm Google/Facebook/SDK đăng nhập hoặc account linking thất bại. Nếu cần giữ đăng nhập chính thức, ưu tiên tìm phương án không thay cert của app đang cài (ví dụ root hot-update nếu game thực sự hỗ trợ). Re-sign chỉ sau khi người dùng chấp nhận tác động và có kế hoạch khôi phục.

## 3. Khảo sát cấu trúc và update

### 3.1. Trích xuất tối thiểu

- Ghi hash nguồn và lập manifest file trước khi đọc.
- Trích xuất đúng split, bundle hoặc cấu hình cần khảo sát. Không bung toàn bộ asset pack lớn nếu chỉ cần script/config đã chọn.
- Tách rõ `source`, `extracted`, `pretty`, `normalized`, `notes` và `output`.
- Xem file sinh tự động là read-only; ghi diễn giải vào notes và chỉnh file canonical.
- Tránh tạo thêm bản APK/unzip khổng lồ không cần thiết. Dọn file tạm chỉ khi chắc chắn nó thuộc lần chạy hiện tại.

### 3.2. Tìm engine, entry và hot-update

Tìm các dấu hiệu phù hợp với bundle: JS loader, Unity/IL2CPP, Unreal, React Native/WebView, native DEX/SO hoặc custom engine. Xác định:

1. Entry point chạy sớm nhất và cách game khởi tạo.
2. Cấu hình/script nào đóng gói trong APK và file nào tải từ server.
3. Manifest version/project, package URL, search path, cache path hoặc cơ chế đồng bộ tương đương.
4. File được update có thể ghi đè điểm inject sau lần tải kế tiếp hay không.
5. Có API toàn cục/model/util chính thức cho chức năng mục tiêu không; API đó dùng được ở màn hình nào và qua trạng thái nào.

Không kết luận file “bền qua update” chỉ vì nó nằm trong APK. So sánh manifest gốc và manifest đang dùng trên thiết bị/server, sau đó xác minh bằng hash và log khi mở app/update.

### 3.3. Tạo bản đồ module

Ghi ngắn gọn đường đi cho tính năng muốn sửa:

`nút/màn hình → view/controller → model/API → request/response → state cập nhật → UI phản ánh`

Rà soát mọi phụ thuộc: module, event, enum, config, quyền truy cập, điều kiện unlock, scene, timer, cache và API toàn cục. Tìm nơi game tự thực hiện hành động tương tự; đó thường là mẫu đáng tin cậy hơn việc đoán payload.

## 4. Chọn phương án triển khai

Ưu tiên theo mức xâm lấn thấp nhất đáp ứng mục tiêu:

1. **Config hoặc hook chính thức** nếu game có hỗ trợ.
2. **Root hot-update / ghi đè file runtime** nếu game dùng cơ chế đó, file không bị update ghi đè và thiết bị cho phép.
3. **Patch bundle trong APK** nếu xác định được entry, update và tương thích cài đặt.
4. **Native mod/hook** cho game native khi có kỹ thuật phù hợp; cần đánh giá riêng theo engine.

Trước khi triển khai, viết một câu cho mỗi mục: “file nào đổi”, “điều kiện nào kích hoạt”, “tài nguyên nào có thể tiêu”, “cách tắt/rollback”, “bằng chứng thành công”.

Với code dạng module:

- Chỉ đăng ký loader sau khi runtime/game API đã sẵn sàng.
- Mỗi module có lỗi riêng được bắt và log để lỗi một module không che mất nguyên nhân.
- Kiểm tra mọi import động đều có trong danh sách file đóng gói. Một loader có thể tham chiếu module đã tồn tại trong repo nhưng module ấy vẫn bị thiếu khỏi APK.
- Tránh phụ thuộc thứ tự khởi tạo chưa được xác minh.
- Đặt UI theo layout/scale thực tế của game; kiểm tra màn hình nhỏ, modal và các nút chồng lấp.

## 5. Quy tắc thiết kế QoL

- Mặc định OFF; người chơi bật chủ động và nhìn thấy trạng thái hiện tại.
- Phân biệt cài đặt lưu tài khoản, lưu thiết bị và chỉ tồn tại trong phiên; ghi rõ nơi lưu và migration.
- Chặn thao tác lặp bằng pending/lock/cooldown. Chỉ gửi hành động kế tiếp sau khi model hoặc response xác nhận trạng thái cần thiết.
- Re-read state trước khi hành động; không dựa vào snapshot cũ nếu scene hoặc server vừa đổi.
- Tôn trọng điều kiện game: level, unlock, số ô trống, vật liệu, thời gian hồi, giới hạn queue, resources, target hợp lệ và trạng thái trận.
- Có điểm dừng rõ ràng cho hết tài nguyên, rời màn hình, target biến mất, lỗi API hoặc user tắt.
- Không thay đổi hành vi tự động thành mua/claim/switch scene nếu yêu cầu không bao gồm việc đó.
- Log ngắn, có prefix module và lý do dừng; không log token, mật khẩu, dữ liệu tài khoản nhạy cảm.

## 6. Kiểm tra trước khi build

Chỉ chạy kiểm tra đã có trong repo hoặc được yêu cầu. Nếu không có test, không tự dựng một pipeline lớn; có thể đề xuất mock phù hợp và xin/nhận chỉ dẫn theo ngữ cảnh.

Khi kiểm tra được cho phép:

1. Syntax/lint cho file sửa.
2. Mock các nhánh chính: hợp lệ, thiếu tài nguyên, API lỗi, response trễ, target đổi, user tắt, scene rời đi.
3. Static check: loader/import, module đóng gói, tên config, API và payload.
4. So sánh diff; xác nhận không sửa file generated hoặc nguồn gốc.
5. Ghi lệnh thực sự chạy, kết quả, số case và giới hạn test.

Mock pass chỉ chứng minh logic mock. Không ghi thành “đã test live”.

## 7. Đóng gói APK an toàn

Chỉ dùng phần này nếu đã chọn APK làm phương án và có script/toolchain hợp lệ.

### 7.1. Trước build

- Xác nhận base APK đúng game/version bằng metadata và hash.
- Không sửa APK/APKS gốc. Tạo output mới, tên có version/build và thời gian hoặc revision; từ chối ghi đè file tồn tại.
- Nếu là split bundle, xác định đúng split chứa entry và giữ nguyên tập split/ABI cần thiết.
- Xác minh file stock dùng làm nguồn từ đúng phiên bản bằng hash/manifest.
- Soát mọi loader import với danh sách packaging; từ chối build nếu thiếu source hoặc entry.
- Không đưa keystore, password, token hay file account vào repo. Dùng secret store/biến môi trường/secure prompt theo công cụ sẵn có; không ghi plaintext vào script hoặc log.

### 7.2. Sau build

- Kiểm tra ZIP/APK mở được, entry cần thiết có mặt đúng một lần và hash source bên trong khớp.
- Nếu thay entry lớn, đảm bảo bản stock vẫn đúng khi mục tiêu là để game tiếp tục update.
- Chạy zipalign/sign/verify theo toolchain thật của dự án; kiểm tra certificate fingerprint và scheme.
- Kiểm tra kích thước, ABI, package/version và tên output.
- Lưu kết quả vào build report. Không commit APK lớn hoặc secret nếu repo quy định artifact local.

## 8. Cài đặt và live test

Chỉ làm trên thiết bị đã chọn và có thể khôi phục. Trước cài đặt, ghi package/version/cert hiện tại và trạng thái account. Không uninstall hoặc đổi cert rồi mới nghĩ đến backup.

Trình tự:

1. Backup app data hoặc hot-update file nếu phương án hỗ trợ và việc đó an toàn.
2. Cài theo đúng ABI và installer yêu cầu của game.
3. Mở game, đợi update hoàn tất; xem log khởi tạo, lỗi module và crash.
4. Kiểm tra menu, nhãn ON/OFF, persistence và luồng chức năng trong phạm vi an toàn.
5. Với hành động tốn tài nguyên, dùng trạng thái test rẻ/ít rủi ro; không tiêu tài nguyên quan trọng khi chưa được người dùng cho phép.
6. Xác nhận đăng nhập/account linking riêng nếu đó là yêu cầu.
7. Tắt toàn bộ auto, đóng modal và ghi trạng thái cuối của thiết bị.

Kết quả live cần ghi: thiết bị/ABI, app version, file/hash đã deploy, log liên quan, hành động đã làm, tài nguyên trước/sau nếu phù hợp, lỗi quan sát được và bước chưa test được. Không dùng một lần mở menu để tuyên bố toàn bộ tính năng đã xác minh.

Rollback cần chỉ rõ file nào xóa/khôi phục, cách force-stop/reopen, và backup tương ứng. Không xóa file chính thức hoặc dữ liệu app để rollback nếu chưa xác định hậu quả.

## 9. Bàn giao giữa các session

Kết thúc mỗi session bằng cập nhật tài liệu trong repo phù hợp, chẳng hạn `AGENTS.md` hoặc notes riêng. Tách phần bền vững khỏi lịch sử dài; không ghi secret, credential, token hoặc thông tin tài khoản cá nhân.

### Mẫu trạng thái

```text
# Handoff: [GAME] [VERSION] — [DATE]

## Mục tiêu
- [Yêu cầu người dùng]

## Nguồn sự thật
- Repo / source canonical: [PATH]
- Base APK/APKS và SHA-256: [PATH, HASH]
- Extraction manifest / version: [PATH]
- Hướng dẫn repo đã đọc: [FILES]

## Đã xác minh
- Package/version/ABI/certificate: [FACTS]
- Engine, entry, update mechanism: [FACTS + EVIDENCE]
- API/model/event được dùng: [FACTS]

## Thay đổi
- File: [PATH] — [WHAT / WHY]
- Loader/packaging entries: [LIST]
- Rollback: [STEPS + BACKUP]

## Kiểm tra
- Lệnh hiện có đã chạy: [EXACT COMMANDS]
- Mock/syntax/build: [RESULTS]
- Live device: [DEVICE, HASH, OBSERVATION]
- Chưa xác minh / giới hạn: [ITEMS]

## Trạng thái cuối
- Features ON/OFF: [STATE]
- Account/install state: [NON-SENSITIVE SUMMARY]
- Build output: [PATH + HASH + CERT]
- Next action: [CONCRETE STEP]
```

## 10. Checklist mở session game mới

- [ ] Đọc `AGENTS.md`/README và kiểm tra working tree.
- [ ] Xác nhận game package, version, source hash, ABI và cert.
- [ ] Tạo workspace riêng; trích xuất tối thiểu và lập manifest.
- [ ] Tìm entry, update mechanism, overwrite risk và API chính thức.
- [ ] Viết sơ đồ luồng của tính năng trước khi sửa.
- [ ] Chọn cách triển khai ít xâm lấn nhất và xác định rollback.
- [ ] Giữ OFF mặc định, tôn trọng điều kiện và tài nguyên.
- [ ] Kiểm tra loader/packaging đồng bộ.
- [ ] Dùng lệnh có thật trong repo; tách mock, build và live evidence.
- [ ] Xác minh package/ABI/signature/update/login theo yêu cầu.
- [ ] Để thiết bị ở trạng thái an toàn, cập nhật handoff cho session sau.

## Tham chiếu trong repo mẫu

`APK_QOL_HOTUPDATE_PLAYBOOK.md` và `reverse/tools/build_qol_apk.ps1` mô tả một game Cocos cụ thể. Chỉ dùng để tham khảo cách kiểm tra manifest, hash, loader/packaging và ký APK; không sao chép package, URL, cert, đường dẫn app data, tài khoản, phiên bản, ABI hoặc lệnh build sang game khác nếu chưa xác minh lại.
