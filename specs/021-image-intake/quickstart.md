# Hướng dẫn nhanh (Quickstart): kiểm chứng F21 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi lệnh lấy từ `AGENTS.md` mục 8. Trên Windows, đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.

Phần lớn kiểm thử dùng bộ mô tả giả (`FakeVisionClient`), nên chạy được không cần mạng và không cần mô hình. Chỉ bước 4
và 5 cần Ollama cục bộ có mô hình đọc ảnh (`CUUNAN_VISION_MODEL`, mặc định `gemma4:e4b`).

## 0. Ở GĐ0 (trước 16:00 11/12)

F21 không có phạm vi GĐ0. Chỉ chạy kiểm thử khóa hành vi của T002:

```bash
uv run pytest -q tests/test_image_placeholders.py   # trong backend/
```

Mong đợi: `test_s1_media_placeholders_ignored_and_reshares_stay_in_queue` xanh. Buổi demo 12/12 không nói là đã có mô tả
ảnh.

## 1. Cài và chạy kiểm thử (trong `backend/`, GĐ1)

```bash
uv sync
uv run pytest -q tests/test_image_models.py tests/test_image_media.py tests/test_image_hash.py tests/test_image_intake.py tests/test_image_checks.py tests/test_image_offline.py tests/test_image_eval.py tests/test_image_placeholders.py
uv run pytest -q tests/test_api.py tests/test_replay.py tests/policy/test_pol_003_cloud_pii.py
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong các task GĐ1:

- mọi hàm kiểm thử trong ma trận AC → kiểm thử của `tasks.md` đều xanh;
- `tests/test_center_flow.py`, `tests/test_triage.py`, `tests/test_state_machine.py` vẫn xanh: F21 không đổi luồng văn
  bản;
- `tests/test_image_offline.py::test_image_described_by_local_model_with_network_blocked` chạy với ổ cắm mạng bị chặn,
  chỉ cho phép `127.0.0.1`.

## 2. Kiểm giấy phép phụ thuộc (ở gốc repo)

```bash
uv export --project backend --no-dev --all-extras --frozen --no-hashes --no-emit-project > req.txt   # như ci.yml; xong thì xóa
uv run --project backend python tools/check_licenses.py python --only req.txt
```

Mong đợi: Pillow được xếp `ok` (MIT-CMU); không gói nào bị cấm.

## 3. Phát lại có ảnh (trong `backend/`)

```bash
uv run cuunan-replay --json               # phát lại S1, in chỉ số (chỉ quy tắc, không LLM)
```

- Trước T040: hai tệp giữ chỗ `synthetic://S1/media/…` bị bỏ qua; chỉ số không đổi so với trước F21.
- Kịch bản có ảnh (T040, 24/12/2026): `uv run cuunan-replay --scenario S5-anh-kem-tin-2025-11 --provider none --json` in
  thêm `image_flags` và `life_cases_downgraded_or_rejected_by_image`. `count` phải bằng 0. Con số này so hai lượt phát, một có
  ảnh và một bỏ hết ảnh. S5 là tập phát triển, ảnh là hình vẽ: số này để kiểm hồi quy, không trình bày như kết quả.
- Không có mô hình đọc ảnh (`CUUNAN_VISION_PROVIDER=none`, mặc định) thì mỗi ảnh đọc được mang thêm cờ `chua_mo_ta_duoc`.

## 4. Đo mô hình đọc ảnh và đánh giá (cần Ollama cục bộ)

```bash
uv run cuunan-replay --provider ollama    # phát lại với LLM cục bộ
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@0.127.0 eval -c eval/promptfooconfig.yaml   # ở gốc repo; gồm eval/cases/image.yaml
```

- promptfoo 0.127.0 đòi Node từ 22.22.2 trở lên; bản thấp hơn thì lệnh dừng ngay.
- Hai ca ảnh `mai-nha-khong-nguoi` và `mo-ta-anh-mai-nha` đạt với `gemma4:e4b` ngày 02/01/2027. Máy không có mô hình đọc ảnh thì hai ca
  ghi "BỎ QUA" kèm lý do.
