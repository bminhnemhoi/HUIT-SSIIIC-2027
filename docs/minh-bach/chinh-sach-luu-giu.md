# Chính sách lưu giữ dữ liệu: bản nháp

Bản nháp cho F28 T043 (AC-F28-16, FR-014). Claude soạn ngày 23/12/2026 theo F28 research.md R8, và đối chiếu với mã
trên `feat/khung-du-an` cùng ngày. **Vai A duyệt ngày 23/12/2026 năm thời hạn:** 30 ngày sau khi đóng sự vụ cho
tin gốc, kho dữ liệu cá nhân và âm thanh tin thoại; 12 tháng cho nhật ký quyết định (F28 research.md, câu hỏi 1) và
12 tháng cho phản ánh về dữ liệu cá nhân (F28 T073). Các thời hạn còn lại chưa duyệt. Mọi thời hạn vẫn mang nhãn `[Mục tiêu]` tới khi mã tự xóa hay ẩn danh đúng hạn.

## Nguyên tắc

- Dữ liệu cá nhân "được lưu trữ trong khoảng thời gian phù hợp với mục đích xử lý" (Luật 91/2025/QH15 Điều 3 khoản 3,
  đã đọc bản gốc; xem `tu-phan-loai-ai.md` mục Căn cứ).
- Cơ sở xử lý khẩn cấp (Luật 91 Điều 19 khoản 1) không cho phép giữ vô thời hạn. Khi sự vụ đóng thì mục đích cứu nạn hết,
  nên dữ liệu cá nhân thật phải xóa hoặc ẩn danh theo hạn.
- Bản demo và các lần thi chỉ dùng dữ liệu tổng hợp. Các dòng dưới đây mô tả cách hệ thống phải làm khi có dữ liệu thật.
  Chúng ghi đúng chỗ nào đã có cơ chế, chỗ nào chưa.

## Bảng lưu giữ

`tools/transparency_pack.py` (`retention_problems`) kiểm bảng này đủ tám loại dữ liệu của AC-F28-16, mỗi dòng đủ cột.

