# Hợp đồng: định dạng kịch bản diễn tập, kịch bản trích xuất, lỗi cài và biến thể (F35)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/drills/build.py`, `faults.py`, `variants.py`, `timeline.py`

## 1. Thư mục của một biến thể

Một biến thể là một thư mục kịch bản của F04 (`scenario.json`, `messages.jsonl`, `labels.jsonl`, `datasheet.md`) cộng bốn tệp:

```text
data/scenarios/D1-lu-mien-trung-A/
  scenario.json            của F04; "synthetic": true; scenario_id kết thúc bằng -A hoặc -B
  messages.jsonl           của F04; số điện thoại chỉ dạng 0900000xxx
  labels.jsonl             của F04 GĐ1: mức, mã cụm, mã hộ
  datasheet.md             của F04; thêm mục "Mẫu và biến thể"
  drill.json               DrillScenarioManifest (data-model.md mục 2.3)
  injects.jsonl            DrillInject, source = timeline
  callbacks.jsonl          CallbackScriptEntry
  extraction_script.jsonl  ExtractionScriptEntry, dựng bằng cuunan-drill build
```

`python data/tools/check_scenario.py <thư mục>` (của F04) phải đạt; `cuunan-drill check-scenario <thư mục>` kiểm thêm: mọi tệp trong
`drill.json.files` có và khớp băm; mọi `source_ref` trong `callbacks.jsonl` và `extraction_script.jsonl` có trong `messages.jsonl`; mỗi tin
có đúng một dòng trong `extraction_script.jsonl`; `t_offset_s` của sự kiện tiêm trong `[0, duration_s]`; `team_id` có trong lớp `teams`
của bản sao số; `scenario_id` không bắt đầu bằng `S2-`.

## 2. `drill.json`

```json
{
  "template_id": "D1-lu-mien-trung",
  "variant": "A",
  "variant_seed": 3501,
  "twin_id": "22276",
  "twin_version": "2026.12.1",
  "module": "lu-mien-trung",
  "structure": {
    "messages": 60,
    "gold_priority": {"P1": 14, "P2": 22, "P3": 24},
    "same_household_pairs": 9,
    "messages_per_hour": [6, 9, 12, 11, 8, 6, 5, 3]
  },
  "files": {
    "injects.jsonl": "<sha256>",
    "callbacks.jsonl": "<sha256>",
    "extraction_script.jsonl": "<sha256>"
  }
}
```

Các con số trên là ví dụ định dạng, không phải số đo.

## 3. Dòng thời gian gộp

`timeline.merge(scenario, injects)` trả danh sách phần tử `TimelineItem` (`kind` ∈ {`message`, `inject`}, `t_offset_s`, `ref`) sắp theo
`(t_offset_s, 0 nếu message còn 1 nếu inject, ref)`. Trình phát của F04 gọi `item.apply(center, at)` cho từng phần tử. Áp dụng của từng
`kind` sự kiện tiêm ở research.md R-04; mọi áp dụng dùng tác nhân `drill-script`, hoặc bí danh người huấn luyện với tiêm tay. Lỗi khi áp
dụng một phần tử được ghi vào trạng thái phát (như F04 FR-006) và không dừng buổi.

## 4. `cuunan-drill build`

```text
cuunan-drill build <thư mục biến thể> [--extractor rules|local] [--fault-plan <tệp>] [--check-effects]
```

1. Với mỗi tin, chạy bộ trích xuất đã chọn (mặc định `rules`), ghi `ExtractionScriptEntry` với `built_with`. Với các cặp tin mà bước gộp
   của F09 sẽ hỏi mô hình, ghi phán đoán cùng hộ (khi F09 GĐ1 có; chưa có thì `pair_verdicts` rỗng).
