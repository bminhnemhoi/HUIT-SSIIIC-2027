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
    { "role": "user", "content": "Mô tả ảnh theo lược đồ.", "images": ["<toàn cảnh, base64, đã xóa EXIF, cạnh dài ≤ 1024 px>", "<bốn phần phóng to>"] }
  ],
  "format": "<WATER_SCHEMA, rồi VISION_SCHEMA>",
  "stream": false,
  "think": false,
  "keep_alive": "30m",
  "options": { "temperature": 0 }
}
```

- Ảnh được thu nhỏ để cạnh dài ≤ 1024 px `[Mục tiêu]` trước khi gửi, để giảm thời gian và bộ nhớ. Ảnh lưu trong kho
  giữ cỡ gốc.
- Gửi kèm bốn phần phóng to cắt từ ảnh gốc (`views`, 02/01/2027). Ollama ép mỗi ảnh còn khoảng 280 ô nhìn, nên người ngồi
  trên mái ở xa chỉ còn vài ô (research.md R-01). Lượt hỏi mực nước dùng các phần chồng nhau một dải (55% mỗi chiều) để cửa giữa
  ảnh không bị cắt đôi; lượt đếm người dùng các phần không chồng nhau (50%) để không đếm một người hai lần.
- Trước mỗi ảnh, máy khách gọi `POST {ollama_url}/api/generate` chỉ có tên mô hình, để Ollama nạp mô hình rồi mới tính giờ
  (02/01/2027). Bên gọi bỏ giữa lúc nạp thì Ollama hủy việc nạp; nếu lần nạp nằm trong 60 giây của một ảnh, cả ba lần thử có
  thể cùng hỏng. Việc nạp có giới hạn riêng 180 giây `[Mục tiêu]`.
- Thời gian chờ là `settings.vision_timeout_s` (60 giây `[Mục tiêu]`). Quá thời gian thì coi là một lần hỏng.
- Mỗi ảnh hỏi hai lượt `/api/chat`, mỗi lượt năm ảnh (02/01/2027): `WATER_SCHEMA` cho mực nước, rồi `VISION_SCHEMA` cho người,
  thuyền, hư hại và dấu hiệu đăng lại. Cả hai lượt nằm chung trong một thời gian chờ. Một lượt hỏng thì cả lần mô tả hỏng.
- Ảnh gần như một màu (độ lệch chuẩn mức xám dưới 8 `[Mục tiêu]`) không được gửi cho mô hình: lý do là "ảnh quá tối hoặc không có
  chi tiết", ảnh vào "Cần người xem". Trước đó mô hình đọc một ảnh đen kịt thành "đất khô, không có ai".
- **Lược đồ gửi mô hình khác `VisionFields`** (02/01/2027). `read_answer` ghép hai câu trả lời, đổi về `VisionFields` rồi mới qua
  validator. Lý do và số đo ở research.md R-01:
  - nhãn là tiếng Việt có dấu ("có", "không", "không rõ"), không phải mã không dấu;
  - mọi trường bắt buộc: thiếu trường, thừa trường hay nhãn lạ là "đầu ra sai cấu trúc", không điền thay;
  - `people_on_roof` là số người; `on_roof` do mã suy ra. Trên mái nhiều hơn tổng số người thấy được là "đầu ra mâu thuẫn";
  - không hỏi bậc mực nước. Mô hình trả lời năm câu có/không về vật mốc, hàm `water_level` suy ra bậc:

  | Thấy nhà | Đất ngập | Thấy tường trên mặt nước | Thấy chân cửa | Bệ cửa sổ trên mặt nước | `water_level` |
  |---|---|---|---|---|---|
  | không | không | – | – | – | `khong_thay_nuoc` |
  | không | có | – | – | – | `khong_ro` |
  | có | không | có | – | – | `khong_thay_nuoc` |
  | có | không | không | – | – | `khong_ro` (tự mâu thuẫn) |
  | có | có | không | – | – | `ngap_toi_mai` |
  | có | có | có | có | – | `duoi_dau_goi` |
  | có | có | có | không | có | `ngang_hong` |
  | có | có | có | không | không | `ngang_nguc_tro_len` |

  Có người trên mái thì coi là thấy nhà, dù mô hình đáp "không". Ảnh tối tới mức không đếm được người thì mực nước cũng là
  `khong_ro`.
- `VISION_SYSTEM_PROMPT` (tiếng Việt) yêu cầu:
  - chỉ tả cái nhìn thấy;
  - không đoán địa điểm;
  - không đọc to biển số hay số điện thoại;
  - ảnh tối, mờ hoặc bị che thì chọn "không rõ";
  - đếm số người, không đếm một người hai lần; ảnh quá tối hoặc quá mờ thì để rỗng;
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
