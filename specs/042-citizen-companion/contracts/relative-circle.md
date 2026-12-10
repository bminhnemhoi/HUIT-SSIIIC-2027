# Hợp đồng: vòng người thân (F42)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/companion/relatives.py`; trang
`web/src/app/(public)/nguoi-than/`

Vòng người thân chỉ chạy khi `CUUNAN_RELATIVES_ENABLED = true`, và chỉ bật được khi dòng đánh giá tác động của F28 đã duyệt (research.md R-21).

## 1. Xác minh người thân

- Mã 6 chữ số ngẫu nhiên, băm khi lưu, hạn 10 phút, tối đa 5 lần nhập; gửi bằng mẫu `NT_MA_XAC_MINH` qua SMS (F30) hay Zalo khi số có Zalo OA
  theo dõi.
- Đúng mã: cấp `relative_token` (chuỗi ngẫu nhiên 256 bit, lưu băm, hạn 30 ngày) gắn với `relative_ref`.

## 2. Mời

1. Người thân gửi số của hộ. Điểm trả ngay 202 với câu cố định "Nếu số này dùng được, người nhà bạn sẽ nhận một lời mời. Khi người nhà đồng ý,
   bạn sẽ nhận tin." Không tra sổ, không chờ việc gửi.
2. Hàng việc `companion.relatives`:
   - giới hạn: người thân quá 5 đăng ký mới trong ngày, hay số được mời đã có 3 lời mời `cho_dong_y` trong ngày → bỏ, ghi nhật ký, không gửi;
   - tạo `RelativeSubscription(status=cho_dong_y)`, mã mời 4 chữ số (băm), hạn 48 giờ;
   - gắn `household_id` khi `invitee_ref` trùng khóa liên lạc của một hộ trong sổ F38;
   - gửi `NT_LOI_MOI` tới số của hộ: "Một người thân (số đuôi {duoi}) muốn nhận tin về tình trạng an toàn của nhà bạn trong mùa lũ. Đồng ý thì
     nhắn: DONG Y {ma}. Không đồng ý thì không cần làm gì." Kèm nhãn tin tự động và 112.
3. Thời gian trả lời của điểm không phụ thuộc số có trong sổ hay không, vì mọi việc ở bước 2 chạy sau khi trả lời.

## 3. Đồng ý, hủy, xem danh sách (câu trả lời của hộ)

`ReplyRouter` của F16 (chạy trước trợ lý) nhận thêm ba dạng, sau khi bỏ dấu, viết thường, gộp khoảng trắng:

| Dạng | Mẫu | Xử lý |
|---|---|---|
| `dong_y(code)` | `^dong y (\d{4})$` | Đăng ký `cho_dong_y` có `invitee_ref` = người gửi và mã băm khớp → `dang_theo_doi`, `consent_via = ho_tra_loi`; gửi `NT_DA_DONG_Y` cho người thân và `NT_XAC_NHAN_DONG_Y` cho hộ. Không khớp → gửi `NT_MA_KHONG_DUNG` cho người gửi, không lộ có lời mời nào không |
| `huy_theo_doi` | `^huy theo doi$` | Mọi đăng ký `cho_dong_y`, `dang_theo_doi` có `invitee_ref` = người gửi → `da_huy`; gửi `NT_DA_HUY` cho hộ; người thân không được báo lý do, chỉ thấy trạng thái `da_huy` trên trang |
| `ds_theo_doi` | `^ds theo doi$` | Gửi `NT_DANH_SACH` cho hộ, khe `{danh_sach}` là các số đuôi ba chữ số của người đang theo dõi, hay "chưa có ai" |

Ba dạng này không bao giờ là câu trả lời cho một sự vụ (không đổi trạng thái sự vụ, không ghi `CitizenReply`).

## 4. Tin trạng thái cho người thân

- Nguồn sự kiện: `HOUSEHOLD:STATUS` (F38) cho đăng ký có `household_id`; đổi trạng thái phiếu của `invitee_ref` (F01) cho đăng ký không có hộ.
- Ánh xạ: research.md R-12 (`STATUS_TEMPLATE`).
- Gộp: mỗi đăng ký có bộ hẹn giờ `RELATIVES_DEBOUNCE_MIN`; khi hết giờ, gửi mẫu của trạng thái cuối nếu khác `last_sent_state`. Trạng thái `NT_AN_TOAN`
  vẫn chờ hết giờ gộp (tránh "an toàn" rồi "cần hỗ trợ" trong vài phút).
- Khe được phép: `gio` (giờ của sự kiện trạng thái), `ma_ho_che` (ba số cuối số của hộ). Mọi khe khác bị validator của danh mục chặn.
- Mỗi tin qua POL-002 và luật tin đồng hành với `subscription_id`.

## 5. "Lần cuối thấy"

`POST …/last-seen` (contracts/companion-api.md mục 2) ghi `LastSeen(source=nguoi_than, household_id, at, contact_method, battery_pct)`; ghi chú đã
che lưu kèm, ≤ 200 ký tự. Đăng ký không có hộ: ghi kèm `incident_id` của phiếu đang mở của `invitee_ref` nếu có; không có thì chỉ lưu và hiện
trên trang người thân "đã ghi nhận". Không đổi mức, không tạo sự vụ, không đổi trạng thái hộ.

## 6. Hết hạn

Tác vụ mỗi giờ: `cho_dong_y` quá 48 giờ → `het_han_loi_moi`; `dang_theo_doi` quá `expires_at` → `het_han`, gửi `NT_HET_HAN` cho người thân (một
lần). Trạng thái cuối xóa sau 30 ngày.

## 7. Kiểm thử

- `backend/tests/companion/test_relatives_consent.py` ([[T:relative_consent_test]]): chưa đồng ý thì không tin nào; đồng ý từ số khác; mã sai;
  câu trả lời giống nhau với số có và không có trong sổ; giới hạn.
- `backend/tests/companion/test_relatives_revoke.py` ([[T:relative_revoke_test]]), `test_relatives_status.py` ([[T:relative_status_test]]),
  `test_relatives_last_seen.py` ([[T:relative_lastseen_test]]), `test_relatives_expiry.py` ([[T:relative_expiry_test]]).
