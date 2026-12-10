# Hợp đồng: cổng phát hành, so ca P1, chạy bóng, báo cáo bóng, thẻ mô hình (F37)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/learning/gate.py`, `p1_compare.py`, `shadow.py`,
`model_card.py`

## 1. Cổng

`cuunan-learning gate RELEASE_ID` tạo `GateRun`, chạy 8 bước theo thứ tự của research.md R-11 trong tiến trình con có
`CUUNAN_RELEASE_OVERRIDE=<sha256>`, `CUUNAN_GATE_CHILD=1`, thư mục trạng thái và bộ đệm tạm mới. Bước đỏ đầu tiên làm các bước sau thành
`chua_chay`, trừ `phan_loai` luôn chạy khi có kết quả của bước 6. Kết quả ghi vào `RELEASE_DIR/<sha256>/gate/<gate_id>/`:

```text
summary.json     # GateRun (data-model.md mục 2.6)
regression/      # đầu ra promptfoo và pytest của bước 2
invariants.json  # bước 3
redteam.json     # bước 4
pass5/           # bản tóm tắt eval/run_summary.py của bước 5, của ứng viên và của bản đang chạy
p1.json          # bước 6 (mục 2)
card-check.json  # bước 8
```

Ví dụ `summary.json` (rút gọn):

```json
{"gate_id": "g-…", "release_sha256": "…", "baseline_release_id": "rel-20270915-1a2b3c4d", "verdict": "DO",
 "steps": [{"name": "giay_phep", "result": "dat"}, {"name": "hoi_quy", "result": "dat", "metrics": {"new_failures": 0}},
           {"name": "bat_bien", "result": "dat"}, {"name": "red_team", "result": "dat", "metrics": {"leaked": 0}},
           {"name": "pass5", "result": "dat", "metrics": {"pass5": 0.9, "pass1": 1.0}},
           {"name": "p1_dong_bang", "result": "do", "metrics": {"downgraded_cases": 1}},
           {"name": "phan_loai", "result": "dat", "metrics": {"change_class": "LON"}},
           {"name": "the_mo_hinh", "result": "chua_chay"}]}
```

Thành phần `llm_cloud` khi `--offline` hay không có mạng: bước 2, 5, 6 là `bo_qua_can_mang`, kết luận `DO` (AC-F37-20).

## 2. So ca P1 (`p1.json`)

```json
{"p1_cases": 14, "runs": 5,
 "active_undertriage_cases": 0, "candidate_undertriage_cases": 1,
 "downgraded": [{"case_id": "dong-bang-07", "run": 3, "candidate_priority": "P2",
                 "differing_fields": {"vulnerable": {"active": ["nguoi_liet"], "candidate": []}}}]}
```

Đỏ khi `downgraded` không rỗng hoặc `candidate_undertriage_cases > active_undertriage_cases` (research.md R-12). Một ca chỉ ở
`downgraded` khi bản đang chạy xếp P1 ở cả 5 lượt.

## 3. Chạy bóng

- `shadow start RELEASE_ID`: từ chối khi bản không ở `DANG_CHAY_BONG`, khi đã có lượt `DANG_CHAY` hay `TAM_DUNG` cho bản đó, khi Ollama không
  giữ được hai mô hình (đo bộ nhớ trống so với kích thước hai tệp GGUF), khi `run_mode = drill`.
- Đầu vào: tin đã tách PII của kho sự kiện, theo con trỏ `message_id` tăng dần; bỏ `phat_lai`.
- Mỗi tin: trích xuất → định vị → gộp trùng (kho trong bộ nhớ riêng) → xếp mức, với `ReleaseComponents` của ứng viên; ghi `ShadowResult`.
  Mô-đun `shadow.py` chỉ được nhập `extraction`, `geo`, `fusion`, `triage`, `learning.resolver`, `learning.models`; kiểm tĩnh danh sách nhập
  cấm `graph`, `service`, `comms`, `dispatch`, `ledger`, `api` ([[T:shadow_imports]]).
- Tạm dừng khi p95 của bản đang chạy trong 10 phút > `SHADOW_MAX_P95_RATIO` × p95 chuẩn; chạy lại sau 10 phút khi về dưới ngưỡng.
- Kết thúc: `DU` khi đủ ngày và tin, ghi báo cáo, chuyển bản sang `CHO_DUYET`; `CHUA_DU` sau `SHADOW_MAX_DAYS`.

## 4. Báo cáo bóng (`shadow-report.json` và trang trong màn chi tiết bản)

| Mục | Nội dung |
|---|---|
| Phạm vi | thời gian, số ngày chạy, số tin, số sự vụ, các khoảng tạm dừng |
| Khớp | tỷ lệ khớp mức (ứng viên với máy đang chạy; ứng viên với quyết định cuối của người), tỷ lệ khớp từng trường, kèm n và khoảng tin cậy bootstrap |
| P1 | danh sách sự vụ có quyết định cuối P1 mà ứng viên xếp thấp hơn: mã sự vụ, mức ứng viên, trường khác; không rỗng thì bản `BI_TU_CHOI` |
| Vận hành | p50, p95 thời gian xử lý của ứng viên; tỷ lệ rơi về quy tắc; tỷ lệ lỗi; ảnh hưởng tới p95 của bản đang chạy |

## 5. Thẻ mô hình (bước 8)

`model_card.py` điền khuôn thẻ của F28 với: mục đích (cố định: trích xuất thông tin từ tin kêu cứu; không quyết mức, không phân công), thành
phần và mã băm, giấy phép, tập huấn luyện (`dataset_sha256`, số nhãn theo nguồn, `legal_basis_ref`), số đo từ `pass5/`, `p1.json`,
`regression/` (mỗi số một tham chiếu `{path, sha256, role}`; `role` lấy từ `eval/cases/manifest.yaml` của F24), số đo theo nhóm từ báo cáo công
bằng gần nhất của bản đang chạy (ghi rõ là của bản đang chạy), ca hỏng đã biết (`loi-da-biet.yaml` và ca hạ của bước 6 trước đó), giới hạn.
Sau đó gọi `tools/transparency_pack.py check --model-card <tệp>`; khác 0 là `do` (AC-F37-29, AC-F37-30).
