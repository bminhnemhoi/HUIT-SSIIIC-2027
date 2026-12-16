# Hợp đồng mô-đun luật: F18 — Lá chắn chính sách dạng mã

**Ngày**: 2026-12-10 · **Plan**: [../plan.md](../plan.md) · Quy trình chi tiết: skill `them-luat-chinh-sach`

## 1. Chữ ký

Mỗi luật là một tệp `backend/src/cuunan/policy/rules/pol_NNN_<ten_ngan>.py` có:

```python
RULE_ID = "POL-008"

def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    """Trả None nếu luật không áp dụng cho hành động này."""
```

- Hàm thuần: không I/O, không gọi mạng hay LLM, không đọc đồng hồ, không đọc kho. Ngữ cảnh lấy từ
  `action.payload` (GĐ1: bộ nạp ngữ cảnh đã ghi đè khóa bằng dữ liệu kho trước khi gọi luật).
- Không ném ngoại lệ có chủ ý. Nếu ném, cổng coi là CHAN với mã luật đó (GĐ1, AC-F18-11).
- `reason_vi` là câu cố định tiếng Việt có dấu, không chèn nội dung payload (để nhật ký không chứa dữ liệu
  người dân).
- Đăng ký trong bộ `RULES` của `backend/src/cuunan/policy/engine.py`, theo thứ tự mã.

## 2. Số hiệu

