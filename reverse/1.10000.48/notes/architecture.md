# Sơ đồ runtime — Haunted Room 1.10000.48

## Boot và version/config

```text
APK assets/main.js
  ├─ khôi phục HotUpdateSearchPaths nếu JSB/localStorage có giá trị
  ├─ tạo GET tới <HttpSerever đổi game_api thành get_versionInfoApi>
  │    ├─ thành công: cache res.data → applyRemoteConfig → ready
  │    └─ lỗi: retry / cache __remote_config_cache__ / đợi lần thử sau
  └─ ready
       ├─ đọc HotUpdateJSVer hoặc localConfig.jsbLocalVer
       ├─ nạp settings.<version>.js, cocos2d-jsb.<version>.js và adapter
       └─ cc.assetManager.loadBundle + boot/loadScene
```

Các điểm tương ứng trong file đã trích:

- Search path migration/restore: dòng 55–84.
- Timeout và retry config: dòng 234 trở đi; request timeout 5.000 ms, 2 lần nhanh, cache key `__remote_config_cache__`.
- Host/region và query params: `getAgentHosts` ở dòng 392, `buildAgentParams` ở dòng 410.
- Apply remote/cached response: dòng 477.
- Slow retry sau boot: dòng 573.
- Engine load và boot: `ready` ở dòng 598.

`HttpSerever`, `remoteResHost`, `jsbLocalVer`, `ClientVer`, region và platform nằm trong `assets/manifest.json`. URL CDN/manifest cụ thể nằm trong `assets/src/version_62127.manifest`. Đây là giá trị đóng gói, chưa được so với trạng thái server hiện tại.

## Java bridge nhìn thấy từ JS

`getNativeReflection()` tạo/reuse `JavascriptJavaBridge`; `callNative()` gọi `com/flamingo/game/NativeCaller.call(String)` với JSON `{method: ...}`. Từ `main.js`, bốn lệnh gọi được quan sát là:

- `logStartupEvent`
- `showNetRetryToast`
- `showNetRetryDialog`
- `hideNetRetryDialog`

DEX xác nhận `NativeCaller` ở `classes22.dex`, cùng `MainActivity` và Cocos `AppActivity`. Chưa dựng call graph sâu trong `MainActivity`; không suy diễn hành vi server từ tên method.

## Cấu hình Cocos

Có 15 bundle config trong base. Các nhóm tên bundle cho thấy khu vực module như battle, guide, guild, hangup, miniGame, rechargeShop, summon và towerDefense. Config JSON chứa bảng UUID, resource path, dependency và version hash. Field `encrypted: true` xuất hiện trong các config; cần xác minh cơ chế runtime nếu muốn chỉnh asset import/native.

`main` config có scene key:

- `db://assets/scene/main[Persist].fire`
- `db://assets/scene/mapEditor.fire`
- `db://assets/scene/campGVGMapEditor.fire`
- `db://assets/scene/ghostWarMapEditor.fire`

`settings.62127.jsc` đã giải mã thành `decrypted/src/settings.62127.js`; scene thực tế khởi chạy được chọn từ settings ở runtime. Tên trong config riêng lẻ chưa đủ chứng minh scene nào user gặp đầu tiên.

## Độ phủ của file trong gói

`project_small_62127.manifest` khớp toàn bộ 8.321 file có mặt trong base. Sáu font vắng mặt là các asset login dưới `assets/login/native/...`; không có hash mismatch cho file đã tìm thấy. `project_62127.manifest` mô tả tập lớn hơn nhiều, nên gói cài đặt có thể cần tải tiếp asset. Đây chỉ là so sánh với file đóng gói; chưa xác minh cập nhật đang chạy.

## Phần cần runtime evidence

- File thực tế được chọn sau khi game cài/cập nhật và nội dung `HotUpdateSearchPaths`.
- Response/version/config hiện tại từ API, cache được dùng khi mất mạng, và CDN manifest mới nhất.
- Scene/luồng đăng nhập thực tế, API gameplay và các request do server quyết định.
- Runtime trace, traffic capture, server response và trạng thái hot-update thực tế trên thiết bị.
