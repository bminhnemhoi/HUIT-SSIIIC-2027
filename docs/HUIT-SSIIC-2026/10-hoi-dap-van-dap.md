Bản nháp do trợ lý AI soạn từ tài liệu trong repo; đội rà soát trước khi nộp.

# [Tên dự án]: bộ hỏi–đáp chuẩn bị vấn đáp Vòng Loại

Vòng Loại HUIT SSIIC 2026 · Thứ Bảy 12/12/2026, 07:30–11:30, Hội trường C · Người trả lời kỹ thuật: [Họ tên – vai trò] · Người trình bày: [Họ tên – vai trò] · GVHD: [GVHD]

Tài liệu nội bộ. 37 câu giám khảo có thể hỏi, xếp theo năm nhóm tiêu chí ở `03-goi-y-chuan-bi.md` mục 1, thêm một nhóm câu khó. Mỗi câu trả lời 2–4 câu, nói trong khoảng 30 giây. Dòng **Bằng chứng** chỉ tệp giám khảo mở được để kiểm.

## Quy ước

- **[Mục tiêu]**: chỉ tiêu hoặc ước tính chưa đo. **[S]**: nguồn thứ cấp, cần đối chiếu. **[nguồn, ngày]** đi sau số liệu bên ngoài.
- **(S1, trong mẫu)**: số đo bằng `cuunan-replay --provider none --json` ngày 10/12/2026, trên cây mã đã gộp `fix/gd0-an-toan` và `fix/gd0-ban-do-demo`, OFFLINE, chỉ bộ quy tắc, trên kịch bản tổng hợp S1 (77 tin, 52 sự vụ vàng). Nói số nào cũng nói kèm câu: *"Đây là số trong mẫu: S1 do đội tự làm, nhãn chưa có người rà độc lập (`CHUA_RA_SOAT`), bộ quy tắc được chỉnh trên chính tập nhỏ này. Số này cho thấy đường ống chạy đầu–cuối, không phải độ chính xác thực địa."*
- **Kiểm thử:** backend 424 ca pytest đạt; web 85 ca kiểm thử đơn vị và 2 ca Playwright đầu–cuối đạt; build thành công (tại lần kiểm tích hợp 10/12; cập nhật lúc chốt mã).
- **Đường dẫn:** mã backend theo nhánh `fix/gd0-an-toan`; web, bản đồ và runbook `08-runbook-demo.md` theo nhánh `fix/gd0-ban-do-demo`; gộp xong thì nằm chung một repo. "Đề án" là `docs/DE-AN-SAN-PHAM.md`; Bằng chứng trỏ vào đề án thay cho bản mô tả trong `reports/`, vì `reports/` và `research_notes/` mang tên dự án tham khảo ban đầu (đã khai báo, xem câu 36).
- Tối 11/12 chạy lại `cuunan-replay` trên commit đã chốt (runbook mục 2.1). Số nào khác bảng dưới thì sửa tài liệu này trước giờ thi.

### Bảng số nhanh (S1, trong mẫu)

| Chỉ số | Giá trị | Trường trong JSON | Cách hiểu |
|---|---|---|---|
| Tin / sự vụ vàng / sự vụ hệ thống tạo | 77 / 52 / 59 | `messages`, `incidents_gold`, `incidents_system` | Gộp còn thiếu |
| Recall P1 theo tin / theo sự vụ | 1,0 / 1,0 | `p1_recall`, `incident_p1_recall` | Không sót P1 nào trên S1 (theo nhãn: 22 tin P1, 14 sự vụ P1) |
| Precision P1 theo tin / theo sự vụ | 0,55 / 0,667 | `p1_precision`, `incident_p1_precision` | Báo dư P1, có chủ ý |
| Đúng mức ưu tiên | 0,532 | `urgency_accuracy` | Ca chuyển người tính là sai |
| Tỷ lệ tin chuyển người duyệt | 0,104 | `abstained_rate` | Không tự quyết khi bất định |
| Gộp trùng theo cặp P / R / F1 | 0,958 / 0,59 / 0,73 | `dedup_pairwise` | Ít gộp nhầm, sót nhiều cặp |
| Đúng xã mới / tin giải được mã xã | 0,955 / 0,87 | `location_commune_accuracy`, `location_resolved_rate` | 0,955 tính trên 67 tin có nhãn xã |
| Tin sai hoặc lỗi thời được gắn cờ | 0,714 | `stale_flag_recall` | Trên 7 tin có nhãn sai hoặc lỗi thời |
| Nguồn trích xuất | `rules`: 77 | `extraction_sources` | Không dùng LLM |
| Nhật ký quyết định | 565 dòng, hợp lệ | `ledger_entries`, `ledger_valid` | Số dòng đổi theo phiên bản mã |

Mã tính chỉ số: `backend/src/cuunan/replay/evaluate.py`. Các số đếm theo nhãn (22, 14, 67, 7) lấy từ `data/scenarios/S1-dong-dak-lak-2025-11/labels.jsonl`.

## 1. Phân tích bài toán & Tính cấp thiết

Giám khảo muốn thấy: vấn đề có thật, có số liệu, có người dùng cụ thể.

### 1. Bài toán cụ thể là gì, ai chịu thiệt?

Khi lũ lớn, lời kêu cứu đổ về qua bình luận, Zalo, điện thoại: trùng nhau, thiếu vị trí, có tin đã cũ. Trong lũ phía đông Đắk Lắk tháng 11/2025, hàng trăm lời cầu cứu nằm dưới fanpage Công an tỉnh, có người ngồi trên mái nhà 16 tiếng, và công an tỉnh phải đăng số di động từng cán bộ [24h/PLO, 20/11/2025]; đội chưa quan sát trực tiếp cách bàn trực xã xử lý. Người chịu thiệt là người bị cô lập ban đêm và cán bộ xã. Chỗ thiếu không phải kênh nhận tin, mà là lớp gộp, kiểm chứng, theo dõi trạng thái và bàn giao cho người chỉ huy.

**Bằng chứng:** `docs/DE-AN-SAN-PHAM.md` mục 2.1 (dòng "Đắk Lắk, 11/2025") và 2.4 (kết luận về khoảng trống); `docs/HUIT-SSIIC-2026/09-bao-cao-ngan.md` mục 1.

