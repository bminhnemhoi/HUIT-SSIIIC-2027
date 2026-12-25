# Hợp đồng: ứng dụng tùy chọn, tín hiệu thiết bị (GĐ3) và chuyển tin qua máy gần (GĐ4) (F42)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: ứng dụng `apps/companion/` (bọc `web/` bằng Capacitor), plugin
`apps/companion/plugins/motion-watch/`, `apps/companion/plugins/relay-ble/`; máy chủ `backend/src/cuunan/companion/device.py`, `relay.py`

## 1. Đăng ký thiết bị

1. Màn đầu của ứng dụng (route `web/src/app/(public)/dong-hanh/cai-dat/`, chỉ hiện trong ứng dụng): nói rõ mục đích từng quyền (vận động:
   "đếm thời gian máy nằm im trong đợt lũ, không gửi đi"; thông báo: "hỏi bạn có ổn không"; pin: "gửi kèm khi hỏi lại"), rồi mới xin quyền.
   Từ chối quyền nào thì tính năng đó tắt, ứng dụng vẫn dùng như trang đồng hành.
2. Xác minh số của người dùng như người thân (contracts/relative-circle.md mục 1).
3. Ứng dụng sinh cặp khóa Ed25519 (libsodium), khóa riêng lưu trong kho khóa của hệ điều hành (Android Keystore bọc khóa, iOS Keychain).
4. `POST /api/companion/devices` thân `{verification_token, public_key, consent_version, sensors_enabled}` → `{device_id}`; ghi `DEVICE:ENROLLED`.
5. `PATCH /api/companion/devices/{id}` (ký) thân `{sensors_enabled}`; `DELETE` (ký) thu hồi thiết bị.

## 2. Đợt đã kích hoạt

`GET /api/companion/episode?device_id=…` (ký) → `{active: bool, episode_id, until, still_threshold_min, quiet_hours}`. Đợt là đợt của F38 cho vùng có
hộ của thiết bị (hay vùng của phiếu đang mở khi chưa gắn hộ), do chỉ huy xã kích hoạt qua F32 và F38. Ứng dụng hỏi khi có mạng, khi mở, và mỗi 30
phút khi chạy nền. `active = false` → plugin dừng đếm và xóa bộ đếm.

## 3. Plugin `motion-watch`

```ts
interface MotionWatch {
  start(opts: { thresholdMin: number; quietHours?: [string, string] }): Promise<void>;
  stop(): Promise<void>;
  status(): Promise<{ running: boolean; blockedByOs: boolean; stillForMin: number }>;
  addListener(e: "stillTooLong", cb: () => void): PluginListenerHandle;
}
```

- Android: `TYPE_STEP_COUNTER` và `TYPE_SIGNIFICANT_MOTION`, kiểm bằng WorkManager mỗi 15 phút, dịch vụ chạy nền có thông báo cố định "Đang theo dõi
  trong đợt lũ" chỉ khi đợt đang mở.
- iOS: `CMMotionActivityManager.queryActivityStarting` khi `BGAppRefreshTask` chạy; không bảo đảm giờ.
- Không ghi, không gửi số bước, gia tốc hay vị trí; chỉ giữ `lastMovedAt` trên máy.
- Hệ điều hành chặn chạy nền → `blockedByOs = true`, ứng dụng hiện hướng dẫn bật và gửi tín hiệu `bi_he_dieu_hanh_chan` một lần mỗi đợt.

## 4. Hỏi lại và tín hiệu

1. `stillTooLong` → thông báo cục bộ "Bạn có ổn không?" với hai nút "Ổn", "Cần giúp"; không trả lời sau 15 phút → hỏi lần hai; không trả lời sau 15
   phút nữa → tín hiệu `khong_tra_loi`.
2. "Ổn" → tín hiệu `tra_loi_on`. "Cần giúp" → mở trang đồng hành ở ô gửi tin với nội dung soạn sẵn "Can giup", hỏi "Gửi kèm vị trí hiện tại?" rồi
   gửi qua hộp thư đi (contracts/offline-page.md mục 3); đồng thời tín hiệu `tra_loi_can_giup`.
3. `POST /api/companion/devices/{id}/signals` thân `DeviceSignal` (data-model.md mục 2.6) có chữ ký; tín hiệu chưa gửi được nằm trong hộp thư
   đi riêng của ứng dụng, gửi đúng một lần theo `signal_id`.
4. Máy chủ (`device.py`):

