# Hợp đồng: EDXL-SitRep 1.0 và gói EDXL-DE 2.0 (F36)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/interop/edxl_sitrep.py`, `edxl_de.py`, `schemas.py`

EDXL-SitRep 1.0 và EDXL-DE 2.0 là bản Committee Specification 02 của ủy ban kỹ thuật OASIS. Không gian tên:
`urn:oasis:names:tc:emergency:EDXL:SitRep:1.0`, `urn:oasis:names:tc:emergency:EDXL:DE:2.0`. Tên phần tử dưới đây lấy từ đặc tả; lực lượng
và danh sách giá trị chốt lại theo tệp lược đồ trong `backend/src/cuunan/interop/schemas/oasis/` (research.md R-04, R-05). Kiểm thử ánh xạ
dựng tệp rồi kiểm theo lược đồ, nên chỗ nào lệch lược đồ thì kiểm thử đỏ.

## 1. Nguồn và điều kiện

- Chỉ dựng từ `SitRep` có `status = da_duyet` và dấu vết khớp (F17). Không đếm lại từ kho.
- Trạng thái: `Exercise` khi khóa ký không phải `that`, khi dữ liệu tổng hợp, khi đang phát lại, hoặc khi bản CAP của cùng bản duyệt là
  `Exercise`; `Actual` chỉ khi cả bốn điều kiện của F17 (R5 của F17) đủ và khóa `that`.
- Không phần tử nào chứa họ tên, số điện thoại, văn bản tin; người lập và người duyệt ghi bằng tên đơn vị, vai và mã người.

## 2. Ánh xạ bảng số sang EDXL-SitRep

Phần đầu:

| Phần tử | Giá trị |
|---|---|
| `messageID` | `<distribution_id>:sitrep` |
| `preparedBy` | tên đơn vị, vai `truc_xa` hoặc vai người tạo nháp, mã người tạo nháp |
| `authorizedBy` | tên đơn vị, vai `chi_huy`, mã người duyệt, giờ duyệt |
| `reportPurpose` | "Báo cáo tình hình cứu nạn theo bảng số đã duyệt" |
| `reportNumber` | số thứ tự báo cáo của đơn vị trong đợt, tăng dần |
| `reportVersion` | giá trị đầu tiên của danh sách cho phép ("Initial") cho bản đầu của đợt, giá trị "Update" cho các bản sau; chốt theo lược đồ |
| `forTimePeriod` | từ giờ của báo cáo trước (hoặc đầu đợt) tới `SitRep.numbers.at` |
| `reportTitle` | "Báo cáo tình hình số {reportNumber}, {tên đơn vị}" |
| `incidentID` | `CUUNAN_INTEROP_INCIDENT_ID` |
| `incidentLifecyclePhase` | theo danh sách cho phép; mặc định giai đoạn ứng phó |
| `reportConfidence` | mức "đã xác minh một phần" của danh sách cho phép; ghi chú "số đếm từ kho sự vụ, gồm cả sự vụ chưa xác minh" |
| `severity` | mức cao nhất khi `by_priority.P1` > 0, mức tiếp theo khi chỉ có P2, mức thấp khi còn lại; sự vụ `CHO_NGUOI_DUYET` tính như P2 (có thể là ca tính mạng chưa xếp được, không xếp xuống mức thấp) |

Báo cáo `SituationInformation` (mỗi dòng là một số; tên phần tử con chốt theo lược đồ, giá trị lấy đúng khóa):

| Khóa `SitRepNumbers` | Nội dung trong báo cáo |
|---|---|
| `incidents_total`, `incidents_open`, `resolved`, `rejected` | tổng số sự vụ, đang mở, đã xong, đã bác bỏ |
| `by_priority` | số sự vụ đang mở theo P1, P2, P3 và `CHO_NGUOI_DUYET` (ghi là "chờ người duyệt") |
| `by_state` | số sự vụ theo trạng thái (mã trạng thái của F01) |
| `by_commune` | số sự vụ đang mở theo tên xã (như `sitrep.py` và F17); khóa "Chưa rõ vị trí" ánh xạ thành một dòng `Chưa rõ vị trí`, không có mã xã |
| `people_waiting_known` | số người đang chờ hỗ trợ (chỉ sự vụ có ghi số người) |
| `vulnerable` | số sự vụ đang mở có nhóm dễ tổn thương, theo nhóm |
| `p1_unassigned`, `p1_escalated`, `oldest_p1_wait_min` | P1 chưa có đội, trong đó đã đề nghị cấp trên; thời gian chờ lâu nhất (phút) |
| `need_location`, `escalated` | sự vụ đang cần thêm thông tin; sự vụ đã đề nghị cấp trên |
| `reports_total` | tổng số tin đã gộp vào sự vụ |

