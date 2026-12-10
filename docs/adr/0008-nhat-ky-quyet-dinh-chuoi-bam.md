# ADR-0008: Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

- **Trạng thái:** Chấp nhận
- **Ngày:** 2026-12-09
- **Người quyết định:** Trưởng nhóm; Backend/điều phối
- **Liên quan:** hiến pháp nguyên tắc I, VI, VIII; ADR-0005; đề án mục 4.3, 4.6 (I7), 5.2 (L5), 7.3; báo cáo mục 5.6

## Bối cảnh và vấn đề

Nguyên tắc "AI đề xuất – con người quyết định – hệ thống chứng minh" đòi hỏi ghi lại được: ai quyết điều gì,
lúc nào, dựa trên đầu vào nào, với phiên bản mô hình và bộ luật nào, ai phê duyệt. Bản ghi phải phát hiện được
mọi lần sửa hay xóa về sau, kể cả do người có quyền quản trị. Câu hỏi: cấu trúc nhật ký nào đủ mạnh mà vẫn đơn
giản cho GĐ0?

## Yếu tố quyết định

- Phát hiện được sửa, chèn, xóa bản ghi.
- Không phụ thuộc khóa bí mật dễ lộ hay khóa mặc định.
- Không chứa dữ liệu cá nhân thô.
- Đơn giản, chạy cục bộ, kiểm chứng được bằng một hàm.
- Mở rộng được sang ký số và nhiều nút ở thí điểm.

## Các phương án đã xem xét

1. **Bảng log thường**, sửa được.
2. **Chữ ký HMAC từng bản ghi** bằng một khóa bí mật của máy chủ.
3. **Chuỗi băm SHA-256 chỉ ghi thêm**: mỗi bản ghi chứa băm của bản ghi trước; kho chặn UPDATE và DELETE;
   định kỳ neo đầu chuỗi ra ngoài.
4. **Blockchain hoặc sổ cái phân tán**.

## Quyết định

Chọn **phương án 3**, hiện thực trong `cuunan.ledger`:

- Mỗi `DecisionLogEntry` có `seq` tăng dần, `at`, tác nhân (`human`, `system`, `model` cùng mã), `action`,
  `incident_id`, trạng thái trước và sau, `inputs_hash`, `model_version`, `ruleset_version`, `approver_id`
  (bắt buộc với hành động điều động), `prev_hash`, `hash`.
- `hash = sha256(prev_hash ‖ JSON chuẩn hóa của bản ghi không gồm trường hash)`; JSON chuẩn hóa sắp khóa,
  mã hóa UTF-8, không khoảng trắng thừa. Bản ghi đầu tiên dùng `prev_hash` là 64 chữ số 0.
- `verify()` tính lại toàn chuỗi và báo vị trí đầu tiên bị đứt.
- Mọi chuyển trạng thái qua `transition()` ghi **đúng một** bản ghi (I7). Ghi đồng bộ trước khi trả lời người
  dùng (RPO bằng 0 cho bản ghi đã xác nhận).
- Kho chặn UPDATE và DELETE bằng trigger (SQLite ở GĐ0, Postgres ở thí điểm). Một tiến trình ghi duy nhất cho
  mỗi chuỗi.
- Không ghi dữ liệu cá nhân thô: chỉ băm đầu vào và `contact_ref`. Chữ tự do (`reason`, `note`,
  `resolution_note`) được che SĐT (di động, máy bàn), tọa độ thô (cặp vĩ độ, kinh độ thập phân, kể cả trong
  đường dẫn bản đồ, và độ-phút-giây → `[TỌA ĐỘ]`) và tên người sau danh xưng TRƯỚC khi băm (`ledger/redact.py`), nên
  chuỗi băm vẫn hợp lệ. Lý do gộp (`MERGE`) không ghi tên người; lỗi LLM chỉ ghi
  loại lỗi. `SET_LOCATION` không ghi tọa độ ghim: chỉ mức phân giải cũ và mới, mã xã và `loc_hash` (băm có muối
  `CUUNAN_LEDGER_SALT`, trống thì muối ngẫu nhiên của phiên; F02 T027, research D7).
- **GĐ2+:** định kỳ ký số đầu chuỗi và ghi bản sao chỉ-ghi-một-lần; mỗi nút biên giữ chuỗi riêng, khi đồng bộ
  thì ghi bản ghi hợp nhất tham chiếu đầu chuỗi của nút.

## Hệ quả

**Tích cực**

- Phát hiện được sửa hay xóa ở giữa chuỗi mà không cần khóa bí mật.
- Dùng làm bằng chứng cho giải trình, kiểm toán, phát lại và tạo nhãn đánh giá.
- Đơn giản; kiểm thử dễ.

**Tiêu cực và rủi ro**

- Chuỗi băm không ngăn được việc cắt bỏ đuôi chuỗi hay viết lại toàn bộ chuỗi; phải neo đầu chuỗi ra ngoài
  (GĐ2+). Trong demo, hiển thị băm đầu chuỗi trên giao diện là một cách neo đơn giản.
- Ghi tuần tự một tiến trình giới hạn thông lượng; đủ cho một xã, cần phân vùng theo xã ở quy mô tỉnh.
- Đồng bộ nhiều nút cần thiết kế hợp nhất riêng (F34).
- Nhật ký lớn dần; chính sách lưu giữ phải tách dữ liệu cá nhân (đã không có trong nhật ký) khỏi nghĩa vụ giữ
  nhật ký hệ thống ít nhất 12 tháng.

## Xác nhận tuân thủ

- Kiểm thử: sửa một trường của bản ghi bất kỳ thì `verify()` báo đúng vị trí.
- Kiểm thử: UPDATE và DELETE trên bảng nhật ký bị từ chối.
- Kiểm thử: số bản ghi bằng số chuyển trạng thái thành công; chuyển bị từ chối không sinh bản ghi.
- Kiểm thử: không bản ghi nào khớp mẫu số điện thoại.

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. Log thường | Đơn giản nhất | Sửa được mà không ai biết; không đạt mục tiêu "chứng minh" |
| 2. HMAC | Phát hiện sửa nếu khóa an toàn | Lộ khóa hoặc dùng khóa mặc định là mất toàn bộ giá trị; người giữ khóa vẫn giả được |
| 3. Chuỗi băm | Không cần khóa; phát hiện sửa, chèn, xóa ở giữa | Cần neo đầu chuỗi để chống viết lại toàn bộ |
| 4. Blockchain | Phân tán, khó giả | Phức tạp, tốn kém, không cần cho một đơn vị vận hành |

## Bằng chứng và tham khảo

- Đề án mục 4.6, bất biến I7; mục 5.2, tầng L5; mục 7.3, RPO bằng 0 cho nhật ký.
- Báo cáo mục 5.6: `AUDIT_LOG` dạng chuỗi băm ghi đầu vào, phiên bản mô hình và bộ luật, kết quả solver, người
  duyệt; khác với chữ ký HMAC dùng khóa mặc định.
- Báo cáo mục 6.2: nghĩa vụ ghi log với AI rủi ro cao; QA phủ 100% cuộc gọi ở Baltimore [NCC] —
  [prepared911.com](https://prepared911.com/case-studies/baltimore-911-call-processing-assistive-ai).
- [Điều 14 Đạo luật AI EU](https://artificialintelligenceact.eu/article/14/).
- Nghị định 53/2022 về lưu nhật ký hệ thống tối thiểu 12 tháng [S] —
  [vbpl.vn](https://vbpl.vn/TW/Lists/vbpq/Attachments/180306/53.2022.ND.CP.doc).
