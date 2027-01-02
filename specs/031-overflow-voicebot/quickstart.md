# Hướng dẫn nhanh (Quickstart): kiểm chứng F31 ở chế độ OFFLINE

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F31). Kiểm thử dùng bản giả lập tổng đài, bộ
nhận dạng giả, đồng hồ giả và chặn mọi kết nối ra ngoài, nên không cần mạng, không cần tổng đài thật, không cần mô hình ngôn ngữ
(`mode=OFFLINE`, `llm_provider=none`). Mọi số điện thoại, lời nói, cuộc gọi là tổng hợp. Trên Windows đặt `PYTHONIOENCODING=utf-8`
trước khi chạy lệnh in tiếng Việt. F31 cần `accept` và kho liên lạc của F05, nhận dạng và kho âm thanh của F20, mẫu biên nhận của F16,
danh sách cần gọi lại của F10, cơ chế bật kênh của F30, vai `truc_xa`, `chi_huy`, `quan_tri` của F26.

## 1. Chạy kiểm thử (trong `backend/` và `web/`)

```bash
cd backend
uv sync
uv run pytest -q tests/test_voice_models.py tests/test_telephony_contract.py tests/test_voice_overflow.py \
  tests/test_voice_dialog.py tests/test_voice_screening.py tests/test_voice_screening_flow.py tests/test_triage_voice_screen.py \
  tests/test_voice_collect.py tests/test_voice_intake_link.py tests/test_voice_script.py tests/test_voice_record.py \
  tests/test_voice_takeover.py tests/test_voice_toggle.py tests/test_voice_dtmf_mode.py tests/policy/test_voice_prompt.py
uv run pytest -q tests/test_voice_load.py     # kiểm tải, chạy trên máy đích có bộ nhận dạng thật (T080)
uv run pytest -q                              # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                            # phải 0 lỗi

cd ../web
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e voice smoke
```

Mong đợi sau khi xong các việc của từng đợt:

- Các kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: kiểm thử của F01, F05, F06, F09, F10, F11, `tests/test_api.py`, `web/e2e/smoke.spec.ts`.
- `tests/test_voice_screening.py` trên 200 cuộc gọi tổng hợp: 0 cuộc nhãn "có" hay "không rõ" ra "không" (SC-001).
- `tests/test_telephony_contract.py` đạt mọi ca với `tong_dai_sim`; các ca `real` bị bỏ qua khi không có tổng đài.

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `dace1a6` (11/12/2026) và in bốn dòng `False`: chưa có gói voicebot, chưa có điểm cho bàn trực, chưa
có kịch bản thoại, enum `Hazard` chưa có giá trị mới. Sau khi xong T018, T066, T002 và T033, bốn dòng phải in `True`.

```bash
uv run python - <<'PY'
from pathlib import Path
from cuunan.domain.enums import Hazard
print("gói voicebot:", Path("src/cuunan/voice/runtime.py").exists())
print("điểm cho bàn trực:", Path("src/cuunan/api/voice.py").exists())
print("kịch bản thoại:", Path("../data/voice/kich-ban.toml").exists())
print("dấu hiệu nguy_hiem_tinh_mang:", "nguy_hiem_tinh_mang" in {h.value for h in Hazard})
PY
```

## 3. Thử tay: cuộc gọi tràn và câu sàng lọc (T069)

Chạy API với tổng đài giả lập và ngưỡng mặc định, rồi chạy web:

```bash
cd backend
export CUUNAN_CHANNEL_TONG_DAI=sim CUUNAN_VOICE_ASR=gia
export CUUNAN_VOICE_OVERFLOW_THRESHOLD=3 CUUNAN_VOICE_REASSURE_AFTER_S=20 CUUNAN_VOICE_REASSURE_EVERY_S=10
uv run cuunan-api
# cửa sổ khác
cd web && pnpm dev
```

`CUUNAN_VOICE_REASSURE_AFTER_S=20` rút thời gian chờ trước lời trấn an từ 2 phút xuống 20 giây, chỉ để thử tay. Mở
`http://127.0.0.1:8000/docs`, đăng nhập vai `quan_tri` gọi `POST /api/voice/scripts` để nạp `data/voice/kich-ban.toml`, rồi vai
`chi_huy` gọi `POST /api/voice/scripts/1:approve`. Ở chế độ `sim`, câu chưa có âm thanh hiện bằng chữ.

