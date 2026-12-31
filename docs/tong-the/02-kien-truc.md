# 02. Kiến trúc tổng thể

Tài liệu này mô tả kiến trúc ở mức sản phẩm, đủ để mọi spec dùng chung một ngôn ngữ. Chi tiết mô-đun mã ở
`docs/kien-truc/README.md`; lý do công nghệ ở `docs/adr/`.

## 1. Luồng một sự vụ, từ tin nhắn đến khi đóng

```text
Tin vào (form web, Zalo, SMS, tổng đài, phát lại)
  → chuẩn hóa tiếng Việt (F06) → trích xuất có kiểu (F07) → định vị, đổi địa danh cũ sang mới (F08)
  → gộp trùng thành sự vụ (F09) → sổ bằng chứng, điểm tin cậy (F10) → xếp ưu tiên có lý do (F11)
  → hàng đợi bàn trực (F12) → người duyệt, sửa, gộp, tách (F13)
  → solver đề xuất điều động (F14) → người chỉ huy duyệt → thẻ nhiệm vụ cho đội (F15)
  → phản hồi người dân theo mẫu đã duyệt (F16) → đội báo "đã đưa ra an toàn" → RESOLVED
  → báo cáo tình hình, CAP (F17); mọi bước ghi nhật ký chuỗi băm (F02)
Song song: sổ trạng thái hộ và hàng rà soát người không lên tiếng (F38)
```

## 2. Chuỗi quyết định sáu tầng

| Tầng | Ai làm | Ràng buộc |
|---|---|---|
| L0 Trích xuất | LLM điền schema `ExtractedRequest` | Qua validator cấu trúc và ngữ nghĩa; sai thì thử lại có giới hạn, rồi vào hàng "Cần người xem" (AG1) |
| L1 Xếp ưu tiên | Luật cứng và công thức điểm U | Sàn P1 khi có dấu hiệu nguy hiểm tính mạng; lưới an toàn: bộ dò quy tắc chạy song song, hợp kết quả kiểu HOẶC cho nguy cơ tính mạng |
| L2 Phân công | Solver (VROOM, dự phòng tham lam) | Mục tiêu có trọng số ưu tiên; một ca P1 không bao giờ thua tổng của các ca thấp hơn |
| L3 Chặn | Policy Guardian (`policy/rules/`) | Mọi `ProposedAction` qua luật, kết quả `CHO_PHEP`, `HOI_NGUOI` hoặc `CHAN` |
| L4 Duyệt | Con người, qua `interrupt()` | Bắt buộc `approver_id`; chỉ `chi_huy` đưa sự vụ vào `ASSIGNED` (I1) |
| L5 Nhật ký | `ledger/` | Chỉ ghi thêm, nối chuỗi băm, `verify()` chỉ đúng dòng bị sửa |

**Supervisor là máy trạng thái tất định**, không phải một LLM làm "quản lý" (ADR-0001). Hệ đa tác tử chỉ
dùng ở chỗ việc song song được; việc tuần tự đi qua đồ thị cố định có điểm lưu và điểm chờ người.

## 3. Bảy mô-đun

| Mã | Mô-đun | Tính năng chính |
|---|---|---|
| M1 | Cổng công dân | F05, F16, F20, F21, F30, F31, F32, F42 |
| M2 | Lõi trí tuệ | F01, F03, F06, F07, F08, F09, F10, F11, F14, F19, F22, F23, F34, F37 |
| M3 | Bàn điều hành đa cấp | F12, F13, F33, F38, F40 |
| M4 | Ứng dụng hiện trường | F15, F29 |
| M5 | Dữ liệu, mô phỏng, huấn luyện | F04, F24, F35 |
| M6 | Liên thông và tiêu chuẩn | F17, F36, F43 |
| M7 | Lớp tin cậy | F02, F18, F25, F26, F27, F28 |
| — | Nền chung | F41 (hệ thiết kế) |

## 4. Máy trạng thái sự vụ (16 trạng thái)

Nguồn: `backend/src/cuunan/domain/state_machine.py`. Mọi chuyển trạng thái đi qua `transition()` và ghi
đúng một dòng nhật ký (I7).

