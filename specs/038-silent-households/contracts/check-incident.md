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
   - `channel = ra_soat` (khi F01 đồng ý; trước đó `hotline` kèm cờ trong bảng liên kết, ghi rõ trong plan);
   - `location`: nhà (độ phân giải `nha`) hoặc tâm thôn, hoặc tâm ô với độ phân giải "vùng";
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
`RESOLVED` do gọi lại an toàn → `o_lai_an_toan` có hạn; `REJECTED` → `chua_ro` (AC-F38-13, AC-F38-14).
