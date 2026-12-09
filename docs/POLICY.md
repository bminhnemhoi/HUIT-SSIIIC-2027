# Bộ luật chính sách (policy-as-code)

Mọi hành động sắp rời hệ thống (gửi tin cho người dân, giao nhiệm vụ, đổi mức ưu tiên, xuất báo cáo, gọi LLM đám mây, gọi dịch vụ bản đồ trực tuyến, đổi trạng thái sự vụ) được đóng gói thành một `ProposedAction`. Trước khi thực hiện, hành động đi qua `PolicyEngine` (`backend/src/cuunan/policy/engine.py`). Đây là bất biến 3 trong `AGENTS.md`.

- **Kết quả:** `CHO_PHEP`, `HOI_NGUOI` (cần người duyệt) hoặc `CHAN`. Khi nhiều luật cùng áp dụng: `CHAN` thắng `HOI_NGUOI`, `HOI_NGUOI` thắng `CHO_PHEP`. Không luật nào áp dụng thì `CHO_PHEP`.
- **Nhật ký:** mọi kết quả khác `CHO_PHEP` được ghi vào nhật ký quyết định chuỗi băm, kèm mã luật và phiên bản bộ luật.
- **Phiên bản hiện tại:** `policy-2026.12.10` (thêm POL-007), xem `POLICY_VERSION`.
- **Thêm luật:** dùng skill `.claude/skills/them-luat-chinh-sach/`.

| Mã | Hành động | Luật | Căn cứ | Ngày thêm |
|---|---|---|---|---|
| POL-001 | `DOI_MUC_UU_TIEN` | Hạ từ P1 xuống mức khác: hệ thống hoặc mô hình → `CHAN`. Con người có vai trò nhưng không ghi lý do → `CHAN`. Con người có vai trò, có lý do → `CHO_PHEP`. | Luật AI 134/2025/QH15 (AI không thay thẩm quyền quyết định); bất biến 4 | 09/12/2026 |
| POL-002 | `GUI_TIN_DAN` | Tin ngoài mẫu đã duyệt → `HOI_NGUOI`. Đúng mẫu nhưng thiếu dòng "đây là tin tự động" → `CHAN`. | Tránh tin sai gây hoảng loạn; minh bạch nội dung do AI tạo (Luật AI 134/2025/QH15) | 09/12/2026 |
| POL-003 | `GOI_LLM_DAM_MAY` | Văn bản còn số điện thoại hoặc email chưa che → `CHAN`. | Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15; Nghị định 356/2025/NĐ-CP; bất biến 6 | 09/12/2026 |
| POL-004 | `GIAO_NHIEM_VU` | Người thực hiện không phải chỉ huy → `CHAN`. Kế hoạch chưa ở trạng thái `DA_DUYET` hoặc chưa có người duyệt → `CHAN`. | Luật AI 134/2025/QH15 (con người quyết định); bất biến I1 | 09/12/2026 |
| POL-005 | `DAT_TRANG_THAI` → `REJECTED` | Hệ thống hoặc mô hình tự loại sự vụ → `CHAN`, nhất là khi có dấu hiệu nguy hiểm tính mạng. Chỉ con người được bác bỏ. | Bất biến I3, I6: độ tin cậy thấp không phải lý do bỏ ca nguy hiểm tính mạng | 09/12/2026 |
| POL-006 | `XUAT_BAO_CAO` | Bản nháp nội bộ → `CHO_PHEP`. Gửi ra ngoài mà không phải chỉ huy → `HOI_NGUOI`. | Số liệu báo cáo lên cấp trên mang trách nhiệm pháp lý của Ban Chỉ huy | 09/12/2026 |
| POL-007 | `GOI_DICH_VU_BAN_DO` | Chế độ `OFFLINE`, chế độ không hợp lệ, hoặc `DEGRADED` khi chưa bật `CUUNAN_GEO_LIVE_IN_DEGRADED` → `CHAN`. Truy vấn còn số điện thoại hoặc email → `CHAN`. Truy vấn có dáng tên người (danh xưng + tên như "bà Lan", "bà lan", "anh Tuấn"; hoặc họ tên đầy đủ không danh xưng như "Nguyễn Văn A") → `CHAN`. Truy vấn có tọa độ người dân (bên gọi khai `has_coords`, hoặc chuỗi truy vấn chứa tọa độ thập phân, độ-phút hay Plus Code) mà `CUUNAN_GEO_ALLOW_COORDS_ONLINE=false` → `CHAN`. Còn lại → `CHO_PHEP`. | Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 (Đ37 k2: bên xử lý chỉ nhận dữ liệu khi đã có hợp đồng); Nghị định 356/2025/NĐ-CP Đ4 k1 đ.h (vị trí xác định qua dịch vụ định vị là dữ liệu nhạy cảm); bất biến 6, 7; ADR-0009 | 10/12/2026 |

