# Nghiên cứu (Phase 0): F04 — Trình phát lại kịch bản thảm họa

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mỗi mục ghi Quyết định, Lý do, Phương án đã cân nhắc. Mọi dẫn chứng về mã là đọc mã ngày 10/12/2026; không chạy
bộ kiểm thử (máy thiếu bộ nhớ), chỉ chạy `data/tools/check_scenario.py` trên S1 (ĐẠT, 0 lỗi).

## R1. Kênh của tin phát lại

- **Quyết định**: tiêm với `Channel.REPLAY` (`"replay"`); giữ kênh gốc mô phỏng trong `ScenarioMessage.origin_channel`
  (mới) để bộ chấm và màn Diễn tập ghi "mô phỏng Zalo".
- **Lý do**: `docs/FEATURES.md` mục 3 (F04: "kênh `replay`") và `docs/kien-truc/README.md` mục 3; `Channel.REPLAY`
  đã có trong `backend/src/cuunan/domain/enums.py` và `web/src/lib/vocab.ts` đã dịch là "Phát lại". Tin phản hồi
  người dân đi theo kênh của tin đầu (`backend/src/cuunan/service/center.py:381`): khi F05 và F16 nối kênh thật,
  sự vụ phát lại mang kênh gốc "zalo" có thể gửi ra Zalo thật. Ngoài ra AG8 và nguyên tắc VII: tin tổng hợp không
  được trông như tin thật trên bàn trực.
- **Phương án đã cân nhắc**: giữ kênh gốc (hiện trạng, `backend/src/cuunan/replay/scenario.py:77`) để demo "nhìn như
  thật": bị loại vì hai lý do trên. Thêm cờ "tổng hợp" riêng mà vẫn giữ kênh gốc: bị loại vì phải sửa mọi chỗ đọc
  kênh (gửi tin, thống kê) để tránh gửi ra ngoài.
- **Ảnh hưởng**: lời dẫn demo nói "kênh Phát lại (mô phỏng Zalo, SMS, tổng đài)". Câu hỏi cho trưởng nhóm.

## R2. Tiêu chí 2: "giống hệt nhau, trừ mã phiên"

- **Quyết định**: so mọi trường của `RawMessage` trừ `msg_id` (sinh bằng `new_id` ngẫu nhiên,
  `backend/src/cuunan/domain/models.py:42-44`, `:63`) và mã phiên phát lại (GĐ1); so cả thứ tự. Kiểm thử chạy hai
  `CommandCenter` mới, mỗi cái một lượt `run_sync`.
- **Lý do**: trình phát không dùng số ngẫu nhiên; thứ tự là `(t_offset_s, msg_id)` (`scenario.py:83`); giờ nhận là
  `base_time + t_offset_s`; `contact_ref` là băm SHA-256 ổn định của số (`backend/src/cuunan/nlp/normalize.py:102-104`,
  `:118-122`). `seed` 20251119 trong `scenario.json` là hạt giống của bước sinh dữ liệu; mọi phần ngẫu nhiên thêm sau
  này (xáo nhịp trong diễn tập) chỉ lấy từ hạt giống đó.
- **Phương án đã cân nhắc**: sinh `msg_id` tất định từ mã tin kịch bản: bị loại vì đổi hợp đồng chung của F01, F05
  (mã tin của cổng là duy nhất toàn hệ thống); `source_ref` đã mang mã tin kịch bản.

## R3. Lỗi hai lượt cùng sống sau dừng rồi bấm lại

- **Hiện trạng**: `_stop` là một `threading.Event` dùng chung (`runner.py:33`); `stop()` đặt cờ, `join(timeout=5)`
  rồi đặt `running=False` dù luồng còn sống (`runner.py:57-61`); `start()` xóa cờ (`runner.py:53`). Khi cổng xử lý
  một tin lâu hơn 5 giây (mô hình cục bộ trên máy yếu), luồng cũ thoát khỏi `join`, cờ bị xóa, luồng cũ chạy tiếp
  cùng luồng mới. Lần tái hiện của phiên đối chiếu độc lập ngày 10/12/2026 cho kết quả này; chỉ dùng làm gợi ý.
- **Quyết định**: cờ dừng riêng cho mỗi lượt (tạo mới trong `start()`, truyền vào `_loop`); `threading.Lock` quanh
  `start()` và `stop()`; `start()` từ chối khi luồng cũ `is_alive()`; `stop()` chỉ đặt `running=False` khi luồng đã
  ngừng, nếu chưa thì trạng thái có `stopping=True` và API trả trạng thái đó; luồng tự đặt `running=False` khi thoát.
- **Phương án đã cân nhắc**: `join()` không giới hạn: bị loại vì chặn luồng xử lý yêu cầu HTTP khi mô hình treo.
  Hàng đợi lệnh một luồng điều khiển: đúng nhưng nặng so với GĐ0; để dành nếu GĐ1 thêm tạm dừng và tua làm phức tạp.

