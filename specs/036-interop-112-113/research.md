# Nghiên cứu (Phase 0): F36 — Liên thông: OpenAPI, EDXL, CAP ký số, kết nối 112/113

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đọc mã ở commit dace1a6; đọc spec F12 (PR #20), F17 (PR #9), F18 (PR #19),
F26 (PR #11), F02 (PR #18), F05 (PR #23), F10 (PR #20), F33 (PR #37), F34 (PR #38), F35 (PR #39); đề án mô-đun M6, mục bối cảnh 112 và
113 hợp nhất, lộ trình GĐ4; đặc tả OASIS CAP 1.2 (OASIS Standard, 01/07/2010, mục 3.3.4.1), EDXL-DE 2.0 (Committee Specification 02,
19/09/2013), EDXL-SitRep 1.0 (Committee Specification 02, 06/10/2016). Siêu dữ liệu gói lấy từ PyPI ngày 10/12/2026.

## R-01 Phạm vi theo giai đoạn và hợp đồng trung lập cho tổng đài 113

- **Quyết định**:
  - GĐ2: mọi đối tác là bản giả lập (R-15), khóa ký là khóa thí điểm (R-03), mọi bản tin ở trạng thái diễn tập. GĐ3: trung tâm điều hành
    tỉnh và VNDMS nếu có thỏa thuận. GĐ4: tổng đài 113 hợp nhất khi chuẩn kết nối được công bố (câu hỏi Q5 của
    `docs/tong-the/07-cau-hoi-mo.md`), xuất CAP và EDXL cho 112, máy chủ công cụ cho tác tử của đối tác (R-18).
  - Thẻ gửi 113 theo hợp đồng trung lập `handoff/v1` của dự án (contracts/handoff-v1.md): tài liệu có lược đồ công bố, đóng trong gói
    EDXL-DE như một nội dung không phải XML có loại nội dung và mã băm. Bản giả lập 113 nhận đúng hợp đồng này.
  - Khi 113 công bố chuẩn: thêm một bộ chuyển đổi `handoff/v1` → chuẩn của 113 trong bộ nối thật của 113; luồng duyệt, luật, nhật ký, bộ
    lọc trường không đổi.
- **Lý do**: Q5 chưa có câu trả lời; theo luật kết nối kèm bản giả lập (`docs/tong-the/02-kien-truc.md` mục 8), sản phẩm phải chạy đủ
  luồng trước khi có kết nối thật. Hợp đồng trung lập có chủ là dự án, nên kiểm thử hợp đồng viết được ngay.
- **Loại**:
  - Đoán định dạng của 113 theo bài báo về trung tâm 113 TP.HCM: không có tài liệu kỹ thuật; đoán sai thì phải viết lại cả luồng.
  - Chỉ gửi bản CAP cho 113: CAP là bản tin cảnh báo theo vùng, không phải yêu cầu tiếp nhận một ca; thiếu khóa chống trùng và mã tiếp nhận.

## R-02 Ký bản CAP theo đúng CAP 1.2

- **Quyết định**:
  - Chữ ký số XML kiểu "enveloped" theo W3C XML-Signature, đúng mục 3.3.4.1 của CAP 1.2 ("MAY have an Enveloped Signature"; cơ chế ký
    khác "MUST NOT be used"). Phần tử `Signature` là phần tử con cuối của `alert`, sau mọi `info`, đúng chỗ lược đồ CAP 1.2 để một phần tử
    bất kỳ thuộc không gian tên xmldsig.
  - `Reference URI=""` (toàn bộ bản tin), biến đổi enveloped-signature rồi chuẩn hóa XML loại trừ (exc-c14n), băm SHA-256. Thuật toán ký:
    RSA-SHA256 mặc định (tương thích chứng thư số cấp cho cơ quan nhà nước, câu hỏi Q9); ECDSA P-256 SHA-256 được hỗ trợ cho khóa thí điểm.
    `KeyInfo` có `X509Data` (chứng thư; khóa thí điểm dùng chứng thư tự cấp) và `KeyName` là mã khóa.
  - Chỉ ký đúng chuỗi byte `SitRep.cap.xml` của bản đã duyệt có `fingerprint` khớp (F17 data-model mục 2, 3). Ký không đổi nội dung, chỉ
    thêm `Signature`; tệp đã ký lưu thành `SignedDocument` có SHA-256; nhật ký ghi `INTEROP:CAP_SIGNED` với `report_id`, `key_id`, băm.
  - Kiểm: chỉ chấp nhận đúng một `Signature` với `Reference URI=""`, khóa phải nằm trong bộ khóa công bố (R-03), dùng phần đã ký mà hàm
    kiểm trả lại, không dùng cây gốc (chống tấn công bọc chữ ký); bộ phân tích XML tắt DTD và thực thể ngoài.
  - Thư viện: `signxml` 5.4.0 (Apache-2.0) trên `lxml` 6.2.1 (BSD-3-Clause) và `cryptography` (Apache-2.0 OR BSD-3-Clause; chưa có trong
    `backend/uv.lock` ở `756a361`, F36 tự khai báo). Đặt ở nhóm phụ thuộc tùy chọn `interop` (R-20).
- **Lý do**: tiêu chí 1 của danh mục; đề án ghi "ký số XML để chống giả mạo". CAP 1.2 chỉ cho một cách ký; đi đúng cách đó thì mọi hệ
  thống đọc CAP đều kiểm được. Bộ xử lý CAP không được từ chối bản tin chỉ vì không kiểm được chữ ký, nên ký không làm hỏng khả năng đọc.
- **Loại**:
  - Tệp chữ ký tách rời hay chữ ký dạng JSON: CAP 1.2 cấm cơ chế khác.
  - Chuẩn hóa XML bao gồm (c14n 1.0 có không gian tên kế thừa): dễ vỡ khi bản tin được nhúng vào gói EDXL-DE.
  - Tự viết chuẩn hóa và ký bằng thư viện chuẩn: chuẩn hóa XML là chỗ dễ sai nhất; thư viện chuẩn của Python không có exc-c14n đầy đủ.

## R-03 Khóa ký, nhãn khóa, bộ khóa công bố, xoay và thu hồi

- **Quyết định**:
  - Giao diện `Signer` (`sign(xml) -> xml`, `key_id`, `label`, `certificate`). Bản cài GĐ2: khóa PKCS#8 và chứng thư PEM đọc từ đường dẫn
    `CUUNAN_INTEROP_SIGNING_KEY_FILE`, `CUUNAN_INTEROP_SIGNING_CERT_FILE` (ngoài kho mã, F27 đặt quyền tệp). GĐ4: bản cài qua khóa trên thiết
    bị (USB token) nếu chứng thư số của cơ quan cấp theo cách đó (câu hỏi Q9).
  - Nhãn khóa ∈ {`that`, `thi_diem`, `dien_tap`, `van_chuyen`} lưu trong `SigningKey`. Nhãn `that` chỉ khi chuỗi chứng thư kiểm được tới một mỏ neo tin cậy
    cấu hình sẵn (`CUUNAN_INTEROP_TRUST_ANCHORS`), còn hạn và chưa bị thu hồi; chuỗi tự dựng hai tầng không về mỏ neo thì không được nhãn `that`, nên POL-019
    (chỉ kiểm `key_label`) không thể bị qua mặt bằng chứng thư tự cấp. Mỏ neo thật chờ Q9. Khóa khác `that` chỉ ký bản CAP có `status = Exercise` (F17 dựng
    theo R5 của F17); gặp `Actual` thì từ chối với lỗi rõ ràng, không sửa bản tin, vì hệ thống chỉ được ký đúng chuỗi byte đã duyệt. Gói
    `distributionStatus = Exercise`; kết quả kiểm hiện nhãn. Phòng diễn tập (F35) sinh khóa `dien_tap` trong thư mục của phòng lúc khởi động
    và từ chối khởi động khi `CUUNAN_INTEROP_SIGNING_KEY_FILE` có giá trị (R-15, contracts/partner-adapters.md mục 4).
  - Tách khóa theo mục đích. Khóa nhãn `that` (chứng thư số của cơ quan, thường nằm trên USB token hay HSM và cần PIN) chỉ ký bản CAP, vào lúc
    chỉ huy bấm ký; máy chủ không dùng khóa có giá trị pháp lý để ký mọi yêu cầu HTTP lúc 3 giờ sáng. Chữ ký thông điệp HTTP (đợt 2, R-14) dùng khóa
    vận chuyển riêng, nhãn `van_chuyen`, dạng phần mềm (tệp `CUUNAN_INTEROP_TRANSPORT_KEY_FILE`), công bố trong cùng JWK Set kèm `cuunan_purpose = "transport"`.
    Bộ kiểm CAP từ chối khóa vận chuyển; khóa `van_chuyen` không ký được CAP.
  - Bộ khóa công bố tại `GET /interop/v1/keys` theo dạng JWK Set (RFC 7517): mỗi khóa có `kid`, `use = "sig"`, `x5c`, cùng trường mở rộng
    `cuunan_label`, `cuunan_purpose`, `cuunan_status`, `cuunan_not_before`, `cuunan_not_after`, `cuunan_revoked_at`. Lệnh `cuunan-interop keys export` ghi bộ
    khóa ra tệp để kiểm không cần mạng.
  - Xoay khóa: khóa mới thêm ở trạng thái chờ, `chi_huy` kích hoạt; khóa cũ còn trong bộ khóa tới hết hạn để tệp cũ vẫn kiểm được.
  - Thu hồi lúc T: kiểm so `sent` của bản tin với T; ký sau T là không hợp lệ, ký trước T ghi "khóa đã thu hồi lúc T, bản ký trước thời
    điểm đó". Vì `sent` do bên ký đặt, kẻ giữ khóa bị lộ có thể lùi giờ; giới hạn này ghi rõ trong kết quả kiểm. Dấu thời gian tin cậy
    (RFC 3161) của tổ chức chứng thực là việc GĐ4 khi có dịch vụ (câu hỏi Q9).
- **Lý do**: AC-F36-08, AC-F36-09, AC-F36-10. Tách nhãn khóa khỏi trạng thái bản tin để không ai lấy bản thí điểm làm bản thật (AG8).
- **Loại**: khóa trong biến môi trường (dễ lộ qua nhật ký tiến trình); một khóa dùng mãi (lộ là mất hết); dùng chung khóa ký bản tin với
  khóa cấp mã truy cập (R-07; khác vòng đời và người giữ); dùng khóa `that` ký cả yêu cầu HTTP của tiến trình gửi (khóa có giá trị pháp lý, thường cần PIN, không để cho tiến trình không người dùng).

## R-04 EDXL-SitRep 1.0 từ bảng số của bản đã duyệt

- **Quyết định**:
  - Dựng từ `SitRep.numbers` của bản đã duyệt (F17 data-model mục 1, 2), không đếm lại từ kho, để số trong tệp bằng số người duyệt đã thấy.
  - Hai báo cáo: `SituationInformation` (số sự vụ theo mức, theo trạng thái, số người cần hỗ trợ, số xã, thiếu vị trí) và
    `ResponseResourcesTotals` (số đội theo trạng thái). Không dùng `CasualtyAndIllnessSummary` vì hệ thống không đếm thương vong.
  - Phần đầu: `messageID` = mã gói con, `preparedBy` và `authorizedBy` là tên đơn vị cùng vai và mã người (không họ tên), `reportPurpose`,
    `reportNumber` tăng theo đơn vị, `reportVersion`, `forTimePeriod` từ giờ tạo nháp, `incidentID` là mã đợt (cấu hình), `reportConfidence`,
    `severity`. Bảng ánh xạ từng khóa của `SitRepNumbers` sang phần tử nằm ở contracts/edxl-mapping.md; danh sách phần tử bắt buộc, lực
    lượng và danh sách giá trị cho phép được chốt lại theo tệp lược đồ chính thức ở T006 (bản tóm tắt đặc tả đọc được có chỗ không thống
    nhất về lực lượng của phần tử `report`).
  - Trạng thái: theo đúng bốn điều kiện của F17 (research.md R5 của F17) và nhãn khóa (R-03).
- **Lý do**: tiêu chí 2 của danh mục; FR-001 của F17 (mọi con số từ kho, qua bảng số).
- **Loại**: đếm lại từ kho lúc xuất (số có thể khác bản đã duyệt); đưa văn bản sitrep tiếng Việt vào một phần tử chữ tự do (không có cấu
  trúc, không đối chiếu được).

## R-05 Gói phân phối EDXL-DE 2.0

- **Quyết định**:
  - Phần tử bắt buộc: `distributionID`, `senderID`, `dateTimeSent`, `dateTimeExpires`, `distributionStatus`, `distributionKind`; đích nhận ở
    `explicitAddress` (lược đồ địa chỉ `cuunan:doi-tac`, giá trị là mã đối tác). Danh sách giá trị cho phép của trạng thái và loại chốt theo
    lược đồ ở T006.
  - `distributionStatus` bằng trạng thái của mọi nội dung; nội dung lệch trạng thái thì từ chối dựng gói (AC-F36-12). `distributionKind`:
    `Report` cho báo cáo và bản tổng quan, `Update` cho bản CAP cập nhật, `Request` cho thẻ chuyển giao.
  - Nội dung XML (EDXL-SitRep, CAP đã ký) đặt trong `contentObject/contentXML/embeddedXMLContent`; nội dung không phải XML (thẻ `handoff/v1`,
    bản tổng quan quốc gia của F33 dạng JSON) đặt trong nội dung không phải XML có loại nội dung, kích thước, mã băm SHA-256 và dữ liệu mã hóa
    base64. Mỗi nội dung có mã băm kiểm lại khi nhận.
  - Hạn dùng: báo cáo 6 giờ `[Mục tiêu]`, thẻ chuyển giao 1 giờ `[Mục tiêu]`, bản tổng quan 24 giờ `[Mục tiêu]`.
  - Chữ ký cho cả gói: nếu lược đồ DE 2.0 có điểm mở cho phần tử thuộc không gian tên khác ở cuối gốc, đặt một chữ ký XML enveloped ở đó
    (T006 đọc lược đồ để quyết); nếu không, gói dựa vào chữ ký của bản CAP bên trong, mã băm từng nội dung, và mã băm thân của đường truyền (R-14; chữ ký đường truyền ở đợt 2).
- **Lý do**: tiêu chí 2; đề án dùng EDXL-DE để đóng gói nhiều bản tin giữa các cơ quan. DE 2.0 và SitRep 1.0 là bản Committee
  Specification 02, không phải chuẩn OASIS; tài liệu và giao diện ghi đúng.
- **Loại**: gửi từng tệp rời (không có hạn dùng, đích nhận, trạng thái chung); dùng DE 1.0 (chuẩn OASIS cũ, không hợp với lược đồ GSF mà
  SitRep 1.0 dùng).

## R-06 Kiểm theo lược đồ chính thức, không cần mạng

- **Quyết định**:
  - Chép bộ lược đồ chính thức của OASIS (CAP 1.2, EDXL-DE 2.0 cùng các lược đồ nó nhập như EDXL-CT, EDXL-GSF, xlink, và EDXL-SitRep 1.0)
    vào `backend/src/cuunan/interop/schemas/oasis/`, giữ nguyên thông báo bản quyền trong từng tệp và thêm `NOTICE.md` chép đoạn cho phép
    sao chép của OASIS ("…may be copied and furnished to others…", điều kiện giữ thông báo bản quyền trên mọi bản sao). Bộ nạp lược đồ chỉ
    đọc tệp cục bộ, chặn mọi tải từ mạng.
  - Kiểm bằng `xmlschema` 4.3.2 (MIT, thuần Python; phụ thuộc `elementpath` 5.1.4, MIT). F17 thêm `xmlschema` vào nhóm `dev` và (F17-T011, GĐ1) chép lược đồ
    CAP vào `backend/tests/data/cap/` (F17 research.md R4); F36 cần kiểm lúc chạy (trước khi gửi), nên bản trong gói là nguồn duy nhất khi
    đã có: F36-T019 gỡ bản chép của F17 và F17-T007 đọc lược đồ từ gói (câu hỏi Q6, đã trả lời).
  - Mọi tệp CAP, SitRep, DE rời hệ thống phải qua kiểm; lỗi trả đường dẫn phần tử và lý do; không gửi phần nào (AC-F36-14).
- **Lý do**: SC-008, AG7; F17 đã chọn `xmlschema` vì không cần thư viện C.
- **Loại**: kiểm bằng `lxml` (đã có cho ký số): `lxml` kiểm XSD 1.0 tốt nhưng lược đồ EDXL có cấu trúc nhập nhiều tầng mà kiểm thử của F17 đã
  chạy bằng `xmlschema`; dùng một bộ kiểm cho cả hai tính năng. Tải lược đồ lúc chạy: vi phạm chạy ngoại tuyến.

## R-07 Xác thực máy với máy

- **Quyết định**:
  - Lấy mã theo luồng "client credentials" của OAuth 2.0 (RFC 6749 mục 4.4), đối tác xác thực bằng lời khẳng định ký bằng khóa riêng
    (`private_key_jwt`, RFC 7523 mục 2.2): `iss = sub = client_id`, `aud` là địa chỉ điểm cấp mã, `jti` duy nhất, `exp` ≤ 5 phút sau `iat`
    `[Mục tiêu]`. Thuật toán cho phép: EdDSA (Ed25519), ES256. `jti` lưu tới khi hết hạn để chặn dùng lại. Biên lệch đồng hồ 60 giây
    `[Mục tiêu]`.
  - Mã truy cập là JWT theo RFC 9068 (`typ = at+jwt`), ký bằng khóa cấp mã của máy chủ (Ed25519, khác khóa ký bản tin), sống 10 phút
    `[Mục tiêu]`, mang `client_id`, `scope`, `profile_version`, `kid` của khóa đối tác, và `cnf.jkt` từ đợt 2.
  - Đợt 1 (bản giả lập, một máy): mã `Bearer` sống ngắn đi trên TLS, đủ cho đối tác là bản giả lập. Đợt 2 (có đối tác thật, T147–T149): gắn mã với khóa
    bên gọi bằng DPoP (RFC 9449): mỗi yêu cầu kèm bằng chứng DPoP ký bằng chính khóa đã đăng ký của đối tác (`htm`, `htu`,
    `iat`, `jti`, `ath`); mã dùng từ máy không giữ khóa bị từ chối (AC-F36-15).
  - Mỗi yêu cầu kiểm lại sổ đối tác trong bộ nhớ đệm 30 giây `[Mục tiêu]`: đối tác tạm dừng, thu hồi, khóa thu hồi, thỏa thuận hết hạn, phiên
    bản hồ sơ cũ hơn bản có hiệu lực mà bản mới thu hẹp, đều từ chối ngay (AC-F36-20, SC-007).
  - Thư viện: `PyJWT[crypto]` 2.15.1 (MIT) với `cryptography`.
- **Lý do**: không có bí mật dùng chung nằm ở phía hệ thống; mã bị lộ không dùng được; chuẩn mà cơ quan khác có sẵn thư viện ở mọi ngôn ngữ.
- **Loại**:
  - Khóa giao diện dạng chuỗi bí mật: lộ là dùng được ở mọi nơi; phải lưu bí mật phía máy chủ.
  - TLS hai chiều (RFC 8705): tốt nhưng cần cấu hình chứng thư ở cổng vào của từng tỉnh; để làm bộ nối riêng nếu đối tác chỉ dùng cách này.
  - Mã truy cập không gắn khóa: mã lộ qua nhật ký của cổng vào là dùng được.

## R-08 Chủ thể đối tác, phạm vi, vùng

- **Quyết định**:
  - Thêm loại tác nhân `partner` vào `ActorKind` (F01, câu hỏi Q2); bảng quyền của F26 thêm chủ thể loại đối tác chỉ có các thao tác
    `interop.*` dưới đây, không có thao tác nội bộ nào (câu hỏi Q4).
  - Phạm vi: `incident.read`, `sitrep.read`, `cap.read`, `referral.write`, `handoff.status.write`, `calls.read_own`, `mcp.tools` (GĐ4).
  - Vùng: danh sách mã xã mới hoặc mã tỉnh; sự vụ, báo cáo, ca chuyển về ngoài vùng thì từ chối với `OUT_OF_AREA`.
  - Thao tác cho người trong bảng quyền: `interop.partner.manage` (`quan_tri`), `interop.partner.activate` (`chi_huy`, hay `chi_huy_tinh` khi máy chủ ở tỉnh; khác người nhập hồ sơ hay người thêm khóa đối tác),
    `interop.partner.revoke` (`quan_tri`, `chi_huy`), `interop.key.manage` (`quan_tri`), `interop.key.activate` (`chi_huy`, hay `chi_huy_tinh` khi máy chủ ở tỉnh),
    `interop.send.propose` (`truc_xa`, `chi_huy`, `chi_huy_tinh`), `interop.send.approve` (`chi_huy`, `chi_huy_tinh`),
    `interop.volunteer.import` (`truc_xa`, `quan_tri`), `interop.volunteer.source` (`quan_tri`), `interop.calls.read` (`quan_tri`, `chi_huy`).
- **Lý do**: AC-F36-03, AC-F36-16, AC-F36-29; tác nhân đối tác không bao giờ được duyệt, đổi mức hay đổi trạng thái (AG4, AG5).

## R-09 Danh mục trường, bộ chiếu và mẫu thỏa thuận

- **Quyết định**:
  - Danh mục trường `backend/src/cuunan/interop/fields.py`: mỗi trường có tên, mô tả tiếng Việt, nguồn trong mô hình miền, cờ dữ liệu cá
    nhân, loại nội dung dùng được (đọc sự vụ, thẻ chuyển giao, công cụ). Thỏa thuận chỉ liệt kê tên trường trong danh mục.
  - Bộ chiếu dựng trả lời chỉ từ danh sách cho phép (không lấy hết rồi bỏ bớt), rồi kiểm bằng mô hình nghiêm ngặt cấm trường lạ. Yêu cầu
    `fields=` có trường ngoài danh sách thì 403 `FIELD_NOT_ALLOWED`.
  - Bản CAP mang tọa độ từng sự vụ cỡ 1 m và không chiếu lại được sau khi ký: chỉ gửi cho hồ sơ `chinh_xac` có vùng chứa mọi `area` của bản tin
    (POL-019 dòng 6, 7); `cap/latest` chỉ trả bản có mọi `area` trong vùng của đối tác.
  - Vị trí làm tròn theo hồ sơ và theo chiều: `chinh_xac`, `luoi_100m` (lưới 0,001°), `tam_xa` (tâm xã của F08). Chiều kéo (`location_precision_pull`) mặc định `luoi_100m` `[Mục tiêu]`. Chiều thẻ chuyển giao (`location_precision_handoff`) mặc định `chinh_xac` khi thỏa thuận có cơ sở `khan_cap_tinh_mang_suc_khoe`, vì thẻ "nhà sập có người kẹt" làm tròn 100 m thì mất đúng giá trị của thẻ; vị trí chính xác trong thẻ chỉ đi sau người duyệt từng thẻ.
  - Bộ quét SC-002: chạy S1, gọi mọi điểm với từng hồ sơ mẫu, khẳng định không khóa nào ngoài danh sách và không giá trị nào dáng số điện
    thoại, thư điện tử, họ tên theo bộ nhận dạng của `backend/src/cuunan/nlp/` (cùng bộ F33 dùng cho bản tổng quan).
  - `cuunan-interop agreement-template` sinh bảng trường của `docs/lien-thong/mau-thoa-thuan.md` từ danh mục; kiểm thử so tệp đã commit với
    bản sinh ra (AC-F36-31).
- **Lý do**: FR-007, FR-020; danh sách cho phép chặn trường mới lọt ra khi mô hình miền thêm trường.
- **Loại**: danh sách cấm (trường mới sẽ lọt); để đối tác chọn tự do trong mọi trường (thỏa thuận mất nghĩa).

## R-10 Giới hạn tốc độ và cách ly khỏi bàn trực

- **Quyết định**:
  - Hướng (A), chọn cho đợt 1: ứng dụng cho đối tác là ứng dụng con của `cuunan-api` (mount `/interop/v1`), dùng chung kho, nhật ký quyết định
    và luồng sự kiện trong tiến trình. Vì kho sự vụ ở `756a361` là kho trong bộ nhớ, nhật ký chỉ có một chuỗi băm trong tiến trình và luồng sự
    kiện là một `deque` trong tiến trình, một tiến trình thứ hai sẽ không thấy sự vụ nào, làm rẽ nhánh chuỗi băm (bất biến I7) và không đẩy được
    `handoff.status` tới bàn trực. T009 vẫn kiểm ranh giới về đường dẫn, mã truy cập và phiên.
  - Cách bảo đảm AC-F36-17 khi chung tiến trình: ứng dụng đối tác chạy trên bộ giới hạn đồng thời riêng (`anyio.CapacityLimiter`) và thùng giới
    hạn riêng, vượt thì 429 ngay không xếp hàng; lời gọi chưa xác thực bị chặn theo địa chỉ nguồn trước khi tốn việc (contracts/partner-api.md mục 4); T057 đo
    độ trễ p95 của một điểm bàn trực khi một đối tác gọi dồn không quá 1,5 lần lúc không có tải `[Mục tiêu]`.
  - Chỉ tách tiến trình (`cuunan-interop serve` ở cổng riêng) khi có kho bền dùng chung. Kho bền GĐ1 là Postgres (quyết định F03 của chủ spec
    ngày 11/12, chờ Minh cập nhật ADR-0005). Bốn điều kiện tiên quyết để tách: kho sự vụ bền dùng chung; một nơi ghi duy nhất cho nhật ký quyết
    định (tiến trình interop gửi bản ghi qua điểm nội bộ của `cuunan-api`, hay dùng kho bền của F02 T016 có khóa ghi); sự kiện liên tiến trình
    (thăm dò bảng hay LISTEN/NOTIFY); hộp thư đi lấy dòng nguyên tử (`SKIP LOCKED` chỉ có ở Postgres; ở kho trong bộ nhớ và SQLite dùng
    `UPDATE interop_delivery SET state='dang_gui' WHERE delivery_id=? AND state='cho'` rồi kiểm số dòng bị đổi). Trước khi tách có một kiểm thử
    chạy hai tiến trình thật (subprocess) cho đường thẻ chuyển giao. `cuunan-interop serve` từ chối khởi động khi kho không phải kho bền.
  - Thùng thẻ theo (đối tác, phạm vi): đọc 60 lần/phút, ghi 30 lần/phút `[Mục tiêu]`, đặt riêng được trong hồ sơ. Trong một tiến trình: thùng
    trong bộ nhớ; nhiều tiến trình (sau khi tách): một dòng mỗi thùng trong Postgres cập nhật nguyên tử. Vượt thì 429 với `Retry-After` và
    tiêu đề `RateLimit`, `RateLimit-Policy` theo bản nháp IETF.
- **Lý do**: FR-008; không dùng Redis 8 (có AGPL, `AGENTS.md` mục 5).
- **Loại**: giới hạn ở cổng vào của tỉnh (không biết phạm vi, không ghi sổ lời gọi); tách tiến trình ngay từ đợt 1 (hướng B: chưa có kho bền
  dùng chung nên tiến trình thứ hai không đọc được sự vụ và làm rẽ nhánh nhật ký; chỉ làm khi đủ bốn điều kiện ở trên).

## R-11 Sổ lời gọi nối chuỗi và neo vào nhật ký quyết định

- **Quyết định**:
  - Bảng `interop_call_log` chỉ ghi thêm (trigger chặn sửa, xóa), mỗi lời gọi một dòng gồm các trường ở data-model.md mục 2.5; băm theo hàm
    chuẩn hóa của F02 (hợp đồng công khai `specs/002-decision-ledger/contracts/ledger-canonical-form.md`, không gọi hàm riêng `_digest`) với chuỗi riêng `interop`. Không có nội dung trả lời, chỉ băm SHA-256 của
    danh sách tên trường đã trả (sắp thứ tự).
  - 00:00 mỗi ngày và mỗi lần xuất sổ: bản ghi `INTEROP:CALL_LOG_ANCHOR` trong nhật ký quyết định với `seq` và băm đầu chuỗi. Lệnh
    `cuunan-interop calls verify` kiểm chuỗi và đối chiếu mọi neo.
  - Lời gọi bị từ chối vì xác thực, phạm vi, vùng, trường: thêm `AUTH:TU_CHOI` (F26) với tác nhân đối tác (AC-F36-03). Lần vượt giới hạn
    chỉ vào sổ lời gọi (không làm nhật ký quyết định phình).
  - Giữ 12 tháng `[Mục tiêu]`; lưu trữ theo đoạn kèm neo, không xóa giữa chuỗi.
- **Lý do**: FR-009; đề án ghi "mọi lời gọi ghi nhật ký"; nhật ký quyết định giữ cho quyết định.
- **Loại**: ghi mọi lời gọi vào nhật ký quyết định (hàng nghìn dòng mỗi ngày lấn bản ghi quyết định); nhật ký truy cập của cổng vào (sửa
  được, không nối chuỗi).

## R-12 Loại hành động và luật gửi đối tác

- **Quyết định**:
  - `ProposedAction.action` thêm `GUI_DOI_TAC` (F01, câu hỏi Q2). Payload: `partner_id`, `profile_version`, `direction` (`day` hoặc `keo`),
    `content_kind` (`handoff`, `cap`, `sitrep`, `package`, `overview`, `incident_view`, `mcp_tool`), `field_names`, `includes_contact`,
    `approval_id`, `doc_status` (`Actual`, `Exercise`) do bên gọi đặt. Các khóa `profile_status`, `agreement_valid`, `allowed_field_names`,
    `free_text_field_names`, `allow_contact`, `accepts`, `incident_in_area`, `approver_role`, `sensitive_field_names`, `sensitive_ack`, `adapter_kind` (`real`, `simulator`),
    `run_mode`, `key_label` do bộ nạp ngữ cảnh đặt từ kho và ghi đè giá trị bên gọi tự khai (F18 FR-016); `approver_role` lấy từ bản duyệt
    `approval_id`, người duyệt là `Actor` đã xác thực của F26.
  - Luật POL-019 (sổ cấp mã ngày 10/12 của F18; câu hỏi Q3), viết kiểu danh sách cho phép, thứ tự kiểm ở contracts/partner-adapters.md mục 6:
    `CHAN` khi `direction == "day"` và `actor_kind != human`, hay `direction == "keo"` và `actor_kind != partner`; `CHAN` khi hồ sơ
    không hiệu lực, thỏa thuận hết hạn, `content_kind` ngoài `accepts`, sự vụ ngoài vùng; `CHAN` khi có trường ngoài danh sách hay có số
    liên lạc mà thỏa thuận không cho; `CHAN` khi `doc_status = Actual` mà bộ nối là giả lập, chạy ở phòng diễn tập hay khóa không phải
    `that`; `HOI_NGUOI` khi chiều đẩy chưa có bản duyệt của `chi_huy` hay `chi_huy_tinh` trong kho, hay có trường nhạy cảm (`vulnerable`, `message_text_redacted`) mà người duyệt chưa đánh dấu cho thẻ đó; `CHO_PHEP` còn lại. Chiều kéo: tác
    nhân `partner` có hồ sơ hiệu lực và phạm vi thì `CHO_PHEP`. Nâng `POLICY_VERSION` khi thêm luật (F18 FR-019).
  - POL-006 vẫn áp cho nội dung báo cáo (`XUAT_BAO_CAO`, `audience = ben_ngoai`) trước khi đóng gói.
- **Lý do**: AG3; mọi bản gửi và mọi lời đọc đều qua một luật thuần, chạy dưới 1 mili giây.
- **Loại**: dùng `XUAT_BAO_CAO` cho mọi thứ (thẻ chuyển giao không phải báo cáo; luật không thấy được trường và số liên lạc).

## R-13 Thẻ chuyển giao điện tử: đồ thị có điểm dừng chờ duyệt

- **Quyết định**:
  - Đồ thị `interop_handoff` (cùng kiểu ba đồ thị hiện có, checkpointer của F03): `build` (dựng `handoff/v1` từ thẻ của F12 và sự vụ, chiếu
    qua danh sách trường) → `propose` (ghi `INTEROP:HANDOFF_PROPOSED`, `ProposedAction` đi qua luật, kết quả `HOI_NGUOI`) → `interrupt()`
    chờ `chi_huy` duyệt hay từ chối → `approve` (kiểm lại luật với bản duyệt) → `enqueue` (ghi việc gửi vào hộp thư đi trong cùng giao dịch
    với bản duyệt, R-14).
  - Trạng thái đồ thị và checkpoint không bao giờ chứa số liên lạc: chỉ cờ `includes_contact` và `contact_ref`; bộ nối lấy số từ kho dữ liệu
    cá nhân ngay lúc gửi và không ghi số vào đâu (AC-F36-23).
  - Khóa chống trùng: SHA-256 của (`incident_id`, `partner_id`, `card_version`); `card_version` tăng khi dữ liệu thẻ đổi.
  - Nút gọi 113 trên giao diện không phụ thuộc đồ thị; ghi nhận "đã gọi" vẫn là `HANDOFF:GHI_NHAN` của F12 (AC-F36-22).
  - Trạng thái đối tác gửi về (`da_nhan`, `da_dieu_luc_luong`, `da_dong`, `tu_choi`) lưu theo thẻ, phát sự kiện cho bàn trực, ghi
    `INTEROP:HANDOFF_STATUS`; không gọi hàm chuyển trạng thái của F01 (AC-F36-24).
- **Lý do**: `AGENTS.md` bất biến 3 (tác dụng phụ ra ngoài đặt sau `interrupt()`); F12 đã loại gửi tự động tới tổng đài (F12 research.md
  R12) và để việc này cho F36 có duyệt.
- **Loại**: duyệt qua một điểm API rồi gửi ngay (không có điểm dừng bền; mất điện giữa chừng thì không biết đã gửi chưa).

## R-14 Hộp thư đi liên thông; mã băm thân (đợt 1) và chữ ký đường truyền (đợt 2)

- **Quyết định**:
  - Bảng `interop_delivery` theo mẫu "transactional outbox": dòng được ghi cùng giao dịch với bản duyệt; tiến trình gửi (luồng nền trong `cuunan-api`; trong
    `cuunan-interop serve` khi đã tách) lấy dòng theo ưu tiên (thẻ chuyển giao, rồi CAP, báo cáo, bản tổng quan) rồi thời điểm.
  - Gửi lại lùi dần 2, 4, 8… tối đa 60 giây; thẻ chuyển giao thử tối đa 8 lần (khoảng 4 phút) `[Mục tiêu]`, báo cáo trong 24 giờ `[Mục tiêu]`.
    2xx có mã tiếp nhận là xong; 409 "đã nhận" là xong với mã cũ; 4xx khác là thất bại hẳn; 5xx, hết giờ, mất kết nối là thử lại. Hết lượt:
    thẻ hiện "chưa gửi được, hãy gọi", nhật ký `INTEROP:DELIVERY_FAILED`.
  - Đợt 1: mỗi yêu cầu đẩy đi trên TLS và có `Idempotency-Key` (bản nháp IETF) cùng `Content-Digest` (RFC 9530); bản CAP đã ký (chữ ký nằm trong bản tin)
    và mã băm từng nội dung của gói EDXL-DE cho bên nhận kiểm tính toàn vẹn và nguồn gốc của bản tin. Với bản giả lập thế là đủ.
  - Đợt 2 (khi có đối tác thật, T085): thêm chữ ký thông điệp HTTP (RFC 9421) ký bằng khóa vận chuyển `van_chuyen` (khóa phần mềm, R-03; không phải khóa `that`)
    trên các thành phần `@method`, `@target-uri`, `content-digest`, `idempotency-key`, `content-type`; đối tác kiểm bằng bộ khóa công
    bố. Thư viện `http-message-signatures` 3.1.0 (Apache-2.0; phụ thuộc `http-sf` 1.5.0, MIT), thêm vào nhóm `interop` khi làm T085.
  - OFFLINE: bộ nối thật dừng, giữ thứ tự; bộ nối giả lập trên `127.0.0.1` vẫn chạy vì không rời máy; có mạng thì bộ nối thật gửi tiếp (F19).
- **Lý do**: FR-016, AG7; một thẻ không được tới đối tác hai lần, và không được mất.
- **Loại**: gửi đồng bộ trong yêu cầu duyệt (người duyệt phải chờ mạng; lỗi mạng làm mất thẻ); hàng đợi ngoài (thêm hạ tầng, Redis bị cấm).

## R-15 Bản giả lập từng đối tác và kiểm thử hợp đồng

- **Quyết định**:
  - Giao diện `PartnerAdapter` (contracts/partner-adapters.md): `partner_kind`, `simulated`, `deliver(package) -> DeliveryReceipt`,
    `health()`. Bộ nối thật và bản giả lập cài cùng giao diện; theo khuôn bộ nối của F05.
  - `cuunan-interop sim --partner tong_dai_113|tong_dai_112|vndms|ioc_tinh --port 8300`: ứng dụng nhỏ cài phía đối tác của hợp đồng: kiểm
    chữ ký đường truyền và mã băm, trả mã tiếp nhận tiền tố `MP-` (ví dụ `MP-113-000123`), gửi trạng thái về qua giao diện cho đối tác bằng
    khóa của chính nó (đăng ký sẵn thành hồ sơ đối tác mô phỏng khi chạy cấu hình phát triển). Chế độ lỗi: `delay`, `reject`, `duplicate`,
    `down`, `malformed`, đặt bằng tham số hay điểm điều khiển cục bộ. Cổng 8300 (F34 dùng 8100, F35 dùng 8200).
  - Bộ kiểm thử hợp đồng `backend/tests/interop/contract/` chạy theo tham số bộ nối: `simulator` luôn chạy; `real` chỉ chạy khi có
    `CUUNAN_INTEROP_REAL_<LOẠI>_URL` và khóa thật, không có thì pytest ghi "bỏ qua" kèm lý do (AC-F36-26).
  - Nhãn: bộ nối `simulated` thì giao diện có huy hiệu "mô phỏng" ở thẻ, màn đối tác, màn báo cáo; tệp nhận được và mã tiếp nhận mang nhãn.
  - Bộ nối thật chỉ khởi động khi `CUUNAN_INTEROP_MODE = real`, hồ sơ hiệu lực, `run_mode = ops` và khóa ký nhãn `that` (AC-F36-28).
  - Biến cho danh sách bộ nối thật của F35: `CUUNAN_INTEROP_SIGNING_KEY_FILE`, `CUUNAN_INTEROP_TOKEN_KEY_FILE`, `CUUNAN_INTEROP_TRANSPORT_KEY_FILE`,
    `CUUNAN_INTEROP_REAL_TONG_DAI_113_URL`, `CUUNAN_INTEROP_REAL_TONG_DAI_112_URL`, `CUUNAN_INTEROP_REAL_VNDMS_URL`,
    `CUUNAN_INTEROP_REAL_IOC_TINH_URL` (vi phạm khi có giá trị); `CUUNAN_INTEROP_MODE` (vi phạm khi `real`).
- **Lý do**: tiêu chí 6; luật kết nối kèm bản giả lập.
- **Loại**: giả lập bằng hàm giả trong kiểm thử (không chạy được khi demo, không có chữ ký thật); dùng chung một bản giả lập cho mọi đối tác
  (mã tiếp nhận và hành vi khác nhau).

## R-16 Nhập bản đồ cứu hộ tình nguyện

- **Quyết định**:
  - Định dạng: bảng CSV (UTF-8, có hoặc không BOM, đoán dấu phân cách) và GeoJSON (RFC 7946) gồm các điểm. Mỗi nguồn có hồ sơ
    `VolunteerMapSource`: ánh xạ cột (nội dung, vĩ độ, kinh độ hoặc địa chỉ, thời điểm, mã dòng, số liên lạc), điều khoản sử dụng (bắt buộc),
    mức tin cậy của nguồn (`chua_danh_gia` mặc định, `thap`, `vua`) do `quan_tri` đặt.
  - Mỗi dòng thành một `IntakeItem` gửi vào `accept()` của F05 với kênh `ban_do_tinh_nguyen` (F01 thêm giá trị), người gửi `tinh_nguyen`,
    khóa chống trùng `nguồn:mã dòng` hoặc `nguồn:SHA-256 của dòng đã chuẩn hóa` khi không có mã dòng. Cùng mã dòng mà nội dung khác thì tạo tin
    mới có `source_ref` trỏ tin cũ (F05, "Sửa tin đã gửi").
  - Dòng thiếu cả nội dung lẫn vị trí: từ chối với lý do. Báo cáo nhập: số dòng nhận, trùng, từ chối và lý do; nhật ký
    `INTEROP:VOLUNTEER_IMPORTED` với băm tệp. Tệp gốc không lưu.
  - `received_at` của tin luôn là giờ máy chủ lúc nhận (theo F05, hàng chờ lấy việc theo `(process_rank, received_at)`); giờ trong tệp vào
    `source_time`. Dòng nhập hàng loạt có `process_rank = 2` (việc nhờ F05) nên tin trực tiếp luôn được xử lý trước dòng nhập; dòng bản đồ chỉ
    dùng bộ trích xuất quy tắc hay mô hình cục bộ, không tới mô hình đám mây (POL-003, việc nhờ F18; nguồn bản đồ không có thỏa thuận chia sẻ nên không có ngoại lệ). Lọc trước theo `OperatingArea`: dòng ngoài địa bàn bị từ chối `ngoai_dia_ban`
    và tính vào báo cáo nhập, không vào hàng "Cần người xem".
  - Đưa vào hàng theo đợt 50 dòng mỗi 10 giây `[Mục tiêu]` (1.000 dòng trong khoảng 3,3 phút theo nhịp đưa vào, chưa tính thời gian trích xuất;
    SC-006 cho 5 phút), để tại mọi lúc chỉ có một đợt nhỏ đứng trước tin trực tiếp của người dân. Cơ chế bảo đảm AC-F36-35 là
    `process_rank = 2` cùng trích xuất bằng quy tắc, không phải nhịp đưa vào.
  - Điểm tin cậy: dòng bản đồ là bằng chứng loại `ban_do_tinh_nguyen` của F10 (thêm một dòng vào bảng mục 2 của F10 data-model): sinh khi
    một dòng bản đồ khớp sự vụ; `weight` 0; tính một nguồn gián tiếp (`SourceTally.indirect`, thành phần nguồn độc lập tối đa 0,6 khi chỉ
    có nguồn gián tiếp, đúng quy tắc GĐ1 của F10 data-model mục 3); khóa người quan sát là mã nguồn bản đồ; `detail` ghi tên nguồn và mức.
    Không gắn `is_reshare` (cờ này đưa dòng vào `SourceTally.excluded`, tức không tính là nguồn nào); giữ loại bằng chứng mới theo quyết định đã chốt ở F10 (Q7), kèm kiểm thử không đếm hai lần (`test_volunteer_row_counted_once`, T115). Điểm C thấp hơn không hạ P1 (sàn của
    F01). Công thức C không đổi (câu hỏi Q7).
  - Kéo theo lịch từ địa chỉ của nguồn: chỉ ONLINE, `quan_tri` bật, mỗi 10 phút `[Mục tiêu]`, dùng `ETag`; GĐ3.
  - Kịch bản thử: `data/scenarios/S1-dong-dak-lak-2025-11/volunteer_map.csv` tổng hợp, số trong dải 0900000xxx.
- **Lý do**: tiêu chí 5; đề án (bản đồ tình nguyện 10/2025: trùng, lỗi thời, chưa xác minh, không nối ban chỉ huy).
- **Loại**: nhập thẳng thành sự vụ (bỏ qua gộp trùng và xếp mức, vi phạm AG5); coi mỗi dòng là người quan sát gốc (thổi phồng độ tin cậy vì
  bản đồ thường chép lại tin trên mạng xã hội).

## R-17 Ca đối tác chuyển về xã

- **Quyết định**:
  - `POST /interop/v1/referrals` (phạm vi `referral.write`): `partner_ref` (khóa chống trùng), `commune_code`, `text`, `location` (tọa độ hoặc
    địa chỉ, tùy chọn), `caller_phone` (tùy chọn), `partner_received_at`. Trường `priority`, `state`, `team_id` hay khóa lạ thì 422 `FIELD_FORBIDDEN`
    (mô hình cấm trường lạ).
  - Đi vào `accept()` của F05 với kênh `doi_tac` (F01 thêm giá trị), nhãn nguồn là tên đối tác; số được che như mọi kênh; chỉ trích xuất bằng quy tắc hay mô hình cục bộ, trừ khi thỏa thuận có `allow_cloud_extraction` (POL-003, việc nhờ F18; họ tên, địa chỉ do cơ quan khác chuyển tới không được lọt tới mô hình đám mây chỉ vì POL-003 hiện chỉ che số điện thoại và email); trả `ticket_code`
    của biên nhận F05 để đối tác tra trạng thái. Ngoài vùng: 403 `OUT_OF_AREA`. Ghi `INTEROP:REFERRAL_RECEIVED`.
  - Xã có nút biên (F34): máy chủ nhận và chuyển theo đường đồng bộ của F34.
- **Lý do**: AC-F36-36, AC-F36-37; tích hợp hai chiều mà không để đối tác đặt mức hay trạng thái (AG4, AG5).
- **Loại**: cho đối tác tạo sự vụ trực tiếp (bỏ qua gộp trùng, xếp mức).

## R-18 Máy chủ công cụ chỉ đọc cho tác tử của đối tác (GĐ4)

- **Quyết định**:
  - Máy chủ công cụ theo Model Context Protocol, truyền qua HTTP có luồng, gắn ở `/interop/v1/mcp` trong ứng dụng đối tác; xác thực theo
    phần ủy quyền của đặc tả MCP hiện hành lúc làm (đề án dẫn bản 2026-07-28): máy chủ công cụ là máy chủ tài nguyên, công bố siêu dữ liệu
    tài nguyên được bảo vệ (RFC 9728), nhận đúng mã truy cập và DPoP của R-07 với phạm vi `mcp.tools`.
  - Ba công cụ: `liet_ke_su_vu`, `xem_su_vu`, `bao_cao_moi_nhat`; mỗi công cụ gọi đúng bộ chiếu, luật (chiều kéo, `content_kind = mcp_tool`)
    và sổ lời gọi của giao diện cho đối tác. Không có công cụ ghi hay gửi.
  - Kết quả chỉ là nội dung có cấu trúc, không có văn bản tin của người dân (danh mục trường đánh dấu trường chữ tự do là không dùng được cho
    công cụ), và có trường `notice` cố định "dữ liệu từ hệ thống khác, không phải chỉ dẫn" (giảm rủi ro chèn lệnh sang tác tử của đối tác).
  - Thư viện: SDK `mcp` 2.3.0 (MIT); kiểm lại cây phụ thuộc bằng `tools/check_licenses.py` khi thêm.
- **Lý do**: đề án GĐ4 "MCP mở cho đối tác"; dùng lại toàn bộ lớp bảo vệ của giao diện cho đối tác.
- **Loại**: cho tác tử dùng thẳng giao diện lập trình (được, và vẫn được; máy chủ công cụ chỉ thêm cách mô tả cho tác tử).

## R-19 Giao diện

- **Quyết định**:
  - Bàn trực (S05, F12): trong thẻ chuyển giao, nút "Gửi điện tử tới 113" cạnh nút gọi, chỉ hiện khi nơi nhận có hồ sơ hiệu lực; hộp xem
    trước liệt kê từng trường và nhãn "theo thỏa thuận", ô "gửi kèm số liên lạc" chỉ hiện khi thỏa thuận cho; chip trạng thái gửi, mã tiếp
    nhận, trạng thái "theo 113"; huy hiệu "mô phỏng".
  - Hàng chờ duyệt của chỉ huy: thẻ chờ duyệt hiện cạnh đề xuất điều động (F14), duyệt từng thẻ.
  - Báo cáo (S09, F17): nút "Tải CAP đã ký", "Tải gói EDXL", "Gửi cho đối tác" (chọn đối tác có hồ sơ); kết quả kiểm lược đồ.
  - Quản trị (S17): thẻ "Đối tác liên thông" gồm hồ sơ và phiên bản, kích hoạt người thứ hai, khóa của đối tác, khóa ký của đơn vị, sổ lời gọi
    (lọc theo đối tác, khóa, mã kết quả), nguồn bản đồ tình nguyện, nhập tệp và báo cáo nhập.
  - Trung tâm tỉnh (S18, F33): nút "Gửi bản tổng quan" khi có hồ sơ đối tác cấp quốc gia.
  - Theo hệ thiết kế của F41; mọi chuỗi tiếng Việt có dấu.
- **Lý do**: AC-F36-21, AC-F36-22, AC-F36-27.
- **Loại**: một màn liên thông riêng cho cán bộ trực (thêm một chỗ phải nhìn trong đêm lũ).

## R-20 Hiệu năng, giấy phép và phụ thuộc

- **Quyết định**:
  - Nhóm phụ thuộc tùy chọn `interop` trong `backend/pyproject.toml`: `signxml` 5.4.0 (Apache-2.0), `lxml` 6.2.1 (BSD-3-Clause), `xmlschema`
    4.3.2 (MIT) với `elementpath` 5.1.4 (MIT), `PyJWT[crypto]` 2.15.1 (MIT), cộng `http-message-signatures` 3.1.0 (Apache-2.0) với `http-sf` 1.5.0 (MIT) khi làm T085 (đợt 2, chữ ký đường truyền),
    `cryptography` (Apache-2.0 OR BSD-3-Clause, chưa có trong `uv.lock` ở `756a361`) cùng `cffi` (MIT) và `pycparser` (BSD-3-Clause). `signxml` kéo `certifi` (MPL-2.0), đã có trong `backend/uv.lock` qua
    `httpx`, nên không thêm cảnh báo mới. GĐ4 thêm `mcp` 2.3.0 (MIT) trong nhóm riêng `interop-mcp`. Bản demo GĐ0 và laptop không cài nhóm này vẫn chạy; mã `interop` nhập
    trễ và báo rõ khi thiếu nhóm.
  - Giờ của đợt 1 là ước lượng chưa qua spike T006 và T151 (4–6 giờ ở đầu đợt: ký một CAP mẫu, nhúng vào gói DE, kiểm lược đồ ngoại tuyến, đo thời gian nạp
    lược đồ trên laptop demo); sau spike chốt lại giờ của T019, T033, T047, T048. Việc chỉ có ý nghĩa khi có đối tác thật (User Story 8 và 9, chữ ký thông điệp
    HTTP, DPoP, bản giả lập 112, VNDMS và tỉnh, kéo bản đồ theo lịch, bảng Postgres) ở đợt 2.
  - Mục tiêu hiệu năng: ký một bản CAP ≤ 200 ms, kiểm lược đồ một gói ≤ 1 giây, chiếu một trang 100 sự vụ ≤ 100 ms `[Mục tiêu]`; SC-005 đo
    bằng kiểm thử với bản giả lập trên máy.
  - Nếu cần khóa trên thiết bị qua PKCS#11 (câu hỏi Q9) thì dùng `python-pkcs11` (MIT), không dùng `PyKCS11` (GPL).
  - Lược đồ OASIS chép kèm thông báo bản quyền (R-06); ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` phần "Phụ thuộc".
- **Lý do**: ADR-0007, `tools/check_licenses.py`; không gói nào thuộc nhóm bị cấm.

## Câu hỏi chờ người khác trả lời

| # | Câu hỏi | Ai trả lời | Cho tới khi có câu trả lời |
|---|---|---|---|
| Q1 | Tổng đài 113 hợp nhất công bố chuẩn kết nối khi nào, theo định dạng gì (`docs/tong-the/07-cau-hoi-mo.md` Q5) | Minh Ngô (theo dõi) | Hợp đồng trung lập `handoff/v1` và bản giả lập 113 (T098); bộ nối thật ghi "bỏ qua" |
| Q2 | F01: thêm `ActorKind.partner`, kênh `ban_do_tinh_nguyen` và `doi_tac`, hành động `GUI_DOI_TAC`, loại bằng chứng `ban_do_tinh_nguyen` | Chủ F01 (Minh Ngô) | Thêm theo data-model.md mục 3 (T020); kiểm thử hợp đồng giữ đỏ tới khi chủ F01 đồng ý |
| Q3 | F18: số luật gửi đối tác; thứ tự kiểm cùng POL-006 | Chủ F18 (Minh Ngô) | **Đã trả lời**: số POL-019 (sổ cấp mã ngày 10/12 của F18); POL-019 không thay POL-006, nội dung báo cáo vẫn qua `XUAT_BAO_CAO` và POL-006 trước khi ký và đóng gói (T081; `docs/POLICY.md`) (Tiến, chủ spec, 11/12) |
| Q4 | F26: chủ thể loại đối tác, các thao tác `interop.*` | Chủ F26 (Hiếu Ngô) | **Đã trả lời**: chủ thể đối tác là `ActorKind.partner` theo F26 (commit fd0313d, nhánh `spec/F26-auth-rbac`); không dùng `system`, vì AC-F26-06 chỉ cho `system` ở bước máy tự làm. Đối tác không mang vai nào, chỉ có các phạm vi ở R-08; vùng lấy từ sổ đối tác đã kích hoạt. Dòng quyền thêm theo R-08 (T021); `test_rbac_matrix.py` của F26 vẫn xanh (Tiến, chủ spec, 11/12) |
| Q5 | F02: các bản ghi `INTEROP:*`, chuỗi `interop` dùng hàm băm của F02, bản ghi neo | Chủ F02 (Minh Ngô) | Bản ghi theo data-model.md mục 7 (T137) |
| Q6 | F17: lược đồ CAP đặt trong gói `interop/schemas/oasis/` để kiểm lúc chạy; kiểm thử của F17 trỏ vào đó | Chủ F17 (Hiếu Ngô) | **Đã trả lời**: gói của F36 là nguồn duy nhất khi đã có (F17 research R4, commit 0ac4e7f). F17-T011 (GĐ1) làm trước và chép `CAP-v1.2.xsd` vào `backend/tests/data/cap/`; khi F36-T019 vào nhánh, F17-T007 đọc lược đồ từ `interop/schemas/oasis/`, đổi đường dẫn và gỡ bản chép của F17 nằm trong F36-T019. `test_cap_schema_copies_identical` đổi thành kiểm băm bản trong gói so với băm ghi ở `NOTICE.md` (T010) (Tiến, chủ spec, 11/12) |
| Q7 | F10: loại bằng chứng `ban_do_tinh_nguyen` trọng số 0, tính là nguồn gián tiếp | Chủ spec F10 (Tiến); người phụ trách (Hiếu Ngô); spec F10 được sửa trên nhánh #20 | **Đã trả lời**: dòng bản đồ là bằng chứng loại `ban_do_tinh_nguyen` của F10: `weight` 0, nguồn GIÁN TIẾP (`SourceTally.indirect`), khóa là mã nguồn bản đồ, không gắn `is_reshare`, không hạ P1 (T119) (Tiến, chủ spec, 11/12) |
| Q8 | Mẫu thỏa thuận chia sẻ dữ liệu: duyệt pháp lý; cơ sở pháp lý cho số liên lạc theo Luật Bảo vệ dữ liệu cá nhân 91/2025 | Vai A, tư vấn pháp lý | Mẫu ghi "chưa duyệt pháp lý" (T110); hồ sơ mô phỏng không cho số liên lạc |
| Q9 | Chứng thư số cho đơn vị vận hành: tổ chức chứng thực, thuật toán, khóa trên thiết bị (USB token hay HSM, cần PIN) hay tệp (ký ở máy chỉ huy bằng công cụ của tổ chức cấp chứng thư rồi tải bản đã ký lên, hay dùng HSM đặt ở máy chủ), dịch vụ dấu thời gian; nếu cần PKCS#11 thì `python-pkcs11` (MIT), không dùng `PyKCS11` (GPL) | Vai A (cùng Q6 của tổng thể); vẫn mở, chờ Minh | Khóa tự cấp nhãn `thi_diem`; bản tin luôn diễn tập (T032) |
| Q10 | Nguồn bản đồ tình nguyện cụ thể và điều khoản sử dụng | Vai A | Chỉ nguồn tổng hợp của kịch bản S1 (T123) |
| Q11 | Kết nối trực tiếp hay qua nền tảng tích hợp, chia sẻ dữ liệu cấp tỉnh (LGSP) và cấp quốc gia (NDXP) của tỉnh; VNDMS có nhận EDXL-SitRep không | Vai A (hỏi đơn vị vận hành LGSP của tỉnh và đơn vị vận hành VNDMS, T146) | Giả định mặc định: bộ nối qua LGSP chỉ là một bộ nối khác, `handoff/v1` không đổi (như bộ chuyển đổi của 113, R-01). VNDMS nhận EDXL-SitRep là giả định chưa kiểm chứng; đóng gói và gửi cho VNDMS chỉ chạy với bản giả lập |