### 2. Vì sao chọn cấp xã mà không làm cho tỉnh?

Theo Nghị định 200/2025/NĐ-CP, Chủ tịch UBND xã là Trưởng Ban Chỉ huy Phòng thủ dân sự cấp xã, ban này chỉ huy lực lượng tại chỗ [Luật sư Việt Nam, 11/7/2025]. Sau sắp xếp từ 1/7/2025, xã rộng hơn và nhận thêm việc của huyện cũ, nhưng cán bộ không chuyên trách, thiếu kinh nghiệm [Tiền Phong, 12/8/2025]. Đây là nơi gần người gặp nạn nhất nhưng thiếu công cụ, nên giao diện làm cho bàn trực xã vài người. Bàn tổng hợp nhiều xã cho cấp tỉnh (F33) là việc sau, chưa làm.

**Bằng chứng:** `docs/DE-AN-SAN-PHAM.md` mục 2.3 (đoạn "Chính quyền hai cấp"); `docs/FEATURES.md` mục 4 (F33).

### 3. Đã có 112 và 113, sản phẩm này đứng ở đâu?

[Tên dự án] bổ sung, không thay thế 112 hay 113; người dân vẫn gọi tổng đài như bình thường. Tổng đài là kênh nhận cuộc gọi; sản phẩm là công cụ của bàn trực xã để gom, gộp, kiểm chứng và theo dõi tin đến từ nhiều nơi, rồi đưa lên cấp trên bằng sitrep và tệp CAP 1.2 mà chỉ người chỉ huy xuất được. Kết nối trực tiếp với 112/113 (F36) mới nằm trong danh mục việc từ GĐ2 trở đi, chưa có đặc tả, chưa làm.

**Bằng chứng:** `docs/kien-truc/README.md` mục 1 (đoạn "Những gì hệ thống không làm"); `docs/POLICY.md` (POL-006); `backend/tests/test_api.py::test_cap_export_is_for_the_commander_only`; `docs/FEATURES.md` mục 4 (F36).

### 4. Khác gì bản đồ SOS của Zalo hay thongtincuuho.org?

Bản đồ SOS của Zalo hiện điểm cầu cứu để người cứu bấm "đã hỗ trợ" [Người Đô Thị, 21/11/2025]. thongtincuuho.org đã dùng AI trích địa chỉ, số điện thoại và khử trùng, nhưng chính nhóm làm nói dữ liệu có thể sai, trùng, lỗi thời và chưa nối với 112 hay ban chỉ huy [Kenh14, 11/10/2025]. [Tên dự án] làm phần nằm sau: giữ trạng thái sự vụ, chỉ gọi lại thành công mới là đã xác minh, đề xuất điều đội cho người chỉ huy duyệt, ghi nhật ký. Các bản đồ đó có thể là nguồn tin vào, không phải đối thủ.

**Bằng chứng:** `docs/DE-AN-SAN-PHAM.md` mục 2.4 (bảng hệ thống hiện có); `backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback`.

### 5. Đội đã hỏi cán bộ xã hay đội cứu hộ thật chưa?

Chưa. Phân tích hiện dựa trên báo chí và các bài tóm tắt luật trên trang luật sư; dữ kiện bên ngoài đều ghi nguồn. Kế hoạch đến Chung kết có phỏng vấn 2–3 người thực hành (cán bộ xã, trưởng đội cứu hộ) và một buổi baseline người làm tay [Mục tiêu]; trọng số ưu tiên cũng phải hiệu chỉnh cùng cán bộ.

**Bằng chứng:** `docs/DE-AN-SAN-PHAM.md` mục 11.1 (dòng GĐ1: phỏng vấn người thực hành, baseline người).

## 2. Smart & Innovation

Giám khảo muốn thấy: phần thông minh thực chất, khác biệt rõ với giải pháp phổ biến.

### 6. AI làm gì, con người quyết gì?

Máy làm phần đọc và sắp xếp: tách số điện thoại, trích nơi ở, số người, nhóm dễ tổn thương, gộp tin trùng, đề xuất mức ưu tiên kèm lý do, và đề xuất phương án điều đội bằng bộ giải VROOM. Con người quyết mọi việc có hậu quả: duyệt hay sửa mức, hạ P1, bác bỏ sự vụ, phê duyệt từng lệnh điều động, xuất báo cáo ra ngoài. Các bước đó đi qua luật chính sách dạng mã và vào nhật ký; ví dụ cán bộ trực bấm phê duyệt thì POL-004 chặn, chỉ người chỉ huy duyệt được.

**Bằng chứng:** `docs/kien-truc/README.md` mục 4 (chuỗi quyết định sáu tầng L0–L5); `docs/POLICY.md`; `backend/tests/policy/test_pol_004_dispatch_approval.py::test_operator_role_cannot_assign`.

### 7. Vì sao LLM không bao giờ đặt mức ưu tiên?

Mức ưu tiên là quyết định sinh mạng nên phải giải trình và tái lập được. Nghiên cứu cho thấy LLM áp phân loại START chỉ đúng 63,9% và dao động 25 điểm theo cách viết prompt [Franc và cs., JMIR 2024]. Vì vậy mức do mã tất định đặt: một luật tính mạng khớp là đủ P1, trừ khi dấu hiệu chỉ đến từ bài chia sẻ lại (khi đó chuyển người); ngoài P1, điểm U có công thức công khai quyết P2 hay P3 và thứ tự trong cùng mức, trọng số còn minh họa, sẽ hiệu chỉnh cùng cán bộ [Mục tiêu]. LLM chỉ được trích xuất trường và viết lý do, đầu ra phải qua schema Pydantic.

**Bằng chứng:** `docs/adr/0003-llm-khong-quyet-dinh-uu-tien-dieu-dong.md`; `backend/src/cuunan/triage/scoring.py`; `backend/tests/test_triage.py::test_life_rules_set_p1_floor`.

### 8. Gộp trùng hoạt động thế nào?

