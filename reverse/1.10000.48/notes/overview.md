# Haunted Room 1.10000.48 — kết quả reverse tĩnh

Ngày phân tích: 2026-12-29  
Nguồn: `D:\modgame\Haunted Room_ Ngôi Nhà Hắc Ám_1.10000.48.apks`  
SHA-256 APKS: `e369cf0807601e1a333640fbab194ef0ffc60122f28d31a434d669b78f6a31c3`

## Kết luận nhanh

- Đây là Android App Bundle đã xuất thành APK Set gồm `base.apk`, split `arm64_v8a`, `vi` và `xhdpi`.
- Package `com.ygjszvn.google`, versionName `1.10000.48`, versionCode `1062129`, min SDK 21, target SDK 36. Màn hình khởi chạy là `com.flamingo.game.MainActivity`.
- Game dùng Cocos2d JSB 62127. `assets/main.js`, loader Cocos và cấu hình bundle đọc được. 21 file `.jsc` đã giải mã bằng XXTEA + gzip; gameplay chính có trong `decrypted/assets/main/index.48e0d.js`. Không thấy source map.
- Gói phụ thuộc mạng: loader gọi API lấy version/config trước khi boot; asset manifest trỏ tới CDN. Có localStorage cache config và fallback khi request lỗi. Chưa thể kết luận gameplay đầy đủ chạy offline.
- `project_small_62127.manifest`: 8.321/8.327 asset có trong base khớp size và MD5; 6 font được liệt kê nhưng không có trong base. Không có asset hiện diện nào sai hash. Manifest full có 52.662 mục; 8.436 mục hiện diện trong base và khớp, 44.226 mục không đóng gói tại chỗ.
- Chưa cài/chạy game và chưa truy cập CDN. Bản gốc không bị sửa.

## Package và chữ ký

- ABI native duy nhất trong set: `arm64-v8a`; có `libcocos2djs.so` (~29.4 MB) cùng các thư viện SDK.
- SHA-256 chứng thư ký APK base: `9c8a737bbedd0f18970bd50cdfbd426ec3271edbbefaf786662b7e6a85615c74`.
- Manifest đặt `allowBackup=false`, `usesCleartextTraffic=true`; yêu cầu Internet và quyền mạng, lưu trữ cũ, thông báo, quảng cáo/attribution và các SDK khác.
- Android manifest đã giải mã nằm trong `android/`. Metadata, split hash và inventory nằm trong `source.json`.

## Runtime và cập nhật

1. `assets/main.js` nạp `manifest.js`, khôi phục Cocos hot-update search path nếu có và tạo request tới endpoint version lấy từ `assets/manifest.json`.
2. Request là GET, timeout 5 giây; loader có retry, cache config trong localStorage và nhánh fallback cache. Các sự kiện/toast/dialog khởi động đi qua Java bridge.
3. Khi config sẵn sàng, JSB nạp `settings.62127`, engine Cocos 62127 và adapter, sau đó boot scene từ settings.
4. `assets/src/version_62127.manifest` khai báo version/project manifest và CDN SEA Android. Search path hot-update có thể ưu tiên file đã tải trên thiết bị; nội dung đang chạy có thể khác bundle trong APK.

Đối chiếu ở trên chỉ xác nhận file trong APKS với manifest được đóng gói. Nó không xác nhận manifest hay asset hiện tại trên CDN. Kết quả đầy đủ ở `hotupdate_audit.json`.

## Bundle và asset

Đã trích riêng 15 file `config.*.json` (auctionHouse, battle, guide, guild, hangup, internal, login, main, miniGame, mount, password, rechargeShop, resources, summon, towerDefense). Tổng các bảng config có 6.737 UUID reference và 4.406 path reference; đây là tổng số mục theo từng bundle, không phải số UUID duy nhất. Bảng chi tiết ở `bundle_index.json`.

Archive base có 6.384 JSON, 21 JSC, 7 JS, 1.539 PNG, 397 atlas và nhiều asset Spine/audio/font. Bundle config đánh dấu `encrypted: true`; các JSC script đã giải mã riêng ra `decrypted/`, còn phần lớn import/native asset chưa được bung hoặc giải mã.

## Java/native surface

- Có 39 file `classes*.dex` và một `audience_network.dex`. Trong DEX có `MainActivity`, Cocos `AppActivity`, `NativeCaller`; JS gọi `NativeCaller.call(String)` để chuyển lệnh sang lớp Android.
- Native ABI arm64 có Cocos, crash reporting, AppLovin và các thư viện SDK/telemetry. Không thấy ABI x86_64 trong set này.
- Báo cáo này chưa phân tích logic cấp thưởng hoặc cổng quảng cáo.

## Phạm vi và giới hạn

Đây là reverse tĩnh từ file được Operator cung cấp. JSC đã giải mã thành JavaScript; chưa có runtime trace, traffic capture hoặc response backend trong lần phân tích này. Operator xác nhận riêng rằng bản chặn quảng cáo đã chạy thành công trên điện thoại.

## Artifact tạo ra

- `source.json` — hash nguồn/split, manifest Android, chữ ký và file đã trích.
- `file_inventory.json` — inventory ZIP theo split.
- `android/*.xml` — Android manifest đã giải mã.
- `extracted/base/assets/main.js`, manifests và `assets/assets/*/config.*.json` — file chọn lọc.
- `hotupdate_audit.json` — đối chiếu hash manifest với base APK.
- `bundle_index.json` — bundle, dependency, scenes và số mục config.
- `notes/ad_review.md` — rà soát flow quảng cáo và các vấn đề trong Android bridge; disassembly ở `notes/ad_bridge_disassembly.txt`.
- Công cụ tái chạy: `reverse/tools/analyze_apks.py` (cần Python và `androguard`).