## R4. Phát lần hai trên cùng kho

- **Hiện trạng**: lượt hai thêm tin vào kho cũ (S1 hai lần: tin gộp vào sự vụ cũ) và đặt đồng hồ về giờ gốc 2025,
  nên thời điểm nhật ký đi lùi so với lượt trước hoặc với tin thử gửi qua form theo giờ thật. Màn Diễn tập chỉ dặn
  "khởi động lại backend" (`web/src/components/console/replay-view.tsx:166-168`).
- **Quyết định GĐ0**: từ chối khi trình phát đã có lượt trên trung tâm này, hoặc khi `at` của bản ghi nhật ký mới
  nhất muộn hơn `base_time` của kịch bản; lời từ chối: "Kho đã có dữ liệu, phát lại sẽ làm đồng hồ lùi. Khởi động lại
  máy chủ để diễn tập sạch". **GĐ1**: lệnh "phiên diễn tập mới" (AC-F04-24) lưu trữ nhật ký cũ, làm trống kho, giữ
  `_seq` của `MemoryStore` để bàn trực đang mở không mất sự kiện.
- **Lưu ý**: khi bật `CUUNAN_PERSIST_LEDGER` (mặc định tắt, `backend/src/cuunan/config.py:41`), nhật ký được nạp lại
  từ `.state/ledger.jsonl` lúc khởi động (`backend/src/cuunan/ledger/ledger.py:44-49`), nên khởi động lại không làm
  sạch. Quickstart và quy trình demo giữ mặc định tắt; lời từ chối nhắc điều này.
- **Phương án đã cân nhắc**: làm mới kho ngay ở GĐ0: bị loại vì phải đụng `CommandCenter`, đồ thị có checkpoint và
  luồng sự kiện SSE trong lúc đóng băng mã; từ chối là thay đổi nhỏ, an toàn.

## R5. Đo "lệch ≤ 1 giây mỗi tin" mà không chạy S1 35 phút

- **Quyết định**: hai kiểm thử. (a) Hàm chờ giả: trình phát nhận `monotonic` và `wait` làm tham số; phát cả S1 ở 60x
  tức thì, khẳng định thời gian chờ được yêu cầu cho mỗi tin bằng `t_offset_s / 60` trừ thời gian đã trôi, thứ tự
  đúng. (b) Thời gian thực: kịch bản nhỏ 5 tin cách nhau 60 giây ở 60x (khoảng 4 giây), đo `max_lag_s` ≤ 1 giây.
  Số đo trên laptop demo ghi ở quickstart (T051) với nhãn `[Đã đo: …]`.
- **Lý do**: S1 dài 127.251 giây kịch bản, ở 60x là khoảng 35 phút, quá dài cho CI; khoảng cách nhỏ nhất giữa hai tin
  S1 là 272 giây (4,5 giây ở 60x) nên bộ quy tắc xử lý kịp.
- **Phương án đã cân nhắc**: chạy S1 ở 2000x trong CI: không đo đúng nhịp 60x; khóa thời gian bằng thư viện ngoài:
  bị loại vì thêm phụ thuộc.

## R6. Kiểm thử OFFLINE

- **Quyết định**: trong kiểm thử, thay `socket.socket.connect` và `socket.create_connection` bằng hàm ném lỗi
  (`monkeypatch`), rồi phát S1 với cấu hình OFFLINE, nhà cung cấp `none`. Khẳng định 77 tin, 0 lỗi.
- **Lý do**: thư viện chuẩn, không phụ thuộc mới; bắt cả lời gọi mạng ẩn (tải mô hình, gọi dịch vụ địa chỉ).
- **Phương án đã cân nhắc**: chạy trong container không mạng: bị loại vì CI hiện không có bước đó và máy dev yếu.

## R7. Bộ chấm GĐ1

- **Quyết định**: thêm móc sau mỗi lần tiêm để chụp mức của sự vụ chứa tin vừa tiêm; nhãn "mức tại thời điểm tin
  đến" chấm theo ảnh chụp. Giữ nguyên tên khóa cũ của `evaluate()` (CI và slide đang đọc); thêm khóa mới (xem
  `contracts/replay-cli.md`). F1 từng trường tính trên các tin có nhãn; tỷ lệ phân loại thiếu P1 = số tin nhãn P1 mà
  hệ thống xếp thấp hơn P1 chia số tin nhãn P1. Kappa và băm viết bằng thư viện chuẩn.
- **Lý do**: `evaluate()` hiện chấm trên trạng thái cuối (`evaluate.py:39-49`), lệch với định nghĩa nhãn; issue #13
  mục 8 cần "số ca thật bị hạ mức vì bị nghi là giả".