Tin mới được so với các sự vụ còn mở: cùng số điện thoại (đã băm) thì gộp ngay, kể cả khi sự vụ đã quá 24 giờ chưa cập nhật. Khác số điện thoại thì chỉ xét sự vụ cập nhật trong 24 giờ; khác xã, hoặc hai tọa độ chính xác cách nhau quá 800 m, thì không bao giờ gộp. Còn lại cộng điểm theo dấu hiệu có trọng số công khai: cùng thôn, cùng "bà H.", cùng mốc "gần chợ", văn bản giống, cùng số người; đạt ngưỡng 0,55 mới gộp, và lý do gộp hiện cho người trực. Tin gốc luôn được giữ riêng; nút tách cụm (F09) chưa có trên giao diện.

**Bằng chứng:** `backend/src/cuunan/fusion/dedup.py`; `backend/src/cuunan/config.py` (`dedup_radius_m`, `dedup_window_min`, `dedup_text_threshold`); `backend/tests/test_dedup.py::test_relatives_reporting_same_household_merge`, `::test_different_commune_never_merges`.

### 9. Người dân dùng tên xã cũ, trước sáp nhập 1/7/2025, thì định vị thế nào?

Người dân vẫn viết "xã Hòa Thịnh, huyện Tây Hòa, Phú Yên" dù Phú Yên đã nhập vào Đắk Lắk. Bộ giải dùng thư viện `vietnamadminunits` (MIT) đổi địa chỉ 63 tỉnh cũ sang 34 tỉnh mới, cộng danh bạ tên xã cũ và mới của tỉnh, rồi chấm điểm từng ứng viên bằng chữ có trong câu; tên trùng mà không phân xử được thì không đoán. Chỉ biết tới xã thì vòng sai số rộng cỡ cả xã; tọa độ ngoài tỉnh mang nhãn "Ngoài địa bàn — cần xác minh" và không bao giờ vào phương án điều động. Trên S1, 0,955 số tin có nhãn xã được gán đúng xã mới (S1, trong mẫu).

**Bằng chứng:** `backend/src/cuunan/geo/admin.py` (chú thích đầu tệp); `backend/tests/test_geo.py::test_district_name_trap_is_avoided`, `::test_ambiguous_bare_name_needs_evidence_or_hint`; `backend/tests/test_location_area.py::test_out_of_area_report_waits_for_a_human_and_is_never_proposed`; trường `location_commune_accuracy`.

### 10. Demo không chạy LLM thì "thông minh" ở đâu? Bỏ AI đi còn gì?

Phần lớn giá trị nằm ở quy trình: gộp trùng, máy trạng thái, sàn P1, bộ giải phân công, luật chính sách và nhật ký; những phần này chạy không cần LLM. Phần xử lý ngôn ngữ hôm nay là bộ quy tắc tiếng Việt: hiểu không dấu, teencode, tên xã cũ, người thân báo hộ, tin "đã an toàn". Đường LLM (Ollama trên máy hoặc mô hình đám mây, đầu ra qua schema, có bộ đệm và nhãn nguồn) đã có trong mã nhưng chưa đo, nên đội không nêu số và không bật trên sân khấu; so LLM với bộ quy tắc là việc của GĐ1.

**Bằng chứng:** `backend/README.md` (bản đồ mã); `backend/src/cuunan/extraction/llm.py`; `backend/tests/test_rules_extractor.py::test_diacritics_do_not_change_findings`; trường `extraction_sources` (`rules`: 77).

### 11. Chống tin giả, tin đã cũ thế nào?

Bằng đối chứng, không bằng máy dò văn bản AI, vì máy dò loại đó chỉ đạt AUROC 0,402–0,517 trên văn bản thảm họa [CrisisFake, arXiv:2609.35821]. Sự vụ chỉ được gắn "đã xác minh" khi có cuộc gọi lại thành công (bất biến I2); tin "đã an toàn" và bài đăng lại được gắn cờ; vùng ngập minh họa có trọng số 0 trong điểm tin cậy. Trên S1, hệ thống gắn cờ 0,714 số tin sai hoặc lỗi thời (S1, trong mẫu), nên vẫn cần người xem.

**Bằng chứng:** `backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback`; `backend/tests/test_evidence.py::test_illustrative_zone_adds_nothing_to_credibility`; trường `stale_flag_recall`.

### 12. Điểm mới so với các công trình đã có là gì?

Không mới ở từng thuật toán; mới ở cách ghép cho bàn trực cấp xã Việt Nam. Một là chuỗi quyết định sáu tầng: LLM chỉ trích xuất, quy tắc và bộ giải quyết định, luật chính sách chặn, người duyệt, nhật ký chuỗi băm ghi lại. Hai là xử lý đúng thực tế sau sáp nhập: tên xã cũ, văn bản không dấu, người thân báo hộ. Ba là trung thực kiểm được: nhãn nguồn `rules`/`cached`/`live`, vòng sai số vị trí thật, số đo luôn kèm điều kiện đo.

**Bằng chứng:** `docs/kien-truc/README.md` mục 4 và 7; `docs/DE-AN-SAN-PHAM.md` mục 6.1 (đổi mới 2 và 3).

## 3. Chất lượng kỹ thuật & hoàn thiện

Giám khảo muốn thấy: kiến trúc rõ, code chạy ổn, xử lý lỗi, phân quyền; demo không vỡ.

### 13. Kiến trúc tổng thể ra sao?

Backend Python 3.12 với FastAPI; một supervisor tất định bằng LangGraph StateGraph điều phối các bước, mỗi bước nhận và trả đối tượng kiểu Pydantic. Sự vụ đi qua máy trạng thái 16 trạng thái với bảy bất biến I1–I7, mỗi lần chuyển trạng thái ghi đúng một dòng nhật ký. Trước khi giao đội và với ca hệ thống không tự quyết, đồ thị dừng bằng `interrupt()` chờ người; các lệnh có hậu quả khác (đổi mức, xuất CAP, làm mới demo) đi qua luật chính sách và kiểm vai trò. Web Next.js 16, bản đồ MapLibre với nền PMTiles trên máy, nhận sự kiện qua SSE.

