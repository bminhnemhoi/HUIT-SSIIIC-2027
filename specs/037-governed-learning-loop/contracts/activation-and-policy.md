# Hợp đồng: bật, quay về, thu hồi và luật phát hành mô hình (F37)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/learning/activation.py`,
`backend/src/cuunan/policy/rules/` (luật mới), `backend/src/cuunan/graph/` (không đổi)

## 1. Luồng bật

1. Người có `learning.release.activate` gọi API hay lệnh; hệ thống dựng `ProposedAction(action="BAT_BAN_PHAT_HANH", payload={release_id, site,
   reason}, actor=<người>)`.
2. `PolicyEngine` chạy luật phát hành mô hình (mục 3) và các luật chung. `CHAN` → 409 `POLICY_BLOCKED`, ghi `POLICY:CHAN` như mọi luật.
3. Bộ bật nạp trước mô hình cục bộ của bản (Ollama `keep_alive`), kiểm mã băm thư mục bản.
4. Một giao dịch: ghi `MODEL:ACTIVATED` (`phase = started`), đổi dòng `model_release_active` (tăng `version`), đổi trạng thái bản cũ sang
   `DA_THAY`, bản mới sang `DANG_CHAY`, ghi `MODEL:ACTIVATED` (`phase = completed`). Lỗi ở bất kỳ bước nào: rút giao dịch, ghi `phase = failed`
   ngoài giao dịch, bản cũ vẫn chạy.
5. Phát sự kiện `release.active`; bàn trực cập nhật thanh trên.

Bật không cần người thứ hai vì người duyệt đã có ở `ReleaseApproval`; bật và duyệt có thể là cùng một thành viên hội đồng, nhưng duyệt
không được là người đề nghị.

## 2. Quay về và thu hồi

- Quay về dùng cùng luồng với `QUAY_VE_BAN_PHAT_HANH`; đích mặc định là bản `DA_THAY` có `completed_at` gần nhất ở cùng `site`. Chưa có bản
  `DA_THAY` thì đích là bản khởi đầu: xóa dòng `model_release_active` của `site`, quyết định mới có `release_id = None` (research.md R-03).
  Đích ghi rõ (`--to`, `target_release_id`) chưa từng duyệt hay đã thu hồi thì 409 `ROLLBACK_TARGET_INVALID`.
- Khi không có mạng, mọi bước chạy cục bộ; khi API dừng, `cuunan-learning release rollback` ghi thẳng (cùng giao dịch, cùng luật).
- Thu hồi: chỉ bản không `DANG_CHAY`; đổi sang `THU_HOI_AN_TOAN`; gói cho nút của bản đó bị liệt vào danh sách thu hồi gửi theo đồng bộ của
  F34; nút đang chạy bản đó hiện cảnh báo và quay về khi chỉ huy xã chạy lệnh (nút không tự quay về).
- Đo (T097): từ lúc gọi tới lúc quyết định đầu tiên của tin mới mang `release_id` đích, trên laptop demo với mô hình 4B; mục
  tiêu ≤ 5 phút `[Mục tiêu]`.

## 3. Luật phát hành mô hình (số do chủ F18 cấp; tên tạm `pol_phat_hanh_mo_hinh`)

Áp cho `BAT_BAN_PHAT_HANH` và `QUAY_VE_BAN_PHAT_HANH`. Kiểm theo thứ tự, dòng đầu khớp quyết định.

| # | Điều kiện | Kết quả | Kiểm thử (`backend/tests/policy/test_pol_phat_hanh_mo_hinh.py`) |
|---|---|---|---|
| 1 | `actor.kind` không phải `human` | `CHAN` | `test_non_human_actor_blocked` |
| 2 | Bật: người gọi không có vai `hoi_dong_mo_hinh`. Quay về: không có `hoi_dong_mo_hinh` hay `chi_huy` đang trực | `CHAN` | `test_role_required` |
| 3 | Bật: không có `GateRun` `DAT` mới nhất cho đúng `sha256` | `CHAN` | `test_gate_must_pass_for_hash` |
| 4 | Bật: `change_class = LON` và không có `ShadowRun` `DU` | `CHAN` | `test_major_needs_shadow` |
| 5 | Bật: số `ReleaseApproval` `duyet` khác người đề nghị < 1 (`NHO`) hay < 2 (`LON`) | `CHAN` | `test_approvals_count_excluding_proposer` |
| 6 | Bật: bước `the_mo_hinh` của cổng không `dat` | `CHAN` | `test_model_card_required` |
| 7 | Quay về: đích (không phải bản khởi đầu) chưa từng `DA_DUYET` hoặc đang `THU_HOI_AN_TOAN` | `CHAN` | `test_rollback_target_must_be_approved_not_revoked` |
| 8 | `run_mode = drill` và bản không thuộc {`DA_DUYET`, `DANG_CHAY`, `DA_THAY`} | `CHAN` | `test_drill_only_approved_releases` |
| 9 | Còn lại | `CHO_PHEP` | `test_allowed_when_all_conditions_met` |

Luật đọc trạng thái bản, cổng, bóng, duyệt qua một giao diện chỉ đọc `ReleaseFacts` truyền vào (luật không truy vấn CSDL), giống cách các
luật khác của F18 nhận dữ kiện. Số luật và vị trí trong `docs/POLICY.md` do chủ F18 cấp khi gộp (T094).

## 4. Bản ghi

Xem data-model.md mục 7. Mọi bản ghi bật và quay về có `sha256`, `site`, `from_release_id`; bản ghi từ nút có `node_id` và giờ gốc, hợp nhất
theo F34.