2. Ghi `extraction_script.jsonl`, cập nhật băm trong `drill.json`.
3. Với `--fault-plan`: kiểm từng `SeededFault` (data-model.md mục 2.7), rồi với `--check-effects` chạy toàn bộ luồng tiếp nhận (quy tắc, sàn
   P1, điểm, gộp) trên một `CommandCenter` trong bộ nhớ hai lần, có và không có từng lỗi, và ghi `expected_effect`. In bảng
   `fault_id, kind, source_ref, expected_effect`. Lỗi `khong_doi_ket_qua` in cảnh báo.

Kịch bản trích xuất trong thư mục biến thể không chứa lỗi; lỗi chỉ áp lúc buổi bắt đầu, từ `FaultPlan` của buổi (`faults.apply(script,
plan)` trả một bản sao, không ghi ra đĩa).

## 5. Áp lỗi

| `kind` | `field` cho phép | Áp thế nào |
|---|---|---|
| `bo_co_de_ton_thuong` | `vulnerable` | Bỏ `true_value` khỏi danh sách |
| `bo_dau_hieu_nguy_hiem` | `hazards`, `water_trend` | Bỏ một giá trị khỏi `hazards`, hoặc đặt `water_trend` thành `seeded_value` |
| `sai_so_nguoi` | `people_count` | Đặt `seeded_value` (số nguyên ≥ 1) |
| `sai_dia_chi` | `location_text`, `village` | Đặt thôn hoặc địa chỉ của thôn bên cạnh trong bản sao số; bước định vị (F08) chạy trên giá trị đó |
| `phan_doan_cung_ho_sai` | `pair_verdicts` | Đặt phán đoán `CO` cho cặp (`source_ref`, `other_source_ref`), trích dẫn là đoạn nguyên văn của từng tin |

Validator từ chối mọi `field` khác, đặc biệt `priority`, `category`, `triage`, `plan`, `assignment`. Kiểm thử T040 liệt kê từng trường bị
cấm.

## 6. Mã cam kết

```text
fault_commitment = SHA-256( canonical_json(plan.faults) || bytes.fromhex(plan.salt) )
```

`canonical_json` là dạng chuẩn hóa của F02 (khóa sắp xếp, không khoảng trắng, UTF-8). Danh sách rỗng vẫn có cam kết. Công bố gửi lại
`faults` và `salt`; hệ thống tính lại và so với `DrillSession.fault_commitment` lưu lúc bắt đầu (và với payload của `DRILL:STARTED` trong
nhật ký đã kiểm chuỗi).

## 7. Biến thể và bộ kiểm tương đương

```text
cuunan-drill variant <thư mục mẫu> --variant B --seed 3502 --out data/scenarios/D1-lu-mien-trung-B
cuunan-drill check-pair <thư mục A> <thư mục B>
```

`template.json` khai cấu trúc cố định (mỗi tin: giờ lệch gốc, nhãn mức, mã hộ, khung nội dung có ô) và danh sách ô. `variant` điền ô tất
định theo hạt giống từ `phrases.jsonl` và danh sách thôn của bản sao số, dịch giờ lệch trong ±10 phút, giữ nhãn và mã hộ. `check-pair` đạt
khi mọi điều kiện dưới đây đúng; mỗi điều kiện sai là một dòng `failures`:

| Điều kiện | So |
|---|---|
| `messages` | bằng nhau |
| `gold_priority` | bằng nhau từng mức |
| `same_household_pairs` | bằng nhau |
| `messages_per_hour` | lệch từng giờ ≤ 1 |
| `twin_id`, `twin_version` | bằng nhau |
| Lỗi cài theo loại (khi so hai buổi) | cùng số lỗi mỗi `kind` |
| Văn bản tin | không có tin nào giống hệt giữa A và B (chống nhớ đáp án) |

## 8. Bộ soạn sẵn lỗi cài

`data/drills/fault-presets/<template_id>-<n>loi-<A|B>.json` = `{template_id, variant, faults}`. API không phục vụ thư mục này; người huấn
luyện chọn theo mã khi tạo buổi, hoặc gửi danh sách riêng.
