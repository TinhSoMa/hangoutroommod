# Haunted Room 1.10000.48: thẻ và quyền lợi trả phí

Nguồn: `Haunted Room_ Ngôi Nhà Hắc Ám_1.10000.48.apks` (đọc tĩnh; không sửa entitlement).

## Dấu vết đã xác nhận

| Dấu vết | Vị trí trong `base.apk` | Kết luận có thể đưa ra |
|---|---|---|
| `超值月卡特权` (đặc quyền thẻ tháng) | `assets/assets/hangup/import/92/92cb3f87-8ad3-4f3e-b32b-186f791a111d.a427c.json` | UI của hệ thống treo máy có nhắc quyền lợi thẻ tháng. JSON là dữ liệu giao diện; nó không chứng minh logic cấp quyền hoặc điều kiện máy chủ. |
| `福利月卡次数+1` (thêm 1 lượt thẻ tháng phúc lợi) | `assets/assets/guild/import/2e/2e2d0cdf-3dea-41c3-bf8c-ace45af80d5d.2d8f8.json` | UI guild có hiển thị một lượt gắn với thẻ tháng. Chưa đủ dữ liệu để kết luận đây là quyền lợi mua hay phần thưởng sự kiện. |
| `古玩特权卡` (thẻ đặc quyền đồ cổ) | `assets/assets/summon/import/71/718ba978-b58c-4045-a380-5a9f6edd3042.03305.json` | UI summon/đồ cổ có nhãn thẻ đặc quyền. JSON không chứa bằng chứng sở hữu hoặc xác thực quyền lợi. |
| `终身卡额外效率10/时` (thẻ trọn đời: thêm hiệu suất 10/giờ) | `assets/assets/towerDefense/import/a1/a14b0e7a-f3cc-4a3b-8efb-81fbf90405b2.b5b3c.json` | UI tower defense mô tả bonus thẻ trọn đời, khác với thẻ tháng. |

## Luồng native mua/khôi phục subscription

`smali_classes22/com/flamingo/game/MainActivity.smali` có `onGoPaySubs(JSONObject)`: nó nhận các action `pay`, `recover`, `cancle`, `clause`, `prolicy`; `pay` và `recover` gọi `paySubs(JSONObject)`. `paySubs` đọc user/order/item/product và thông tin người chơi/giá từ JSON. Đoạn Java này là cầu nối xử lý yêu cầu mua subscription; không có bằng chứng trong phần đã đọc rằng nó tự cấp quyền lợi cục bộ.

## Giới hạn kết luận

Gameplay Cocos chính ban đầu nằm trong JSC mã hóa. Ngày 2026-12-30 đã giải mã được 21 file JSC bằng XXTEA rồi gzip; mã `main/index` bung thành 26.865.023 byte JavaScript. Output và SHA-256 nằm trong `../decrypted/decode-report.json`; các file gốc trong APK không bị sửa.

## Kết quả rà sâu native bridge

Trong `MainActivity.smali`, dispatcher `handleMsg` chuyển `goPaySubs` sang `onGoPaySubs` (khoảng dòng 6080). `onGoPaySubs` nhận `pay`/`recover`, nhưng cả hai chỉ đi vào `paySubs`. Thân `paySubs` (dòng 9178 trở đi) đọc thông tin order/product/role rồi kết thúc; không gọi `FNSDK.invoke`, không phát callback thành công và không có logic cấp quyền tại đây. Vì thế đường subscription native này hiện không chứng minh được là một cơ chế có thể dùng để bật thẻ.

Mua hàng thường là luồng khác: `onGoPurchase` dựng `FNParam` rồi gọi `FNSDK.invoke("pay", ...)` (khoảng dòng 8723), tức là đi qua SDK thanh toán. Không có client-side grant cho tháng/trọn đời được xác nhận trong native smali đã rà.

## Quyết định kỹ thuật

Đã tìm thấy check tăng tốc 2x trong client. Đây là bằng chứng rằng UI/điều kiện điều khiển nút nằm phía client; chưa chứng minh backend chấp nhận mọi trạng thái client hoặc không kiểm tra lúc xử lý trận. Chưa sửa check entitlement, thanh toán hay dữ liệu tài khoản.

## Kết quả giải mã và kiểm tra tốc độ trận đấu

Trong `assets/main/index.48e0d.js`, `_onButtonSpeed` chỉ tăng tốc khi một trong các điều kiện đúng: callback ép chuyển tốc độ, `_useSpeedCard`, `UnlockMgr.checkPass(BattleSpeed, false).allow`, hoặc `PlayerModule.inBattleSpeedExperienceSubscribe`. Module `BattleSpeed` có ID `9003`. Nếu không có quyền và không có thẻ dùng một trận, client hiện dialog mời mở `MonthCardDict` với nội dung “解锁超值月卡后解锁二倍速功能”.

