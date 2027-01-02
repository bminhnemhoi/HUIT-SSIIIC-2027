# Nghiên cứu (Research): F17 — Báo cáo tình hình và xuất CAP 1.2

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-10

Mỗi mục ghi: quyết định, lý do, phương án đã cân nhắc. Số dòng mã theo commit `f79e2cc`. Đặc tả CAP 1.2:
https://docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2-os.html (đường dẫn đã ghi sẵn ở đầu `backend/src/cuunan/reports/cap.py`).

## R1. Hai câu làm rõ và giả định mặc định

**Quyết định**: (1) Mỗi `area` có một `polygon` 32 đỉnh ngoại tiếp vòng bất định và `circle` giữ bán kính bất định.
(2) GĐ0 dùng mẫu của đội; GĐ1 đối chiếu mẫu thật nếu xin được qua phỏng vấn (#3), không thì AC-F17-13 giữ "Chưa".

**Lý do**: Tiến chỉ định ở #2 làm plan ngay và sửa spec trong cùng PR; Minh chưa trả lời, nên đây là giả định mặc định,
đổi được bằng góp ý trên PR #9.

- Câu 1: đặc tả CAP 1.2 cho một `area` chứa nhiều `polygon` và `circle`; vùng là hợp của chúng. Đa giác ngoại tiếp chứa
  trọn vòng tròn, nên hợp vẫn là đa giác, bên nhận chỉ đọc `polygon` vẫn có vùng đúng. Bên đọc `circle` thấy đúng bán kính
  bất định. Như vậy tiêu chí gốc `area/polygon` được giữ, không phải nới như phương án A hoặc C cũ.
- Câu 2: không có mẫu chính thức trong tay; dựng một mẫu rồi gọi là mẫu của Ban Chỉ huy là nói quá.

**Phương án đã cân nhắc**: chỉ `circle` (C cũ), loại vì phải nới tiêu chí gốc; chỉ `polygon` (B cũ), loại vì mất bán kính
dạng số mà bên nhận dùng để hiểu độ bất định; đưa lớp vùng ngập vào bản xuất, loại vì lớp hiện có
(`data/reference/flood_zones.geojson`) là minh họa.

## R2. Việc GĐ0 đã có chủ

**Quyết định**: F17 không viết mã trước đóng băng. Nối POL-006 vào `cap.xml` là F18-T022, F18-T024, F18-T025 (F18 ghi rõ
"việc sửa lỗi dùng chung … T024 và T025 với F17 chỉ làm một lần ở đây; spec kia dẫn mã việc này"). Bán kính vùng là
F08-T016, mã ứng viên trên nhánh sửa lỗi GĐ0 của Minh (README của bộ spec mục 4.2, dòng "vòng CAP trung thực của F17").
F17 viết ba kiểm thử khóa (T001, T006, T017), kiểm thử bán kính (T018), đối chiếu mã ứng viên (T020) và ghi bằng chứng
(T010).

**Lý do**: tránh hai gói cùng sửa `api/main.py:258-269` và `reports/cap.py` trước đóng băng; README mục 4.1 không có việc
F17 trên đường găng.

**Phương án đã cân nhắc**: F17 tự nối POL-006 ở GĐ0, loại vì trùng F18-T024.

## R3. Duyệt một bản cụ thể

**Quyết định**: tạo nháp là chụp lại bảng số, văn, neo nhật ký và tệp CAP dựng từ cùng thời điểm thành một `SitRep` bất
biến có `report_id` và `fingerprint` (SHA-256 của JSON chuẩn hóa, khóa sắp xếp, không khoảng trắng). Chỉ huy duyệt theo
`report_id` và `fingerprint` đang thấy; máy chủ so lại dấu vết rồi ghi `REPORT:DUYET`. Xuất ra ngoài trả đúng ảnh chụp đã
duyệt. Kho đổi thì phải tạo nháp mới và duyệt lại; bản cũ vẫn xuất được nội dung cũ (AC-F17-09). Duyệt trùng: bản đã
duyệt trả 409 "Bản này đã được duyệt lúc …", không ghi bản ghi thứ hai.

POL-006 mở rộng: mọi `audience` khác `noi_bo` (không so bằng `ben_ngoai`, vì điểm xuất CAP hiện gửi `cap_tren`, so như vậy sẽ để lọt; `data-model.md` của F18 đã ghi) cần `approval_id` và `fingerprint` khớp bản đã duyệt; thiếu hoặc lệch thì
`HOI_NGUOI` (AC-F17-03 giữ đúng nguyên văn). POL-006 thuộc F18, nên T013 cần chủ spec F18 đồng ý; F18 đã dự kiến thêm
nhánh `CHAN` cho tác nhân mô hình ở POL-006 (`data-model.md` của F18, mục luật), hai thay đổi không đụng nhau.

**Lý do**: tiêu chí "duyệt một bản cụ thể" và "bản đã duyệt chỉ xuất đúng nội dung đã duyệt" chỉ kiểm được khi nội dung
có dấu vết; ảnh chụp giúp xuất không cần tính lại từ kho đã đổi.

**Phương án đã cân nhắc**: chỉ kiểm vai `chi_huy` khi xuất (cách F18-T024 ở GĐ0), giữ cho GĐ0 nhưng không đủ cho
AC-F17-09; ký số bản duyệt, loại vì thuộc F36 (GĐ2+).

## R4. Kiểm theo lược đồ khi chạy ngoại tuyến

**Quyết định**: chép tệp lược đồ CAP 1.2 của OASIS vào `backend/tests/data/cap/`, giữ nguyên thông báo bản quyền trong tệp;
kiểm bằng `xmlschema` (MIT, thuần Python) ở nhóm phụ thuộc `dev`. Kiểm thử không tải gì từ mạng. GĐ0 chỉ kiểm cấu trúc bằng
thư viện chuẩn (thứ tự phần tử, giá trị cho phép), không cần phụ thuộc mới.

**Lý do**: thư viện chuẩn Python không kiểm được XSD; `xmlschema` không cần thư viện C nên chạy được trên laptop demo
Windows và CI. T011 đọc điều kiện sao chép trong thông báo bản quyền của tệp lược đồ trước khi chép.

**Khi F36 có gói lược đồ (GĐ2+)**: F36-T019 chép bộ lược đồ OASIS vào gói chạy `backend/src/cuunan/interop/schemas/oasis/`
để kiểm lúc chạy. Từ lúc đó gói này là nguồn duy nhất: kiểm thử của F17 (T007) đọc `CAP-v1.2.xsd` từ gói, không đọc bản ở
`backend/tests/data/cap/`. Trước khi F36-T019 vào nhánh, F17 giữ bản chép của mình. Trong lúc hai bản cùng có,
F36-T010 (`test_cap_schema_copies_identical`) so băm để hai bản không lệch nhau. Đổi đường dẫn và bỏ bản chép của F17
thuộc F36-T019, không thêm việc cho F17. Căn cứ: Tiến hỏi ở PR #44 (F36, câu Q6).

**Phương án đã cân nhắc**: `lxml` (BSD-3), loại vì cần bản dựng sẵn theo nền tảng và không cần cho phần còn lại; tải lược
đồ khi chạy kiểm thử, loại vì vi phạm chạy ngoại tuyến.

## R5. Vòng đời `msgType`, người gửi, `Actual`

**Quyết định**: bản CAP đầu tiên của một đợt là `Alert`; các bản sau là `Update` có `references` gồm
"sender,identifier,sent" của bản trước, cách nhau bằng khoảng trắng, theo đặc tả CAP 1.2 mục 3.2.1. `sender` và tiền tố
`identifier` lấy từ cấu hình `cap_sender`, `cap_identifier_prefix`; mặc định cho diễn tập là `ban-truc.dien-tap` (không
phải địa chỉ mẫu `example.com`, `api/main.py:263`). Chỉ được `Actual` khi đủ bốn điều: `cap_status = Actual`, dữ liệu
không tổng hợp, không đang phát lại kịch bản, và có bản đã duyệt; thiếu một điều thì giữ `Exercise` và ghi lý do.

**Lý do**: FR-008, FR-009; F04 yêu cầu báo cáo lập trong lúc phát lại mang trạng thái diễn tập.

**Phương án đã cân nhắc**: luôn `Update` như hiện nay, loại vì sai nghĩa với bản đầu.

## R6. Mẫu báo cáo nhanh thật

**Quyết định**: sitrep dựng từ tệp mô tả mẫu `data/reference/sitrep_template.json` (mục, thứ tự, câu cố định, khóa số dùng
cho mỗi mục). Tệp mặc định là mẫu của đội, đúng tám mục hiện có ở `reports/sitrep.py:65-93`. Bảng đối chiếu mục với mẫu
thật điền ở T023 khi xin được mẫu.

**Cập nhật 31/12/2026 (Claude, Minh chưa rà).** Chưa có mẫu một xã đang dùng: tới 31/12 đội chưa liên hệ được người thực hành nào
(`docs/gop-y/hieu-nguyen.md` mục 3). AC-F17-13 vì vậy giữ "Chưa". Trong lúc chờ, bảng dưới đối chiếu với **nội dung bắt buộc theo
văn bản**: Thông tư 59/2026/TT-BNNMT ngày 27/11/2026 (<https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/11/59-bnnmt.signed.pdf>),
điểm b và c khoản 2 Điều 8. Theo đó, UBND cấp xã giao Ban Chỉ huy Phòng thủ dân sự cấp xã hoặc cơ quan chuyên môn lập báo cáo
nhanh hằng ngày, gửi Sở Nông nghiệp và Môi trường và Ban Chỉ huy Phòng thủ dân sự cấp tỉnh trước 16 giờ, bản đầu trong vòng 24 giờ.
Thông tư có hiệu lực từ 11/01/2027 và bãi bỏ Thông tư liên tịch 43/2015/TTLT-BNNPTNT-BKHĐT. Thông tư nêu nội dung và biểu mẫu số
liệu thiệt hại (Phụ lục I), không ấn định bố cục văn bản, nên bảng này **không thay** cho mẫu thật.

| Nội dung bắt buộc (điểm b khoản 2 Điều 8) | Mục tương ứng của mẫu tám mục | Còn thiếu |
|---|---|---|
| Diễn biến, phạm vi ảnh hưởng của thiên tai | 1 Tiếp nhận; 8 Theo xã/phường | Lượng mưa, mực nước |
| Số liệu thiệt hại | không có | Người chết, mất tích, bị thương (Biểu 01), tài sản và hạ tầng (Biểu 02), nông nghiệp (Biểu 03). Hệ thống không thống kê thiệt hại; ghi "chưa có" |
| Công tác ứng phó, sơ tán, cứu hộ, cứu nạn, khắc phục hậu quả | 3 P1 chưa có đội; 7 Lực lượng; phần "đã an toàn" của mục 1 | Sơ tán, khắc phục hậu quả |
| Nhu cầu cứu trợ, hỗ trợ | 4 Số người đang chờ cứu; 5 Nhóm dễ tổn thương; phần "đề nghị cấp trên" của mục 3 | Lương thực, nước, thuốc, phương tiện |
| Thông tin cần thiết khác phục vụ chỉ đạo, điều hành | 2 Mức ưu tiên; 6 Thiếu vị trí | |

`data/reference/sitrep_template.json` xếp các số đang có theo đúng năm nội dung này, phần hệ thống không có thì ghi "chưa có, cán bộ
điền" (`backend/tests/test_sitrep_template.py::test_circular_59_template_keeps_the_five_required_parts`). Mặc định vẫn là mẫu tám
mục; đổi bằng `CUUNAN_SITREP_TEMPLATE=../data/reference/sitrep_template.json` sau khi Vai A duyệt câu chữ.

Khi có mẫu thật thì hỏi đúng ba điều: tên và thứ tự các mục, mục nào phải có dù số bằng 0, ai ký và gửi qua đường nào.

**Lý do**: đổi mẫu không cần sửa mã; kiểm thử T022 so tệp mẫu với đầu ra.

## R7. Văn do mô hình viết lại

**Quyết định**: chỉ ở ONLINE hoặc DEGRADED (trạng thái chế độ của F19), dùng bộ gọi mô hình của F07; đầu vào chỉ là bảng số
tổng hợp và văn mẫu đã điền, không có mã phiếu, tọa độ, tên người. Bộ kiểm số tách mọi số trong văn (chữ số Ả Rập, kể cả
có dấu chấm ngăn nghìn) và đòi mỗi số có trong tập giá trị của bảng số hoặc thời điểm của báo cáo; lệch một số là loại cả
văn, dùng mẫu và ghi lý do. Văn được nhận mang nhãn "văn do mô hình viết".

**Lý do**: AG2 và nguyên tắc IV; POL-003 cho phép lời gọi vì không có dữ liệu cá nhân.

**Phương án đã cân nhắc**: để mô hình tự viết số, loại vì vi phạm AG2.

## R8. Neo nhật ký trên báo cáo và bản CAP

**Quyết định**: dùng neo của F02 (`{seq, hash}` của bản ghi cuối, F02-T039, hàm `check_anchor` trả `ok`, `missing`,
`mismatch`). F17 thêm thời điểm lấy neo vào `SitRep`, đưa neo vào dấu vết duyệt, in dòng "Neo nhật ký: #N · 12 ký tự đầu của
băm…" cuối sitrep, và ghi neo vào phần tử `note` của `alert` trong CAP. Điểm đối chiếu trả kết quả `check_anchor` cùng dòng
đầu tiên bị sửa lấy từ `Ledger.verify` (`ledger/ledger.py:96-104`, lỗi nêu "chuỗi băm đứt tại dòng i").

**Lý do**: tránh hai dạng neo; AC-F17-17 cần chỉ ra bản ghi đầu tiên bị lệch, mà `check_anchor` chỉ nói khớp hay không.

**Phương án đã cân nhắc**: in mã băm của bản ghi đầu tiên, loại vì không phát hiện được cắt đuôi (ADR-0008 mà F02 dẫn).

## R9. P1 ở `ESCALATED` và nhãn khi phát lại

**Quyết định**: "P1 chưa có đội" gồm cả `ESCALATED`, cùng tập với bàn trực (F12); dòng "đã đề nghị cấp trên hỗ trợ" trở
thành "trong đó đã đề nghị cấp trên hỗ trợ". Khi trình phát lại đang chạy, sitrep có dòng "Nguồn: kịch bản tổng hợp" và CAP
giữ `Exercise`.

**Lý do**: F12 ghi "bàn trực và sitrep phải đếm cùng một tập; lỗi sitrep bỏ sót `ESCALATED` do F17 sửa"; F01 ghi lỗi này
không lộ trong demo sau bản sửa GĐ0 của F01, nên sửa ở GĐ1 (T005). F04 yêu cầu nhãn kịch bản.

**Phương án đã cân nhắc**: sửa ngay ở GĐ0, loại vì F01 đã chặn đường vào `ESCALATED` trong demo và README mục 4.1 đã kín.