| Từ | Được sang |
|---|---|
| `RECEIVED` | `NORMALISED` |
| `NORMALISED` | `NEED_INFO`, `CLUSTERED` |
| `NEED_INFO` | `NORMALISED` |
| `CLUSTERED` | `UNCONFIRMED` |
| `UNCONFIRMED` | `CONFIRMED`, `TRIAGED` |
| `CONFIRMED` | `TRIAGED` |
| `TRIAGED` | `REVIEW`, `PROPOSED`, `ESCALATED`, `STALE` |
| `REVIEW` | `TRIAGED`, `REJECTED` |
| `PROPOSED` | `ASSIGNED`, `TRIAGED` |
| `ASSIGNED` | `EN_ROUTE` |
| `EN_ROUTE` | `RESOLVED`, `BLOCKED` |
| `BLOCKED` | `TRIAGED` |
| `ESCALATED` | `ASSIGNED`, `PROPOSED`, `RESOLVED`, `TRIAGED`. Chỉ `chi_huy` đưa sự vụ vào đây và trả về `TRIAGED`; đóng sang `RESOLVED` phải do người. Hệ thống không tự leo thang: P1 thiếu đội ở lại `TRIAGED` kèm cảnh báo `P1_KHONG_DU_DOI` (quyết định D3, `specs/README.md` mục 8.1; F01 T036) |
| `STALE` | `TRIAGED`, `RESOLVED` |
| `REJECTED` | `TRIAGED` |
| `RESOLVED` | (kết thúc) |

**Bất biến I1–I7** (đề án mục 4.6): I1 chỉ `chi_huy` đưa vào `ASSIGNED`; I2 chỉ gọi lại thành công mới
được `CONFIRMED`; I3 chỉ người hạ P1; I4 P1 quá T phút chưa `ASSIGNED` hay `ESCALATED` thì cảnh báo lên trên (hệ thống cảnh báo, không tự chuyển trạng thái); I5 tin chỉ do người
thân báo mà quá hạn không xác nhận thì `STALE`; I6 chỉ người đưa vào `REJECTED`; I7 mỗi chuyển trạng thái
đúng một bản ghi nhật ký. Định nghĩa chính xác ở `docs/kien-truc/README.md` mục 6.

## 5. Tám bất biến của hệ thống (`AGENTS.md` mục 4)

1. **AG1** Đầu ra LLM phải qua schema và validator ngữ nghĩa trước khi ghi; sai thì thử lại có giới hạn,
   sau đó vào hàng "Cần người xem".
2. **AG2** LLM không quyết định mức ưu tiên cuối cùng, không phân công.
3. **AG3** Mọi tác dụng phụ ra bên ngoài chỉ xảy ra sau khi có người duyệt (hoặc dùng mẫu tin đã duyệt) và
   phải đi qua Policy Guardian.
4. **AG4** Chỉ con người được hạ mức P1.
5. **AG5** Không bỏ qua máy trạng thái.
6. **AG6** Không gửi dữ liệu cá nhân thật ra API nước ngoài.
7. **AG7** Demo chạy được khi không có mạng; kết quả có nhãn `live`, `cached` hoặc `rules`.
8. **AG8** Không trình bày mục tiêu như kết quả; số chưa đo gắn `[Mục tiêu]`.

## 6. Hợp đồng dữ liệu

Nguồn: `backend/src/cuunan/domain/models.py`, trừ dòng ghi tệp khác. Spec chỉ dùng các tên dưới đây; hợp đồng chưa có trong mã ghi
"(mới)".

| Hợp đồng | Đại diện cho | Trường then chốt |
|---|---|---|
| `RawMessage` | Tin gốc từ một kênh | `channel`, `received_at`, `text`, `sender_kind`, `contact_ref` (khóa tới kho dữ liệu cá nhân, không phải số thô) |
| `ExtractedRequest` | Kết quả trích xuất có kiểu | `people_count`, `vulnerable`, `hazards`, `water_trend`, `says_already_safe`, `is_reshare`, `location`, `missing_fields`, `source`, `model_version` |
| `Location` | Vị trí đã chuẩn hóa | `lat`, `lon`, `plus_code`, `commune_code`, `commune_name`, `old_admin_text`, `resolution`, `confidence` |
| `EvidenceItem` | Một bằng chứng | `type` (độc lập, vùng ngập, mưa, gọi lại, nhất quán, ảnh, đội hiện trường, mâu thuẫn), `callback_result`, `weight` |
| `Incident` (vai `VerifiedIncident`) | Sự vụ đã gộp | `state`, `report_ids`, `independent_sources`, `evidence`, `credibility`, `triage`, `assigned_team_id`, `ticket_code` |
| `TriageDecision` | Quyết định ưu tiên | `urgency` U, `credibility` C, `actionability` A, `category`, `abstained`, `rule_hits`, `rationale_vi`, `evidence_ids`, `decided_by`, `override_reason` |
| `Team` | Đội cứu hộ | `mode` (đường bộ, ca nô, đi bộ), `capacity`, `skills`, `status`, `synthetic` |
| `DispatchPlan`, `Assignment` | Đề xuất điều động | `solver`, `assignments`, `unassigned`, `status`, `approver_id` |
| `CitizenMessage` | Tin gửi người dân | `ticket_code`, `template_id`, `body_vi`, `automated = True` |
| `ProposedAction`, `PolicyVerdict` | Hành động sắp ra ngoài và phán quyết | `action` (gửi tin dân, giao nhiệm vụ, đổi mức, xuất báo cáo, gọi LLM đám mây, đặt trạng thái), `verdict` |
| `DecisionLogEntry` | Một dòng nhật ký | `seq`, `actor_kind`, `action`, `payload`, `ruleset_version`, `prev_hash`, `hash` |
| `SitRep`, `CAPAlert` | Báo cáo tình hình, bản tin CAP 1.2 | F17; báo cáo mang neo nhật ký (`ledger_anchor`) |
| `Household`, `HouseholdStatus` | Hộ trong sổ trạng thái hộ | F38, `domain/households.py`: khóa hộ, thôn, vị trí, cờ người yếu thế, số tầng, trạng thái, nguồn, hạn hiệu lực |
| `HandoverCard` | Thẻ chuyển giao sang đơn vị khác | `dispatch/handover.py`: `target` (nơi nhận), `call` (số gọi), `summary_vi` (vị trí, số người, mức nguy hiểm, bằng chứng), `handed_over_by` |