Khi có vật phẩm `EPropTypeSpeedExperience`, client gửi `UsePropRequest` để tiêu thụ 1 thẻ; callback thành công đặt `_useSpeedCard = true` cho trận hiện tại rồi gọi lại handler tốc độ. Đường subscription tạm thời đọc `PlayerInfo.speedCardEndDt`; `inBattleSpeedExperienceSubscribe` so sánh mốc hết hạn đó với server time. `speedCardEndDt` được cập nhật từ `GetPlayerInfoR_PlayerInfo_S2C`.

`UnlockMgr` dùng loại điều kiện `PrivilgeMonthCard`, gọi `MallModule.checkActVipCardIsBuy(NewMonthCard, privilegeType)`. Hàm này kiểm tra activity đang mở, danh sách quyền trong `config.privilege.value`, trạng thái mua (`buyDt`/`isBuy`) và hạn `finishDt`. Bảng `UnlockLO` của ID `9003` không có trong asset local đã trích, nên chưa xác nhận được mảng điều kiện cụ thể của record ấy; dialog, module ID và luồng check đều nối trực tiếp tốc độ với thẻ tháng.

Hằng số tốc độ là `[1, 1.6]`, còn nhãn UI tính theo index thành `x1`/`x2`.

## Các quyền tháng khác có check trong client

- Quét nhanh vô hạn: `NewMonthCard + SweepNoCountLimit`; handler patrol cũng dùng cùng check trước khi chặn vì hết lượt.
- Quét nhiều lần: `NewMonthCard + AdventuremultipleSweep`.
- Tăng giới hạn thể lực màn chính: `NewMonthCard + AdventureAddMaxPower`.
- Tăng số nhánh nghiên cứu đồng thời từ 1 lên 2: `NewMonthCard + TelepathizeTreeConcurrenceNum`.
- Tự động ủy thác/trợ chiến có dialog “解锁豪华月卡后解锁自动托管功能”; code cũng có đường dùng vật phẩm trải nghiệm ủy thác.
- Guild có chuỗi “福利月卡增加次数+”, nhưng ở lượt rà này chưa nối được chuỗi UI đó tới check tiêu thụ/quyền cụ thể.

`checkActVipCardIsBuy` đọc activity/config/data trong client và dùng server time. Mã này xác nhận vị trí check client, không chứng minh backend bỏ qua kiểm tra. Không có thay đổi entitlement nào được áp dụng.

## Rà soát bản mod hiện tại

- `build/skip-ads-signed/build-report.json` chỉ ghi patch `MainActivity.playAd`: gửi callback `onAdsCB` thành công và bỏ qua FN rewarded-ad SDK. Operator xác nhận bản chặn quảng cáo chạy thành công trên điện thoại.
- So sánh 21 entry `.jsc` trong APK gốc với `build/skip-ads-signed/base.apk`: hash của cả 21 file giống nhau. Vì vậy bản mod hiện tại không sửa các check quyền lợi nằm trong JavaScript.
- Không thấy bật cờ mở khóa toàn cục: `skipAllCheckForDebug` chỉ có một chỗ đọc trong `UnlockMgr.checkPass`; không thấy chỗ gán giá trị trong JSC.

Các nhóm check phía client nhìn thấy trong JSC:

- **NewMonthCard:** `BattleSpeed` (ID 9003), thêm giới hạn thể lực, quét nhanh vô hạn, quét nhiều lần và thêm nhánh nghiên cứu đồng thời. Tăng tốc còn có đường dùng subscription tạm thời hoặc tiêu thẻ trải nghiệm một trận.
- **Thẻ trọn đời (`WholeCard`):** tăng lượt làm mới đấu trường, lượt Guild Co-Boss, quyền mua thể lực và số lượt World Boss. Trạng thái thẻ cũng tham gia vào nhánh miễn quảng cáo.
- **NewWholeCard / quyền miễn quảng cáo:** `isViewCardInEffect` kiểm tra hạn NewWholeCard, thưởng OnePrice, OnePrice recharge hoặc WholeCard; `showAdvertise` bỏ qua quảng cáo khi cờ này bật. Bản mod hiện tại còn patch native callback quảng cáo độc lập với trạng thái thẻ.
- **Điều kiện nạp/VIP:** `UnlockMgr` có check mua thẻ nạp đầu, VIP level, tổng tiền nạp, số voucher và quyền tháng.
- **Thẻ đặc quyền đồ cổ:** check activity card còn hạn trước khi cho qua `AntiquePrivilge`.
- **Ủy thác tự động và một số module khác:** handler có check qua `UnlockMgr` cùng prompt mở thẻ; record điều kiện cụ thể không có trong asset local.

Không thể xác nhận “mọi” module bị khóa chỉ từ APK tĩnh: các record `UnlockLO`, danh sách `privilege.value` và trạng thái mua/expiry được nạp qua cấu hình hoặc dữ liệu activity. Kết quả chắc chắn hiện tại là chỉ luồng quảng cáo được patch; các check entitlement JavaScript vẫn nguyên trạng và nhiều check dựa trên dữ liệu tài khoản/server.