Báo cáo `ResponseResourcesTotals`:

| Khóa | Nội dung |
|---|---|
| `teams_total`, `teams_busy` | số đội; số đội đang làm nhiệm vụ |

Kiểm thử `test_sitrep_numbers_roundtrip` đọc lại tệp và so từng số với `SitRep.numbers` (AC-F36-11). Danh sách khóa lấy từ chính mô hình `SitRepNumbers` của F17 (không viết tay), duyệt mọi khóa: khóa nào chưa có dòng trong hai bảng trên thì kiểm thử đỏ, để chỗ lệch kiểu `by_priority`, `by_commune` không lọt qua lần nữa.

## 3. Gói EDXL-DE 2.0

| Phần tử | Giá trị |
|---|---|
| `distributionID` | `DistributionPackage.distribution_id` |
| `senderID` | `CUUNAN_INTEROP_SENDER_ID` |
| `dateTimeSent`, `dateTimeExpires` | giờ dựng; cộng 6 giờ (báo cáo), 1 giờ (thẻ), 24 giờ (bản tổng quan) `[Mục tiêu]` |
| `distributionStatus` | bằng `doc_status` của mọi nội dung; lệch thì từ chối |
| `distributionKind` | `Report` (báo cáo, bản tổng quan), `Update` (CAP cập nhật), `Request` (thẻ chuyển giao) |
| đích nhận | `explicitAddress` với lược đồ địa chỉ `cuunan:doi-tac`, giá trị là từng `partner_id` |
| nội dung XML | `contentObject/contentXML/embeddedXMLContent` chứa nguyên tài liệu (EDXL-SitRep, CAP đã ký) |
| nội dung không phải XML | phần nội dung không phải XML với loại nội dung, kích thước, mã băm SHA-256 (dạng chuỗi theo lược đồ) và dữ liệu base64 |

Thứ tự nội dung trong gói báo cáo: EDXL-SitRep, rồi bản CAP đã ký của cùng bản duyệt nếu có. Gói bản tổng quan: chỉ bản tổng quan
(`NationalOverview` của F33, nguyên văn đã duyệt, sau luật xuất tổng quan của F33).

Chữ ký cả gói: T006 đọc lược đồ gốc; nếu gốc cho phép phần tử thuộc không gian tên khác ở cuối, `edxl_de.py` thêm chữ ký enveloped theo
hồ sơ của contracts/cap-signing.md mục 1; nếu không, gói không có chữ ký riêng và đường truyền ký theo contracts/partner-adapters.md mục 3.

## 4. Kiểm lược đồ

`schemas.validate(kind, xml_bytes) -> list[SchemaError]` với `kind` ∈ {`cap`, `sitrep`, `de`}; bộ nạp chỉ đọc tệp trong thư mục lược đồ,
chặn tải mạng (kiểm thử chạy với mạng bị chặn). `SchemaError` có `path` (đường dẫn phần tử) và `reason`. Có lỗi: không dựng gói, ghi
`INTEROP:PACKAGE_REJECTED` (AC-F36-14).

## 5. Bộ ca kiểm (SC-008)

`backend/tests/interop/data/edxl_cases/`: báo cáo của kho trống, của S1 lúc 03:00, của kho 200 sự vụ; gói có một, hai nội dung; gói có thẻ;
gói bản tổng quan; các bản hỏng (thiếu `senderID`, trạng thái lệch, mã băm sai, phần tử lạ). Mỗi bản có kết quả kiểm mong đợi.
