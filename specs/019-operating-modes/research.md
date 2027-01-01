# Nghiên cứu (Phase 0): F19 — Chế độ vận hành ONLINE, DEGRADED, OFFLINE

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Đối chiếu mã**: commit `f79e2cc` (đọc mã); nhánh `feat/goong-geo` cho mục R8

Mỗi mục có câu hỏi, quyết định, lý do và phương án đã loại.

## R1. Ba câu làm rõ của spec

- **Hiện trạng**: spec nháp có ba câu hỏi chờ trả lời. Tiến chỉ định ở #2 (10/12) làm plan ngay, chỗ spec cần sửa thì sửa
  trong cùng PR và ghi vào mô tả PR. README của bộ spec mục 8 dùng cách "câu hỏi mở kèm giả định mặc định".
- **Quyết định**: ghi ba giả định mặc định vào mục Clarifications của spec (phiên 2026-12-10):
  1. quyền theo hướng đổi (phương án B): hạ do `truc_xa`, `chi_huy`, `quan_tri`; nâng chỉ `chi_huy`, `quan_tri`;
     `doi_truong` không đổi; tác nhân hệ thống chỉ hạ;
  2. DEGRADED ở GĐ0 giữ như mã hiện tại; phân đường theo độ dài ở GĐ1;
  3. mô hình cục bộ ghim theo D5; quá 60 giây thì chỉ chạy 1 đến 2 tin trực tiếp, còn lại từ bộ đệm.
- **Lý do**: (1) hạ chế độ bớt đường dữ liệu ra ngoài và là việc cần nhanh khi mất mạng; nâng mở đường gửi văn bản lên
  đám mây nên cần người chịu trách nhiệm (AG3, AG6). (2) Demo 12/12 chạy cố định ở OFFLINE (D8), chưa có số đo độ dài tin.
  (3) D5 đã chốt mô hình; ADR-0006 đã nói rõ cách trình diễn khi mô hình chậm.
- **Đã loại**: (1) phương án A (chỉ chỉ huy đổi cả hai hướng): cán bộ trực không hạ được khi mất mạng lúc chỉ huy vắng;
  phương án C (đổi tự do ở GĐ0): story công tắc đã sang GĐ1 nên không cần. (2) phương án B (phân đường ngay ở GĐ0): không
  có số đo, không kịp trước giờ đóng băng. (3) dùng bộ đệm cho mọi tin: mất khoảnh khắc giám khảo nhắn thử.
- **Nếu Tiến hoặc Minh đổi**: sửa mục Clarifications, bảng quyền ở data-model.md mục 4 và kiểm thử T007.

## R2. Chế độ lúc chạy nằm ở đâu?

- **Hiện trạng**: `Settings` là đối tượng cấu hình dùng chung qua `get_settings()` có `lru_cache`
  (`backend/src/cuunan/config.py`). Dịch vụ trích xuất đọc `self._s.mode` ở mỗi tin
  (`backend/src/cuunan/extraction/service.py:171`, `:186`).
- **Quyết định**: thêm `ModeState` (mới, `backend/src/cuunan/modes/state.py`) giữ chế độ hiệu lực sau một khóa
  `threading.Lock`. `CommandCenter` tạo một `ModeState` từ `Settings.mode` khi khởi động và truyền cho dịch vụ trích xuất,
  API và (sau khi gộp nhánh bản đồ) dịch vụ bản đồ. `Settings.mode` chỉ còn nghĩa là "chế độ khi khởi động".
- **Lý do**: một nơi giữ giá trị (FR-001); đổi giá trị có khóa và có bản ghi; kiểm thử tạo `ModeState` riêng mà không
  phải sửa cấu hình dùng chung.
- **Đã loại**: (a) gán thẳng `settings.mode = …`: `Settings` của pydantic-settings không được thiết kế để sửa lúc chạy,
  không có khóa, không có chỗ ghi nhật ký, và `lru_cache` làm mọi kiểm thử dùng chung một đối tượng; (b) lưu chế độ vào tệp
  để qua được lần khởi động: trái AC-F19-10 (khởi động lại về chế độ cấu hình).

## R3. Hai lệnh đổi chế độ gần như cùng lúc

