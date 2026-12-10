# Hợp đồng: danh mục mẫu đồng hành, duyệt, cấu hình xã, gói nội dung (F42)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/companion/catalog.py`, `guide.py`; dữ liệu
`data/reference/companion/templates.yaml`, `data/reference/companion/sources.md`

## 1. Tệp danh mục

Một khối YAML mỗi mẫu. Bộ nạp của F16 đọc tệp này cùng bộ mẫu của F16 và dựng `MessageTemplate` có khối `companion` (data-model.md mục 2.1).

```yaml
- id: DONG_HANH_LEN_MAI
  version: 1
  body_vi: "Mã {ticket}: Chỉ lên mái khi nước đã vào nhà và không còn chỗ cao hơn trong nhà. ..."
  sms: "Ma {ticket}: Chi len mai khi nuoc da vao nha va khong con cho cao hon trong nha. ... Khan cap goi 112."
  slots: [ticket]
  allowed_states: [RECEIVED, NORMALISED, NEED_INFO, CLUSTERED, UNCONFIRMED, CONFIRMED, TRIAGED, REVIEW, PROPOSED, ASSIGNED, EN_ROUTE, BLOCKED, ESCALATED, STALE]
  companion:
    kind: huong_dan
    topic: len_mai
    summary: "Khi nào nên lên mái nhà, chuẩn bị gì trước khi lên"
    match: ["len mai", "leo mai", "leo len mai", "tren mai", "nuoc toi mai"]
    hazards: [lu]
    source: "<tên tài liệu công khai>, mục <…>"
    selectable: true
    review_until: 2027-12-31
```

Câu chữ ở ví dụ chỉ minh họa dạng tệp; câu thật do người soạn viết từ nguồn và được duyệt ([[T:content_draft]]).

## 2. Validator (chạy khi nạp và trong CI)

| Mã lỗi | Điều kiện |
|---|---|
| `TEN_MAU` | `id` không bắt đầu bằng `DONG_HANH_` hay `NT_` |
| `THIEU_NGUON` | `kind` là `huong_dan` hay `y_te` mà `source` rỗng |
| `Y_TE_CHU_CAM` | `kind = y_te` và `body_vi` hay `sms` có chữ trong danh sách cấm của `medical.py` |
| `NT_KHE_LA` | `kind = trang_thai_nguoi_than` có khe ngoài `{gio, ma_ho_che}` |
| `MATCH_RONG` | `selectable = true` mà `match` rỗng |
| `MATCH_CO_DAU` | cụm trong `match` có ký tự ngoài ASCII in được hay chữ hoa |
| `MATCH_TRUNG` | một cụm `match` có trong hai mẫu `selectable` |
| `BIEN_THE` | `variant_of` trỏ tới mẫu không có hay khác `kind` |
| validator của F16 | khe, độ dài SMS, "112", `allowed_states` |

Lệnh `uv run cuunan-companion catalog check` in lỗi theo dòng và trả mã thoát khác 0 khi có lỗi. Kiểm thử:
`backend/tests/companion/test_catalog.py` ([[T:catalog_test]]).

## 3. Duyệt và thu hồi

- `POST /api/companion/templates/{id}/approve` (contracts/companion-api.md mục 4): ghi `TemplateApproval` cho `version` hiện tại với vai của
  người gọi (`duyet_noi_dung` hay `y_te`). Mẫu thành `da_duyet` khi có duyệt `duyet_noi_dung`, và thêm duyệt `y_te` với mẫu `y_te`. Người soạn
  (ghi trong lịch sử Git của tệp, khai báo ở `authored_by` khi nạp) không tự duyệt mẫu của mình.
- Đổi câu chữ: `version + 1`, mẫu về `nhap`, các duyệt cũ không áp cho bản mới.
- `POST /api/companion/templates/{id}/revoke` thân `{reason}`: `thu_hoi` ngay; trả danh sách `question_id` đã nhận mẫu đó trong 30 ngày để xã
  gửi đính chính qua đường của F16.
- Hạn duyệt: quá `review_until` thì mẫu không dùng được; màn danh mục báo trước 30 ngày.

## 4. Cấu hình xã

- `PUT /api/companion/communes/{code}/templates/{id}` thân `{enabled}`: chỉ mẫu đã duyệt; `chi_huy` của đúng xã.
- `PUT /api/companion/communes/{code}/config` thân `{health_station_phone?, still_threshold_min?, quiet_hours?}`; số trạm y tế kiểm định dạng số
  Việt Nam; ngưỡng trong 60–720 phút.
- Xã không sửa được câu chữ; không có điểm nào nhận `body_vi` từ xã.

## 5. Gói nội dung đồng hành

- `guide.build(commune_code)`: các mẫu `huong_dan` dùng được của xã (bản có dấu và không dấu), chuỗi dự phòng (contracts/offline-page.md mục 4)
  với số tiếp nhận SMS của xã; JSON chuẩn hóa (khóa sắp xếp, UTF-8); `sha256`.
- Phát hành: `POST /api/companion/communes/{code}/guide/publish` (vai `duyet_noi_dung`) dựng gói, so `sha256` với bản trước; khác thì tạo
  `version` mới và ghi `COMPANION:GUIDE_PUBLISHED`. Thu hồi một mẫu `huong_dan` tự phát hành lại gói của mọi xã có mẫu đó.
- `GET /api/companion/guide/{commune_code}` công khai, `ETag: "<sha256>"`, `Cache-Control: no-cache`; `If-None-Match` trùng thì 304.

## 6. Kiểm thử

- `backend/tests/companion/test_catalog.py` ([[T:catalog_test]]): mọi mã lỗi ở mục 2.
- `backend/tests/companion/test_approval.py` ([[T:approval_test]]): chưa duyệt, thiếu duyệt y tế, tự duyệt, đổi version, quá hạn, xã tắt.
- `backend/tests/companion/test_guide.py` ([[T:guide_test]]): gói đổi khi thu hồi, `ETag`, 304.
