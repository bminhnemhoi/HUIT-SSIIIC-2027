# Quickstart: kiểm chứng F20 — Đầu vào giọng nói tiếng Việt

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md)

Lệnh lấy nguyên văn từ `AGENTS.md` mục 8. Trên Windows, đặt `PYTHONIOENCODING=utf-8` trước khi chạy script in tiếng Việt.
Máy phát triển thiếu bộ nhớ: chạy trên laptop demo hoặc CI, không chạy trên máy đó. Mọi dữ liệu là tổng hợp.

## 1. GĐ0: bản ghi cuộc gọi đã phiên âm sẵn (OFFLINE, không mô hình ngôn ngữ)

Chuẩn bị (một lần, khi còn mạng), trong `backend/`:

```bash
uv sync
```

Kiểm thử (trong `backend/`). Lệnh đầy đủ gồm thanh an toàn S1 và bộ ca `eval/`:

```bash
uv run pytest -q
```

Khi chỉ cần xem phần của F20, thêm đường dẫn tệp vào cùng lệnh: `uv run pytest -q tests/test_voice_intake.py`.

Mong đợi: các kiểm thử của AC-F20-04, AC-F20-05, AC-F20-06 xanh; kiểm thử của AC-F20-07 báo `xfailed` cho tới khi bản sửa sàn
P1 của F01 vào, sau đó xanh (bỏ `xfail`).

Phát lại S1 chỉ bằng quy tắc (trong `backend/`):

```bash
uv run cuunan-replay --json
```

Mong đợi: không lỗi, `ledger_valid` là `true`, `p1_recall` ≥ 0,9 như thanh an toàn S1 (`backend/tests/test_replay.py`); so với số in
ra trước khi gộp bản sửa, `p1_recall` không giảm.

Kiểm kịch bản và kiểm spec (ở gốc repo):

```bash
python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11
python tools/check_specs.py --strict specs/020-voice-intake
```

Mong đợi: bộ kiểm kịch bản không lỗi (8 bản ghi tổng đài có chữ "TỔNG HỢP"); bộ kiểm spec báo 0 LỖI cho
`specs/020-voice-intake`.

Xem bằng mắt (trong `backend/`, rồi `web/`):

```bash
uv run cuunan-api
pnpm install && pnpm dev
```

Mở `http://localhost:3000`, phát lại S1, mở sự vụ có tin S1-0022: danh sách "Tin đã gộp" có tin "Tổng đài" (hoặc "Phát lại"
sau thay đổi của F04), bảng bằng chứng không có "cấp cứu y tế", sự vụ P1.

## 2. GĐ1: tin thoại trên laptop demo đã rút mạng

Chuẩn bị khi còn mạng (trong `backend/`): `uv sync` với extra `asr` (T019 thêm vào `backend/pyproject.toml`), chép thư mục
trọng số đã đổi sang CTranslate2 vào máy, đặt `CUUNAN_ASR_ENGINE=faster_whisper`, `CUUNAN_ASR_MODEL_DIR=<thư mục>`,
`HF_HUB_OFFLINE=1` trong `backend/.env`. Sau đó rút mạng.

```bash
uv run pytest -q
uv run cuunan-api
```

Kiểm bằng tay (đúng diễn tập T050):

1. `GET http://127.0.0.1:8000/health`: `asr.ready` là `true`, `asr.model_version` đúng bản đã chọn.
2. Tải một tệp tổng hợp có đồng ý qua `POST /api/messages/audio` (contracts/voice-intake-api.md): nhận `202`; trên bàn trực
   thấy bản phiên âm theo đoạn, nhãn `live`, nghe lại được bằng vai `truc_xa`.
3. Tải lại đúng tệp đó: nhãn `cached`, nội dung giống hệt.
4. Đổi vai sang `doi_truong`: nút nghe lại bị từ chối có lý do.
5. Tải tệp chỉ có tiếng mưa: tin vẫn có trong hàng "Cần người xem" với văn bản giữ chỗ.
6. `GET /api/ledger`: có `TRANSCRIBE` chỉ với mã băm và số; không có văn bản hay âm thanh.

Đo WER (trong `backend/`, để dùng PyYAML của nhóm dev; sau khi Vai A duyệt bảng khai):

```bash
uv run python ../eval/asr/wer.py --manifest ../eval/asr/manifest.yaml --split kiem --result
```

Mong đợi: báo cáo theo ba giọng với N và khoảng tin cậy; dừng nếu mã băm lệch sổ đóng băng.
