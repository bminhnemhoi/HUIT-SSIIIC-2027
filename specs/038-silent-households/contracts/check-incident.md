# Hợp đồng: sự vụ kiểm tra hộ hoặc vùng

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

```python
def create_check_incident(target: HouseholdTarget | CellTarget, actor: Actor) -> CheckResult
# CheckResult = (incident_id: str, created: bool)
```

1. `actor` phải là người có vai `truc_xa` hoặc `chi_huy`; khác thì ném lỗi quyền.
2. Nếu mục tiêu đã có sự vụ kiểm tra đang mở (liên kết `kiem_tra` còn hiệu lực, sự vụ chưa `RESOLVED` hay `REJECTED`): trả sự
   vụ đó, `created = False` (AC-F38-12).
3. Dựng `ExtractedRequest`:
   - `channel = ra_soat` (chủ F01 đồng ý ngày 22/12/2026, có từ `f8d598b`; trước đó là `hotline` kèm cờ trong bảng liên kết);
   - `location`: nhà (sổ ghi `nha`: `so_nha`, 30 m) hoặc tâm thôn (sổ ghi `thon`: `thon_to`, 1 000 m), hoặc tâm ô với độ phân giải `thon_to` và bán kính 142 m (Q7, Vai A
     duyệt 22/12/2026; không có mức "vùng"). Ô có tâm nằm trong ranh giới xã nào thì mang xã đó (23/12/2026, F08 T027), để
     sự vụ vào đúng hàng đợi; cán bộ xã khác đề nghị thì bị từ chối 403;
   - `vulnerable`: của hộ; `people_count`: `members`;
   - `hazards = [nuoc_dang]` khi trong vùng ngập; `water_trend = khong_ro`;
   - `contact_lost = True` khi hộ `mat_lien_lac`;
   - `contact_ref = None`; `sender_kind = khong_ro`; `source = rules`; `extraction_confidence = 1.0`.
4. Đi qua đường tạo sự vụ chung: `RECEIVED → NORMALISED → CLUSTERED → UNCONFIRMED`, rồi `triage()` của F11 đưa vào `TRIAGED`
   hoặc `REVIEW` như mọi sự vụ; không gộp trùng với sự vụ từ tin nhắn (sự vụ kiểm tra không vào bước gộp).
5. Gắn bằng chứng "hồ sơ hộ" (cờ, trạng thái hộ, thời gian im lặng) và liên kết `method = kiem_tra`.
6. Ghi `HOUSEHOLD:CHECK_REQUESTED`; trạng thái hộ sang `can_ho_tro` với `incident_id` này.
7. Không gửi tin cho người dân (không có khóa liên lạc), không tạo đề xuất điều động: điều động đi theo F14 như mọi sự vụ.

Khi sự vụ kiểm tra đóng (bộ nghe sau `_walk`): `RESOLVED` do đội báo an toàn hoặc đội đánh dấu đã kiểm tra → hộ `da_kiem_tra`;
`RESOLVED` do gọi lại an toàn → `o_lai_an_toan` có hạn; `REJECTED` → `chua_ro`, chỉ cho hộ chưa có sự kiện `da_kiem_tra` nguồn
`doi_danh_dau` gắn với sự vụ đó. Hộ đã có sự kiện ấy (đội ghi tận nơi qua F15) giữ `da_kiem_tra`: dấu đó là bằng chứng thực
địa, sổ chỉ ghi thêm và không tạo sự kiện đảo ngược (AC-F38-13, AC-F38-14, AC-F38-29).

## Hai đường cùng nguồn `doi_danh_dau`

Trạng thái `da_kiem_tra` nguồn `doi_danh_dau` đến từ hai đường; cả hai ghi qua cùng hàm `record_status` của dịch vụ sổ hộ:

| Đường | Khi nào ghi | Ai gọi |
|---|---|---|
| A. Đóng sự vụ kiểm tra | `RESOLVED` do đội báo an toàn hoặc đội đánh dấu đã kiểm tra (đoạn trên) | bộ nghe của F38 |
| B. Nút "Đã kiểm tra" từng nhà trên thẻ | Đội trưởng bấm trên thẻ của F15, trước khi sự vụ đóng | F15, qua `POST /api/cards/{card_id}/households/{household_id}/checked` |

Quy tắc không trùng sự kiện giữa hai đường (AC-F38-28):

1. Khóa không trùng là cặp (mã hộ, mã sự vụ) của trạng thái `da_kiem_tra` nguồn `doi_danh_dau`. Nếu sự kiện mới nhất của hộ
   đã là `da_kiem_tra`, nguồn `doi_danh_dau`, cùng mã sự vụ, `record_status` trả sự kiện đó, không ghi sự kiện thứ hai và
   không thêm bản ghi `HOUSEHOLD:STATUS`.
2. Đường B đến trước: khi sự vụ đóng, bộ nghe thấy hộ đã `da_kiem_tra` cùng sự vụ nên bỏ qua hộ đó.
3. Đường A đến trước: hộ đã `da_kiem_tra` từ lúc đóng sự vụ; lần bấm sau của đội trưởng trả trạng thái hiện tại.
4. Ghi lặp đường B cho cùng hộ và cùng thẻ cũng theo khóa trên (F15 trả 200 và không ghi thêm).
5. Đường B chỉ nhận lời gọi của `doi_truong` có đội trùng đội được giao sự vụ chứa hộ; khác thì từ chối, sổ hộ không đổi, nhật ký
   ghi lý do (AC-F38-27). Chi tiết ở contracts/household-api.md.