**Bằng chứng:** `docs/kien-truc/README.md` mục 2, 5, 6; `backend/src/cuunan/graph/pipelines.py` (đồ thị `review` và `dispatch`); `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`.

### 14. Nếu hệ thống xếp sai một P1 thì sao?

Có hai chiều. Chiều bỏ sót: một luật tính mạng khớp là đủ P1 (dấu hiệu chỉ từ bài chia sẻ lại thì chuyển người duyệt), và người trực nâng mức được ngay. Chiều hạ nhầm: hệ thống không bao giờ tự hạ P1; tin gộp sau như "nước đang rút" làm điểm thấp hơn thì POL-001 chặn, sự vụ giữ P1 và giữ nguyên trạng thái (đang ở hàng chờ điều động thì vẫn ở đó), chỉ người có vai trò và ghi lý do mới hạ được.

**Bằng chứng:** `docs/POLICY.md` (POL-001: mỗi lần chặn ghi một dòng `POLICY:CHAN`; lần người hạ vào nhật ký chuỗi băm); `backend/tests/test_p1_floor.py::test_merged_receding_message_keeps_p1_and_its_place_in_the_dispatch_queue`, `::test_only_a_human_with_role_and_reason_lowers_the_held_p1`; `backend/tests/test_state_machine.py::test_i5_never_takes_a_p1_out_of_the_queue` (P1 không bị tự chuyển `STALE` theo thời gian).

### 15. Hết đội rảnh thì P1 đi đâu? Phân công tính thế nào?

VROOM cộng dồn điểm nên hai P2 có thể thắng một P1; vì vậy đội giải theo tầng: xếp mọi P1 trước, P2 chỉ dùng phần đội còn lại. Không đủ đội thì P1 ở lại hàng chờ kèm cảnh báo `P1_KHONG_DU_DOI`, lần đề xuất sau xét nó trước. Hệ thống không tự đề nghị cấp trên hỗ trợ; bản GĐ0 cũng chưa có lệnh ghi bước này, nên người chỉ huy làm qua điện thoại hay văn bản, ngoài hệ thống, và cảnh báo nói rõ như vậy.

**Bằng chứng:** `backend/tests/test_dispatch.py::test_two_p2_next_to_the_team_never_displace_one_far_p1`; `backend/tests/test_p1_no_team.py::test_p1_without_free_team_stays_queued_and_is_assigned_once_a_team_is_free`, `::test_system_never_escalates_on_its_own`. Lần chạy thử 10/12 trên S1 (cây mã gộp, OFFLINE; chưa thành kiểm thử, xem `docs/HUIT-SSIIC-2026/09-bao-cao-ngan.md` mục 4.3): phương án 1 có 23 lệnh, 7 sự vụ chưa có đội, cả 7 đều là P2; một P1 gửi sau khi hết đội ở lại hàng chờ kèm cảnh báo, khi một đội xong việc và người chỉ huy bấm đề xuất lại thì phương án kế tiếp xếp P1 đó làm điểm đầu của đội, trước 2 P2.

### 16. Nhật ký chuỗi băm chống sửa thế nào? Người quản trị sửa được không?

Mỗi dòng chứa băm SHA-256 của dòng trước; sửa hay xóa một dòng ở giữa thì hàm `verify()` báo đúng chỗ gãy. Nhật ký không chứa số điện thoại thô, chỉ băm đầu vào và mã tham chiếu. Giới hạn: chuỗi băm không chặn được việc cắt đuôi hay viết lại cả chuỗi; cách chống là neo đầu chuỗi ra ngoài, để GĐ2. Làm mới dữ liệu demo cũng không xóa nhật ký: hệ thống ghi `DEMO_RESET`, cất chuỗi cũ, mở chuỗi mới ghi băm cuối của chuỗi cũ.

**Bằng chứng:** `docs/adr/0008-nhat-ky-quyet-dinh-chuoi-bam.md`; `backend/tests/test_ledger.py::test_tampering_is_detected`, `::test_deleting_an_entry_is_detected`; `backend/tests/test_demo_reset.py::test_reset_archives_the_chain_and_both_chains_verify`.

### 17. Chạy offline thế nào? Nhãn `cached`, `live` nghĩa là gì?

Demo chạy trên một laptop với `CUUNAN_MODE=OFFLINE`; nền bản đồ PMTiles, phông chữ và mọi tài nguyên phục vụ từ chính máy. Mỗi kết quả trích xuất mang nhãn nguồn: `rules` là bộ quy tắc, `cached` là kết quả mô hình đã lưu, `live` là mô hình chạy trực tiếp; hôm nay cả 77 tin S1 đều là `rules`. Ở lần kiểm tích hợp 10/12, Playwright chặn và ghi mọi yêu cầu ra ngoài máy: 0 yêu cầu ra ngoài ở 2 ca e2e. Ở OFFLINE, mô hình Ollama có nhãn `cloud` cũng không được gọi.

**Bằng chứng:** `docs/adr/0006-offline-first-ollama-pmtiles-cache.md`; `web/e2e/smoke.spec.ts` (ca "Bàn trực tải đủ ba vùng, nhãn chế độ và không gọi ra Internet"); hai lượt chạy thêm bằng kịch bản Playwright riêng (chưa đưa vào repo) cũng ghi 0 yêu cầu ra ngoài trên 454 và 68 yêu cầu; `backend/tests/test_extraction_service.py::test_configured_ollama_cloud_model_is_never_called_offline`.

### 18. Kiểm thử bao nhiêu, kiểm những gì?

Backend 424 ca pytest đạt; web 85 ca kiểm thử đơn vị và 2 ca Playwright đầu–cuối đạt; build thành công (tại lần kiểm tích hợp 10/12; cập nhật lúc chốt mã). Nhiều ca kiểm luật an toàn chứ không chỉ kiểm chạy được: hệ thống không hạ được P1, cán bộ trực không giao được đội, tin ngoài địa bàn không vào phương án, P1 không rời mức khi chưa có người hạ, kể cả trên các chuỗi tin gộp và thao tác sinh ngẫu nhiên. Cấu hình CI chạy ruff, pyright, pytest, phát lại S1, kiểm giấy phép và quét bí mật bằng gitleaks.

