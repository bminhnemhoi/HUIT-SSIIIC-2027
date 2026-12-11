# Hợp đồng: ký bản CAP, bộ khóa công bố và công cụ kiểm (F36)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/interop/signing.py`, `keys.py`, `verify.py`

## 1. Hồ sơ chữ ký (theo CAP 1.2 mục 3.3.4.1)

Khóa ký bản CAP (`purpose = cap`, nhãn `that`, `thi_diem`, `dien_tap`) chỉ ký bản CAP vào lúc chỉ huy bấm ký (mục 2); không dùng để ký yêu cầu HTTP. Khóa vận chuyển `van_chuyen` (`purpose = transport`) là khóa phần mềm riêng, không ký được CAP (mục 3, mục 4).

| Mục | Giá trị |
|---|---|
| Kiểu | Enveloped Signature, W3C XML-Signature |
| Vị trí | phần tử `ds:Signature` là con cuối của `alert`, sau mọi `info` |
| `Reference` | đúng một, `URI=""` |
| Biến đổi | `http://www.w3.org/2000/09/xmldsig#enveloped-signature`, rồi `http://www.w3.org/2001/10/xml-exc-c14n#` |
| `CanonicalizationMethod` | `http://www.w3.org/2001/10/xml-exc-c14n#` |
| `DigestMethod` | `http://www.w3.org/2001/04/xmlenc#sha256` |
| `SignatureMethod` | `http://www.w3.org/2001/04/xmldsig-more#rsa-sha256` (mặc định) hoặc `http://www.w3.org/2001/04/xmldsig-more#ecdsa-sha256` |
| `KeyInfo` | `ds:KeyName` = `key_id`; `ds:X509Data/ds:X509Certificate` |

## 2. Ký

```text
sign_cap(report_id, actor) -> SignedDocument
  1. Lấy SitRep theo report_id; status phải là da_duyet và fingerprint khớp approval.fingerprint → không thì 409 REPORT:DAU_VET_LECH (của F17)
  2. ProposedAction(XUAT_BAO_CAO, audience=ben_ngoai, format=cap) qua POL-006 → CHO_PHEP (vai chi_huy)
  3. key = SigningKey hieu_luc; không có → 409 "chưa có khóa ký đang hiệu lực"
  4. Nếu key.label != that: trạng thái trong bản CAP phải là Exercise (F17 đã dựng theo R5 của F17; nếu không khớp thì từ chối, không sửa)
     (nhãn `that` chỉ có khi chuỗi chứng thư của khóa kiểm được tới mỏ neo `CUUNAN_INTEROP_TRUST_ANCHORS`; chứng thư tự dựng không có nhãn này)
  5. xml_signed = Signer.sign(SitRep.cap.xml); kiểm ngay bằng verify (mục 4) trước khi lưu
  6. Kiểm lược đồ CAP 1.2 (lược đồ cho phép phần tử xmldsig ở cuối alert)
  7. Lưu SignedDocument; ghi INTEROP:CAP_SIGNED
```

Điểm nội bộ: `POST /api/interop/reports/{report_id}/sign-cap` (contracts/console-api.md mục 2).

## 3. Bộ khóa công bố (`GET /interop/v1/keys`, `cuunan-interop keys export`)

```json
{"keys": [
  {"kty": "RSA", "kid": "hoa-thinh-2026-01", "use": "sig", "alg": "RS256", "n": "…", "e": "AQAB", "x5c": ["…"],
   "cuunan_label": "thi_diem", "cuunan_purpose": "cap", "cuunan_status": "hieu_luc",
   "cuunan_not_before": "2026-12-10T00:00:00+07:00", "cuunan_not_after": "2027-12-10T00:00:00+07:00", "cuunan_revoked_at": null}
]}
```

Có mọi khóa `hieu_luc`, và mọi khóa `het_han` hay `thu_hoi` còn trong thời gian lưu bản tin (bằng `retention_days` lớn nhất của các thỏa
thuận, tối thiểu 1 năm `[Mục tiêu]`). Khóa vận chuyển `van_chuyen` (đợt 2) nằm trong cùng bộ khóa với `"cuunan_label": "van_chuyen"` và `"cuunan_purpose": "transport"`; bộ kiểm CAP chỉ nhận khóa `cuunan_purpose = cap`. Bộ khóa dùng để kiểm chữ ký đường truyền từ đợt 2 (contracts/partner-adapters.md mục 3).

## 4. Kiểm (`verify.py`, `cuunan-interop verify <tệp> --keys <bộ khóa>`)

Đầu ra là một trong các kết luận, kèm `key_id`, `label`, lý do:

| Kết luận | Khi nào |
|---|---|
| `hop_le` | chữ ký đúng, khóa trong bộ khóa, `hieu_luc` hay `het_han` mà `sent` trong hạn khóa |
| `bi_sua` | băm hay chữ ký không khớp (AC-F36-01) |
| `khoa_la` | `KeyName` hay chứng thư không có trong bộ khóa, hay khóa có `cuunan_purpose = transport` (khóa vận chuyển không ký CAP) |
| `khoa_het_han` | `sent` ngoài `not_before`…`not_after` của khóa |
| `khoa_thu_hoi_truoc` | khóa thu hồi lúc T và `sent` < T; câu kèm "khóa đã thu hồi lúc T, bản ký trước thời điểm đó; giờ ký do bên ký đặt" |
| `khoa_thu_hoi_sau` | khóa thu hồi lúc T và `sent` ≥ T: không hợp lệ |
| `cau_truc_sai` | không có hoặc có nhiều `Signature`, `Reference` khác `URI=""`, có DTD hay thực thể ngoài |

Luật kiểm: tắt DTD, thực thể ngoài và tải mạng khi phân tích; chỉ dùng phần đã ký mà hàm kiểm trả lại; nhãn khóa khác `that` thì in thêm
"bản thí điểm" hay "bản diễn tập". `verify` nhận gói EDXL-DE thì tách từng `alert` thành tài liệu riêng (giữ khai báo không gian tên) rồi mới kiểm, vì `Reference URI=""` trỏ tới gốc
của tài liệu chứa chữ ký và một CAP nhúng trong `embeddedXMLContent` sẽ không kiểm được nếu kiểm ngay trong gói. Công cụ chạy không cần mạng (AC-F36-10). Mã thoát: 0 với `hop_le`, 1 với mọi kết luận khác.

## 5. Bộ ca kiểm (SC-001)

`backend/tests/interop/data/signing_cases/`: một bản CAP ký đúng; 30 bản sửa một ký tự ở các vị trí khác nhau (trong `info`, `area`,
`sent`, thuộc tính, trong chính `SignatureValue`, `DigestValue`); bản thêm `Signature` thứ hai; bản bọc chữ ký (chữ ký đúng nhưng nội dung
thật nằm ở phần tử khác); bản có DTD; một CAP đã ký lấy ra từ gói EDXL-DE (kết luận `hop_le`). Kiểm thử khẳng định đúng kết luận cho từng bản.
