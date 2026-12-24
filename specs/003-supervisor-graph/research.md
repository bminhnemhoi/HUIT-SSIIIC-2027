# Nghiên cứu (Research): F03 — Supervisor: đồ thị xử lý có điểm lưu trạng thái và điểm dừng chờ người duyệt

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-10

Mỗi mục ghi: quyết định, lý do, phương án đã cân nhắc. Số dòng mã theo commit `f79e2cc`.

## R1. Ba câu làm rõ và giả định mặc định

**Quyết định**:

1. Phương án C: GĐ0 rơi về bộ quy tắc như hiện tại; GĐ1 thử lại tối đa 2 lần rồi dùng bộ quy tắc và đưa tin vào hàng
   "Cần người xem".
2. 12/12 theo phương án C, không đổi mã; GĐ1 theo phương án A, điểm lưu và kho bằng SQLite.
3. 12/12 dùng hàng duyệt `REVIEW` đã có. Danh sách lỗi trích xuất kèm lý do là việc GĐ1.

**Lý do**: Tiến chỉ định ở #2 làm plan ngay và sửa spec trong cùng PR. Minh chưa trả lời, nên đây là giả định mặc định,
đổi được bằng góp ý trên PR #7.

- Câu 1: spec F07 (PR #20) đã chốt phương án C và ghi "trưởng nhóm xác nhận cùng câu hỏi 1 của F03". F07-T041 làm phần
  thử lại và trả tín hiệu; F03 chọn khác thì F07 phải làm lại. README của bộ spec mục 8.2 ghi "câu hỏi 1 của F03 (phương án
  C) quyết định cách F07 dự phòng ở GĐ1".
- Câu 2: README mục 4.1 không có việc F03 trước giờ đóng băng. ADR-0005 chọn SQLite cho demo và GĐ1, kèm điểm lưu SQLite
  của LangGraph.
- Câu 3: hàng duyệt đã chạy (`center.py:411-420`, `/api/reviews`); thêm hàng mới trước đóng băng là mã mới.

**Phương án đã cân nhắc**: B cho câu 1, loại vì bỏ đường dự phòng làm mất sàn P1 khi mô hình hỏng; A cho câu 2 ở 12/12,
loại vì phải viết bản SQLite của kho trước đóng băng.

## R2. Việc GĐ0 và việc đã có chủ

**Quyết định**: F03 GĐ0 chỉ có kiểm thử khóa (T001, T002, T003, T009), kiểm thử tác vụ định kỳ (T010) cùng đối chiếu mã
ứng viên (T015), và đo S1 (T024, T025). Việc liên quan đã có chủ ở gói khác, F03 chỉ dẫn mã:

| Việc | Chủ | Mã việc |
|---|---|---|
| Thử lại tối đa 2 lần, tín hiệu "cần người xem" | F07 | F07-T041 |
| Gọi mô hình ngoài khóa kho trong luồng tiếp nhận | F07, làm cùng chủ F03 | F07-T043 |
| Khóa chống lặp của bản ghi nhật ký | F02 | F02-T045 |
| Bước đề xuất không tự leo thang P1 thiếu đội | F01 | F01-T009, F01-T010 |
| Tác vụ định kỳ gọi I4, I5 (mã ứng viên) | mã trên nhánh sửa lỗi GĐ0, ghi theo F01-T025 | F03 đối chiếu ở T015 |
| Hàng đợi tiếp nhận và tiến trình nền | F05 | hợp đồng `intake-gateway.md` của F05 |

**Lý do**: tránh làm hai lần; F01 (spec mục phối hợp) và F04 (spec mục phụ thuộc) giao tác vụ định kỳ cho F03.

## R3. Hàng "Cần người xem" và hàng duyệt `REVIEW`

**Quyết định**: hàng "Cần người xem" là danh sách `NeedsReviewItem` riêng, không phải một trạng thái sự vụ. Mỗi mục trỏ
tới tin gốc và sự vụ (nếu đã có), mang lý do và số lần thử. Khi mục được thêm:

- sự vụ chưa là P1 chuyển `TRIAGED → REVIEW` qua hàm chuyển trung tâm, nên cũng có mặt ở hàng duyệt của F13;
- sự vụ P1 giữ trạng thái và chỗ ở hàng P1, kèm ghi chú "kết quả từ bộ quy tắc, cần người xem" (F07 spec, bảng trạng
  thái).

Lý do gồm `sai_cau_truc`, `sai_nghia`, `het_thoi_gian`, `loi_mo_hinh`, `diem_luu_hong`; từ 24/12/2026 thêm bốn lý do của tin
thoại (F20): `chua_bat_nhan_dang`, `khong_nghe_ra`, `tin_thoai_qua_lon`, `khong_co_am_thanh`.

**Lý do**: AC-F03-02 đòi tin vào hàng; đưa P1 sang `REVIEW` thì P1 rời hàng điều động (đúng lỗi an toàn 1 ở README mục
4.1). Tách danh sách khỏi trạng thái giữ được cả hai.

**Phương án đã cân nhắc**: dùng `REVIEW` cho mọi mức, loại vì làm P1 rời bước đề xuất điều động.

## R4. Lưu bền: SQLite theo ADR-0005