| Loại dữ liệu | Nơi lưu | Thời hạn | Cách xóa hoặc ẩn danh | Chỗ thực thi | Trạng thái |
|---|---|---|---|---|---|
| Tin gốc (văn bản tin, kênh, thời điểm) | bộ nhớ (mặc định); `<state_dir>/store.sqlite` khi `store_backend=sqlite` (F03 T016); bảng tin của lược đồ thí điểm `infra/db/schema.sql` | 30 ngày sau khi đóng sự vụ [Mục tiêu]; Vai A duyệt 23/12/2026 | xóa văn bản tin; giữ mã tin để nhật ký còn đối chiếu được | chưa có lệnh xóa theo hạn. Bản bộ nhớ mất khi tắt máy chủ. Lệnh đặt lại demo (`backend/src/cuunan/ops/reset.py`) chuyển nguyên vẹn vào `archive/`, không xóa | chưa thực thi (F05) |
| Kho dữ liệu cá nhân (số điện thoại thật sau khóa `contact_ref`) | bộ nhớ (`backend/src/cuunan/nlp/normalize.py`); `<state_dir>/vault.sqlite` (F03 T017); bảng `pii.contact` của lược đồ thí điểm | 30 ngày sau khi đóng sự vụ [Mục tiêu]; Vai A duyệt 23/12/2026 | xóa cả số đã mã hóa và mã băm của số | lược đồ thí điểm có cột `pii.contact.purge_after` nhưng chưa có tác vụ xóa. `vault.sqlite` giữ số tới khi đặt lại (DPIA rủi ro R3) | chưa thực thi (F05) |
| Sự vụ (mức, trạng thái, vị trí, nhóm dễ tổn thương, số người) | bộ nhớ; `<state_dir>/store.sqlite`; bảng sự vụ của lược đồ thí điểm | 12 tháng sau khi đóng sự vụ [Mục tiêu] | ẩn danh: bỏ `contact_ref`, làm thô vị trí về cấp xã; giữ mức, trạng thái và mốc thời gian cho báo cáo tổng hợp | chưa có | chưa thực thi (F03) |
| Nhật ký quyết định | bộ nhớ, hoặc `<state_dir>/ledger.sqlite3` khi `persist_ledger` bật (F02 T016); chuỗi cũ cất ở `<state_dir>/ledger-archive/` khi làm mới demo | 12 tháng [Mục tiêu], Vai A duyệt 23/12/2026; Nghị định 53/2022/NĐ-CP được nguồn thứ cấp nêu là tối thiểu 12 tháng, chưa xác minh điều khoản | chỉ ghi thêm, không xóa từng dòng; hết hạn thì xóa nguyên tệp chuỗi đã cất. Nhật ký chỉ giữ khóa tham chiếu, băm có muối và chữ tự do đã che (DPIA rủi ro R2, R4 còn mở) | `DecisionLedger.rotate` (`backend/src/cuunan/ledger/ledger.py`) cắt chuỗi sang tệp cất; chưa có lệnh xóa tệp cất quá hạn | thực thi một phần (F02) |
| Bộ đệm kết quả mô hình | `data/cache/llm_cache.json` (`CUUNAN_LLM_CACHE_PATH`); bộ đệm hạt chỉ đọc trong ảnh API (F27) | tới khi đổi mô hình hoặc lời nhắc [Mục tiêu]; trong cuộc thi chỉ chứa kết quả trên dữ liệu tổng hợp | xóa tệp. Khi có dữ liệu thật: bộ đệm riêng ngoài kho mã, xóa cùng hạn với tin gốc [Mục tiêu] | chưa có lệnh xóa theo hạn | chưa thực thi (F07) |
| Bản ghi phát lại | tệp do `cuunan-replay --json` hoặc `--rows` ghi ra nơi người chạy chọn | giữ khi còn dùng để so số đo [Mục tiêu] | chỉ chạy trên kịch bản tổng hợp đã qua `data/tools/check_scenario.py`; xóa tệp khi không dùng | không có lệnh xóa; nơi ghi do người chạy chọn | chưa thực thi (F24) |
| Dữ liệu đánh giá | `eval/cases/`, `eval/FROZEN.md`, `data/scenarios/` | giữ cùng kho mã để tái lập số đo [Mục tiêu] | không chứa dữ liệu cá nhân thật: chỉ dữ liệu tổng hợp, có datasheet ghi nguồn và giấy phép | datasheet có bước kiểm: `backend/tests/test_transparency_pack.py::test_datasheet_for_every_dataset` | đã thực thi |
| Tài khoản người dùng | `<state_dir>/accounts.json` (F26), ngoài kho mã | tới khi người dùng thôi nhiệm vụ, cộng 30 ngày [Mục tiêu] | khóa tài khoản (cờ `disabled`), rồi xóa dòng tài khoản khi hết hạn; nhật ký giữ mã người dùng theo hạn của nhật ký | máy chủ từ chối tài khoản có `disabled`; lệnh `cuunan-account` chưa có thao tác khóa hay xóa, phải sửa tệp bằng tay | chưa thực thi (F26) |
| Âm thanh tin thoại | bộ nhớ (`backend/src/cuunan/store/audio.py`), thêm thư mục `<state_dir>/audio` khi dùng kho bền (F05 US4); bảng `pii.audio` của lược đồ thí điểm | 30 ngày sau khi đóng sự vụ [Mục tiêu]; Vai A duyệt 23/12/2026 | xóa byte âm thanh và mục phiên âm của nó trong bộ đệm (`<state_dir>/asr_cache.json` khi dùng kho bền), giữ mã băm để đối chiếu; bản phiên âm đã che số theo hạn của tin gốc | quản trị thấy danh sách quá hạn (`GET /api/audio/overdue`) và ra lệnh xóa có lý do, có bản ghi `AUDIO_PURGED` (`backend/src/cuunan/service/voice.py`); chưa có tác vụ tự xóa | thực thi một phần (F20) |
| Phiên đăng nhập | cookie ký ở trình duyệt (F26) | 8 giờ (`session_ttl_h`) [Mục tiêu] | phiên hết hạn thì máy chủ từ chối | `backend/src/cuunan/auth/sessions.py` | đã thực thi |
| Phản ánh về dữ liệu cá nhân (F28 T073: chữ phản ánh đã che số, loại yêu cầu, kết quả, ghi chú) | bộ nhớ; `<state_dir>/store.sqlite`, phần `data_requests` | 12 tháng sau khi đóng phản ánh [Mục tiêu]; Claude đề xuất, Vai A duyệt 23/12/2026 | xóa dòng; nhật ký chỉ giữ mã phản ánh, loại, kết quả, không có chữ hay số | chưa có: cần việc định kỳ như các dòng trên | chưa thực thi |

Ba dòng cuối không thuộc tám loại bắt buộc. Hai dòng đầu trong số đó được ghi vì có thời hạn hoặc cơ chế xóa đã có trong mã; dòng phản ánh được ghi vì kênh phản ánh giữ dữ liệu cá nhân (F28 T073).

## Việc còn mở

- Vai A chốt các thời hạn chưa duyệt: sự vụ, bộ đệm kết quả mô hình, bản ghi phát lại, dữ liệu đánh giá, tài khoản, phiên
  đăng nhập (F28 research.md, câu hỏi 1).
- Một tác vụ xóa theo hạn chung cho tin gốc, kho dữ liệu cá nhân, sự vụ và âm thanh, đọc `purge_after` của lược đồ thí
  điểm. Chưa có tính năng nào nhận việc này. Đề xuất giao F05 (kho dữ liệu cá nhân) và F03 (kho bền).
- Thời hạn của nhật ký phụ thuộc điều khoản của Nghị định 53/2022/NĐ-CP, chưa xác minh (`tu-phan-loai-ai.md`, mục Việc
  chưa xác minh).