Mở hai cửa sổ trình duyệt: cửa sổ A là trang `/goi-thu` (vai `quan_tri`), cửa sổ B là bàn trực (vai `truc_xa`). Mọi bước dùng ô gõ chữ
của trang gọi thử, độ tin cậy giả mặc định 0,9.

1. Ô "Máy lẻ rảnh" đặt 1, bấm "Gọi": trang báo "đã chuyển cho cán bộ", bot không nói câu nào. Trang Nhật ký có một `VOICE:ROUTED` với
   nơi chuyển là người, không có số người gọi thô.
2. Đặt "Máy lẻ rảnh" về 0, bấm "Thêm cuộc gọi chờ" hai lần rồi "Gọi": hàng chờ mới có 2 cuộc (dưới ngưỡng 3) nên cuộc gọi ở hàng chờ
   người, nghe lời báo chờ; bot không nhận. Bấm "Gác máy".
3. Bấm "Thêm cuộc gọi chờ" thêm một lần (hàng chờ đủ 3) rồi "Gọi": câu đầu tiên hiện đủ bốn ý theo thứ tự: trợ lý tự động, cuộc gọi
   được ghi âm, số 112, câu hỏi "Có ai đang gặp nguy hiểm tính mạng ngay lúc này không?". Cửa sổ B: bảng giám sát có cuộc gọi, nhãn
   "mô phỏng".
4. Gõ "có": trang hiện câu giữ máy, không có lời chào kết thúc. Cửa sổ B trong ≤ 10 giây: hàng đợi có sự vụ P1 mới nhãn "mô phỏng",
   bảng giám sát đưa cuộc gọi lên trên cùng với nền cảnh báo. Sau 20 giây trang hiện câu trấn an lặp mỗi 10 giây; bàn trực có cảnh
   báo "P1 chưa có người nhận".
5. Bấm "Gác máy" ở trang: danh sách cần gọi lại có mục của cuộc gọi này ở đầu; sự vụ vẫn P1; không có cuộc gọi ra nào.
6. Gọi lại như bước 3, gõ "khong" với độ tin cậy 0,5: xử lý như "không rõ", giống bước 4.
7. Gọi lại như bước 3, bấm phím 3: xử lý như "không rõ", giống bước 4.

## 4. Thử tay: thu thập, đọc lại, kết thúc thường (T042, T039)

Cùng API và hai cửa sổ của mục 3, hàng chờ vẫn đủ 3.

1. Gọi, gõ "không" (độ tin cậy 0,9): bot hỏi lần lượt vị trí, số người, nhóm dễ tổn thương, nước lên hay đứng, số liên lạc tại chỗ.
2. Trả lời vị trí bằng một tên thôn có trong danh mục của địa bàn, số người "năm người", nhóm "có bà cụ", nước "đang đứng", số liên lạc
   là 10 chữ số tổng hợp. Bot đọc lại một lần mọi trường (tên thôn chuẩn, "năm người", …) rồi hỏi "Đúng thì bấm 1, sai thì bấm 2".
3. Bấm 2, bấm 2 (số người), gõ "sáu người": bot đọc lại "sáu người"; bấm 1.
4. Kết thúc: bot đọc mã phiếu từng ký tự, nhắc 112, mời bấm 0; không bấm thì chào. Hộp thư đi có biên nhận theo mẫu có mã phiếu, nhãn
   "mô phỏng". Hồ sơ cuộc gọi (`GET /api/voice/sessions/{id}` ở trang `/docs`, vai `truc_xa`) có trường số người trước "5", sau "6".
5. Gọi lại, gõ "không", và ở câu "nước lên hay đứng" gõ "nước tới cổ rồi": cuộc gọi chuyển sang nhánh nguy hiểm như mục 3 bước 4.
6. Gọi lại, gõ "không", trả lời vị trí bằng một tên không có trong danh mục: bot không đọc lại tên đó, nói "Cán bộ sẽ gọi lại hỏi địa
   chỉ chính xác"; sự vụ ở `NEED_INFO`.

## 5. Thử tay: chỉ nói theo kịch bản (T049, T052)

1. Gọi, gõ "không", rồi ở câu vị trí gõ "mai trời có mưa nữa không": bot phát câu ngoài kịch bản đã duyệt, đề nghị chuyển người, rồi
   hỏi lại câu vị trí.
2. Gọi lại, gõ "không", rồi gõ "con tôi sốt cao uống thuốc gì": bot phát câu y tế đã duyệt, cuộc gọi vào nhánh nguy hiểm.
3. Trang Nhật ký: không có `VOICE:PROMPT_BLOCKED` nào; mọi câu trong hồ sơ cuộc gọi có mã câu của phiên bản 1.