**Quyết định**: GĐ1 thêm bản `store/sqlite.py`, kế thừa `MemoryStore` và chép thay đổi xuống đĩa khi nhả khóa kho (sửa
17/12/2026 khi làm T017: bản đầu dự kiến giao diện `store/base.py` riêng và cột khóa để tìm; kho vài trăm sự vụ tìm trong
bộ nhớ nên không cần). Mỗi dòng giữ JSON của hợp đồng Pydantic. Điểm lưu dùng `SqliteSaver` của `langgraph-checkpoint-sqlite`, tệp
riêng. Kho dữ liệu cá nhân ở tệp riêng để không lẫn vào bản sao lưu hay tệp xuất. Cấu hình `store_backend`,
`checkpoint_backend`: `memory` (mặc định cho kiểm thử và trình phát lại) hoặc `sqlite`.

Spec F05 (PR #23) dự kiến hàng đợi Postgres ở GĐ1, còn ADR-0005 ghi Postgres là tùy chọn. Nếu nhóm chốt Postgres theo F05,
F03 thêm bản Postgres cùng giao diện và dùng `PostgresSaver`, không đổi mã nghiệp vụ. Đây là điểm cần Tiến chốt
(mô tả PR #7).

**Lý do**: ADR-0005 đã chấp nhận; gói điểm lưu SQLite đã có trong phụ thuộc; demo chạy bằng một tệp, không cần Docker.

**Phương án đã cân nhắc**: dựng lại sự vụ từ nhật ký (phương án B của câu 2), loại vì bản ghi nhật ký không mang đủ trạng
thái sự vụ; lưu ảnh chụp toàn bộ kho ra JSON sau mỗi thao tác, loại vì ghi lại cả kho mỗi tin và dễ hỏng khi tắt giữa
chừng.

## R5. Khóa chống lặp khi nút áp dụng chạy lại

**Quyết định**: theo F02 research D12: nút áp dụng truyền khóa "{thread_id}:{node}:{plan_id hoặc incident_id}" cho
`ledger.append`; khóa đã có thì nhật ký trả bản ghi cũ. Tác dụng phụ kiểm khóa trước khi chạy:

- giao đội: `apply_plan_decision` đã bỏ qua sự vụ không còn `PROPOSED` (`center.py:683-684`); thêm kiểm khóa cho bản ghi
  `PLAN:*`;
- tin người dân: `_send` nhận khóa "{thread_id}:{template_id}:{incident_id}", đã gửi thì bỏ qua.

Duyệt đồng thời: `decide_plan` giữ khóa kho khi đổi trạng thái phương án; người sau nhận 409 "Phương án này đã có quyết
định".

**Lý do**: điểm lưu ghi sau khi nút xong, nên nút sau `interrupt()` có thể chạy lại nếu tiến trình chết giữa tác dụng phụ
và điểm lưu (hiến pháp nguyên tắc V).

## R6. Dựng lại luồng đang chờ; điểm lưu hỏng

**Quyết định**: khi khởi động với kho SQLite, bàn trực dựng lại `_plan_threads` từ phần `plan_threads` của kho và
`_review_open` từ các sự vụ `REVIEW`. Đọc điểm lưu của một luồng lỗi thì không đoán: sự vụ liên quan vào hàng "Cần người
xem" với lý do `diem_luu_hong`, phương án giữ `DE_XUAT` nhưng chỉ được trả về hàng chờ (`PROPOSED → TRIAGED` là quyền của
người chỉ huy, hệ thống không tự lùi trạng thái), rồi chỉ huy lập phương án mới.

Ba tệp ghi theo thứ tự nhật ký, điểm lưu, kho. Chết giữa một thao tác thì nhật ký đi trước kho; thao tác đó chưa trả lời
cho ai và chưa gửi gì ra ngoài, nên kho ở trạng thái trước thao tác là trạng thái đúng. Bàn trực so đầu nhật ký lúc ghi
kho với nhật ký hiện tại: phần dôi ra là thao tác dở, được đếm trong `STORE:KHOI_PHUC`, sự vụ có tên ở đó vào hàng cần xem.

Tin gốc đã lưu mà chưa có sự vụ (tiến trình chết giữa luồng tiếp nhận) thì chạy lại luồng `msg:<msg_id>` từ bước trích
xuất, theo thứ tự nhận: bước đó không có tác dụng phụ, và kết quả trích xuất không nằm trong điểm lưu (CC-08). Tin chạy lại
vẫn lỗi thì vào hàng "Cần người xem".

**Lý do**: FR-009, FR-011; trường hợp biên 1 và 3.

## R7. Tác vụ định kỳ I4, I5

**Quyết định**: vòng đời ứng dụng chạy một tác vụ nền gọi `center.tick()` mỗi 30 giây [Mục tiêu] khi trình phát lại không
chạy; trình phát lại vẫn tự gọi `tick` như hiện nay (`replay/runner.py:89`). `tick` giữ khóa kho ngắn và không chờ luồng
nào. Cảnh báo không lặp nhờ `alerts_sent`.

**Lý do**: F01 (spec mục phối hợp) ghi "tác vụ chạy định kỳ gọi phép kiểm I4 và I5 khi không phát lại kịch bản (F03)".
Hiện nay ngoài lúc phát lại, P1 quá hạn không được nhắc.

## R8. Đo thời gian S1

**Quyết định**: kiểm thử `test_s1_cached_timing` chỉ chạy khi có biến môi trường bật và bộ đệm đã làm nóng (F07-T010). Kiểm
thử gửi 77 tin S1 qua `ingest`, in số giây và thất bại khi vượt 60 giây. Vai E chạy trong buổi diễn tập rút mạng rồi ghi
số vào mục Hiện trạng với nhãn [Đã đo: …].

**Lý do**: AC-F03-04 là chỉ tiêu trên laptop demo; CI không có bộ đệm làm nóng nên không đo được.
