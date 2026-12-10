# Bộ luật chính sách (policy-as-code)

Mọi hành động sắp rời hệ thống (gửi tin cho người dân, giao nhiệm vụ, đổi mức ưu tiên, xuất báo cáo, gọi LLM đám mây, đổi trạng thái sự vụ) được đóng gói thành một `ProposedAction`. Trước khi thực hiện, hành động đi qua `PolicyEngine` (`backend/src/cuunan/policy/engine.py`). Đây là bất biến 3 trong `AGENTS.md`.

- **Kết quả:** `CHO_PHEP`, `HOI_NGUOI` (cần người duyệt) hoặc `CHAN`. Khi nhiều luật cùng áp dụng: `CHAN` thắng `HOI_NGUOI`, `HOI_NGUOI` thắng `CHO_PHEP`. Không luật nào áp dụng thì `CHO_PHEP`.
- **Nhật ký:** mọi kết quả khác `CHO_PHEP` được ghi vào nhật ký quyết định chuỗi băm, kèm mã luật và phiên bản bộ luật, theo đồng hồ của hệ thống như mọi dòng khác (giờ kịch bản khi đang phát lại). Khi người đổi mức được cho phép, dòng `PRIORITY_OVERRIDE` ghi thêm mã luật đã xét (`policy`, ví dụ `["POL-001"]` khi hạ P1).
- **Phiên bản hiện tại:** `policy-2026.12.10.2`, xem `POLICY_VERSION`. Mỗi lần thêm, sửa hay đổi mã một luật phải
  nâng phiên bản (FR-019, AC-F18-18 của spec F18). `policy-2026.12.10` đã gắn với bộ luật trước lần đổi số D4 và
  với bộ luật của nhánh `feat/goong-geo`, nên không dùng lại; khi gộp nhánh đó phải đặt một phiên bản mới.
