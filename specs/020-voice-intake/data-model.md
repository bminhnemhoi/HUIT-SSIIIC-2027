# Mô hình dữ liệu (Phase 1): F20 — Đầu vào giọng nói tiếng Việt

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md)

Đánh dấu "(mới)" cho thứ chưa có ở commit f79e2cc. Mọi lớp mới kế thừa `Strict` (`backend/src/cuunan/domain/models.py:51`):
cấm trường lạ, kiểm kiểu chặt. Ví dụ đều là dữ liệu tổng hợp; số liên lạc chỉ dạng 0900000xxx.

## 1. GĐ0: không thêm hợp đồng

Bản ghi cuộc gọi đã phiên âm sẵn là `RawMessage.text` (1–4000 ký tự, `backend/src/cuunan/domain/models.py:60-77`). Dạng văn
bản ghi ở `contracts/transcript-format.md` mục 1. GĐ0 chỉ thêm một hàm thuần:

```python
# backend/src/cuunan/extraction/transcript.py (mới)
CALL_ANNOTATION_RE: re.Pattern[str]   # danh sách đóng, research.md R2
def strip_call_annotations(text: str) -> str: ...
"""Thay mỗi chú thích khớp danh sách đóng bằng một khoảng trắng; không đổi gì khác; tất định; không vào ra."""
```

Bất biến kiểm bằng kiểm thử: với mọi tin S1 không có chú thích trong danh sách, `strip_call_annotations(t) == t`.

## 2. GĐ1: hợp đồng mới

### 2.1 `TranscriptSegment` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `start_s` | `float` | ≥ 0 |
| `end_s` | `float` | > `start_s` |
| `text` | `str` | 0–2000 ký tự, đã NFC, đã che số điện thoại, luôn một dòng (chữ trong đoạn không tự mở được lượt lời mới); có thể rỗng nếu đoạn không rõ lời |
| `confidence` | `float` | 0..1 (research.md R4) |
| `speaker` | `Literal["nguoi_goi", "tong_dai_vien", "khong_ro"]` | tin nhắn thoại một người nói: `nguoi_goi` |
| `unclear` | `bool` | `True` khi đoạn bị lọc vì không rõ lời (research.md R5) |

### 2.2 `Transcript` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `msg_id` | `str` | trùng `RawMessage.msg_id` |
| `audio_ref` | `str \| None` | khớp `^pii://audio/[0-9a-f]{16}$`; `None` với bản ghi văn bản của kịch bản |
| `audio_sha256` | `str \| None` | 64 ký tự hex; cùng có hoặc cùng trống với `audio_ref`, và 16 ký tự đầu phải khớp khóa đó |
| `duration_s` | `float \| None` | > 0 và ≤ 120 giây (`ASR_MAX_SECONDS`, [Mục tiêu]). `None` hoặc dài hơn chỉ khi `placeholder`: tệp không đọc được, tin thoại quá dài |
| `segments` | `list[TranscriptSegment]` | theo thứ tự `start_s`, không chồng nhau, `end_s` cuối ≤ `duration_s` + 0,5 |
| `engine` | `str` | ví dụ `faster-whisper` hoặc `fake` |
| `model_version` | `str` | tên và mã băm ngắn của trọng số |
| `params_version` | `str` | băm của bộ tham số giải mã |
| `source` | `ResultSource` | chỉ `live` hoặc `cached` (validator chặn `rules`) |
| `synthetic` | `bool` | lấy từ cấu hình triển khai, không từ người gửi; `True` cho mọi âm thanh ở GĐ1 |
| `placeholder` | `bool` | `True` khi không nhận dạng được (AC-F20-10); khi đó `segments` có thể rỗng |

Thuộc tính suy ra: `text` (nối các đoạn không `unclear`, mỗi lượt một dòng, có tiền tố "NG:" hoặc "TĐV:" khi biết người nói),
`min_confidence` (thấp nhất trong các đoạn không `unclear`). Validator ngữ nghĩa: `placeholder` thì `text` là văn bản giữ chỗ;
không `placeholder` thì có ít nhất một đoạn không `unclear`.

Bản phiên âm không sửa được sau khi lập (AC-F20-16), nên tên các trường đang có cờ không nằm trong nó: danh sách đó tính từ
`MemoryStore.reread_flags` lúc trả cho bàn trực.

