# T049: gói quyết định giấy phép cho nhận dạng giọng nói (F20)

> **ĐỀ XUẤT, CHƯA ĐƯỢC DUYỆT.** Người quyết: Vai A (Minh). Soạn ngày 31/12/2026 với hỗ trợ của AI. Đây là kết quả đọc tài liệu, không
> phải tư vấn pháp lý. Chứng cứ đầy đủ: `claude-3-ket-qua.md`, mục 31/12/2026.

## 1. Cần quyết gì

Extra `asr` (faster-whisper 1.2.1) kéo theo 5 gói mà công cụ không tự xác định được giấy phép. Cần ký **5 dòng ánh xạ** và **1 ngoại lệ**
trong `docs/minh-bach/giay-phep-anh-xa.json`. Chưa ký thì bước giấy phép của CI đỏ và nhánh giọng nói không được gộp.

| # | Dòng cần ký | Giấy phép đề xuất | Căn cứ | Khuyến nghị |
|---|---|---|---|---|
| 1 | Ánh xạ flatbuffers 26.12.11 | Apache-2.0 | Bánh xe có tệp `LICENSE` Apache 2.0 | Duyệt |
| 2 | Ánh xạ hf-xet 1.8.2 | Apache-2.0 | `License-Expression: Apache-2.0`, có tệp `LICENSE` | Duyệt |
| 3 | Ánh xạ huggingface-hub 2.9.0 | Apache-2.0 | Trường `License` và tệp `LICENSE` | Duyệt |
| 4 | Ánh xạ tokenizers 0.23.3 | Apache-2.0 | Chỉ có nhãn PyPI, **bánh xe không kèm tệp giấy phép**; bản 1.0.1 cùng dự án khai Apache-2.0 | Duyệt |
| 5 | Ánh xạ ctranslate2 4.9.5 | MIT, kèm phần riêng của Intel và NVIDIA | Mã là MIT; bánh xe Windows có thêm `libiomp5md.dll`, `cudnn64_9.dll` | Duyệt cùng dòng 6 |
| 6 | **Ngoại lệ** ctranslate2 | như dòng 5 | ADR-0007: giấy phép không có mã SPDX chuẩn phải được trưởng nhóm duyệt riêng | Duyệt có điều kiện, xem mục 2 |

Dòng 1 đến 4 là thủ tục. **Dòng 5 và 6 là quyết định thật.**

## 2. Điều cần cân nhắc ở ctranslate2

- **NVIDIA cuDNN:** điều khoản chỉ cho dùng trên máy có GPU NVIDIA. Sản phẩm chạy bằng CPU và không cần tệp này: đã xóa thử, bộ nhận
  dạng vẫn chạy.
- **Intel OpenMP:** giấy phép Intel (ISSL) cho phân phối lại nguyên bản kèm thông báo. **Chưa xác minh** được `libiomp5md.dll` trong bánh
  xe theo đúng giấy phép này; trang `intel-openmp` trên PyPI ghi một EULA khác.
- **Phạm vi:** `asr` là extra tùy chọn. `backend/Dockerfile` không cài extra này, nên ảnh phát hành không chứa ctranslate2.

Điều kiện đề xuất nếu duyệt:

1. dùng nguyên bản, chạy tại chỗ;
2. xóa `cudnn64_9.dll` sau khi cài trên máy không có GPU NVIDIA;
3. không đóng gói lại hay phát hành bánh xe này cùng sản phẩm.

## 3. Ba lựa chọn

| Lựa chọn | Hệ quả |
|---|---|
| **A. Duyệt cả 6 dòng (khuyến nghị)** | CI giấy phép xanh sau khi sinh lại bảng; mới có thể gộp nhánh |
| B. Chưa duyệt dòng 5, 6 | CI vẫn đỏ, nhánh chờ. Ký riêng dòng 1 đến 4 không làm CI xanh |
| C. Từ chối ctranslate2 | Gỡ dòng `asr` trong `backend/pyproject.toml`, chạy `uv lock`, bỏ 6 dòng này. Tin thoại vẫn được giữ, chờ người nghe |

Câu hỏi riêng, **không ảnh hưởng CI:** có cho dùng một bản FFmpeg LGPL đặt ngoài kho mã để đọc tin thoại nén (Zalo aac) không? Khuyến nghị
duyệt. Không duyệt thì chỉ tệp WAV được phiên âm. `av` (kèm mã GPL) đã bị loại, không cần quyết.

## 4. Ký thế nào

Vai A tự điền. Không ai điền thay, kể cả AI.

1. Trong `docs/minh-bach/giay-phep-anh-xa.json`, tìm các dòng có `"vai_duyet": ""` (đúng 6 dòng). Điền `vai_duyet` (ai duyệt, đã tự đọc giấy
   phép hay duyệt theo đề xuất) và `ngay_duyet`.
2. Sinh lại bảng rồi kiểm, ở gốc kho mã. Bỏ bước sinh lại thì CI vẫn đỏ với chữ `LỆCH`:

   ```bash
   (cd web && pnpm licenses list --json > ../../node-licenses.json)
   uv run --frozen --all-extras --project backend python tools/transparency_pack.py deps --node-licenses ../node-licenses.json
   uv run --frozen --all-extras --project backend python tools/transparency_pack.py check --only deps --node-licenses ../node-licenses.json
   ```

3. Commit `giay-phep-anh-xa.json`, `phu-thuoc.json`, `phu-thuoc.md`. Ghi quyết định vào T049 của `specs/020-voice-intake/tasks.md`.

Đã thử ngày 31/12 trên một bản sao ngoài kho mã với chữ ký thử: chưa ký thì mã thoát 2, ký mà chưa sinh lại bảng thì 5, ký và sinh lại thì 0.
Ánh xạ gắn với đúng số phiên bản: nâng phiên bản thì phải ký lại.

## 5. Quyết định (Vai A điền)

| Mục | Duyệt / Không | Người, ngày | Ghi chú |
|---|---|---|---|
| Dòng 1 đến 4 | *(chưa quyết)* | | |
| Dòng 5 và 6 | *(chưa quyết)* | | |
| FFmpeg LGPL đặt ngoài | *(chưa quyết)* | | |