- **Thêm luật:** dùng skill `.claude/skills/them-luat-chinh-sach/`. Mã luật mới lấy số trống tiếp theo trong
  [sổ đăng ký mã luật](#sổ-đăng-ký-mã-luật) ở cuối tệp này.

| Mã | Hành động | Luật | Căn cứ | Ngày thêm |
|---|---|---|---|---|
| POL-001 | `DOI_MUC_UU_TIEN` | Hạ từ P1 xuống mức khác: hệ thống hoặc mô hình → `CHAN`. Con người có vai trò nhưng không ghi lý do → `CHAN`. Con người có vai trò, có lý do → `CHO_PHEP`. Xếp lại mức sau tin mới mà hệ thống tính ra mức thấp hơn P1 cũng là đề nghị hạ của hệ thống: bị chặn và ghi đúng một dòng `POLICY:CHAN`; sự vụ giữ P1 và giữ trạng thái, lý do ghi "hệ thống đề xuất hạ mức, chờ người quyết" (AC-F18-06). | Luật AI 134/2025/QH15 (AI không thay thẩm quyền quyết định); bất biến 4 | 09/12/2026 |
| POL-002 | `GUI_TIN_DAN` | Tin ngoài mẫu đã duyệt → `HOI_NGUOI`. Đúng mẫu nhưng thiếu dòng "đây là tin tự động" → `CHAN`. | Tránh tin sai gây hoảng loạn; minh bạch nội dung do AI tạo (Luật AI 134/2025/QH15) | 09/12/2026 |
| POL-003 | `GOI_LLM_DAM_MAY` | Văn bản còn số điện thoại hoặc email chưa che → `CHAN`. "LLM đám mây" gồm mọi nhà cung cấp ngoài Ollama, và cả Ollama khi văn bản rời máy: mô hình mang nhãn `cloud` (`gemma4:31b-cloud`, `deepseek-v4.1-flash:cloud`) hoặc `CUUNAN_OLLAMA_URL` trỏ sang máy khác (mọi máy chủ ngoài `localhost`, IP loopback, `host.docker.internal` và dịch vụ compose `ollama`; tên một nhãn như `gpu-box` cũng là máy khác). Ở chế độ `OFFLINE` các mô hình này không được gọi. | Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15; Nghị định 356/2025/NĐ-CP; bất biến 6 | 09/12/2026 |
| POL-004 | `GIAO_NHIEM_VU` | Người thực hiện không phải chỉ huy → `CHAN`. Kế hoạch chưa ở trạng thái `DA_DUYET` hoặc chưa có người duyệt → `CHAN`. | Luật AI 134/2025/QH15 (con người quyết định); bất biến I1 | 09/12/2026 |
| POL-005 | `DAT_TRANG_THAI` → `REJECTED` | Hệ thống hoặc mô hình tự loại sự vụ → `CHAN`, nhất là khi có dấu hiệu nguy hiểm tính mạng. Chỉ con người được bác bỏ. | Bất biến I3, I6: độ tin cậy thấp không phải lý do bỏ ca nguy hiểm tính mạng | 09/12/2026 |
| POL-006 | `XUAT_BAO_CAO` | Bản nháp nội bộ → `CHO_PHEP`. Gửi ra ngoài mà không phải chỉ huy → `HOI_NGUOI`. Xuất CAP 1.2 (`GET /api/reports/cap`) là gửi ra ngoài: người khác chỉ huy nhận 403; bản được xuất ghi `REPORT:XUAT_CAP` kèm danh sách sự vụ và băm SHA-256 của tệp. | Số liệu báo cáo lên cấp trên mang trách nhiệm pháp lý của Ban Chỉ huy | 09/12/2026 |
| POL-011 | `LAM_MOI_DU_LIEU_DEMO` | Dữ liệu không ở trạng thái diễn tập (`CUUNAN_CAP_STATUS` khác `Exercise`, `Test`) → `CHAN`, kể cả với chỉ huy. Hệ thống hoặc mô hình → `CHAN`. Con người không phải chỉ huy hoặc quản trị → `HOI_NGUOI`. Còn lại → `CHO_PHEP`. Gọi qua `POST /api/demo/reset`: người không đủ quyền nhận 403; lần làm mới được phép ghi `DEMO_RESET` vào cuối chuỗi nhật ký, cất chuỗi vào `ledger-archive/` rồi mở chuỗi mới ghi băm cuối của chuỗi cũ. | Làm mới xóa cả bức tranh tình huống; khi vận hành thật đó là mất dấu người đang chờ cứu. Nhật ký không bị xóa (bất biến I7) | 10/12/2026 |

Ngoài lớp luật này, cơ sở dữ liệu pilot (`infra/db/schema.sql`) chặn thêm ở tầng dữ liệu:

- phân công khi kế hoạch chưa duyệt (I1);
- hệ thống tự xếp P1 mà không có luật tính mạng;
- sửa hoặc xóa nhật ký kiểm toán (I7).

## Sổ đăng ký mã luật

Tệp này là nơi đăng ký mã luật (quyết định D4, 10/12/2026). Mỗi mã chỉ thuộc một luật; mã đã giữ chỗ hay đã bỏ
không được dùng lại. Luật mới lấy số trống tiếp theo, hiện là **POL-021**, và ghi vào bảng này cùng lúc với bảng
luật ở trên.

| Mã | Luật | Trạng thái |
|---|---|---|
| POL-001 | Chỉ con người có vai trò được hạ P1, phải ghi lý do | Đang dùng: `pol_001_p1_downgrade.py` |
| POL-002 | Tin gửi người dân dùng mẫu đã duyệt | Đang dùng: `pol_002_citizen_template.py` |
| POL-003 | Không gửi số điện thoại, email chưa che tới LLM đám mây | Đang dùng: `pol_003_cloud_pii.py` |
| POL-004 | Giao nhiệm vụ chỉ khi người chỉ huy đã duyệt kế hoạch | Đang dùng: `pol_004_dispatch_approval.py` |
| POL-005 | Không tự loại sự vụ; chỉ con người bác bỏ | Đang dùng: `pol_005_no_auto_reject_life.py` |
| POL-006 | Báo cáo gửi ra ngoài cần chỉ huy ký duyệt | Đang dùng: `pol_006_report_release.py` |
| POL-007 | Dữ liệu cá nhân trong truy vấn gửi dịch vụ bản đồ trực tuyến | Giữ chỗ: nhánh `feat/goong-geo` (`pol_007_geo_service_pii.py`), chưa gộp |
| POL-008 | Xác nhận chỉ khi gọi lại thành công | Giữ chỗ: spec F18 (`specs/018-policy-guardian/contracts/rule-module.md`), GĐ0 |
| POL-009 | Không hứa giờ đến trước khi đội lên đường | Giữ chỗ: spec F18, GĐ0 |
| POL-010 | Chỉ định tuyến sự vụ đã qua kiểm chứng | Giữ chỗ: spec F18, GĐ1 |
| POL-011 | Làm mới dữ liệu demo chỉ khi diễn tập, do chỉ huy hoặc quản trị | Đang dùng: `pol_011_demo_reset.py` |
| POL-012 | Tin điểm danh an toàn chỉ gửi khi người chỉ huy đã duyệt đợt | Giữ chỗ: spec F32 (PR #26), GĐ1 |
| POL-013 | Quyền đổi chế độ vận hành theo hướng hạ hay nâng | Giữ chỗ: spec F19 (PR #10), GĐ1 |
| POL-014 | Tin SMS trả lời đội chỉ theo ba mẫu cố định, tới số đã đăng ký | Giữ chỗ: spec F29 (PR #34), GĐ2+ |
| POL-015 | Tuyến tin mẫu ZBS chỉ với mẫu đã duyệt khớp phiên bản F16 | Giữ chỗ: spec F30 (PR #35), GĐ2+ |
| POL-016 | Voicebot chỉ phát câu trong kịch bản đã duyệt | Giữ chỗ: spec F31 (PR #36), GĐ2+ |
| POL-017 | Phạm vi điều động đội ngoài xã | Giữ chỗ: spec F33 (PR #37), GĐ2+ |
| POL-018 | Xuất tổng quan quốc gia chỉ số đếm, không dữ liệu cá nhân | Giữ chỗ: spec F33 (PR #37), GĐ2+ |
| POL-019 | Gửi đối tác theo hồ sơ và thỏa thuận | Giữ chỗ: spec F36 (PR #44), GĐ2+ |
| POL-020 | Bật hay quay về bản phát hành mô hình chỉ khi qua cổng đánh giá, đúng vai | Giữ chỗ: spec F37 (PR #51), GĐ2+ |

POL-012 đến POL-020 được cấp ngày 10/12/2026 theo mục "Sổ mã luật" của spec F18 (`specs/018-policy-guardian/spec.md`,
PR #19). Ghi chú cho các PR dùng các mã này:

- Giữ chỗ không nâng `POLICY_VERSION`; chỉ nâng khi luật vào mã. Tên tệp theo dạng `pol_NNN_<ten_ngan>.py`.
- Hành động mới mà các luật này cần (`DOI_CHE_DO`, `GUI_TIN_DOI`, `PHAT_CAU_THOAI`, `DUYET_DIEU_DONG_NGOAI_XA`,
  `XUAT_TONG_QUAN_QUOC_GIA`, `GUI_DOI_TAC`, `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH`, và `GOI_DICH_VU_BAN_DO`
  của POL-007) chưa có trong `ProposedAction.action` (`domain/models.py`). PR viết luật thêm giá trị đó trong cùng
  PR, kèm kiểm thử hợp đồng của F01; mỗi loại hành động mới phải có ít nhất một luật áp dụng (FR-012 của F18).
- POL-012 và POL-015 dùng lại `GUI_TIN_DAN`, nên POL-002 và POL-009 vẫn áp dụng cho cùng tin đó.
- POL-019 không thay POL-006: báo cáo hay bản CAP vẫn qua `XUAT_BAO_CAO` và POL-006 trước, rồi bản gửi mới qua
  `GUI_DOI_TAC` và POL-019.