- **Phương án đã cân nhắc**: chấm bằng nhật ký sau khi phát: được, nhưng phụ thuộc định dạng bản ghi của F02 đang đổi;
  dùng lại kiểm toán của F02 (tiêu chí số 16 của F02) khi có.

## R8. Dời sang GĐ1

- **Tạm dừng, tua** (mô tả F04 có): bảng giai đoạn của `docs/FEATURES.md` mục 2 chỉ đòi "Kịch bản S1, 60–80 tin,
  1x–600x" ở GĐ0; demo 12/12 không cần.
- **Đồng hồ chạy tiếp sau khi phát xong**: hiện đồng hồ đứng ở giờ tin cuối; chỉ ảnh hưởng thời gian chờ hiển thị
  sau khi phát xong; tác vụ định kỳ thuộc F03.
- **Cờ `--warm-cache`** (khai mà không dùng, `backend/src/cuunan/replay/cli.py:30`): bộ đệm đã được ghi khi chạy
  `cuunan-replay --provider ollama`; quickstart dùng lệnh đó. GĐ1 hoặc bỏ cờ, hoặc nối cờ với lệnh trên.
- **Kiểm vai `quan_tri`**: API hiện chỉ nghe ở máy cục bộ khi demo; F26 (PR #11) cung cấp vai.

## R9. Bộ kịch bản có thật khác bản 10/12 (thêm ngày 24/12/2026)

Đếm ở commit 50a9fbf4 bằng cách đọc tệp; với S2 và S4 chỉ lấy số đếm, tên trường và băm.

| Mã | Bản 10/12/2026 (theo đề án D1) | Có trong kho | Vai trò | Tin / sự vụ vàng |
|---|---|---|---|---|
| S1 | Đông Đắk Lắk 11/2025 | `S1-dong-dak-lak-2025-11` | phát triển | 77 / 52 |
| S2 | Thái Nguyên 10/2025, giữ riêng | `S2-yagi-bac-bo-2024-09`: lũ sau bão Yagi 9–11/9/2024 | giữ riêng | 109 / 74 |
| S3 | Bão Yagi 9/2024 | `S3-lu-mien-trung-2025-10`: lũ miền Trung 26/10–5/11/2025 | hiệu chuẩn | 120 / 79 |
| S4 | Mưa lớn TP.HCM 9/2026 | `S4-ngap-ha-noi-2025-09`: ngập Hà Nội 30/9–1/10/2025 | giữ riêng | 108 / 71 |

- **Lý do đổi**: không tài liệu hay commit nào trong kho ghi lý do. Spec này chỉ chép lại cái đang có. Đề án
  (`docs/DE-AN-SAN-PHAM.md`, trình phát lại và D1) cùng spec F09, F12, F35 còn ghi tên cũ.
- **Nhãn**: nhãn của S1 đến S4 được gán với sự trợ giúp của AI và chưa có người thứ hai rà; chưa có kappa.
- **Thứ tự đóng băng**: bản 10/12 đòi ghi băm trước khi ai chỉnh quy tắc. Điều đó không xảy ra. S2 và S4 đã đo thăm dò hai
  lần ngày 17/12 (`eval/PROTOCOL.md` mục 7.1), luật được chỉnh ngày 17/12 và 19/12, sổ `eval/FROZEN.md` lập ngày 24/12. Điều
  kiểm được từ lịch sử git: tệp S2 và S4 không đổi từ commit tạo ra chúng (b2df38e2, 8df60f96). Vì vậy AC-F04-18 nay theo
  giao thức Vai A duyệt ngày 24/12: chốt luật rồi đo mỗi tập giữ riêng đúng một lần.
- **Mã hộ**: không kịch bản nào có `household_id` trước ngày 24/12. S1 và S3 đã thêm (T030); S2 và S4 đóng băng nên không
  thêm.
- **Bốn loại tin sai ở S2**: nhãn đánh dấu 8 tin sai, không ghi loại. Tìm bằng máy không có cặp tin nào gần giống nhau (độ
  trùng từ ≥ 0,8), nên không có dấu hiệu của tin nhắn đồng loạt. Không kết luận được ba loại kia nếu không đọc tin.
- **Một số điện thoại báo cho hai hộ**: 0 trường hợp ở cả bốn kịch bản. Thêm vào S1 thì đổi tin, làm bộ đệm mô hình 77/77 và
  các số đã công bố trên S1 không còn khớp, nên tách thành T053 chờ Vai A.
- **Phương án đã cân nhắc**: sửa S2, S4 tại chỗ để đủ trường: bị loại vì phá băm đã đăng ký. Bỏ các yêu cầu còn thiếu khỏi
  spec: bị loại vì che mất phần chưa làm; để `xfail(strict=True)` trỏ tới T031, T032, T053 và ghi T054 cho Vai A quyết.