- **Quyết định**: lệnh đổi mang `from_mode` (chế độ người bấm đang thấy). `ModeState.compare_and_set(from_mode, to_mode)`
  trong khóa: khớp thì đổi và ghi `MODE:DOI`; không khớp thì không đổi, ghi `MODE:XUNG_DOT` và API trả 409 kèm chế độ
  hiện tại. Lệnh có `to_mode` trùng chế độ hiện tại trả 200, không đổi gì và không ghi bản ghi.
- **Lý do**: AC-F19-09 cần kết quả cuối rõ ràng và cả hai lần đổi đều có bản ghi. So rồi đặt cho đúng điều đó; người
  thua thấy ngay chế độ mới trên giao diện và quyết lại.
- **Đã loại**: (a) lệnh sau ghi đè lệnh trước: hai người tưởng mình thắng; (b) khóa phiên đổi chế độ theo người: phức tạp,
  không cần cho một xã.

## R4. Ghi chế độ vào nhật ký

- **Hiện trạng**: F02 ghi "Ghi chế độ vận hành vào từng bản ghi (F19)" ở mục Ngoài phạm vi của nó. Hợp đồng
  `DecisionLogEntry` không có trường chế độ; F02 đang đổi dạng chuẩn hóa để thêm `approver_id`, `inputs_hash`.
- **Quyết định**: không thêm trường vào hợp đồng nhật ký. Chế độ tại mọi bản ghi suy ra được từ chuỗi: một bản ghi
  `MODE:KHOI_DONG` khi `CommandCenter` khởi tạo và một bản ghi `MODE:DOI` cho mỗi lần đổi; bản ghi đứng sau thuộc chế độ
  của bản ghi `MODE:*` gần nhất trước nó. Bản ghi EXTRACT, nơi chế độ quyết định đường xử lý, thêm khóa `mode` trong
  `payload` (FR-015).
- **Lý do**: không chạm dạng chuẩn hóa của F02 nên chuỗi cũ không đứt; `payload` là từ điển tự do nên thêm khóa không
  phải đổi hợp đồng.
- **Rủi ro**: bản ghi khởi động làm tăng số bản ghi của mọi lần chạy, nên các kiểm thử đang so số bản ghi phải sửa trong
  cùng thay đổi (T016).
- **Đã loại**: thêm trường `mode` cấp cao vào `DecisionLogEntry`: đổi dạng chuẩn hóa, chồng lên việc của F02.

## R5. Chặn kết nối ra ngoài trong kiểm thử

- **Quyết định**: fixture trong tệp kiểm thử thay `socket.socket.connect` và `socket.create_connection` bằng hàm chỉ cho
  phép địa chỉ loopback (`127.0.0.1`, `::1`, `localhost`) và đếm mọi lần thử khác. Kiểm thử phát S1 đầu cuối dưới fixture
  và khẳng định số lần thử bằng 0.
- **Lý do**: không thêm phụ thuộc (CC-09); đủ bắt httpx và SDK đám mây vì cả hai đi qua `socket`. Phía trình duyệt đã có
  cách chặn yêu cầu ra ngoài trong `web/e2e/smoke.spec.ts`.
- **Đã loại**: gói chặn mạng cho pytest: thêm phụ thuộc chỉ để làm việc mười dòng mã làm được; tắt card mạng trong CI:
  không làm được trên máy CI.

## R6. DEGRADED ở GĐ1

- **Quyết định**: ở DEGRADED, tin đã che có độ dài không quá `degraded_cloud_max_chars` đi mô hình đám mây nhỏ (qua
  POL-003); tin dài hơn đi mô hình cục bộ; không có mô hình cục bộ thì bộ quy tắc. Không leo mô hình lớn. Ngưỡng mặc định
  280 ký tự [Mục tiêu], chọn lại bằng số đo phân bố độ dài tin S1 và S2 (T025).
- **Lý do**: đúng bảng chế độ của tài liệu kiến trúc (đám mây cho văn bản ngắn khi chỉ có 4G); quy tắc tất định, LLM không
  chọn đường (CC-04).
- **Phụ thuộc**: cần hai máy khách cùng lúc. PR #28 thêm nhà cung cấp tương thích OpenAI cho F07; nhà cung cấp đó cũng
  được coi là đám mây.