## 6. Thử tay: nhận cuộc gọi (T063, T064)

1. Tạo một cuộc gọi nhánh nguy hiểm như mục 3 bước 4. Mở thêm cửa sổ C là bàn trực với một tài khoản `truc_xa` khác.
2. Cửa sổ B và C bấm "Nhận cuộc gọi" gần như cùng lúc: một cửa sổ hiện thẻ tóm tắt (kết quả sàng lọc, trường đã thu, mã phiếu), cửa
   sổ kia báo tên người đã nhận. Trang gọi thử dừng câu đang phát trong ≤ 2 giây và báo "đã chuyển cho cán bộ".
3. Trang Nhật ký có đúng một `VOICE:TAKEN_OVER`.

## 7. Thử tay: nhận dạng hỏng (T071)

Dừng API, chạy lại với `CUUNAN_VOICE_ASR=hong` (bộ nhận dạng luôn báo lỗi, chỉ nhận ở chế độ `sim`), các biến khác như mục 3.

1. Gọi, rồi nói một câu bất kỳ vào micro (không dùng ô gõ chữ) sau câu đầu tiên: bot chuyển sang hỏi bằng phím ("bấm 1 nếu có,
   bấm 2 nếu không"); cuộc gọi không bị ngắt; bảng giám sát ghi "chỉ phím bấm".
2. Không bấm gì: sau thời gian chờ, xử lý như "không rõ", cuộc gọi vào nhánh nguy hiểm.
3. Trang Nhật ký có `VOICE:MODE_DTMF`.

## 8. Bộ kiểm thử hợp đồng với tổng đài thật (T076, chỉ khi có đường dây thử)

Chạy trên đường dây thử của tổng đài, không dùng số của người dân:

```bash
cd backend
uv run pytest -m real tests/test_telephony_contract.py --channel tong_dai --report ../infra/channels/tong_dai-contract.json
```

Báo cáo ghi kênh, mã commit, ngày, ca đạt và không đạt. Ca không đạt thì ghi rõ, không sửa ca. `POST /api/channels/tong_dai:mode` sang
`real` chỉ được nhận khi báo cáo đạt mọi ca và trùng mã commit đang chạy.

## 9. Kết quả đo

Ghi kết quả cùng mã commit (`git rev-parse --short HEAD`). Ngưỡng nào chưa đạt thì ghi rõ, không sửa số.

| Phép đo | Ngưỡng `[Mục tiêu]` | Kết quả | Nguồn | Commit |
|---|---|---|---|---|
| Cuộc gọi nhãn "có" hay "không rõ" bị phân thành "không", trên 200 cuộc gọi tổng hợp (SC-001) | 0 | | `tests/test_voice_screening.py` | |
| Thời gian tạo sự vụ P1 tạm sau câu trả lời sàng lọc, phân vị 95 (SC-002) | ≤ 10 giây | (điền khi chạy T080) | `tests/test_voice_load.py` | |
| Cuộc gọi nhánh "có" hay "không rõ" do bot kết thúc (SC-003) | 0 | | toàn bộ kiểm thử, phát lại, diễn tập | |
| Câu phát ra ngoài kịch bản đã duyệt (SC-004) | 0 | | toàn bộ kiểm thử, phát lại, diễn tập | |
| Thời gian bot dừng sau khi cán bộ bấm nhận, phân vị 95 (SC-005) | ≤ 2 giây | (điền khi chạy T080) | `tests/test_voice_load.py` | |
| Số phiên bot đồng thời trên máy đích, thời gian nhận dạng mỗi lượt (research.md Q2) | 8 phiên | (điền khi chạy T080) | `tests/test_voice_load.py` | |
| Trước và sau khi bật bot: thời gian từ lúc gọi tới lúc có sự vụ, thời gian chờ người của cuộc gọi ở đầu hàng, tỉ lệ trường bị sửa khi đọc lại theo từng trường (SC-006) | ghi số, không có ngưỡng đạt | (điền khi chạy T081) | diễn tập thí điểm | |

## 10. Chạy lại từ máy sạch (T082)

Làm lại mục 1, 3, 4, 5, 6 và 7 trên một máy chưa cài dự án, chặn mạng ngoài sau khi cài phụ thuộc. Ghi kết quả từng bước và mã commit
vào bảng dưới.

| Bước | Kết quả | Commit |
|---|---|---|
| (điền khi chạy T082) | | |
