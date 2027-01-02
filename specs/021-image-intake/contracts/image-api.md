# Hợp đồng giao diện lập trình: nhận ảnh, xem ảnh, cờ ảnh (F21)

**Ngày**: 2026-12-10 | **Tệp**: `backend/src/cuunan/api/main.py`, `backend/src/cuunan/api/schemas.py`, `backend/src/cuunan/service/views.py`, `backend/src/cuunan/service/images.py` (mới)

Mọi điểm cuối của bàn trực trong tệp này cần tiêu đề danh tính và vai trò (`backend/src/cuunan/api/deps.py`). F21 tự
kiểm vai `truc_xa` hoặc `chi_huy` cho tới khi F26 thay bằng đăng nhập và phân quyền:

- thiếu tiêu đề: 401;
- vai khác: 403 "vai này không được xem ảnh".

Mọi tin, ảnh và số liên lạc trong ví dụ là dữ liệu tổng hợp.

## `POST /api/messages` (đã có, GĐ1 thêm `images`)

```json
{
  "text": "cuu voi nha e o thon 2 Hoa Thinh, Tay Hoa nuoc toi mai roi, 2 me con dang tren mai, e gui hinh",
  "channel": "web",
  "sender_kind": "nan_nhan",
  "phone": "0900000123",
  "images": [
    { "mime": "image/jpeg", "data_b64": "/9j/4AAQSkZJRgABAQ..." }
  ]
}
```

- `images` tùy chọn, mặc định rỗng. Nhận tối đa 10 phần tử; 3 phần tử đầu `[Mục tiêu]` được mô tả.
- `text` rỗng mà có ảnh thì cổng ghi "[Tin chỉ có ảnh]" làm văn bản (`RawMessage.text` cần ít nhất 1 ký tự).
- Base64 sai hoặc ảnh hỏng không làm hỏng yêu cầu: tin vẫn được tiếp nhận, ảnh có cờ `dinh_dang_khong_doc_duoc`.
- Thân yêu cầu > 40 MB `[Mục tiêu]` thì trả 413, và không tạo tin. Trần tính trên số byte thật nhận được (thân gửi
  từng khúc không báo trước độ dài cũng vậy) và áp cho mọi điểm vào, trừ tin thoại có trần riêng. Đây là giới hạn chống lạm dụng; form web chặn trước ở
  phía người dùng, và nếu vẫn nhận 413 thì tự gửi lại phần chữ không kèm ảnh, kèm câu "Ảnh quá lớn, tin của bạn đã được
  gửi không kèm ảnh" (FR-001). Bot của F05 làm tương tự.
- **Phản hồi** (`MessageOut`, đã có) thêm `image_ids: list[str]`. Mã phiếu, trạng thái và mức trả về ngay, không chờ mô
  tả ảnh.
- **Hậu điều kiện**:
  - mỗi ảnh có đúng một `ImageAttachment` và đúng một bản ghi `IMAGE:RECEIVED`; tệp trùng sha256 dùng lại bản ghi cũ;
  - `RawMessage.attachments` = danh sách `image_id`;
  - mức và trạng thái của sự vụ giống hệt khi gửi cùng tin không có ảnh (AC-F21-04);
  - mỗi ảnh đọc được trong 3 ảnh đầu được xếp vào hàng việc nền sau khi `store.lock` đã nhả.

## `GET /api/incidents/{incident_id}` (đã có, GĐ1 thêm `images`)

Thêm vào chi tiết (từ `incident_view(detail=True)`):

```json
{
  "images": [
    {
      "image_id": "img_7k2m",
      "msg_id": "msg_91fa",
      "media_url": "/api/media/img_7k2m",
      "status": "da_mo_ta",
      "captured_at": null,
      "captured_at_vi": "không rõ thời điểm chụp",
      "geo_hint_vi": null,
      "observation": {
        "water_level": "ngap_toi_mai",
        "people_visible": 2,
        "on_roof": "co",
        "boat_visible": "khong",
        "structural_damage": "khong_ro",
        "repost_signs": [],
        "scene_vi": "Nhà một tầng ngập tới mái, hai người ngồi trên mái tôn.",
        "source": "live",
        "model_version": "gemma4:e4b",
        "disclaimer_vi": "Mô tả do máy tạo, có thể sai"
      },
      "flags": []
    }
  ]
}
```

