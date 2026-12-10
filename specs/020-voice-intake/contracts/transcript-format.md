# Hợp đồng: dạng bản ghi cuộc gọi và bản phiên âm (F20)

**Ngày**: 2026-12-10 | **Áp dụng**: GĐ0 (mục 1, 2), GĐ1 (mục 3)

## 1. Bản ghi cuộc gọi tổng hợp đã phiên âm sẵn (GĐ0, đang dùng ở S1)

Một tin `channel: hotline_transcript` trong `data/scenarios/S1-dong-dak-lak-2025-11/messages.jsonl`. Bộ kiểm kịch bản
`data/tools/check_scenario.py` bắt buộc tag `ban_ghi_tong_dai` và chữ "TỔNG HỢP". Dạng văn bản:

```text
[Bản ghi cuộc gọi – chuyển giọng nói thành văn bản – DỮ LIỆU TỔNG HỢP]
TĐV: <lời tổng đài viên>
NG: <lời người gọi>
NG (giọng người lớn tuổi): <lời người gọi, có mô tả người nói>
[<chú thích của tổng đài, ví dụ: Cuộc gọi bị ngắt sau 37 giây>]
```

- Dòng đầu bắt buộc và không bao giờ bị xóa khỏi văn bản lưu (AC-F20-04).
- "TĐV" là tổng đài viên, "NG" là người gọi.
- Số liên lạc chỉ dạng 0900000xxx; cổng tiếp nhận che thành "[SĐT]" trước khi lưu.

## 2. Danh sách đóng chú thích bị bỏ khi so khớp quy tắc (GĐ0)

| Loại | Dạng | Ví dụ trong S1 |
|---|---|---|
| Dòng đầu | `[Bản ghi cuộc gọi …]` | mọi bản ghi |
| Cuộc gọi bị ngắt | `[Cuộc gọi bị ngắt …]` | S1-0019, S1-0022 |
| Cuộc gọi kết thúc | `[Cuộc gọi kết thúc …]` | S1-0030 |
| Dấu nhiễu | `(ngắt quãng)`, `(tiếng ồn)`, `(nhiễu)`, `(mất tín hiệu)`, `(tín hiệu chập chờn)` | S1-0008, S1-0019, S1-0022, S1-0026 |

Không thuộc danh sách, giữ nguyên khi so khớp: `[Cuộc gọi kéo dài …; gọi lại không liên lạc được]` (S1-0026, mang thông tin
mất liên lạc), `[Tổng đài viên giữ máy …]` (S1-0043), `[Cuộc gọi tiếp tục …]` (S1-0061), `(giọng người lớn tuổi)`, mọi lời
"TĐV:" và "NG:". Thêm một mục vào danh sách cần kiểm thử chứng minh không tin nào khác của S1 đổi kết quả trích xuất
(AC-F20-06).

## 3. `Transcript` dạng JSON (GĐ1)

Trả trong `requests[].transcript` của `GET /api/incidents/{incident_id}` (xem `voice-intake-api.md`). Ví dụ tổng hợp:

```json
{
  "audio_available": true,
  "duration_s": 27.4,
  "engine": "faster-whisper",
  "model_version": "phowhisper-medium-ct2-int8@3f2a9c1",
  "source": "live",
  "synthetic": true,
  "placeholder": false,
  "segments": [
    {"start_s": 0.0, "end_s": 6.2, "speaker": "nguoi_goi", "confidence": 0.91, "unclear": false,
     "text": "Alo cứu với, nhà tui ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa"},
    {"start_s": 6.2, "end_s": 11.8, "speaker": "nguoi_goi", "confidence": 0.47, "unclear": false,
     "text": "nhà có năm à không sáu người, bà già tám mươi tuổi"},
    {"start_s": 11.8, "end_s": 14.0, "speaker": "khong_ro", "confidence": 0.0, "unclear": true, "text": ""}
  ],
  "reread_fields": ["people_count"]
}
```

Chi tiết cờ nằm ở `requests[].reread` (cùng cấp với `transcript`), có cả với bản ghi cuộc gọi dạng văn bản không có âm thanh:

```json
[{"field": "people_count", "reason": "self_correction", "heard": ["5", "6"], "chosen": "6",
  "status": "open", "segment_index": [1]}]
```

Không có khóa âm thanh, mã băm hay số liên lạc trong JSON trả về bàn trực; trình nghe gọi đường riêng có kiểm vai.
