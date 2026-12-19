# ADR-0005: Lưu trữ — giao diện repository; bộ nhớ và SQLite cho demo; Postgres, PostGIS, pgvector cho thí điểm

- **Trạng thái:** Chấp nhận
- **Ngày:** 2026-12-09
- **Người quyết định:** Backend/điều phối; AI/dữ liệu
- **Liên quan:** hiến pháp nguyên tắc VI, VII, IX; ADR-0002, ADR-0006, ADR-0008; đề án mục 4.1 (A4, A5), 4.7; báo cáo mục 5.6, 7.2

## Bối cảnh và vấn đề

Đề án nhắm tới Postgres + PostGIS + pgvector cho kho sự vụ, ghi theo sự kiện, đa thuê bao theo tỉnh. Nhưng
demo GĐ0 chạy trên một laptop, có thể không có Docker, phải khởi động nhanh, chạy OFFLINE và chạy lại kịch bản
nhiều lần. Câu hỏi: lưu trữ thế nào để demo đơn giản mà không phải viết lại khi lên thí điểm?

## Yếu tố quyết định

- Khởi động demo bằng một lệnh, không phụ thuộc dịch vụ ngoài.
- Không viết lại mã nghiệp vụ khi đổi kho.
- Nhật ký quyết định chỉ ghi thêm được thực thi ở tầng lưu trữ (ADR-0008).
- Tách tin gốc khỏi sự vụ; tách dữ liệu cá nhân vào kho riêng.
- Giấy phép dễ dãi (ADR-0007).

## Các phương án đã xem xét

1. **Postgres + PostGIS + pgvector từ ngày đầu** (Docker).
2. **Chỉ SQLite**, kể cả cho thí điểm.
3. **Giao diện repository** trong `cuunan.store`, hai bản hiện thực: bộ nhớ (kiểm thử, phát lại) và SQLite
   (demo GĐ0, GĐ1); bản Postgres + PostGIS + pgvector cho thí điểm.
4. **CSDL tài liệu** (document store).

## Quyết định

Chọn **phương án 3**:

- Mã nghiệp vụ (`fusion/`, `triage/`, `dispatch/`, `graph/`, `api/`) chỉ phụ thuộc giao diện repository trong
  `cuunan.store`: kho tin gốc, kho dữ liệu cá nhân (`contact_ref`), kho sự vụ, kho đội, kho nhật ký.
- **GĐ0:** bản bộ nhớ cho kiểm thử và trình phát lại; bản SQLite cho demo, gồm cả checkpointer LangGraph
  SQLite. Phép hình học (điểm trong đa giác ngập, đa giác xã) chạy trong tiến trình; tìm tương đồng cho vài
  trăm tin chạy trong bộ nhớ.
- **GĐ1:** giữ SQLite; Postgres là tùy chọn trong `infra/docker-compose` nếu có thời gian.
- **GĐ2+:** Postgres + PostGIS + pgvector; checkpointer Postgres; outbox hoặc `LISTEN/NOTIFY` thay broker;
  NATS JetStream hoặc Valkey Streams khi cần chịu tải.
- Bảng nhật ký ở cả SQLite và Postgres có trigger chặn UPDATE và DELETE. Lược đồ SQL nằm ở `infra/db/`.
- Mục tiêu kiến trúc là ghi theo sự kiện (đề án A4); GĐ0 lưu trạng thái hiện tại kèm nhật ký, đủ để phát lại.

## Hệ quả

**Tích cực**

- Demo chạy bằng một tệp SQLite; sao lưu và đặt lại kịch bản dễ.
- Đổi kho không đổi mã nghiệp vụ; nút biên xã (GĐ2+) dùng lại được cùng giao diện.
- Một bộ kiểm thử hợp đồng chung chạy trên mọi bản hiện thực.

**Tiêu cực và rủi ro**

- Hai, rồi ba bản hiện thực phải giữ đồng bộ; bắt buộc có bộ kiểm thử hợp đồng chung.
- SQLite không có chỉ mục không gian hay vector như PostGIS và pgvector; chấp nhận được với vài trăm sự vụ,
  không chấp nhận được ở quy mô tỉnh.
- Khác biệt kiểu dữ liệu thời gian và JSON giữa SQLite và Postgres phải được kiểm thử.

## Xác nhận tuân thủ

- Không mô-đun nghiệp vụ nào nhập trực tiếp `sqlite3` hay trình điều khiển Postgres; rà bằng kiểm tra nhập
  mô-đun trong CI (`backend/tests/store/test_store_contract.py::test_only_the_storage_layer_imports_a_database_driver`).
- Bộ kiểm thử hợp đồng của `store/` chạy trên bản bộ nhớ và bản SQLite (và Postgres khi có):
  `backend/tests/store/test_store_contract.py`.
- Kiểm thử: UPDATE hoặc DELETE trên bảng nhật ký bị từ chối.

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. Postgres ngay | Đúng đích; PostGIS, pgvector | Cần Docker và thời gian dựng; rủi ro trong ba ngày; nặng cho laptop demo |
| 2. Chỉ SQLite | Đơn giản nhất | Không đủ cho đa thuê bao, tải tỉnh, truy vấn không gian |
| 3. Repository + SQLite → Postgres | Demo nhẹ, không viết lại | Phải duy trì kiểm thử hợp đồng cho nhiều bản |
| 4. CSDL tài liệu | Lược đồ linh hoạt | Yếu về ràng buộc, giao dịch và không gian; thêm công nghệ |

## Bằng chứng và tham khảo

- Báo cáo mục 5.6: mô hình dữ liệu `REPORT`, `INCIDENT`, `EVIDENCE`, `TRIAGE_DECISION`, `TEAM`, `ASSIGNMENT`,
  `ADMIN_UNIT`, `ADMIN_ALIAS`, `AUDIT_LOG`.
- LangGraph cung cấp checkpointer SQLite và Postgres —
  [langgraph/libs](https://github.com/langchain-ai/langgraph/tree/main/libs).
- [pgvector LICENSE](https://github.com/pgvector/pgvector/blob/master/LICENSE) (PostgreSQL License); PostGIS
  dùng GPL-2.0, chỉ dùng nguyên bản như phần mở rộng.
- [Redis LICENSE](https://github.com/redis/redis/blob/unstable/LICENSE.txt) (RSALv2/SSPLv1/AGPLv3, tránh);
  [valkey](https://github.com/valkey-io/valkey) (BSD-3); [nats-server](https://github.com/nats-io/nats-server)
  (Apache-2.0).
