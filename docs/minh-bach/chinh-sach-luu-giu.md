# Chính sách lưu giữ dữ liệu: bản nháp

Bản nháp cho F28 T043 (AC-F28-16, FR-014). Claude soạn ngày 23/12/2026 theo F28 research.md R8, và đối chiếu với mã
trên `feat/khung-du-an` cùng ngày. **Vai A duyệt ngày 23/12/2026 năm thời hạn:** 30 ngày sau khi đóng sự vụ cho
tin gốc, kho dữ liệu cá nhân và âm thanh tin thoại; 12 tháng cho nhật ký quyết định (F28 research.md, câu hỏi 1) và
12 tháng cho phản ánh về dữ liệu cá nhân (F28 T073). Các thời hạn còn lại chưa duyệt. Mọi thời hạn vẫn mang nhãn `[Mục tiêu]` tới khi mã tự xóa hay ẩn danh đúng hạn.

Ngày 24/12/2026 Claude viết lệnh xóa theo hạn cho năm thời hạn đã duyệt (mục Lệnh xóa theo hạn). Minh chưa rà.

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
| Tin gốc (văn bản tin, kênh, thời điểm) | bộ nhớ (mặc định); `<state_dir>/store.sqlite` khi `store_backend=sqlite` (F03 T016); bảng tin của lược đồ thí điểm `infra/db/schema.sql` | 30 ngày sau khi đóng sự vụ [Mục tiêu]; Vai A duyệt 23/12/2026 | xóa văn bản tin; giữ mã tin để nhật ký còn đối chiếu được | lệnh xóa theo hạn (`backend/src/cuunan/service/retention.py`), xóa cả ô địa chỉ, vị trí kèm tin, bản chép chữ địa chỉ ở sự vụ và thẻ, và tệp ảnh kèm tin. Chưa có lịch tự chạy. Bản bộ nhớ mất khi tắt máy chủ. Lệnh đặt lại demo (`backend/src/cuunan/ops/reset.py`) chuyển nguyên vẹn vào `archive/`; lệnh xóa theo hạn chỉ đếm các phiên đó | thực thi một phần (F05) |
| Kho dữ liệu cá nhân (số điện thoại thật sau khóa `contact_ref`) | bộ nhớ (`backend/src/cuunan/nlp/normalize.py`); `<state_dir>/vault.sqlite` (F03 T017); bảng `pii.contact` của lược đồ thí điểm | 30 ngày sau khi đóng sự vụ [Mục tiêu]; Vai A duyệt 23/12/2026 | xóa cả số đã mã hóa và mã băm của số | lệnh xóa theo hạn xóa dòng của số trong `vault.sqlite` và ghi đè trên đĩa; số của người phản ánh theo hạn của phản ánh; số còn dùng cho một sự vụ mở, sổ hộ hay đợt điểm danh thì giữ. Khóa băm của số còn ở tin và sự vụ, theo hạn của dòng Sự vụ. Chưa có lịch tự chạy; lược đồ thí điểm có cột `pii.contact.purge_after` nhưng chưa có tác vụ xóa (DPIA rủi ro R3) | thực thi một phần (F05) |
| Sự vụ (mức, trạng thái, vị trí, nhóm dễ tổn thương, số người) | bộ nhớ; `<state_dir>/store.sqlite`; bảng sự vụ của lược đồ thí điểm | 12 tháng sau khi đóng sự vụ [Mục tiêu] | ẩn danh: bỏ `contact_ref`, làm thô vị trí về cấp xã; giữ mức, trạng thái và mốc thời gian cho báo cáo tổng hợp | chưa có | chưa thực thi (F03) |
| Nhật ký quyết định | bộ nhớ, hoặc `<state_dir>/ledger.sqlite3` khi `persist_ledger` bật (F02 T016); chuỗi cũ cất ở `<state_dir>/ledger-archive/` khi làm mới demo | 12 tháng [Mục tiêu], Vai A duyệt 23/12/2026; Nghị định 53/2022/NĐ-CP được nguồn thứ cấp nêu là tối thiểu 12 tháng, chưa xác minh điều khoản | chỉ ghi thêm, không xóa từng dòng; hết hạn thì xóa nguyên tệp chuỗi đã cất. Nhật ký chỉ giữ khóa tham chiếu, băm có muối và chữ tự do đã che (DPIA rủi ro R2, R4 còn mở) | `DecisionLedger.rotate` (`backend/src/cuunan/ledger/ledger.py`) cắt chuỗi sang tệp cất; lệnh xóa theo hạn xóa nguyên tệp chuỗi mà cả bản ghi cuối lẫn lần cất đều quá 12 tháng. Chuỗi đang dùng không bao giờ bị cắt: lệnh chỉ báo số bản ghi quá hạn | thực thi một phần (F02) |
| Bộ đệm kết quả mô hình | `data/cache/llm_cache.json` (`CUUNAN_LLM_CACHE_PATH`), `data/cache/vision_cache.json` (`CUUNAN_VISION_CACHE`); bộ đệm hạt chỉ đọc trong ảnh API (F27) | tới khi đổi mô hình hoặc lời nhắc [Mục tiêu]; trong cuộc thi chỉ chứa kết quả trên dữ liệu tổng hợp | xóa tệp. Khi có dữ liệu thật: bộ đệm riêng ngoài kho mã, xóa cùng hạn với tin gốc [Mục tiêu] | chưa có lệnh xóa theo hạn | chưa thực thi (F07) |
| Bản ghi phát lại | tệp do `cuunan-replay --json` hoặc `--rows` ghi ra nơi người chạy chọn | giữ khi còn dùng để so số đo [Mục tiêu] | chỉ chạy trên kịch bản tổng hợp đã qua `data/tools/check_scenario.py`; xóa tệp khi không dùng | không có lệnh xóa; nơi ghi do người chạy chọn | chưa thực thi (F24) |
| Dữ liệu đánh giá | `eval/cases/`, `eval/FROZEN.md`, `data/scenarios/` | giữ cùng kho mã để tái lập số đo [Mục tiêu] | không chứa dữ liệu cá nhân thật: chỉ dữ liệu tổng hợp, có datasheet ghi nguồn và giấy phép | datasheet có bước kiểm: `backend/tests/test_transparency_pack.py::test_datasheet_for_every_dataset` | đã thực thi |
| Tài khoản người dùng, gồm mã Telegram của đội trưởng (F15 T025) | `<state_dir>/accounts.json` (F26), ngoài kho mã | tới khi người dùng thôi nhiệm vụ, cộng 30 ngày [Mục tiêu] | khóa tài khoản (cờ `disabled`), rồi xóa dòng tài khoản khi hết hạn; nhật ký giữ mã người dùng theo hạn của nhật ký | máy chủ từ chối tài khoản có `disabled`; lệnh `cuunan-account` chưa có thao tác khóa hay xóa, phải sửa tệp bằng tay | chưa thực thi (F26) |
| Âm thanh tin thoại | bộ nhớ (`backend/src/cuunan/store/audio.py`), thêm thư mục `<state_dir>/audio` khi dùng kho bền (F05 US4); bảng `pii.audio` của lược đồ thí điểm | 30 ngày sau khi đóng sự vụ [Mục tiêu]; Vai A duyệt 23/12/2026 | xóa byte âm thanh và mục phiên âm của nó trong bộ đệm (`<state_dir>/asr_cache.json` khi dùng kho bền), giữ mã băm để đối chiếu; bản phiên âm đã che số theo hạn của tin gốc | quản trị thấy danh sách quá hạn (`GET /api/audio/overdue`) và ra lệnh xóa có lý do, có bản ghi `AUDIO_PURGED` (`backend/src/cuunan/service/voice.py`); lệnh xóa theo hạn xóa mọi âm thanh tới hạn kèm mục phiên âm của nó trong một lần. Chưa có lịch tự chạy | thực thi một phần (F20) |
| Phiên đăng nhập | cookie ký ở trình duyệt (F26) | 8 giờ (`session_ttl_h`) [Mục tiêu] | phiên hết hạn thì máy chủ từ chối | `backend/src/cuunan/auth/sessions.py` | đã thực thi |
| Phản ánh về dữ liệu cá nhân (F28 T073: chữ phản ánh đã che số, loại yêu cầu, kết quả, ghi chú) | bộ nhớ; `<state_dir>/store.sqlite`, phần `data_requests` | 12 tháng sau khi đóng phản ánh [Mục tiêu]; Claude đề xuất, Vai A duyệt 23/12/2026 | xóa dòng; nhật ký chỉ giữ mã phản ánh, loại, kết quả, không có chữ hay số | lệnh xóa theo hạn, cho phản ánh đã đóng quá 12 tháng; xóa cả số của người phản ánh. Chưa có lịch tự chạy | thực thi một phần (F28) |
| Thẻ gửi bàn 113 mô phỏng (F36: mã sự vụ, loại việc, mức, số người, vị trí, xã, giờ báo đầu) | bộ nhớ; `<state_dir>/store.sqlite`, phần `partner_handoffs` và `interop_sim_desk` | 30 ngày sau khi đóng sự vụ [Mục tiêu], cùng lúc với tin gốc; Claude đề xuất, chờ Vai A rà | xóa thẻ; sổ của bàn mô phỏng chỉ giữ mã tiếp nhận; nhật ký giữ mã thẻ, người duyệt, mã tiếp nhận, không có vị trí | lệnh xóa theo hạn (`backend/src/cuunan/service/retention.py`), kiểm ở `backend/tests/interop/test_handoff_visibility.py` | đã thực thi |