### 2.3 `RereadFlag` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `field` | `Literal["people_count", "location", "age", "hazard", "vulnerable"]` | |
| `reason` | `Literal["low_confidence", "self_correction", "noise_adjacent", "conflicting_values"]` | |
| `heard` | `list[str]` | 1–5 giá trị nghe được theo thứ tự, ví dụ `["5", "6"]` |
| `chosen` | `str \| None` | giá trị phiếu đang dùng |
| `status` | `Literal["open", "confirmed", "corrected"]` | đổi chỉ qua thao tác sửa trường của F13 |
| `segment_index` | `list[int]` | chỉ số đoạn liên quan |

Luật gắn cờ (`backend/src/cuunan/extraction/reread.py`, mới): (1) từ tạo nên trường có độ tin cậy < `asr_reread_below`; (2)
có mẫu tự sửa ("à không", "à nhầm", "không phải … mà là") trong cùng lượt; (3) dấu nhiễu hoặc đoạn `unclear` nằm sát trước
hoặc sau giá trị trong 3 từ; (4) hai giá trị khác nhau cho cùng trường trong lời người gọi. Cờ không bao giờ được đọc bởi
`backend/src/cuunan/triage/scoring.py`.

Chi tiết đã chốt khi viết mã (24/12): mỗi trường tối đa một cờ, lấy lý do theo thứ tự (2), (4), (3), (1). Luật (4) chỉ xét số
người của cả hộ: "hai người kia", "hai người già" là một phần của hộ, còn hai tuổi hay hai địa danh khác nhau thường là hai
người, hai chỗ khác nhau. Lượt trả lời câu hỏi "ở đâu" mà có nhiễu thì vị trí luôn có cờ, `heard` là các mảnh nghe được.
`chosen` của số người là số phiếu đang dùng; bộ quy tắc lấy số lớn nhất, nên khi người gọi tự sửa xuống, phiếu giữ số lớn cho
tới khi người trực sửa. `chosen` của tuổi luôn trống vì phiếu chỉ giữ nhóm. Tin gõ chữ không được gắn cờ.

## 3. Thay đổi ở hợp đồng và kho đã có (GĐ1)

| Chỗ | Thay đổi |
|---|---|
| `RawMessage.attachments` | phần tử âm thanh là khóa `pii://audio/<16 hex>`; validator mới chặn đường dẫn `http`, `file` và dữ liệu nhúng |
| `RawMessage.text` | bản phiên âm đã qua `spoken_numbers` rồi `redact_phones`, hoặc văn bản giữ chỗ |
| `ExtractedRequest.extraction_confidence` | ở `step_extract`, nếu tin có `Transcript`: `min(độ chắc cũ, độ tin cậy nhỏ nhất của các đoạn chứa trường quan trọng)`; dựng lại qua `model_validate` |
| `MemoryStore` | thêm `transcripts: dict[str, Transcript]` và `reread_flags: dict[str, list[RereadFlag]]` theo `msg_id` (`backend/src/cuunan/store/memory.py`). Cờ để riêng vì bản ghi cuộc gọi dạng văn bản (S1) cũng có cờ mà không có `Transcript` |
| `AudioVault` (mới) | `put(audio: bytes, mime: str, purge_after: datetime) -> str`, `get(ref) -> bytes`, `purge(ref) -> bool`; bản demo giữ trong bộ nhớ |
| `infra/db/schema.sql` | bảng `pii.audio(audio_ref text PRIMARY KEY CHECK (audio_ref LIKE 'pii://audio/%'), sha256 char(64) NOT NULL, mime text NOT NULL, duration_s real NOT NULL, audio_enc bytea, created_at timestamptz NOT NULL DEFAULT now(), purge_after timestamptz NOT NULL, purged_at timestamptz)`; cột `report.transcript jsonb` |
| `Settings` | `asr_engine: Literal["none", "faster_whisper"] = "none"` (bộ giả chỉ có trong kiểm thử, `backend/tests/asr_tools.py`: hệ thống chạy thật không được bật thứ tự nghĩ ra lời người gọi), `asr_model_dir: Path \| None`, `asr_compute_type = "int8"`, `asr_cache_path` (trống: `<state_dir>/asr_cache.json` khi kho bền, không ghi ra đĩa khi kho trong bộ nhớ), `asr_reread_below = 0.6` [Mục tiêu], `asr_max_seconds = 120` [Mục tiêu], `asr_max_bytes = 10_000_000` [Mục tiêu], `asr_timeout_s = 300` [Mục tiêu] |

