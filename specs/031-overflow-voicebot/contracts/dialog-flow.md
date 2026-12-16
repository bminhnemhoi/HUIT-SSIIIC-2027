# Hợp đồng: luồng hội thoại, phân loại sàng lọc, ba phần gửi vào cổng (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Máy trạng thái ở data-model.md mục 5. Mọi câu phát qua luật phát câu thoại trước (research.md R-09).

## 1. Câu đầu tiên (`GIOI_THIEU` + `SANG_LOC`)

Câu chữ cuối cùng do Vai A chốt; bốn ý bắt buộc theo thứ tự: trợ lý tự động của ban chỉ huy; cuộc gọi được ghi âm để phục vụ cứu
hộ; khẩn cấp có thể gọi 112; câu sàng lọc "Có ai đang gặp nguy hiểm tính mạng ngay lúc này không? Có thì bấm 1 hoặc nói 'có'.
Không thì bấm 2." Độ dài cả câu ≤ 20 giây `[Mục tiêu]`.

## 2. Phân loại câu trả lời sàng lọc (`voice/screening.py`)

```python
def classify(dtmf: str | None, segments: list[TranscriptSegment], silent: bool) -> tuple[ScreenResult, ScreenSource]: ...
```

| Thứ tự | Điều kiện | Kết quả |
|---|---|---|
| 1 | `dtmf == "1"` | `co`, `phim` |
| 2 | `dtmf == "2"` | `khong`, `phim` |
| 3 | `dtmf` là phím khác | `khong_ro`, `phim` |
| 4 | `silent` (không lời quá 6 giây `[Mục tiêu]`) | `khong_ro`, `im_lang` |
| 5 | Văn bản đã bỏ dấu có từ chỉ nguy hiểm (từ điển dấu hiệu của F06) | `co`, `tu_nguy_hiem` |
| 6 | Có từ "có": `co`, `da co`, `cuu`, `giup`, `co nguoi` | `co`, `loi` |
| 7 | Chỉ có từ "không": `khong`, `ko`, `hong`, `khum`, `khong co ai`, `khong co`; mọi đoạn có độ tin cậy ≥ 0,8 `[Mục tiêu]` | `khong`, `loi` |
| 8 | Còn lại | `khong_ro`, `loi` |

Bộ ca `backend/tests/test_voice_screening.py` dùng `data/voice/sim_calls.jsonl`; một ca nhãn `co` hoặc `khong_ro` ra `khong` là lỗi
an toàn (SC-001).

## 3. Thu thập và đọc lại

| Trường | Câu hỏi | Bộ đọc | Danh sách đọc lại |
|---|---|---|---|
| `location` | Thôn, xã nơi cần cứu | Bỏ dấu, khớp danh mục địa danh của địa bàn (F08); nhận khi khớp đúng một tên | Tên thôn, xã chuẩn |
| `people_count` | Có bao nhiêu người | Bộ đọc số nói của F20; 1–500 | Số và "người" |
| `vulnerable` | Có người già, trẻ nhỏ, người bệnh, phụ nữ có thai không | Từ khóa theo enum `Vulnerable` | Tên nhóm |
| `water_trend` | Nước đang lên, đứng hay rút | Từ khóa | "lên", "đứng", "rút" |
| `onsite_contact` | Số điện thoại của người đang ở đó | Chữ số, 10 số | Từng chữ số |

Mỗi câu hỏi tối đa hai lần. Đọc lại một lần cho mọi trường đã nhận, rồi hỏi "Đúng thì bấm 1, sai thì bấm 2". Bấm 2: bot hỏi "Trường nào
sai? Vị trí bấm 1, số người bấm 2, …", hỏi lại trường đó một lần, đọc lại trường đó; tối đa hai vòng sửa. Mỗi trường sửa sinh
`ConfirmedField(outcome="sua", before, after)`.

Tên địa danh không khớp: `ConfirmedField(outcome="khong_doc_lai")`, bot phát câu "Cán bộ sẽ gọi lại hỏi địa chỉ chính xác".

## 4. Ba phần gửi vào cổng (`voice/intake_link.py`)

| Phần | Khi gửi | Văn bản | Khóa idempotency | `process_rank` | Trích xuất |
|---|---|---|---|---|---|
| `sang_loc` | Ngay khi `screen_result ∈ {co, khong_ro}` hoặc từ chỉ nguy hiểm lúc thu thập | "[Cuộc gọi tổng đài] Câu sàng lọc tính mạng: có" (hoặc "không rõ"), nối lời người gọi đã che số | `(session_id, "sang_loc")` | `-1` | Chỉ bằng quy tắc |
| `thu_thap` | Khi xong đọc lại, hoặc khi cán bộ nhận, hoặc khi người gọi gác | Các trường đã nhận dạng câu chữ | `(session_id, "thu_thap")` | `0` | Thường |
| `phien_am` | Khi cuộc gọi kết thúc | Toàn bộ lời người gọi theo thứ tự lượt, đã che số | `(session_id, "phien_am")` | `0` | Thường |

Mỗi phần: kênh `hotline`, `source_ref = call:<session_id>`, đoạn âm thanh đính kèm là khóa của kho âm thanh. Ghi `call_message_link`.
Ở nhánh "không", phần `thu_thap` là phần đầu tiên và tạo sự vụ.

## 5. Điểm bổ sung sau trích xuất (`voice/hint.py`)

Đọc `call_message_link` của tin. Với phần `sang_loc`: thêm `nguy_hiem_tinh_mang` vào dấu hiệu. Với phần `thu_thap`: điền
`people_count`, `vulnerable`, `water_trend`, vị trí (độ phân giải thôn hoặc xã, nguồn `cuoc_goi_xac_nhan`), `contact_ref` của số tại
chỗ **chỉ khi** trường trích được đang trống. Không bao giờ xóa dấu hiệu hay hạ giá trị đã trích. Dựng lại `ExtractedRequest` qua
`model_validate`.

## 6. Kết thúc

- Nhánh "không", sau `XAC_NHAN`: đọc mã phiếu từng ký tự, nhắc 112, "Bấm 0 nếu muốn gặp cán bộ", chờ 4 giây; không bấm thì chào và
  gác. Biên nhận có mã phiếu đi qua F16 nếu có số người gọi.
- Nhánh nguy hiểm: không có bước chào. Sau 2 phút `[Mục tiêu]` chưa ai nhận: phát `TRAN_AN` mỗi 45 giây `[Mục tiêu]` và bàn trực nhận
  cảnh báo "P1 chưa có người nhận". Người gọi gác máy: mục trong danh sách cần gọi lại của F10, lý do `cuoc_goi_nguy_hiem_gac_may`, ghi
  `VOICE:CALLBACK_SCHEDULED`.
- Câu hỏi y tế (từ khóa: thuốc, sốt, chảy máu, sơ cứu, khó thở, …): phát `Y_TE`, coi như sàng lọc `co`. Câu hỏi khác ngoài kịch bản
  (không khớp câu trả lời mong đợi nào và có từ hỏi): phát `NGOAI_KICH_BAN`, rồi hỏi lại câu đang hỏi (tính là một lần hỏi).