### 6.1. Loại bản ghi nhật ký do các spec thêm

Danh mục hành động gốc nằm ở `specs/002-decision-ledger/data-model.md` mục 3 (F02). Các spec dưới đây thêm loại mới;
người phụ trách F02 gộp chúng vào danh mục đó một lần để cả đội tra cứu ở một chỗ. Quy ước chung: tên viết hoa có
gạch dưới, nhóm có tiền tố (`STATE:`, `PLAN:`, `ALERT:`); payload không chứa văn bản tin, tên, số điện thoại hay khóa hộ
nguyên văn.

| `action` | Tác nhân | Spec | GĐ |
|---|---|---|---|
| `ALERT:P1_KHONG_DU_DOI` | hệ thống | F01 (F01-T010) | 0 |
| `DUPLICATE_FLAG` | hệ thống `hop-nhat` | F09 | 0 |
| `MANUAL_MERGE`, `SPLIT`, `DUPLICATE_RESOLVE` | người | F09 | 0 |
| `FIELD_EDIT` | người | F13 | 0 |
| `ASSESSMENT`, `AUTOMATION_HALT` | người | F13 | 1 |
| `SHIFT_HANDOVER`, `PII_ACCESS` | người | F12 | 1 |
| `CHANNEL:HEALTH` (kênh từ chối vì hạn mức nhiều lần liền, hoặc nhận tin lại) | hệ thống `truyen-thong` | F30 | 2 |
| `CHANNEL:SUPERSEDED` (tin trạng thái cũ không gửi vì đã có tin mới hơn) | hệ thống `truyen-thong` | F30 | 2 |
| `CHANNEL:EVENT_REJECTED`, `CHANNEL:ROUTE` | hệ thống | F30 | 2 |
| `CHANNEL:TOGGLED`, `CHANNEL:SECRET_ROTATED` | người | F30 | 2 |
| `ZBS:TEMPLATE_SUBMITTED` | người | F30 | 2 |
| `ZBS:TEMPLATE_STATUS` | hệ thống | F30 | 2 |
| `PIN:USED` | hệ thống `ung-dung-nho` | F30 | 2 |
| `INTEROP:HANDOFF_PROPOSED`, `INTEROP:HANDOFF_APPROVED` (thẻ gửi bàn 113 mô phỏng) | người | F36 | đã ghi từ 24/12/2026 |
| `INTEROP:DELIVERY_ATTEMPT`, `INTEROP:DELIVERY_FAILED`, `INTEROP:HANDOFF_SENT`, `INTEROP:HANDOFF_ACK`, `INTEROP:HANDOFF_STATUS` | hệ thống `interop` | F36 | đã ghi từ 24/12/2026 |
| `INTEROP:SIM_MODE` (đổi kiểu hỏng của bàn mô phỏng) | người | F36 | đã ghi từ 24/12/2026 |
| `INTEROP:HANDOFF_REJECTED`, `INTEROP:SENT`, `INTEROP:CAP_SIGNED` | người | F36 | 2+ |
| `INTEROP:PARTNER_REGISTERED`, `INTEROP:PARTNER_ACTIVATED`, `INTEROP:PARTNER_VERSIONED`, `INTEROP:PARTNER_SUSPENDED`, `INTEROP:PARTNER_RESUMED`, `INTEROP:PARTNER_REVOKED` | người | F36 | 2+ |
| `INTEROP:PARTNER_KEY_ADDED`, `INTEROP:PARTNER_KEY_ACTIVATED`, `INTEROP:PARTNER_KEY_REVOKED`, `INTEROP:SIGNING_KEY_ADDED`, `INTEROP:SIGNING_KEY_ACTIVATED`, `INTEROP:SIGNING_KEY_REVOKED` | người | F36 | 2+ |
| `INTEROP:PACKAGE_BUILT`, `INTEROP:PACKAGE_REJECTED`, `INTEROP:CALL_LOG_ANCHOR` | hệ thống `interop` | F36 | 2+ |
| `INTEROP:VOLUNTEER_SOURCE_SET`, `INTEROP:VOLUNTEER_IMPORTED` | người | F36 | 2+ |
| `INTEROP:REFERRAL_RECEIVED` | đối tác | F36 | 2+ |