| Mã | Trạng thái | Tệp |
|---|---|---|
| POL-001…006 | Đã có | `pol_001_p1_downgrade.py` … `pol_006_report_release.py` |
| POL-007 | Đang làm — nhánh feat/goong-geo | `pol_007_geo_service_pii.py` (không làm lại ở F18) |
| POL-008 | Mới, GĐ0 | `pol_008_confirmed_needs_callback.py` |
| POL-009 | Mới, GĐ0 | `pol_009_no_eta_before_en_route.py` |
| POL-010 | Mới, GĐ1 | `pol_010_route_only_verified.py` |
| POL-011 | Đã có — gộp vào feat/khung-du-an ở 756a361 (PR #46) | `pol_011_demo_reset.py`: chỉ `chi_huy` hoặc `quan_tri` được làm mới dữ liệu demo (trước là `pol_007_demo_reset.py`, đổi số ngày 10/12 vì trùng POL-007) |
| POL-012 | Giữ chỗ — F32, PR #26, GĐ1 | `pol_012_checkin_approval.py` (tên tạm của F32) |
| POL-013 | Giữ chỗ — F19, PR #10, GĐ1 | `pol_013_mode_change.py` (hành động mới `DOI_CHE_DO`) |
| POL-014 | Cấp 10/12 — F29, PR #34 T068, GĐ2+ | tên tạm `pol_team_sms_reply.py` đổi thành `pol_014_team_sms_reply.py` (hành động mới `GUI_TIN_DOI`) |
| POL-015 | Cấp 10/12 — F30, PR #35 T029, GĐ2+ | tên tạm `pol_zbs_route.py` đổi thành `pol_015_zbs_route.py` (`GUI_TIN_DAN` có `route`, `zbs_template_id`, `f16_version`) |
| POL-016 | Cấp 10/12 — F31, PR #36 T053, GĐ2+ | tên tạm `pol_voice_prompt.py` đổi thành `pol_016_voice_prompt.py` (hành động mới `PHAT_CAU_THOAI`) |
| POL-017 | Cấp 10/12 — F33, PR #37 T052, GĐ2+ | tên tạm `pol_dispatch_scope.py` đổi thành `pol_017_dispatch_scope.py` (hành động mới `DUYET_DIEU_DONG_NGOAI_XA`) |
| POL-018 | Cấp 10/12 — F33, PR #37 T099, GĐ2+ | tên tạm `pol_national_export.py` đổi thành `pol_018_national_export.py` (hành động mới `XUAT_TONG_QUAN_QUOC_GIA`) |
| POL-019 | Cấp 10/12 — F36, PR #44 T081, GĐ2+ | tên tạm `pol_gui_doi_tac.py` đổi thành `pol_019_gui_doi_tac.py` (hành động mới `GUI_DOI_TAC`, chín dòng ở contracts/partner-adapters.md mục 6 của F36) |
| POL-020 | Cấp 10/12 — F37, PR #51 T094, GĐ2+ | tên tạm `pol_phat_hanh_mo_hinh.py` đổi thành `pol_020_model_release.py` (hành động mới `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH`; thứ tự kiểm ở contracts/activation-and-policy.md mục 3 của F37) |
| POL-021 | Cấp 11/12 — F42, PR #52 T025, GĐ2+ | tên tạm `pol_tin_dong_hanh.py` đổi thành `pol_021_companion_reply_only.py` (`GUI_TIN_DAN` có `template_id` thuộc danh mục đồng hành; ba khóa do bộ nạp đặt ở data-model.md mục 1.1; bảng cặp cho phép ở contracts/companion-router.md mục 6 của F42) |
| POL-022 | Cấp 11/12 — F43, PR #57 T082, GĐ2+ | tên tạm `pol_locale_activation.py`, mã tạm `POL-LOCALE-ACT`, đổi thành `pol_022_locale_activation.py` (hành động mới `KICH_HOAT_GOI_VUNG` có `operation`, F43 T081 gộp vào T082; khóa do bộ nạp đặt ở data-model.md mục 1.1; chỉ `CHAN` hoặc `CHO_PHEP`) |
| POL-023 | Cấp 11/12 — F43, PR #57 T102, GĐ2+ | tên tạm `pol_data_transfer.py`, mã tạm `POL-DATA-XFER`, đổi thành `pol_023_data_transfer.py` (`GOI_LLM_DAM_MAY` có sẵn; `processor_id`, `region`, `cross_border`, `pack_country` do bộ nạp đặt, data-model.md mục 1.1; không đọc `text`) |

Số trống kế tiếp: POL-024. Ý định từng luật, tính năng chủ và giai đoạn ở `spec.md` mục "Sổ mã luật". Mã đã cấp
không dùng lại cho luật khác, kể cả khi luật bị gỡ hay PR xin số bị đóng. Tên tệp theo mục 1
(`pol_NNN_<ten_ngan>.py`), nên tệp tên tạm của các PR trên đổi khi viết luật; tệp kiểm thử theo mục 4 cũng mang số
(ví dụ `test_pol_021_companion_reply_only.py`). Mã tạm như `POL-LOCALE-ACT` không dùng được làm `RULE_ID`, vì `rule_id`
phải là "POL-" kèm ba chữ số (data-model.md mục 2).

## 3. Luật mới

### POL-008 — Xác nhận chỉ khi gọi lại thành công

- Áp dụng: `action == "DAT_TRANG_THAI"` và `payload["to"] == "CONFIRMED"`.
- CHO_PHEP: `payload["has_successful_callback"] is True`. Lý do: "Đã có gọi lại xác nhận".
- CHAN: còn lại. Lý do: "Chỉ gọi lại xác nhận thành công mới được đặt đã xác minh".
- Điểm gọi: `CommandCenter.record_callback`, trước `_walk(inc, [S.CONFIRMED], …)`.

### POL-009 — Không hứa giờ đến trước khi đội lên đường

- Áp dụng: `action == "GUI_TIN_DAN"` và `"eta"` có trong `payload["slots"]`.
- CHO_PHEP: `payload["incident_state"] == "EN_ROUTE"`. Lý do: "Đội đã lên đường, giờ đến là ước lượng".
- CHAN: còn lại. Lý do: "Không hứa giờ đến khi đội chưa lên đường".
- Điểm gọi: `CommandCenter._send` (đưa `slots` là tên các khe được điền và `incident_state`).

### POL-010 — Chỉ định tuyến sự vụ đã qua kiểm chứng (GĐ1)

- Áp dụng: `action == "GIAO_NHIEM_VU"` và `payload["stage"] == "de_xuat"`.
- CHO_PHEP: `payload["verified"] is True` (sự vụ đã có điểm tin cậy và sổ bằng chứng, kể cả kết quả "chưa
  xác minh"). Lý do: "Sự vụ đã qua bước kiểm chứng".
- CHAN: còn lại. Lý do: "Sự vụ chưa qua bước kiểm chứng, chưa đưa vào phương án điều động". Sự vụ vẫn ở hàng
  đợi; cổng không loại sự vụ.
- Điểm gọi: `CommandCenter.step_propose`, từng sự vụ trước khi đưa vào bộ giải. POL-004 bỏ qua
  `stage == "de_xuat"`.

## 4. Kiểm thử bắt buộc cho mỗi luật

Tệp `backend/tests/policy/test_pol_NNN_<ten_ngan>.py` có ít nhất:

- một ca CHO_PHEP, một ca CHAN, một ca HOI_NGUOI nếu luật có kết quả đó;
- một ca biên (tên bắt đầu `test_edge_`);
- một ca "không áp dụng" (luật trả `None` cho loại hành động khác).

`backend/tests/policy/test_rule_coverage.py` (T008) giữ bảng ca mẫu cho mọi luật trong `RULES` và đỏ khi một
luật thiếu CHO_PHEP hoặc CHAN, hoặc khi một loại hành động trong Literal của `ProposedAction` không có luật
nào áp dụng.

## 5. Phiên bản

- Mỗi lần thêm, sửa hay gỡ luật: nâng `POLICY_VERSION` theo dạng `policy-YYYY.MM.DD` (thêm hậu tố `.2`, `.3`
  nếu nâng nhiều lần trong ngày), cập nhật `docs/POLICY.md`.
- GĐ1 (T040): `POLICY_FINGERPRINTS` ghi băm SHA-256 của mã nguồn các luật theo phiên bản;
  `backend/tests/policy/test_policy_version.py` đỏ khi băm đổi mà phiên bản không đổi.
- Thay đổi luật đi qua pull request có ít nhất một người duyệt ngoài người viết (CODEOWNERS); không sửa luật
  lúc chạy.