| Tín hiệu | Điều kiện | Tác dụng |
|---|---|---|
| `khong_tra_loi` | đợt đang mở lúc `at`; hộ chưa có sự kiện trạng thái sau `at`; hộ đang `chua_ro` hoặc `o_lai_an_toan` và không có sự vụ mở (research.md R-18, điều kiện 1); thiết bị chưa ghi trạng thái trong đợt | Ghi `HouseholdStatus(state=mat_lien_lac, source=thiet_bi, at)`, `effect = ghi_trang_thai` |
| `khong_tra_loi` | hộ có sự kiện mới hơn `at` | `effect = chi_bang_chung` |
| `khong_tra_loi` | thiết bị đã ghi trạng thái trong đợt | `effect = gop` (gộp vào mục rà soát đã có) |
| `tra_loi_on` | | `LastSeen(source=thiet_bi)` |
| `tra_loi_can_giup`, `bi_he_dieu_hanh_chan` | | Chỉ lưu; tin "cần giúp" đi qua cổng như mọi tin |
| chữ ký sai, thiết bị thu hồi, đợt không mở | | 403 hay 409, ghi `DEVICE:SIGNAL` với `effect` rỗng |

Không nhánh nào tạo `ProposedAction`; không nhánh nào đổi mức sự vụ.

## 5. Phong bì chuyển tiếp (GĐ4)

```text
RelayEnvelope (truyền giữa máy và lên máy chủ dạng JSON; trường nhị phân dạng base64):
  v: 1
  msg_id: 16 byte ngẫu nhiên
  sender: device_id
  created_at: giây Unix
  sealed: crypto_box_seal(json(OutboxItem không có k), server_x25519_pk)   # ≤ 4 KB
  sig: Ed25519(sender_sk, msg_id ‖ created_at ‖ sealed)
  hops: 0..5      # máy trung chuyển tăng 1 khi nhận
  exp: created_at + 86400
```

- Khóa công khai X25519 của máy chủ xã nằm trong gói nội dung (`GuideBundle.relay_pk`, chỉ khi `RELAY_ENABLED`).
- Máy trung chuyển kiểm `sig` với `sender` đã biết hay khóa công khai đi kèm lần đầu (máy trung chuyển không có danh sách thiết bị; máy chủ kiểm
  lại), bỏ khi `hops > 5` hay quá `exp`, giữ tối đa 20 MB, xóa tin cũ nhất khi đầy.
- Truyền BLE: dịch vụ GATT riêng; máy có tin quảng bá; máy gần kết nối, đọc danh sách `msg_id` chưa có, đọc từng phong bì. Plugin `relay-ble` làm
  cả hai vai trên Android; trên iOS chỉ vai trung tâm ở GĐ4.
- Tới máy chủ: `POST /api/companion/relay` thân `{carrier_id, envelopes[]}`; máy chủ kiểm chữ ký theo `companion_device.public_key`, mở `sealed`
  bằng khóa riêng của xã, chống trùng theo `msg_id`, đưa vào cổng F05 với kênh `relay`, `update_id = msg_id`, `composed_at = created_at`, mã máy
  mang. Kết quả mỗi phong bì: `nhan`, `trung`, `sai_chu_ky`, `khong_mo_duoc`.
- Máy mang của đội là thành viên đội cài **ứng dụng đồng hành gốc** của F42 (plugin `relay-ble`), nhận phong bì như một máy trung chuyển. Ứng dụng
  hiện trường của F29 là ứng dụng web cài được (R-01 của F29), trình duyệt không làm được vai quảng bá và nhận kết nối tầm gần của BLE; F42 không mở
  lại R-01 của F29 (câu hỏi Q12).
- Phía máy chủ F29 nhận danh sách phong bì kèm yêu cầu đồng bộ của máy đội và chuyển cho bộ nhận của F42 với `carrier_id` là mã `FieldDevice` đã
  ký (T112). Phong bì không phải thao tác của F29 (không số thứ tự, không qua bảng phân loại xung đột), nên chống trùng theo `msg_id` vẫn là việc của F42.
- Phong bì đã niêm phong nên máy mang không đọc được; tối đa 20 MB, nhường chỗ cho thao tác trạng thái khi hết dung lượng, xóa khi máy bị thu hồi
  hay đăng xuất (tiêu chí 19 của F29).

## 6. Kiểm thử

- `backend/tests/companion/test_device_signal.py` (T089): bảng ở mục 4; không `ProposedAction` nào được tạo.
- `backend/tests/companion/test_relay.py` (T105): chữ ký sai, sửa một byte của `sealed`, `msg_id` trùng, phong bì đến muộn.
- `web/e2e/companion-consent.spec.ts` (T092): màn mục đích hiện trước khi xin quyền; tắt cảm biến được.
- Kiểm trên máy thật (Android tầm trung, iPhone) theo quickstart.md: không có kiểm thử tự động thay được (T104).