- **Đã loại**: phân đường theo độ tin cậy của mô hình nhỏ: phải gọi đám mây trước mới biết, tốn băng thông 4G.
- **Số đo chọn ngưỡng (T025, 18/12/2026)**: độ dài tin sau khi che như cổng tiếp nhận (số điện thoại thành `[SĐT]`, rồi
  `mask_for_external`), đo trên bốn kịch bản tổng hợp trong `data/scenarios/`. [Đã đo: dữ liệu tổng hợp, chưa phải tin
  thật; S1 đã dùng để chỉnh quy tắc.]

  | Kịch bản | Số tin | Trung vị | p90 | p95 | Lớn nhất | ≤ 240 | ≤ 280 | ≤ 320 |
  |---|---|---|---|---|---|---|---|---|
  | S1 Đông Đắk Lắk 11/2025 | 77 | 166 | 311 | 427 | 457 | 87% | 90% | 91% |
  | S2 Yagi Bắc Bộ 9/2024 | 109 | 147 | 200 | 317 | 427 | 94% | 94% | 96% |
  | S3 lũ miền Trung 10/2025 | 120 | 167 | 213 | 438 | 557 | 92% | 92% | 92% |
  | S4 ngập Hà Nội 9/2025 | 108 | 158 | 215 | 418 | 532 | 94% | 94% | 94% |
  | Cả bốn | 414 | 161 | 220 | 389 | 557 | 92% | 93% | 94% |

  Phân bố có một khoảng trống: từ 240 tới 320 ký tự gần như không có tin nào. Cả 29 tin dài hơn 280 ký tự đều là bản
  ghi tổng đài (29 trên 30 bản ghi). Không có tin Zalo, SMS hay web nào vượt ngưỡng. Vì vậy giữ ngưỡng **280**:
  - tin nhắn của người dân đi đám mây nhỏ;
  - bản ghi tổng đài dài, vốn tốn băng thông 4G nhất, ở lại máy.

  `degraded_cloud_max_chars` mặc định đúng số này. Chọn lại khi có tin thật của thí điểm.

## R7. Tự hạ chế độ và nâng lại