Bốn dòng cuối không thuộc tám loại bắt buộc. Hai dòng đầu trong số đó được ghi vì có thời hạn hoặc cơ chế xóa đã có trong mã; dòng phản ánh được ghi vì kênh phản ánh giữ dữ liệu cá nhân (F28 T073); dòng thẻ gửi bàn 113 mô phỏng được ghi vì thẻ mang vị trí của sự vụ (F36).

## Lệnh xóa theo hạn

Hai đường gọi, cùng một mã (`backend/src/cuunan/service/retention.py`), chỉ dành cho quản trị (`retention.run`):

- Máy chủ đã tắt: `uv run cuunan-retention` chỉ chạy thử và in số mục tới hạn; thêm `--apply --by <mã người quản trị>` thì
  xóa. Ở chế độ đăng nhập, mã đó phải là tài khoản quản trị đang dùng được. Lệnh chỉ làm việc với kho bền
  (`CUUNAN_STORE_BACKEND=sqlite`); kho bộ nhớ thì lệnh từ chối.
- Máy chủ đang chạy: `GET /api/retention` để xem trước, `POST /api/retention/apply` để xóa. Đĩa không ghi được thì câu trả
  lời là 503 kèm lý do: bản cũ còn trên đĩa, sửa ổ đĩa rồi gọi lại.