Trong chín loại của F30, đến ngày 24/12/2026 mã mới ghi `CHANNEL:HEALTH` và `CHANNEL:SUPERSEDED`; bảy loại còn lại chờ tài khoản chính thức và
ứng dụng nhỏ. Payload: `specs/002-decision-ledger/data-model.md`, mục F30.

`PLAN:DE_XUAT` của F14 thêm `snapshot_hash` (băm ảnh chụp đầu vào để giải lại) vào payload. Trường này khác
`inputs_hash` cấp bản ghi của F02 (băm của chính kế hoạch); đổi đội khi duyệt không sửa kế hoạch đã đề xuất nên hai bản
ghi đề xuất và duyệt luôn cùng `inputs_hash`.

## 7. Ba chế độ vận hành (F19)

| Chế độ | Điều kiện | Hành vi chung |
|---|---|---|
| ONLINE | Có mạng, LLM đám mây dùng được | Trích xuất `live` bằng mô hình nhỏ đám mây (chỉ dữ liệu tổng hợp hoặc đã che); dịch vụ ngoài bật |
| DEGRADED | Mạng chập chờn hoặc LLM lỗi | Dùng kết quả `cached` hoặc bộ quy tắc `rules`; hàng đợi vẫn chạy |
| OFFLINE | Không có mạng | Toàn bộ chạy trên máy: LLM cục bộ hoặc quy tắc, bản đồ cục bộ, ma trận tính sẵn; nhãn chế độ hiển thị rõ |

## 8. Luật kết nối kèm bản giả lập

Mọi phụ thuộc bên ngoài (Zalo OA, SMS, tổng đài 113, dữ liệu VNDMS và đài khí tượng thủy văn, dữ liệu tỉnh,
dịch vụ bản đồ, dịch vụ tìm đường) PHẢI có:

1. **Một cổng kết nối cố định** trong mã (giao diện, không phụ thuộc nhà cung cấp).
2. **Một bản giả lập chạy được** với dữ liệu tổng hợp. Giao diện và dữ liệu từ bản giả lập luôn mang nhãn
   **"mô phỏng"**, để không ai hiểu là đã nối với hệ thống thật (AG8, nguyên tắc VII).
3. **Kiểm thử hợp đồng** chạy với cả bản giả lập và bản thật, để khi có đối tác chỉ cần thay bộ kết nối.

Nhờ luật này, làm xong mọi task trong Spec Kit thì sản phẩm chạy đủ mọi luồng theo idea; các giai đoạn sau
chỉ còn cắm kết nối thật và làm việc ngoài mã. Luật được đề xuất đưa vào hiến pháp trong PR đổi tên.

## 9. LLM và dữ liệu cá nhân

- Khi demo ở Chung kết: bộ quy tắc và người đọc thứ hai (bộ phân loại thống kê, chỉ chuyển tin P3 sang người trực), không có mô hình ngôn ngữ (`infra/offline/demo.env`). LLM cục bộ (Ollama) phải bật riêng. LLM đám mây chỉ nhận dữ liệu tổng hợp
  hoặc đã che dữ liệu cá nhân, và mọi lời gọi qua luật `POL-003` (`GOI_LLM_DAM_MAY`).
- Nhà cung cấp đám mây nối qua cổng tương thích OpenAI (thêm ở F07): địa chỉ, khóa và tên mô hình đọc từ
  biến môi trường; khóa không bao giờ vào repo.
- Dữ liệu cá nhân (số điện thoại, tên, địa chỉ chi tiết, vị trí GPS) nằm ở kho riêng, tham chiếu bằng
  `contact_ref`; nhật ký và payload LLM không chứa dữ liệu thô. Vị trí GPS là dữ liệu cá nhân nhạy cảm
  (Nghị định 356/2025): thu tối thiểu, nêu căn cứ xử lý trong tình huống khẩn cấp (Luật 91/2025 Điều 19).