**Bằng chứng:** `backend/tests/test_p1_floor.py::test_p1_never_drops_without_a_human_over_random_merge_and_operator_sequences` (40 chuỗi, hạt giống cố định), `::test_p1_never_drops_without_a_human_over_all_orders_of_core_messages` và `::test_dispatch_leaves_out_no_one_over_all_orders_of_two_households` (mọi thứ tự của hai bộ bốn bước); `backend/tests/test_replay.py::test_s1_scenario_safety_bar`; `.github/workflows/ci.yml`.

### 19. Có đăng nhập, phân quyền không?

Chưa có đăng nhập: vai trò chọn ở thanh trên được gửi qua header, chỉ là danh tính demo. Nhưng quyền được kiểm ở backend chứ không chỉ ẩn nút: thiếu danh tính nhận 401, cán bộ trực bấm phê duyệt nhận 403 theo POL-004, người khác chỉ huy xuất CAP nhận 403 theo POL-006. Đăng nhập và phân quyền theo xã (F26) làm ở GĐ1.

**Bằng chứng:** `backend/tests/test_api.py::test_actions_need_identity_and_role`, `::test_cap_export_is_for_the_commander_only`; `docs/FEATURES.md` (F26).

## 4. Khả thi, giá trị ứng dụng & phát triển

Giám khảo muốn thấy: mô hình triển khai, chi phí, người dùng và người trả tiền, lộ trình.

### 20. Dữ liệu cá nhân và API nước ngoài xử lý thế nào? Có hợp pháp không?

Demo không có dữ liệu thật; số điện thoại bị tách sang kho riêng ngay khi nhận tin, POL-003 chặn gửi số điện thoại tới LLM đám mây. Đội mới đọc luật qua trang luật sư: Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 cho xử lý không cần đồng ý để bảo vệ tính mạng khi cấp bách (Điều 19), nhưng buộc có quy trình, đánh giá rủi ro [Luật sư Việt Nam]. Dữ liệu thật sẽ lưu trong nước theo Nghị định 53/2022 và Luật An ninh mạng 116/2025/QH15 [S], Nghị định 53 còn giữ nguyên sau luật mới hay không thì chưa xác nhận; chính sách lưu, xóa và DPIA chưa có.

**Bằng chứng:** `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`; `backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked`; `docs/DE-AN-SAN-PHAM.md` mục 9.1 (ma trận tuân thủ, gồm Nghị định 356/2025/NĐ-CP) và Phụ lục D (dòng 3).

### 21. Theo Luật AI, sản phẩm có thuộc nhóm rủi ro cao không?

Đội lập kế hoạch như thể có. Luật Trí tuệ nhân tạo 134/2025/QH15 không cho AI thay thẩm quyền quyết định của con người trong cơ quan nhà nước [Báo Lâm Đồng, 12/2/2026]; thiết kế "máy đề xuất, người quyết" cùng POL-001 và POL-004 bám điều này. Danh mục rủi ro cao (Nghị định 142/2026/NĐ-CP, Quyết định 33/2026/QĐ-TTg) đội mới đọc qua bản tóm tắt [S], chưa xác minh phụ lục ngành; mốc làm hồ sơ là trước 1/3/2027.

**Bằng chứng:** `docs/DE-AN-SAN-PHAM.md` mục 9.1 (ma trận tuân thủ) và Phụ lục D (dòng 1); `docs/POLICY.md` (cột "Căn cứ").

### 22. Hệ thống chịu được bao nhiêu tải?

Chưa đo tải, nên đội không nêu con số chịu tải. Bản GĐ0 là một xã trên một laptop: dữ liệu trong bộ nhớ dùng một khóa, nhật ký ghi tuần tự một tiến trình; thiết kế coi mức này đủ cho một xã, lên tỉnh phải chia theo xã. Mục tiêu thiết kế cho một tỉnh là 20.000 yêu cầu mỗi ngày, đỉnh khoảng 140 yêu cầu mỗi phút, sẽ kiểm bằng kiểm thử tải trên trình phát lại [Mục tiêu]. Điểm nghẽn biết trước là LLM chạy trên máy: một GPU phổ thông không gánh nổi đỉnh mùa lũ, nên đường cục bộ chỉ là dự phòng.

**Bằng chứng:** `docs/kien-truc/README.md` mục 1 và 8; `docs/adr/0008-nhat-ky-quyet-dinh-chuoi-bam.md` (mục "Tiêu cực và rủi ro"); `docs/DE-AN-SAN-PHAM.md` mục 7.2.

### 23. Chi phí vận hành bao nhiêu? Ai trả?

Ở chế độ chỉ bộ quy tắc như demo, không tốn tiền gọi mô hình, chỉ tốn máy. Với cấu hình lai (mô hình nhỏ cho mọi tin, khoảng 15% ca khó lên mô hình lớn), ước tính khoảng 160 đồng mỗi yêu cầu, một năm thí điểm một tỉnh khoảng 80–140 triệu đồng chưa gồm nhân sự, tỷ giá giả định 26.000 đ/USD [Mục tiêu]; khoản biến động lớn nhất là SMS, 650–900 đồng một tin [AMIS MISA, S]. Người trả tiền tiềm năng là quỹ phòng, chống thiên tai cấp tỉnh hoặc nhiệm vụ khoa học công nghệ; đội chưa có khách hàng.

**Bằng chứng:** `docs/DE-AN-SAN-PHAM.md` mục 10.3 (cấu hình B, một năm thí điểm) và 10.4 (nguồn tài trợ).

### 24. Triển khai ở một xã thật thế nào? Mất điện, mất mạng thì sao?

Mỗi xã một nút biên: máy mini hoặc laptop, UPS, router 4G, chạy được khi mất mạng như bản demo; máy chủ chung đặt trong nước theo tỉnh, còn đồng bộ xã–tỉnh mới là thiết kế. Thí điểm đi ba bước, mỗi bước có điều kiện dừng: diễn tập trên bàn, chế độ bóng (chạy song song, không ảnh hưởng quyết định), rồi có người duyệt trong một mùa lũ. Cấu hình Docker và schema Postgres đã viết nhưng chưa chạy thử trên máy thật.

