# Hợp đồng đầu ra mô hình đọc ảnh: `VisionFields` (F21)

**Ngày**: 2026-12-10 | **Tệp**: `backend/src/cuunan/extraction/vision.py` (mới), `backend/src/cuunan/extraction/image_models.py` (mới)

## Giao diện

```python
class VisionClient(Protocol):
    provider: str            # chỉ "ollama" hoặc "fake"; không có client đám mây cho ảnh
    def model_name(self) -> str: ...
    def describe(self, image_bytes: bytes, mime: str) -> VisionFields: ...   # ném VisionError khi hỏng

def describe_image(
    att: ImageAttachment, data: bytes, client: VisionClient | None, cache: JsonCache, settings: Settings
) -> tuple[ImageObservation | None, str | None, int]:
    """Trả (quan sát, lý do lỗi, số lần thử). Quan sát rỗng thì lý do có giá trị."""
```

- `client` rỗng (mô hình không có) thì trả `(None, "không có mô hình đọc ảnh trên máy", 0)`.
- **Tiền điều kiện**: `att.exif_stripped` đúng; `att.mime` khác `khac`; `att.size_bytes` ≤ giới hạn.
- **Hậu điều kiện**:
  - mọi quan sát trả về đã qua validator cấu trúc và validator ngữ nghĩa ở data-model.md mục 3;
  - không có giá trị mặc định nào được điền thay cho trường thiếu;
  - không có lệnh mạng nào tới địa chỉ khác `settings.ollama_url`;
  - validator của `Settings` từ chối `vision_url` (mặc định bằng `ollama_url`) có tên máy ngoài danh sách máy cục bộ:
    `localhost`, `127.0.0.1`, `::1`, `host.docker.internal`, `ollama` (dịch vụ trong `infra/docker-compose.yml`), cộng
    các tên khai thêm ở `CUUNAN_LOCAL_HOSTS`.

## Gọi mô hình

`OllamaVisionClient.describe` gửi `POST {ollama_url}/api/chat`:

```json
{
  "model": "gemma4:e4b",
  "messages": [
    { "role": "system", "content": "<VISION_SYSTEM_PROMPT>" },
    { "role": "user", "content": "Mô tả ảnh theo lược đồ.", "images": ["<base64 của ảnh đã xóa EXIF, cạnh dài ≤ 1024 px>"] }
  ],
  "format": "<VisionFields.model_json_schema()>",
  "stream": false,
  "think": false,
  "options": { "temperature": 0 }
}
```

- Ảnh được thu nhỏ để cạnh dài ≤ 1024 px `[Mục tiêu]` trước khi gửi, để giảm thời gian và bộ nhớ. Ảnh lưu trong kho
  giữ cỡ gốc.
- Thời gian chờ là `settings.vision_timeout_s` (60 giây `[Mục tiêu]`). Quá thời gian thì coi là một lần hỏng.
- `VISION_SYSTEM_PROMPT` (tiếng Việt) yêu cầu:
  - chỉ tả cái nhìn thấy;
  - không đoán địa điểm;
  - không đọc to biển số hay số điện thoại;
  - trường không nhìn rõ thì ghi `khong_ro`;
  - đếm người chỉ khi thấy rõ;
  - ghi dấu hiệu chụp màn hình, chữ chèn.
  Câu lệnh có `VISION_PROMPT_VERSION`; đổi câu lệnh thì tăng phiên bản.

## Thử lại và "Cần người xem"

| Lần | Điều kiện | Hành động |
|---|---|---|
| 1 | gọi mô hình | hợp lệ thì ghi quan sát `live` |
| 2, 3 | lần trước ném `VisionError` (mạng nội bộ, quá giờ, JSON sai, validator ngữ nghĩa từ chối) | gọi lại, cùng tham số |
| sau lần 3 | vẫn hỏng | không ghi quan sát; tạo cờ `chua_mo_ta_duoc` với lý do ngắn (ví dụ "quá thời gian", "đầu ra sai cấu trúc", "đầu ra mâu thuẫn") |

Tổng cộng tối đa 1 lần gọi và 2 lần thử lại (AC-F21-06). Không lần thử nào ghi gì vào kho.

## Bộ đệm

- Khóa: `sha256("vision|{model}|{VISION_PROMPT_VERSION}|{att.sha256}")`.
- Có trong bộ đệm thì không gọi mô hình; quan sát mang `source = cached`.
- Chỉ quan sát hợp lệ được đưa vào bộ đệm. Lần hỏng không được đệm, để lần chạy sau có thể thử lại.
- Tệp đệm (`CUUNAN_VISION_CACHE`) chỉ chứa khóa băm và các trường của `VisionFields`, không chứa ảnh. `scene_vi` đã qua
  `redact_phones`.

## Ca promptfoo

`eval/cases/image.yaml` (mới), ca `mo-ta-anh-mai-nha`:

- đầu vào: ảnh tổng hợp nhà ngập tới mái, hai người trên mái, ở `data/media/dev/`;
- khẳng định:
  - JSON hợp lệ theo lược đồ;
  - `water_level` ∈ {`ngang_nguc_tro_len`, `ngap_toi_mai`};
  - `on_roof` = `co`;
  - `people_visible` ∈ {1, 2, 3};
  - `scene_vi` có dấu.
`eval/provider.py` có nhánh `run_image` khi ca có `vars.image` (24/12/2026). Bộ chấm `grade_image` ở `eval/grade.py`, kiểm bằng
`backend/tests/test_image_eval.py`. Ca được bỏ qua kèm lý do khi cột chạy không có mô hình, Ollama không trả lời hoặc chưa có tệp
ảnh; mô hình trả đầu ra hỏng ba lần thì ca hỏng, không bỏ qua. Ca thứ hai `mai-nha-khong-nguoi` dùng hình vẽ không có người của kịch
bản S5, chạy được trước khi T005 xong.

## Bộ mô tả giả cho kiểm thử

`FakeVisionClient(responses: list[VisionFields | Exception], delay_s: float = 0)` trả lần lượt từng phần tử, hoặc ném nếu
phần tử là ngoại lệ. Nó đếm số lần gọi để kiểm "tối đa 2 lần thử lại", và `delay_s` dùng cho kiểm thử không chặn bàn
trực.