- `status` thuộc `cho_mo_ta`, `da_mo_ta`, `chua_mo_ta_duoc`, `khong_mo_ta` (ảnh thứ tư trở đi, hoặc vượt cỡ).
- `geo_hint_vi` là "vị trí ghi trong ảnh — gợi ý, cần hỏi lại" khi `geo_ref` có giá trị; không trả tọa độ.
- `images` chỉ có trong chi tiết. Danh sách `GET /api/incidents` chỉ thêm `image_count` và `open_image_flags`.
- `GET /api/tickets/{code}` (trang tra cứu của người dân) không có trường ảnh nào (AC-F21-14).
- Trường `evidence[]` có thêm mục loại `anh` theo data-model.md mục 6.

## `GET /api/media/{image_id}` (mới)

- Vai: `truc_xa`, `chi_huy`.
- Trả byte ảnh đã xóa EXIF với `Content-Type` theo `mime`, `Cache-Control: no-store`.
- `image_id` không có: 404. Ảnh `khac` hoặc hỏng: 415 kèm `reason_vi`.
- Không có điểm cuối nào trả ảnh gốc chưa xóa EXIF; bản gốc không được lưu.

## `GET /api/image-flags` (mới)

- Vai: `truc_xa`, `chi_huy`. Tham số `status` (mặc định `mo`), `incident_id` (tùy chọn).
- Trả danh sách `ImageFlag` theo thứ tự ở data-model.md mục 5: `dau_hieu_tinh_mang_trong_anh` đứng đầu.
- Đây là hàng "Cần người xem" tạm cho ảnh. Khi F03 có hàng "Cần người xem" chung, các cờ này được đẩy vào hàng đó với
  cùng thứ tự, và điểm cuối này giữ làm bộ lọc.

## `POST /api/image-flags/{flag_id}/review` (mới)

```json
{ "conclusion": "anh_cu_hoac_noi_khac", "note": "Ảnh trùng bài đăng năm 2023, đã gọi lại số 0900000123" }
```

- Vai: `truc_xa`, `chi_huy`. Vai khác: 403; thiếu tiêu đề: 401.
- Cờ đã `da_ket_luan`: 409 "cờ đã có kết luận". Muốn sửa kết luận thì tạo cờ mới ở GĐ2+.
- `note` được che số điện thoại trước khi lưu. Ví dụ trên lưu thành "… đã gọi lại số [SĐT]".
- **Hậu điều kiện**:
  - cờ chuyển sang `da_ket_luan`, có `reviewed_by`, `reviewed_role`;
  - đúng một bản ghi `IMAGE:FLAG_REVIEWED`;
  - `triage`, `state`, `credibility`, `independent_sources` của sự vụ không đổi (AC-F21-15);
  - không gọi `review()`, `set_priority()`, `transition()`.
- Phản hồi: `ImageFlag` sau khi cập nhật, kèm câu "Muốn đổi mức hay bác bỏ, dùng thao tác duyệt của sự vụ."

## Sự kiện SSE `GET /api/events` (đã có, GĐ1 thêm loại)

| `kind` | Khi | `data` |
|---|---|---|
| `image` | ảnh được mô tả, hoặc vào "chưa mô tả được" | `incident_id`, `image_id`, `status` |
| `image_flag` | cờ được tạo hoặc có kết luận | `incident_id`, `flag_id`, `kind`, `status` |

`data` không chứa quan sát hay lý do; bàn trực tải lại chi tiết sự vụ.

## Luật chính sách (POL-003 mở rộng)

`ProposedAction` với `action = GOI_LLM_DAM_MAY` mà `payload` có khóa `images` hoặc `image_ids` (danh sách khác rỗng),
hoặc có giá trị chuỗi bắt đầu bằng `data:image/`, thì nhận `CHAN` với `reason_vi` "Không gửi ảnh tới mô hình đám mây
(ảnh chứa dữ liệu cá nhân không che được)". Cổng chính sách đã ghi bản ghi `POLICY:CHAN` khi có nhật ký gắn vào (`backend/src/cuunan/policy/engine.py:68-75`); F21 truyền nhật ký của `CommandCenter` cho cổng chính sách dùng trong luồng ảnh. Cần tăng
`POLICY_VERSION` (`backend/src/cuunan/policy/engine.py:35`).