**Chi tiết POL-007** (dịch vụ bản đồ trực tuyến Goong, xem ADR-0009):

- `GeoService` (`backend/src/cuunan/geo/service.py`) kiểm luật này trước **mỗi** lượt gọi Goong: gợi ý địa danh, chi tiết địa điểm, reverse geocode và ma trận thời gian di chuyển. `payload` gồm `kind`, `mode`, `query` (chuỗi sắp gửi), `has_coords`, cùng hai giá trị cấu hình `allow_degraded` và `allow_coords`, để luật là hàm thuần.
- `GeoService` đã chặn theo chế độ trước khi tới luật; ở `OFFLINE` máy khách Goong không được tạo. Phần kiểm chế độ trong luật là lớp phòng thủ thứ hai.
- Danh xưng được xét: ông, bà, anh, chị, em, cô, chú, bác, cháu, cụ, dì, mợ, thím, có dấu hoặc không dấu. Luật chỉ xét hai từ liền nhau trong cùng một vế. Từ sau danh xưng viết hoa thì là tên. Sau danh xưng có dấu (trừ "anh", "em"), cả tên viết thường như "bà lan" cũng là tên, trừ các cụm thường gặp như "bà con", "ông bà", "bà ở thôn". Sau danh xưng không dấu, cụm viết thường như "ba thôn" không bị coi là tên. Luật cố ý bắt rộng nên có thể chặn nhầm một địa danh như "Bà Rịa".
- Họ tên đầy đủ: một họ phổ biến (Nguyễn, Trần, Lê, Phạm, Hoàng, Huỳnh, Phan, Vũ, Võ, Đặng, Bùi, Đỗ, Hồ, Ngô, Dương, Lý; có dấu hoặc không dấu) + tên đệm "Văn"/"Thị" + một từ nữa. Không tính khi đứng sau từ chỉ đường/khu ("đường Nguyễn Thị Minh Khai") và cụm "thị trấn", "thị xã".
- Tọa độ trong chuỗi truy vấn: hai số thập phân có ít nhất 2 chữ số sau dấu chấm hoặc dấu phẩy, cách nhau bởi dấu phẩy, chấm phẩy, gạch chéo hoặc khoảng trắng ("12.8896, 109.257", "12,8896 109,257"); độ-phút (12°53'); Plus Code ("8X2V+QH"). Nhờ đó tọa độ người trực dán vào ô tìm địa chỉ cũng bị chặn dù ô này khai `has_coords=false`.
- Truy vấn của ma trận chỉ mô tả kích thước, ví dụ "ma trận 3×4 car", không chứa tọa độ. Vì `has_coords=true`, ma trận chỉ được gọi khi `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true`.
- Dòng nhật ký `POLICY:CHAN` ghi mã luật và lý do, không ghi truy vấn. Ngoại lệ duy nhất: ô gợi ý địa chỉ của bàn trực (`GET /api/geo/suggest`) kiểm luật với `record=False`, vì mỗi phím gõ là một lần kiểm, không gắn sự vụ, và bị chặn thì không có gì rời hệ thống. Các lần chặn này được đếm ở `metrics.blocked_policy` của `/api/geo/status`. Ứng viên vị trí của một sự vụ và ma trận điều động vẫn ghi `POLICY:CHAN` như mọi hành động khác.
- Lệnh `uv run cuunan-geo-check` cũng kiểm POL-007, với `mode=ONLINE` kể cả khi `CUUNAN_MODE=OFFLINE`, vì người vận hành chủ động chạy lệnh để kiểm khóa. Lệnh chạy ngoài API nên kết quả không vào nhật ký quyết định.

Ngoài lớp luật này, cơ sở dữ liệu pilot (`infra/db/schema.sql`) chặn thêm ở tầng dữ liệu:

- phân công khi kế hoạch chưa duyệt (I1);
- hệ thống tự xếp P1 mà không có luật tính mạng;
- sửa hoặc xóa nhật ký kiểm toán (I7).
