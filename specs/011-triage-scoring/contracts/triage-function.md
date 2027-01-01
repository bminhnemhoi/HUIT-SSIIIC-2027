# Hợp đồng hàm: `triage()` (F11)

**Ngày**: 2026-12-10 | **Mã nguồn**: `backend/src/cuunan/triage/scoring.py` | **Đối chiếu**: commit `f79e2cc`

Hàm thuần, tất định, không gọi mạng, không đọc đồng hồ hệ thống (nhận `now` từ bộ điều phối), không ghi nhật ký, không
đổi trạng thái. Bộ điều phối (`service/center.py::_retriage`) gọi hàm, ghi bản ghi `TRIAGE` và chuyển trạng thái.

## GĐ0 (đã có)

```python
def triage(i: Incident, now: datetime, *, abstain_below_confidence: float) -> TriageDecision: ...
def criteria(i: Incident, now: datetime) -> dict[str, float]: ...   # khóa L, V, W, R, N, I
def actionability(i: Incident) -> float: ...                         # 0–1, không vào U
def sort_key(i: Incident) -> tuple[int, float]: ...                  # P1, CHO_NGUOI_DUYET, P2, P3; U giảm dần; chưa chấm xếp cuối
WEIGHTS: dict[str, float]          # tổng bằng 1
LIFE_RULES: tuple[LifeRule, ...]   # 8 luật, mã bắt đầu R_TINH_MANG_
TRIAGE_MODEL_VERSION = "mcda-v2"
```

Hậu điều kiện đang giữ (kiểm bằng `backend/tests/test_triage.py`):

- Có luật tính mạng trên tin chưa báo an toàn và sự vụ không chỉ gồm tin chia sẻ lại → `category = P1`, `abstained = false`
  (`test_life_rules_set_p1_floor`, `test_p1_floor_holds_even_with_low_confidence_and_credibility`).
- Chỉ gồm tin chia sẻ lại có luật tính mạng → `CHO_NGUOI_DUYET`, `rule_hits` giữ mã luật và `R_TIN_LAN_TRUYEN`
  (`test_reshare_with_life_signal_goes_to_human_not_p1`).
- Mọi tin báo đã an toàn → P3 (`test_single_already_safe_report_is_p3_not_dispatched`).
- U tăng theo thời gian chờ (`test_waiting_time_raises_urgency`).
- `evidence_ids` khác rỗng; `rationale_vi` ≤ 800 ký tự, tiếng Việt, nêu U và cấp vị trí
  (`test_rationale_cites_formula_and_location_level`).

## GĐ0 (thay đổi đề xuất, T015)

```python
def triage(
    i: Incident,
    now: datetime,
    *,
    abstain_below_confidence: float,
    theta1: float = 65.0,      # (mới) U ≥ θ1 mà không có luật tính mạng → CHO_NGUOI_DUYET
    theta2: float = 40.0,      # (mới) thay P2_MIN_U
    unsupported: Mapping[str, Collection[str]] | None = None,  # (GĐ1, F07 T044) mã tin → giá trị chỉ do mô hình
) -> TriageDecision: ...
TRIAGE_MODEL_VERSION = "mcda-v10"
```

- Tiền điều kiện: `0 <= theta2 < theta1 <= 100`; sai thì `ValueError` với thông báo tiếng Việt.
- Hậu điều kiện thêm:
  - không luật tính mạng, không thuộc nhánh tin đã an toàn hay bất định, U ≥ θ1 → `category = CHO_NGUOI_DUYET`,
    `abstained = true`, `rule_hits` có `R_U_VUOT_NGUONG`, lý do có cụm "xem xét P1" (AC-F11-03);
  - luật tính mạng chỉ kích hoạt khi tính cả giá trị trong `unsupported` → `category = CHO_NGUOI_DUYET`, `abstained = true`,
    `rule_hits` có `R_CHI_DO_MO_HINH`, không có mã `R_TINH_MANG_*`; không truyền `unsupported` thì kết quả như cũ (F07 T044);
  - không có luật tính mạng và số người của sự vụ chỉ có trong `unsupported` (`people_count:<n>`) → `category = CHO_NGUOI_DUYET`,
    `rule_hits` có `R_CHI_DO_MO_HINH`, tiêu chí N không tính số đó; đã có luật tính mạng thì mức và U như khi không truyền
    (F18 T062);
  - U ≥ θ2 → P2, ngược lại P3, ở nhánh cuối (AC-F11-08);
  - P1 và C < 0,25 → lý do có cụm "xác minh song song" (AC-F11-05);
  - mức, U và `rule_hits` không phụ thuộc văn bản tự do; hai tin cùng giá trị trường cho kết quả giống hệt (AC-F11-02).
- Giá trị mặc định của tham số giữ để các nơi gọi cũ (kiểm thử, phát lại) không vỡ; bộ điều phối luôn truyền giá trị từ cấu
  hình.

## GĐ1 (mới)

```python
# triage/rationale.py (mới)
def gate_rationale(decision: TriageDecision, evidence_ids: set[str], proposal: TriageRationale | None) -> TriageRationale: ...
# triage/conformal.py (mới)
def prediction_set(u: float, thresholds: ConformalThresholds) -> set[Priority]: ...
def calibrate(rows: list[tuple[float, Priority]], alpha: float) -> ConformalThresholds: ...
# triage/sensitivity.py (mới)
def perturb(weights: dict[str, float], key: str, delta: float) -> dict[str, float]: ...
def sensitivity_table(incidents: list[Incident], now: datetime, deltas: list[float]) -> list[dict[str, object]]: ...
```

- `gate_rationale` không bao giờ đổi `decision`; trả lý do theo mẫu (`source = rules`) khi đề xuất rỗng, sai cấu trúc, trích
  mã ngoài sự vụ hoặc không trích mã nào (AC-F11-04, AC-F11-10).
- `prediction_set` chỉ được gọi cho sự vụ không có luật tính mạng (AC-F11-13).
- `sensitivity_table` không bao giờ cho một sự vụ P1 mất mức (AC-F11-14).
