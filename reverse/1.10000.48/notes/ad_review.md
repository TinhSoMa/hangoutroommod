# Rà soát code quảng cáo — Haunted Room 1.10000.48

Ngày: 2026-12-29  
Phương pháp: đọc Android manifest, phân tích `base.apk/classes22.dex`, tìm strings trong các `.js/.jsc` đã đóng gói. Kết quả static review. Operator xác nhận sau đó đã chạy bản chặn quảng cáo trên điện thoại và thấy hoạt động thành công; log/device trace không có trong workspace.

## Luồng đã xác nhận

```text
JS/SDK bridge gửi method="showAds"
  → MainActivity.handleMsg (classes22.dex, code_off 0x8768)
  → lấy params.data
  → MainActivity.playAd (code_off 0xa988)
  → fnadv_hasLoadedVideo
  → callback nếu không lỗi thì fnadv_showVideoAD(AdPlacementId = ad_key)
  → callback native onAdsCB về JS qua callJS / GL thread
```

Các tên `ad_key`, `ad_position`, `fnadv_hasLoadedVideo`, `fnadv_showVideoAD`, `onAdsCB` xuất hiện trong bytecode Java của app. Mã tiêu thụ `onAdsCB` hiện đã giải mã và nằm trong `../decrypted/assets/main/index.48e0d.js`.

## Findings

### 1. Medium — lệnh `registerReward` không làm gì trong Android bridge

`MainActivity.handleMsg` nhận diện chuỗi `registerReward`, nhưng case tương ứng đi tới nhánh thoát hàm. Không có lệnh FNSDK, callback hoặc dữ liệu nào được đăng ký ở native. Đây là hành vi xác nhận được trong DEX; cần xem caller JavaScript đã giải mã để biết game có gọi và phụ thuộc vào nó không. Nếu đây là API đăng ký callback thưởng, phần native hiện tại là stub.

### 2. Medium — callback quảng cáo chỉ xét status code; không đọc payload reward

`MainActivity$24.onCallback` và `$24$1.onCallback` rẽ nhánh theo tham số đầu (`int`): zero đi theo nhánh thành công, nonzero đi theo nhánh lỗi. Bridge không đọc `SsjjFNParams` để xác nhận reward/earned state. Callback sau `fnadv_showVideoAD` gửi `onAdsCB` với `result: "success"` khi status bằng zero; log nhánh đó ghi “广告加载成功” (ad load success).

Đây là rủi ro hợp đồng API, chưa phải lỗi đã chứng minh: cần đối chiếu quy ước callback của phiên bản FN SDK này để biết status zero có nghĩa là đã xem xong/được thưởng, chỉ load thành công, hay một trạng thái khác. Nếu callback chỉ báo load/show thành công thì tên `success` có thể khiến JS hiểu nhầm thành thưởng hợp lệ. Nếu SDK trả dữ liệu reward trong `SsjjFNParams`, bridge hiện bỏ qua dữ liệu đó.

### 3. Medium — return value của SDK bị bỏ qua; không thấy timeout cho callback

Hai lệnh `SsjjFNSDK.invoke(..., listener)` trả `boolean`, nhưng bytecode không đọc giá trị trả về. Nếu SDK từ chối lệnh đồng bộ và không gọi listener, bridge không có nhánh fail thay thế. Trong các method này cũng không thấy watchdog/cancel cho request đang chờ. Khi đó UI phía JS có thể giữ trạng thái pending. Cần kiểm tra SDK contract và live behavior trước khi kết luận tái hiện được.

### 4. Low — lỗi bị gom thành `code: -1`, mất slot và chi tiết SDK

Nhánh lỗi không chuyển callback status/message gốc về JS; tất cả được chuẩn hóa thành `code: -1`. Failure object cũng không chứa `ad_position`, trong khi success có field này. Điều đó làm log và xử lý lỗi ở JS khó phân loại theo placement. Thông tin message chỉ được ghi log nội bộ ở nhánh `fnadv_hasLoadedVideo`.

### 5. Low — không kiểm tra đầu vào `ad_key` / `ad_position`

`playAd` dùng `optString`, rồi chuyển `ad_key` thẳng thành `AdPlacementId`; không thấy kiểm tra rỗng hoặc format. Nếu caller thiếu dữ liệu, SDK vẫn nhận placement rỗng. Success callback trả `ad_position`, nhưng không có request ID riêng để ghép hai yêu cầu cùng placement đang chạy song song. Có thể không ảnh hưởng nếu JS luôn gửi dữ liệu hợp lệ và SDK tuần tự hóa request; hai điều này chưa xác minh.

### 6. Low — banner API không có xử lý kết quả ở bridge

`fullBanner()` gọi `FNSDK.invoke("hw_api_showActivityFullBanner")` rồi return. Không có kiểm tra SDK hỗ trợ, kết quả trả về hoặc callback lỗi. `handleMsg.fullBanner` và command `SDKFullBanner` đều dẫn tới cùng API banner. Đây có thể là thiết kế fire-and-forget, nhưng lỗi không hiện về JS trong phần bridge đã đọc.

## SDK và manifest

- Manifest có Google Mobile Ads Application ID, AppLovin SDK key/provider, AppLovin fullscreen activities và quyền `AD_ID` cùng Android AdServices ID/attribution/topics.
- DEX đóng gói class của AppLovin, Google Mobile Ads, Meta Audience Network, Mintegral, Unity Ads và ByteDance. Điều này chứng minh SDK/adapters có trong gói, không chứng minh tất cả đều được bật trong mediation runtime.
- `assets/ad-viewer/` chứa script OM SDK. Đây là thành phần đo lường/viewability, không phải bằng chứng cho reward verification.
- `android:usesCleartextTraffic="true"` được bật ở cấp app. Chưa thấy bằng chứng traffic quảng cáo thực tế dùng HTTP.

## Kết luận phạm vi

Trong code native đã đọc, quảng cáo được gọi qua FN SDK và kết quả được chuyển thành callback JSON cho JS. Không thấy thao tác cấp vật phẩm/tài nguyên trong các method bridge quảng cáo này. Chưa xác minh được việc trao thưởng phía JS/server, server-side verification, callback contract cụ thể của SDK hoặc trạng thái code đang chạy sau hot-update.

## Evidence

- [Disassembly các method ad bridge](ad_bridge_disassembly.txt): `MainActivity.playAd` (dòng 147), `MainActivity.fullBanner` (142), callback `$24` (60), callback `$24$1` (4).
- [Android manifest đã giải mã](../android/base.xml): SDK metadata, activities, providers và permissions.
- `showAds` dispatch được xác nhận tại `MainActivity.handleMsg` (`classes22.dex`, code_off `0x8768`); `registerReward` case đi tới return ở cùng method. `executeCommand` bắt đầu tại code_off `0x7e48`.