- Đo tốc độ và bộ nhớ trên máy sẽ dùng ở buổi trình bày, khi không có việc nặng nào khác:

  ```bash
  backend/.venv/Scripts/python.exe eval/image_timing.py --labels data/media/dev/labels.jsonl --model gemma4:e4b --with-text qwen3:1.7b
  ```

- T003 ghi bộ nhớ đỉnh và thời gian mỗi ảnh vào research.md R-01.
- Lệnh đánh giá (`eval/image_eval.py`, T039), chạy ở gốc repo:

  ```bash
  # tập phát triển, không cần mô hình: chỉ đo ảnh trùng
  backend/.venv/Scripts/python.exe eval/image_eval.py --labels data/scenarios/S5-anh-kem-tin-2025-11/image_labels.jsonl
  # tập phát triển, có mô hình đọc ảnh
  backend/.venv/Scripts/python.exe eval/image_eval.py --labels data/media/dev/labels.jsonl --provider ollama --out <bảng.md>
  # tập giữ riêng của T038, sau khi đóng băng và Vai A duyệt
  backend/.venv/Scripts/python.exe eval/image_eval.py --labels eval/images/heldout/labels.jsonl --provider ollama --out <bảng.md>
  ```

  Bảng chỉ mang nhãn "tập giữ riêng" khi tệp nhãn khớp băm trong `eval/FROZEN.md`. Lệch băm thì lệnh dừng, không in số. Mỗi phiên
  bản câu lệnh chỉ đo tập giữ riêng một lần. Mỗi số kèm khoảng Wilson 95%.

## 5. Xem trên bàn trực (ở OFFLINE)

```bash
uv run cuunan-api                         # trong backend/: API ở http://127.0.0.1:8000 (/docs, /health)
pnpm install && pnpm dev                  # trong web/: http://localhost:3000
```

Kiểm tay:

1. Trên form người dân, gửi tin "cuu voi nha e o thon 2 Hoa Thinh, Tay Hoa nuoc toi mai roi, 2 me con dang tren mai, e
   gui hinh", số 0900000123, kèm một ảnh của bộ phát triển. Mã phiếu hiện ngay.
2. Trên bàn trực, sự vụ có mức giống hệt khi gửi tin không ảnh. Trong vòng 60 giây `[Mục tiêu]`, khối "Ảnh" hiện:
   - bản quan sát;
   - câu "Mô tả do máy tạo, có thể sai";
   - nhãn `live`;
   - nhãn chế độ `OFFLINE`.
3. Gửi lại đúng ảnh đó từ số 0900000124, với tin ở thôn Mỹ Xuân. Hai sự vụ không gộp; cả hai hiện liên kết "ảnh trùng
   với sự vụ …".
4. Gửi một ảnh có khung chụp màn hình (`data/media/dev/images/dl-04-chup-man-hinh.jpg`). Có cờ "có thể là ảnh đăng lại". Sự vụ vẫn ở hàng đợi, không vào `REJECTED`.
5. Ghi kết luận "ảnh cũ hoặc nơi khác" cho cờ. Nhật ký có đúng một bản ghi `IMAGE:FLAG_REVIEWED`. Mức và trạng thái
   không đổi.
6. Tắt Ollama rồi gửi tin kèm ảnh. Tin vẫn có mã phiếu và mức. Ảnh vào "chưa mô tả được ảnh". Hàng đợi vẫn cuộn và lọc
   bình thường.
7. Mở `GET http://127.0.0.1:8000/api/tickets/{mã phiếu}`: không có trường ảnh nào.

## 6. Kiểm thử đầu cuối và kiểm spec

```bash
pnpm lint && pnpm typecheck && pnpm build   # trong web/
pnpm test:e2e                               # gồm web/e2e/image-evidence.spec.ts sau T031
python tools/check_specs.py --strict specs/021-image-intake   # ở gốc repo
```

Mong đợi: e2e xanh; bộ kiểm spec báo `0 lỗi`.
