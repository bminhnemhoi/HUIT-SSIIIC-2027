# Hợp đồng hàm: nạp lớp, tính điểm, móc vào xếp mức

**Tính năng**: F22 · **Tệp mã**: `backend/src/cuunan/geo/risk_layer.py` (mới, GĐ0), `backend/src/cuunan/triage/commune_risk.py`
(mới, GĐ1), `backend/src/cuunan/triage/scoring.py`, `backend/src/cuunan/service/center.py`

## 1. `load_risk_layer(path, aliases, provinces) -> RiskLayerResult` (GĐ0)

- Vào: đường dẫn tệp lớp; danh bạ địa danh của tỉnh hoạt động lấy từ `AdminResolver` của bộ điều phối (để kiểm mã xã
  thuộc tỉnh; `admin_aliases.csv` chỉ có 11 xã của S1); danh sách tỉnh hoạt động.
- Ra: hoặc `ok(snapshot: CommuneRiskSnapshot)` có `content_hash` đã tính, hoặc `rejected(reason_vi)`, hoặc `missing`.
- Không ném lỗi ra ngoài với tệp hỏng; không gọi mạng; hàm thuần trừ việc đọc tệp.
- Kiểm thử: `test_snapshot_rejects_score_outside_unit_interval`, `test_snapshot_rejects_commune_outside_province`,
  `test_snapshot_requires_version_and_data_time`, `test_invalid_snapshot_is_rejected_not_crashing`.

## 2. `count_open(incidents, commune_code) -> int` (GĐ1)

- Đếm sự vụ có `location.commune_code == commune_code`, trạng thái trong tập "đang mở" của
  `backend/src/cuunan/reports/sitrep.py:16`, bỏ sự vụ mà mọi `ExtractedRequest` đều có `is_reshare`.
- Kiểm thử: `test_open_count_excludes_closed_and_reshare`.

## 3. `score_for(snapshot, commune_code, n, now) -> CommuneRiskScore | None` (GĐ1)

- Trả `None` khi lớp là minh họa, xã không có trong lớp, hoặc dòng có `no_data`.
- `raw = p * e * (1 + n)`, `score = min(1.0, raw)`, `capped = raw > 1`, `in_validity = valid_from <= now <= valid_to`.
- Hàm thuần, tất định; cùng đầu vào cho cùng đầu ra.
- Kiểm thử: `test_every_s1_commune_scored_with_version_and_time`, `test_formula_clips_and_keeps_components`,
  `test_uncovered_commune_is_no_data_not_zero`.

## 4. `triage(i, now, *, abstain_below_confidence, commune_risk=None)` (GĐ1, sửa)

- Tham số mới là tùy chọn, mặc định `None`: gọi cũ cho kết quả giống hệt (khóa bằng mọi kiểm thử hiện có ở
  `backend/tests/test_triage.py`).
- Nếu `commune_risk` có và `in_validity`: `R = max(_worsening(i), commune_risk.score)`, `r_source = "diem_xa"` khi điểm xã
  lớn hơn, ngược lại `"xu_huong_nuoc"`. Nếu có mà ngoài hạn: R như cũ, `r_source = "ngoai_thoi_han"`, lý do ghi "lớp nguy
  cơ ngoài thời hạn, không dùng".
- Không đổi `L`, `V`, `W`, `N`, `I`, luật tính mạng, `category` của nhánh luật tính mạng, `credibility`, `evidence_ids`.
- `model_version` thêm hậu tố `+cr` khi `r_source = "diem_xa"` (phối hợp với việc nâng phiên bản của F11).
- Kiểm thử: `test_worsening_is_max_of_trend_and_commune_score`, `test_risk_rise_changes_only_worsening_criterion`,
  `test_risk_drop_never_lowers_p1`, `test_risk_never_touches_credibility_or_evidence`,
  `test_expired_snapshot_falls_back_to_water_trend`, `test_risk_can_lift_p3_to_p2_with_reason`.
- Hệ quả đã biết: R nâng U có thể đưa ca không có luật tính mạng từ P3 lên P2 (U ≥ 40) hay vượt ngưỡng θ1 của F11; lý do
  phải nêu điểm xã (AC-F22-24); không có nhánh mới nào trong `triage()`.

## 5. Nối vào bộ điều phối (GĐ1)

- `CommandCenter.__init__` (`backend/src/cuunan/service/center.py:125-159`): nạp lớp cạnh `FloodLayer.load` (dòng 141);
  lớp đã tính hợp lệ thì ghi một bản ghi `RISK_SNAPSHOT_LOADED`; không chấm lại sự vụ nào.
- `_retriage` (`backend/src/cuunan/service/center.py:322-366`): khi `settings.commune_risk_in_triage` bật và sự vụ có
  `commune_code`, đếm n, gọi `score_for`, truyền vào `triage`; thêm `risk_snapshot`, `commune_score`, `r_source` vào dữ liệu
  kèm của bản ghi `TRIAGE`. Không thêm bản ghi, không đổi nhánh giữ quyết định của người.
- Kiểm thử: `test_snapshot_load_writes_one_ledger_entry`, `test_triage_ledger_records_risk_source`,
  `test_risk_change_triggers_no_action`, `test_field_text_without_diacritics_gets_same_boost`,
  `test_risk_boost_never_lets_p2_outrank_p1`.

## 6. Những gì hàm KHÔNG làm

Không gọi mạng; không sinh `EvidenceItem` hay `ProposedAction`; không gọi hàm chuyển trạng thái; không chấm lại hàng
loạt; không đọc lớp minh họa ở `triage/`; không gọi mô hình ngôn ngữ.