## 4. Bản ghi nhật ký

| Hành động | Khi nào | Payload (không có âm thanh, không có văn bản) |
|---|---|---|
| `MSG:RECEIVED` | như hiện nay | thêm `has_audio: bool` |
| `TRANSCRIBE` (mới) | mỗi lần phiên âm, đúng một bản | `msg_id`, `audio_sha256_16`, `duration_s`, `segments`, `unclear_segments`, `min_confidence`, `mean_confidence`, `engine`, `model_version`, `params_version`, `source`, `placeholder`, `reason` (chỉ khi chưa nghe được: `chua_bat_nhan_dang`, `khong_nghe_ra`, `tin_thoai_qua_lon`) |
| `EXTRACT` | như hiện nay | thêm `capped_by_transcript: bool` khi độ chắc bị chặn, `reread_fields` (tên trường) khi có cờ mở: cờ chỉ biết sau khi trích xuất, nên không nằm ở `TRANSCRIBE` |
| `AUDIO_PURGED` (mới) | mỗi lần `quan_tri` xóa | `msg_id`, `audio_sha256_16` (danh sách, một mã mỗi tin thoại), `reason`, `note` (đã che số), `role`; người ở `actor_id` |
| `EDIT_FIELDS` | do F13 ghi khi gỡ cờ | F13 sở hữu; F20 chỉ đọc để đổi `RereadFlag.status` |

## 5. Bảng khai tập ghi âm (GĐ1)

Một dòng mỗi đoạn trong `eval/asr/manifest.yaml` (mới); chi tiết ở `contracts/asr-eval-set.md`:
`clip_id`, `speaker_code` (mã ẩn danh), `accent` (`bac`, `trung`, `nam`), `noise` (`sach`, `mua`, `gio`, `may_no`),
`snr_db`, `split` (`chon`, `kiem`), `sha256`, `duration_s`, `script_id`, `reference` (bản chép chuẩn), `critical` (danh
sách trường quan trọng và giá trị), `consent_ref` (mã bản ghi đồng ý, ẩn danh).

## 6. Chuyển trạng thái

Không có chuyển trạng thái mới. `ingest_audio` gọi `accept`: tin được lưu với nhãn "[Tin thoại]" và có mã phiếu trước khi
phiên âm. Bước trích xuất của đồ thị tiếp nhận gọi `VoiceService.transcribe` trước khi đọc văn bản, nên tin thoại của kênh
(Telegram, Zalo, tổng đài), tin tải lên, lần chạy lại từ "Cần người xem" và lần xử lý nốt sau khi khởi động lại đi cùng một
đường. Tin `placeholder` đi theo đường "Cần người xem" của F03 với các lý do riêng của tin thoại.

Chi tiết đã chốt khi viết mã (24/12):

- Tin thoại xếp ở làn riêng của hàng chờ (`IntakeQueue.voice`) và tiến trình nền có hai vòng, nên một tin phiên âm lâu không
  giữ tin chữ phía sau.
- Bản phiên âm được đọc hết, không cắt ở 2.000 ký tự như tin chữ (`intake_extract_max_chars`): hai phút nói dài hơn mức đó và
  câu nguy hiểm có thể nằm ở cuối.
- Tin thoại không giữ được âm thanh (tệp hỏng, quá trần, kênh không tải được) vào "Cần người xem" với lý do
  `khong_co_am_thanh`: không có gì để nghe nên cần gọi lại người gửi.
- Lệnh đặt lại demo xóa hẳn tin thoại và bộ đệm phiên âm, không cất vào kho lưu trữ. Bộ đệm làm nóng cho buổi trình diễn thì đặt
  ở `asr_cache_path` riêng.
- Tin có nhiều tin thoại: chỉ tin đầu được phiên âm, cả tin vào "Cần người xem" để người nghe phần còn lại.
- Số điện thoại đọc chậm bị bộ nhận dạng cắt thành nhiều đoạn thì các đoạn đó được ghép lại rồi mới che.
- Bản phiên âm không đánh dấu tổng hợp (FR-017): không gửi mô hình đám mây ở bước trích xuất và bước phân xử cặp tin; có mô
  hình cục bộ thì dùng, không thì dùng bộ quy tắc.
- Độ chắc bị chặn dưới 0,5 đưa ca thường sang "chờ người duyệt" như mọi phiếu nghèo thông tin; luật tính mạng không đọc độ
  chắc nên P1 giữ nguyên.