Lệnh làm và không làm những việc sau:

- Hạn tính từ lúc đóng sự vụ (đã xong hoặc đã bác bỏ). Sự vụ bị bác bỏ rồi mở lại thì tính lại từ lần đóng sau. Tách một
  tin khỏi sự vụ đã đóng thì hạn của các tin còn lại tính lại từ lúc tách. Thứ gì còn một sự vụ mở, một tin chưa thành
  sự vụ hay một phản ánh chưa tới hạn dùng tới thì được giữ.
- Mỗi lần xóa ghi đúng một bản ghi `RETENTION:PURGED`, chỉ có số đếm. Chạy thử không ghi gì.
- Dừng giữa chừng thì phần chưa xóa vẫn tới hạn, chạy lại là xóa nốt.
- Nội dung tin được thay bằng câu "[Nội dung tin đã xóa theo hạn lưu]". Mã tin, mức, trạng thái và các trường đã trích xuất
  thuộc dòng Sự vụ nên còn nguyên, kể cả ghi chú do cán bộ gõ khi gọi lại.
- Ghi chú của đội khi bấm nút cho một lệnh đã bị rút (`late_reports`, F29) xóa cùng nội dung tin, 30 ngày sau khi đóng sự vụ;
  còn lại đội, nút và giờ bấm.
- Không đụng tới bộ đệm kết quả mô hình, bản ghi phát lại, tài khoản và các phiên cũ trong `archive/`. Phiên cũ quá 30 ngày
  chỉ được đếm. Bộ đệm mô hình giữ cụm địa chỉ chép nguyên văn từ tin và câu tả ảnh.
- Tệp ảnh không thuộc tin nào của phiên đang dùng (làm mới dữ liệu demo và đặt lại phiên để lại) chỉ được đếm.
- Số do người dân ghi trong tin hay phản ánh xóa cùng tin hay phản ánh đó. Số do cán bộ gõ vào ghi chú không gắn với tin
  nào: giữ tới khi mọi tin và phản ánh đều tới hạn, lệnh báo còn bao nhiêu số như vậy.
- Phiên đang theo giờ kịch bản của trình phát lại thì hạn cũng tính theo giờ đó.

## Việc còn mở

- Vai A chọn cách chạy định kỳ (tác vụ hằng ngày của hệ điều hành, hay máy chủ tự chạy) và người chịu trách nhiệm. Chưa có
  lịch thì các thời hạn trên chỉ được giữ khi có người chạy lệnh.
- Vai A xác nhận tệp ảnh kèm tin theo hạn 30 ngày của tin gốc. Đặc tả F21 ghi ảnh theo thời hạn chung của dữ liệu cá nhân, và
  lệnh đang làm như vậy; quyết định ngày 23/12/2026 không nêu riêng ảnh.
- Vai A quyết việc xóa các phiên cũ trong `archive/`: chúng còn nguyên nội dung tin đã che số.
- Vai A quyết khi nào cất chuỗi nhật ký đang dùng ở bản thí điểm. Hiện chỉ có thao tác làm mới dữ liệu demo cất chuỗi, nên một
  máy chạy liên tục hơn 12 tháng sẽ giữ bản ghi quá hạn.

- Vai A chốt các thời hạn chưa duyệt: sự vụ, bộ đệm kết quả mô hình, bản ghi phát lại, dữ liệu đánh giá, tài khoản, phiên
  đăng nhập (F28 research.md, câu hỏi 1).
- Ẩn danh sự vụ sau 12 tháng: chưa làm vì thời hạn này chưa duyệt.
- Lược đồ thí điểm (`infra/db/schema.sql`) chưa có tác vụ xóa đọc `purge_after`.
- Thời hạn của nhật ký phụ thuộc điều khoản của Nghị định 53/2022/NĐ-CP, chưa xác minh (`tu-phan-loai-ai.md`, mục Việc
  chưa xác minh).