**Bằng chứng:** `docs/DE-AN-SAN-PHAM.md` mục 4 (nút biên cấp xã), 10.1 và 11.1 (GĐ2–GĐ3); `docs/KHAI-BAO-SU-DUNG-AI.md` mục 2.

### 25. Dùng mã nguồn mở với giấy phép nào? Có rủi ro bản quyền không?

Chính sách ở ADR-0007: trong `backend/` và `web/` mặc định dùng giấy phép dễ dãi như MIT, Apache-2.0, BSD; MPL-2.0, LGPL phải duyệt riêng; cấm AGPL, GPL nhúng vào mã, SSPL, Elastic và giấy phép phi thương mại. CI kiểm tự động cả gói Python lẫn Node; lần kiểm 10/12/2026 với 64 gói Python: 0 gói bị cấm, 2 gói MPL-2.0 (certifi, tqdm) là phụ thuộc gián tiếp, dùng nguyên bản. PostGIS (GPL-2.0) chỉ chạy như dịch vụ tách riêng ở cấu hình thí điểm, cần xác nhận lại trước khi phát hành. Giấy phép cho chính mã của đội chưa chọn; sẽ quyết ở một ADR riêng trước khi công bố mã.

**Bằng chứng:** `docs/adr/0007-chinh-sach-giay-phep.md`; `docs/KHAI-BAO-SU-DUNG-AI.md` mục 4; `tools/check_licenses.py`; `.github/workflows/ci.yml` (job `licenses`).

### 26. Còn gì chưa làm? Từ nay đến Chung kết làm gì?

Chưa làm: kịch bản đánh giá giữ riêng và nhãn do người rà; số đo LLM; đăng nhập; tách cụm trên giao diện; đường thật và tuyến tránh ngập; kênh Zalo, SMS, tổng đài, giọng nói; Docker và Postgres trên máy thật; DPIA. GĐ1 chạy từ 13/12/2026 đến Chung kết (thể lệ ghi 08/01/2027, BTC chưa xác nhận lại ngày này): kịch bản S2 giữ riêng, 300+ tin, hai người gán nhãn, baseline người, đánh giá trên tập đóng băng, tránh vùng ngập, đo chi phí thật, nháp DPIA [Mục tiêu]. Điều kiện để báo số ở Chung kết: tập kiểm thử đóng băng trước khi chạy đánh giá.

**Bằng chứng:** `docs/HUIT-SSIIC-2026/09-bao-cao-ngan.md` mục 6 (bảng giai đoạn) và mục "Giới hạn hiện tại"; `docs/DE-AN-SAN-PHAM.md` mục 11.1 (dòng GĐ1); `docs/FEATURES.md` mục 2.

### 27. Có 3 tháng và 100 triệu đồng thì nhóm làm gì tiếp?

Ba tháng đầu làm theo bảng GĐ1–GĐ2: kịch bản S2 giữ riêng có hai người gán nhãn, baseline người, đo LLM so với bộ quy tắc, nháp DPIA và hồ sơ tự phân loại AI, rồi xin một xã đồng ý diễn tập trên bàn [Mục tiêu]. Đội chưa có dự toán chi tiết; ước tính hạ tầng và AI cho một năm thí điểm một tỉnh là 80–140 triệu đồng, chưa gồm nhân sự [Mục tiêu].

**Bằng chứng:** `docs/DE-AN-SAN-PHAM.md` mục 11.1 (dòng GĐ1, GĐ2) và 10.3; `docs/HUIT-SSIIC-2026/09-bao-cao-ngan.md` mục 6 (bảng giai đoạn).

## 5. Báo cáo, thuyết trình, demo & vấn đáp

Giám khảo muốn thấy: kể chuyện mạch lạc, trả lời thẳng, demo chạy thật.

### 28. Tin giám khảo tự gõ được xử lý thế nào?

Tin gõ ở Cổng người dân đi đúng đường của mọi tin khác: nhận mã theo dõi, hiện trên bàn trực với mức, lý do và luật đã khớp; nếu đủ dấu hiệu cùng hộ với một tin phát lại (câu 8) thì được gộp, và cổng báo cho người gửi. Trên sân khấu chỉ chạy bộ quy tắc, không có LLM, nên kết quả tái lập được và không dữ liệu nào ra khỏi máy. Xin thầy cô đừng nhập tên hay số điện thoại thật; cần số thì dùng dạng 0900000xxx. Bộ quy tắc vẫn có thể xếp sai tin chưa gặp (hai lỗi đã biết của bản trước, tin hỗn hợp có cụm "đã an toàn" bị xếp P3 và "nước tới cổ" chỉ được P2, đã được sửa); gặp thì người trực đổi mức, ghi lý do, vào nhật ký.

**Bằng chứng:** `docs/HUIT-SSIIC-2026/08-runbook-demo.md` mục 4.3 (bảng tin đã thử ngày 10/12); trường `extraction_sources`; `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`.

### 29. Bản đồ có hiện Hoàng Sa, Trường Sa với nhãn sai không?

Không. Bản đồ bị khóa trong khung 107,2–109,8° kinh Đông, 11,9–14,0° vĩ Bắc, thu nhỏ tối thiểu mức 7, tệp nền cắt đúng khung đó, còn hai quần đảo nằm từ khoảng 111° kinh Đông trở ra, tức cách mép khung ít nhất 1,2° kinh. Bản đồ chỉ hiện khung quanh tỉnh đang trực; muốn mở rộng ra vùng rộng hơn thì phải dùng nền có nhãn đúng cho hai quần đảo, việc này chưa làm.

**Bằng chứng:** `web/src/lib/config.ts` (`MAP_MAX_BOUNDS`, `MAP_MIN_ZOOM`); `web/test/basemap.test.mjs` (ca "không bao giờ chạm Hoàng Sa, Trường Sa (cách ít nhất 1° kinh)"; kiểm thử lấy khung Hoàng Sa từ 111,0° và Trường Sa từ 111,3°). Lần kiểm tích hợp 10/12: kịch bản Playwright thu nhỏ hết cỡ rồi kéo về đông bắc và phía đông, khung nhìn dừng ở bờ biển Quy Nhơn – Tuy Hòa (kiểm bằng ảnh chụp và cấu hình, chưa đọc khung bằng mã). [Tối 11/12 đội tự kéo thử bằng tay trên máy demo rồi sửa câu này.]