- **Quyết định**: bộ theo dõi dò một địa chỉ cấu hình mỗi `mode_probe_interval_s` (15 giây [Mục tiêu]) khi chế độ
  khác OFFLINE, và cả khi OFFLINE nếu chính bộ theo dõi đã hạ chế độ (`changed_by` là `system:mode-monitor`); người chọn
  OFFLINE thì không dò. Lời dò không mang dữ liệu và là kết nối ra ngoài duy nhất ở OFFLINE (FR-005). Sửa theo câu Q3
  của F34 (PR #38): trước đây ghi "chỉ khi chế độ khác OFFLINE", nên sau khi tự hạ thì không bao giờ có đề nghị nâng lại. Ba lần dò lỗi liên tiếp thì hạ thẳng về OFFLINE qua POL-013 với tác nhân hệ thống `mode-monitor`. Không bao
  giờ tự nâng. Sau `mode_upgrade_stable_min` phút (10 phút [Mục tiêu]) dò thành công liên tục, giao diện hiện đề nghị nâng
  lại; `chi_huy` hoặc `quan_tri` bấm mới nâng.
- **Lý do**: mất hẳn mạng thì đường 4G của DEGRADED cũng hỏng, nên hạ thẳng về OFFLINE là an toàn và đơn giản; DEGRADED
  là chế độ người chọn khi biết chỉ còn 4G. Không tự nâng và có khoảng ổn định thì không "nhấp nháy" (AC-F19-14).
- **Luật A5**: bộ theo dõi nhận hàm dò từ ngoài vào; bản mô phỏng mất mạng (T022) ghi "mô phỏng" trên giao diện.
- **Đã loại**: tự hạ từng bậc ONLINE → DEGRADED → OFFLINE: thêm một nhịp chờ khi đã mất hẳn mạng.

## R8. Dịch vụ bên thứ ba và cờ `geo_live_in_degraded`

- **Hiện trạng**: nhánh `feat/goong-geo` (PR #16) có cổng `configured()` trong `backend/src/cuunan/geo/service.py`: chỉ
  gọi trực tiếp khi `geo_provider=goong`, có khóa và chế độ là ONLINE, hoặc DEGRADED khi cờ `geo_live_in_degraded` bật (mặc
  định tắt). Luật POL-007 trên nhánh đó cũng chặn ở OFFLINE và ở DEGRADED khi cờ tắt.
- **Quyết định**: F19 giữ quy tắc "chỉ ONLINE" của #13 mục 6.3: cờ để mặc định tắt và không bật trong cấu hình demo. Sau
  khi gộp nhánh, cổng đọc `ModeState` thay `s.mode` (T027) để công tắc lúc chạy có hiệu lực.
- **Lý do**: cờ tắt thì hành vi của nhánh khớp AC-F19-17; F19 không sửa luật của người khác.
- **Ghi chú**: nếu nhóm muốn bật cờ ở DEGRADED thì phải sửa AC-F19-17 của spec này trước.

## R9. Số luật POL-013 và story công tắc sang GĐ1

- **Hiện trạng**: POL-007 dành cho luật bản đồ của nhánh `feat/goong-geo`; F18 giữ POL-008 đến POL-010 và ghi POL-011
  cho luật đặt lại demo (D4); F32 giữ POL-012. `docs/POLICY.md` là sổ đăng ký mã (D4).
- **Quyết định**: F19 dùng POL-013. Số này đã được F18 xác nhận trong bảng mã luật của spec F18 (PR #19), nên không
  còn là số tạm; T014 chỉ ghi dòng vào sổ. Story công tắc tay (User Story 3) để GĐ1.
- **Lý do**: số kế tiếp chưa ai giữ. Công tắc cần loại hành động mới, luật mới, API và giao diện (khoảng 13 giờ), trong
  khi đường găng trước giờ đóng băng đã kín và demo chạy cố định ở OFFLINE (README mục 4.1, D8).
- **Đã loại**: dùng chung POL-003 cho việc đổi chế độ: POL-003 là luật về dữ liệu cá nhân gửi đám mây, khác mục đích.

## R10. Chất lượng phát hiện mất mạng của bộ theo dõi (01/01/2027)

- **Câu hỏi**: vì sao ba lần lỗi, nhịp 15 giây, chờ ổn định 10 phút? Mạng chập chờn thì bao lâu hạ nhầm một lần?
- **Cơ sở**: Chen, Toueg và Aguilera (2002) đo một bộ phát hiện lỗi bằng hai thứ: phát hiện lỗi thật nhanh tới đâu, và tránh
  báo nhầm tốt tới đâu. Hai điều này kéo ngược nhau, nên phải nói rõ cả hai.
- **Cách đo**: chạy chính `ConnectivityMonitor` với hàm dò giả rớt ngẫu nhiên, 300 lần mỗi mức, đối chiếu công thức số lần
  thử trung bình tới k lần lỗi liên tiếp: (1 − p^k) / ((1 − p) · p^k). Lần chạy lệch công thức tối đa 9%.

| Tỷ lệ lời dò bị rớt dù mạng còn | Trung bình giữa hai lần hạ nhầm, k = 3 | Nếu k = 2 | Nếu k = 4 |
|---|---|---|---|
| 10% | 4,6 giờ | 0,5 giờ | 46 giờ |
| 30% | 13 phút | 3,6 phút | 44 phút |

- **Phát hiện mất mạng thật**: 30–45 giây khi lời dò lỗi ngay, 45–60 giây khi mỗi lời dò phải chờ hết 5 giây.
- **Kết luận**: giữ k = 3. k = 2 hạ nhầm nhiều gấp mười lần ở mạng rớt 10%; k = 4 phát hiện chậm thêm 15–20 giây. Hạ nhầm
  là hướng an toàn vì OFFLINE vẫn chạy đủ bằng quy tắc và mô hình cục bộ. Không đổi tham số nào.
- **Hệ quả cần biết**: đề nghị nâng lại cần 40 lời dò tốt liền nhau. Ở mạng rớt 10%, mỗi khoảng 10 phút chỉ có 1,5% cơ hội đạt, nên
  máy gần như không tự đề nghị; người chỉ huy vẫn nâng tay được.
- **Giới hạn**: coi các lời dò rớt độc lập. Mạng thật rớt theo cụm, nên số giờ thật sẽ khác.

Nguồn: W. Chen, S. Toueg, M. K. Aguilera. On the quality of service of failure detectors. IEEE Transactions on Computers 51(5), 561–580, 2002. https://doi.org/10.1109/TC.2002.1004595
