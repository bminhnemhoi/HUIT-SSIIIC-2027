# Hợp đồng giao diện lập trình: văn bản tin trong chi tiết sự vụ (F06, GĐ1)

**Ngày**: 2026-12-10 | **Đối chiếu**: commit `f79e2cc` | **Endpoint**: `GET /api/incidents/{incident_id}`
(`backend/src/cuunan/api/main.py:166-171`, dựng bởi `backend/src/cuunan/service/views.py::incident_view` với
`detail=True`)

## Hiện trạng

`view["requests"]` (`backend/src/cuunan/service/views.py:50-67`) có `report_id`, `channel`, `received_at`, `sender_kind`,
`people_count`, `vulnerable`, `hazards`, `says_already_safe`, `missing_fields`, `extraction_confidence`, `source`,
`model_version`, `has_contact`. Không có văn bản tin, nên cán bộ trực không đối chiếu được máy hiểu gì với người dân viết gì.

## Thay đổi (chỉ thêm trường, không đổi trường cũ; T035)

Mỗi phần tử của `requests[]` thêm:

```json
{
  "text": "Nha toi o thon 2 xa Hoa Thinh, nuoc len toi mai, co ba ngoai 80t. Goi [SĐT]",
  "normalised": {
    "key_phrases": [
      {"start": 38, "end": 54, "surface": "nuoc len toi mai", "restored": "nước lên tới mái", "group": "nguy_hiem"},
      {"start": 59, "end": 72, "surface": "ba ngoai 80t", "restored": "bà ngoại 80 tuổi", "group": "nhom_de_ton_thuong"}
    ],
    "address_segments": [
      {"start": 8, "end": 30, "text": "thon 2 xa Hoa Thinh", "levels": {"thon": "2", "xa": "Hoa Thinh"}, "has_old_admin_word": false}
    ],
    "normaliser_version": "vi-norm-2026.12.11",
    "source": "rules"
  }
}
```

(Vị trí trong ví dụ chỉ minh họa; kiểm thử dùng vị trí tính thật.)

Quy tắc:

- `text` là `RawMessage.text` nguyên văn (đã che số, chưa che tên). Không bao giờ là bản chuẩn hóa.
- `normalised` tính bằng `cuunan.nlp.normalise` lúc dựng chi tiết; `source` luôn `rules` (nhãn nguồn, hiến pháp nguyên tắc
  VII).
- `start`, `end` trỏ vào chính `text` trả về: `text[start:end] == surface` (cụm từ khóa) và `== text` (đoạn địa chỉ).
  Bộ chuẩn hóa lỗi thì `normalised` là `null`; chi tiết sự vụ vẫn trả về và `text` vẫn có (ghi ngày 17/12/2026, T035).
- Danh sách sự vụ (`GET /api/incidents`, `detail=False`) và sự kiện SSE KHÔNG thêm `text` (giữ gọn, giảm lộ dữ liệu).
- Quyền xem: như chi tiết sự vụ hiện nay; khi F26 có phân quyền, chỉ `truc_xa`, `chi_huy` thấy `text`. API chỉ nghe
  `127.0.0.1` ở GĐ0.
- Không có trường số điện thoại; kiểm thử khẳng định chuỗi "0900000123" của tin mẫu không xuất hiện trong phản hồi (giữ
  `backend/tests/test_api.py::test_post_message_and_ticket`).

## Nhật ký

Payload bản ghi `EXTRACT` (`backend/src/cuunan/service/center.py:255-270`) thêm `"normaliser_version"`. Không thêm bản ghi,
không đổi cách tính băm.

## Kiểm thử

- `backend/tests/test_api.py::test_incident_detail_shows_original_and_normalised` (T030): `text` có mặt, khớp nguyên văn đã
  che; có ít nhất một `key_phrases` với `restored` có dấu; không có số thô.
- `backend/tests/test_center_flow.py::test_extract_ledger_records_normaliser_version` (T030).

## Phía giao diện

F12 vẽ `text` cạnh danh sách `restored` (tô sáng theo `start`, `end`). Kiểu TypeScript sinh lại bằng `pnpm gen:api`. F06 không
sửa `web/`.