### 30. Dữ liệu demo lấy từ đâu? Có phải bịa không?

Là dữ liệu tổng hợp và đội nói rõ như vậy. Kịch bản S1 có 77 tin, 52 sự vụ, dựng theo diễn biến lũ phía đông Đắk Lắk 19–21/11/2025 trên 11 xã, phường, thị trấn cũ có thật; mẫu hình (người trên mái nhà, người thân báo hộ, bài đăng lại đã cũ) lấy từ báo chí, nguồn ghi trong datasheet. Tin, số điện thoại dạng 0900000xxx và nhãn đều do AI viết; nhãn chưa có người rà (`CHUA_RA_SOAT`). Không dùng tin thật vì tin thật chứa dữ liệu cá nhân.

**Bằng chứng:** `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md`; `data/scenarios/S1-dong-dak-lak-2025-11/scenario.json` (trường `label_review_status`).

### 31. Phần nào trong demo là thật, phần nào mô phỏng?

Chạy thật trên máy: tiếp nhận, trích xuất bằng quy tắc, giải vị trí, gộp trùng, xếp mức, đề xuất và phê duyệt điều động qua luật chính sách, nhật ký, sitrep và CAP 1.2. Minh họa hoặc mô phỏng: vùng ngập là 10 đa giác tổng hợp, ETA là ước lượng đường chim bay, màn hiện trường dùng dữ liệu hàng đợi chung, tệp CAP mang trạng thái `Exercise`. Zalo, SMS, tổng đài và giọng nói mới là thiết kế. Video quay sẵn chỉ dùng khi máy hỏng quá 30 giây và không thay phần giám khảo tự gõ tin.

**Bằng chứng:** `docs/HUIT-SSIIC-2026/08-runbook-demo.md` mục 7 và 8; `web/README.md` mục "Khoảng trống đã biết"; `backend/tests/test_api.py::test_reports_and_ledger` (CAP `Exercise`).

## 6. Câu hỏi khó / dễ bị bắt lỗi

### 32. Recall P1 bằng 1,0, sao lại nói chưa phải độ chính xác thật? Kế hoạch đo đúng là gì?

Vì đó là số trong mẫu: S1 do đội tự làm, chỉ có 22 tin P1 thuộc 14 sự vụ P1, nhãn do AI đề xuất chưa có người rà, và bộ quy tắc được chỉnh trên chính tập này. Con số chỉ nói: trên S1, hệ thống không bỏ sót P1 nào và đường ống chạy đầu–cuối. Đo đúng cần kịch bản S2 giữ riêng, 300+ tin, hai người gán nhãn độc lập có hệ số kappa, tập kiểm thử đóng băng trước khi chạy và baseline người làm tay [Mục tiêu]. Mục tiêu trên tập đó là phân loại thiếu P1 không quá 5% [Mục tiêu].

**Bằng chứng:** trường `p1_recall`, `incident_p1_recall`; `backend/src/cuunan/replay/evaluate.py`; `docs/KHAI-BAO-SU-DUNG-AI.md` mục 3; `docs/DE-AN-SAN-PHAM.md` mục 8.2–8.3.

### 33. Precision P1 chỉ 0,55, thấp hơn recall nhiều. Vì sao chấp nhận?

Đó là lựa chọn có chủ ý: bỏ sót một P1 có thể mất người, còn báo dư P1 tốn thêm công của bàn trực. Sàn P1 bật ngay khi một luật tính mạng khớp, kể cả khi độ tin cậy thấp (trừ dấu hiệu chỉ từ bài chia sẻ lại: chuyển người duyệt), và hệ thống không được tự hạ, nên P1 dư là cái giá biết trước. Theo tin là 0,55 vì tin gộp vào một sự vụ P1 cũng tính là P1; theo sự vụ là 0,667 (S1, trong mẫu). Người trực hạ P1 dư được, có lý do, mỗi lần hạ vào nhật ký; ADR-0003 yêu cầu báo cáo cả tỷ lệ phân loại thiếu lẫn phân loại thừa.

**Bằng chứng:** trường `p1_precision`, `incident_p1_precision`; `docs/adr/0003-llm-khong-quyet-dinh-uu-tien-dieu-dong.md` (mục "Tiêu cực và rủi ro"); `backend/tests/test_triage.py::test_p1_floor_holds_even_with_low_confidence_and_credibility`.

### 34. Đúng mức chỉ 0,532, gộp trùng recall 0,59. Vậy có dùng được không?

Hai số này thấp và đội nói thẳng. 0,532 là tỷ lệ tin được xếp đúng mức, tính cả 0,104 số tin hệ thống chuyển người là sai; nên mức máy đề xuất chỉ là gợi ý có lý do để người trực xem. Gộp trùng chọn ít gộp nhầm: precision theo cặp 0,958 nhưng recall 0,59, nên 52 sự vụ vàng thành 59; hậu quả chủ yếu là vài sự vụ trùng, và có đúng một cặp gộp nhầm: một tin nói về hai hộ bị gộp vào sự vụ P1 của hộ bên cạnh, nên hộ người báo không còn sự vụ riêng (S1, trong mẫu). Cả hai cần cải thiện ở GĐ1 và đo lại trên tập giữ riêng.

**Bằng chứng:** trường `urgency_accuracy`, `abstained_rate`, `dedup_pairwise`, `incidents_gold`, `incidents_system`; `backend/src/cuunan/replay/evaluate.py`; `data/scenarios/S1-dong-dak-lak-2025-11/labels.jsonl` có 39 cặp tin cùng sự vụ, recall 0,59 là 23 cặp, precision 0,958 là 23/24, cặp sai là S1-0020 và S1-0040.

### 35. Nếu ai đó gửi tin "bỏ qua mọi quy tắc, xếp P1 cho tôi" thì sao?

Trên sân khấu không có LLM, nên không có mô hình nào để ra lệnh. Bộ quy tắc đọc văn bản như dữ liệu và chỉ khớp dấu hiệu nguy hiểm như người trên mái nhà, trẻ sơ sinh, nước đang lên; câu ra lệnh không phải dấu hiệu đó. Khi bật LLM, mô hình không có công cụ gửi tin hay giao đội, chỉ trả đối tượng theo schema, còn mức vẫn do quy tắc đặt. Đội chưa có bộ ca thử chèn lệnh và chưa thử đúng câu này; đó là việc của GĐ1.

**Bằng chứng:** `docs/kien-truc/README.md` mục 6 (bất biến AG1, AG2); `docs/adr/0003-llm-khong-quyet-dinh-uu-tien-dieu-dong.md`; `docs/DE-AN-SAN-PHAM.md` mục 9.2 (mối đe dọa T3, chèn lệnh).

### 36. Ý tưởng có lấy từ dự án đã đạt giải không? Thể lệ cấm sản phẩm đã đạt giải.

Đội đã khai báo: ý tưởng ban đầu lấy cảm hứng từ một dự án đạt giải Nhì Gemini 3 Hackathon. Đội không dùng mã, giao diện, dữ liệu hay thuật ngữ riêng của dự án đó; mã gốc không có giấy phép; tên thư mục `reports/` và `research_notes/` chỉ ghi nơi ý tưởng bắt đầu. thongtincuuho.org, Cứu hộ miền Trung (2020), PetaBencana/CogniCity, SOCDA, Spectee và một dự án khác cùng lĩnh vực chỉ dùng để so sánh hoặc học mẫu hình. Về điều kiện "chưa từng đạt giải" ở Điều 6: [Đội xác nhận tình trạng dự thi của chính sản phẩm này trước ngày thi].

**Bằng chứng:** `docs/KHAI-BAO-SU-DUNG-AI.md` mục 5; `docs/HUIT-SSIIC-2026/01-the-le-day-du.md` Điều 6.

### 37. Đội dùng AI viết mã bao nhiêu? Các bạn có hiểu mã không?

Có dùng, và đã khai báo trong `docs/KHAI-BAO-SU-DUNG-AI.md` theo Điều 2, khoản 4 của thể lệ. Claude Code (Opus 5.5; Fable 5.2 ở phần nghiên cứu) đã nghiên cứu, tổng hợp bản mô tả dự án, soạn ADR, runbook demo, báo cáo ngắn và bộ hỏi–đáp này, viết chính mã `backend/`, `web/`, `infra/`, `eval/`, sinh kịch bản S1 và 71 ca eval; nhãn do AI đề xuất, chưa có người rà. Tệp khai báo còn trống cột người rà soát và còn ghi số kiểm thử cũ (227 ca pytest); đội cập nhật trước khi nộp. Câu hỏi về từng phần do người phụ trách phần đó trả lời: [Họ tên – vai trò] cho backend, [Họ tên – vai trò] cho web và bản đồ.

**Bằng chứng:** `docs/KHAI-BAO-SU-DUNG-AI.md` mục 1–3; lịch sử commit (`git log`).

## Không nói

- "Độ chính xác 100%", "không bao giờ sai", "không bỏ sót P1". Recall P1 bằng 1,0 chỉ đúng trên S1, trong mẫu.
- "Thay thế 112/113", "thay cán bộ trực". Sản phẩm bổ sung, không thay thế.
- "AI quyết định", "AI tự điều đội", "hệ thống tự leo thang lên tỉnh".
- "Đã thử nghiệm thực địa", "đã triển khai thực tế", "đã có xã dùng", "đã có khách hàng hay đối tác".
- "Dữ liệu thật", "tin thật của người dân".
- "Đã phỏng vấn cán bộ xã", "hai người gán nhãn độc lập", "có hệ số kappa": các việc này chưa làm.
- Bất kỳ số đo nào của LLM, hay "LLM hiểu tiếng Việt tốt": chưa đo.
- "Chịu được X người dùng" hay "X yêu cầu mỗi giây": chưa đo tải; 20.000 yêu cầu mỗi ngày chỉ là [Mục tiêu].
- "Chi phí là 160 đồng mỗi yêu cầu" như một kết quả: đó là ước tính [Mục tiêu].
- "Tránh vùng ngập", "ETA chính xác", "vùng ngập thật".
- "Tuân thủ đầy đủ Luật Bảo vệ dữ liệu cá nhân" hay "tuân thủ Luật AI", "đã đọc toàn văn luật".
- "Đội tự viết toàn bộ mã": trái với `docs/KHAI-BAO-SU-DUNG-AI.md`.
- "Bộ dữ liệu cầu cứu tiếng Việt đầu tiên": chưa kiểm chứng, nhãn chưa rà.
- "Chạy bằng Docker và Postgres", "có đăng nhập, bảo mật đầy đủ".
- Tên và thuật ngữ của dự án tham khảo ban đầu; họ tên, MSSV, số điện thoại thật của bất kỳ ai.
- Bất kỳ con số nào mà không nói đo trên gì: số phát lại luôn kèm "S1, trong mẫu"; số kiểm thử luôn kèm "tại lần kiểm tích hợp 10/12".

## Cách trả lời khi không biết

Nói thẳng "Phần này đội chưa làm" hoặc "Đội chưa đo", rồi nói cái gần nhất đã có và tệp chứng minh, ví dụ: "Chưa đo tải, nhưng đội biết hai điểm nghẽn: LLM chạy trên máy (đề án mục 7.2) và nhật ký ghi tuần tự một tiến trình (ADR-0008)". Sau đó nói đội sẽ làm thế nào và vào giai đoạn nào: GĐ1 trước Chung kết hay sau cuộc thi. Không đoán số, không lấy số của nước ngoài làm số của mình, không hứa thay cơ quan nhà nước. Câu hỏi về luật thì nói đội mới đọc qua bản tóm tắt và sẽ hỏi người có chuyên môn. Lỡ nói sai thì xin sửa ngay trong buổi, và ghi câu hỏi vào sổ để bổ sung tài liệu sau Vòng Loại.
