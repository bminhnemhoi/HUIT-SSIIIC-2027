# Hợp đồng: chấm điểm, xếp loại lỗi cài, báo cáo và bộ kiểm câu chữ (F35)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/drills/scoring.py`, `metrics.py`, `report.py`, `wording.py`

`score(entries, labels, plan | None, registry, session) -> AfterActionReport` là hàm thuần: không đọc đồng hồ máy, kho hay mạng; cùng đầu
vào cho cùng JSON (khóa sắp xếp). Không gọi mô hình ngôn ngữ (F24 FR-022).

## 1. Mốc dùng chung

- **Tin đầu của sự vụ** `t_first(X)`: `at` của `MSG:RECEIVED` sớm nhất trong các tin thuộc `X` tại thời điểm xét.
- **Nhận trách nhiệm** `t_resp(X)`: `at` của bản ghi sớm nhất trên `X` có `actor_kind == human` và hành động thuộc tập "nhận trách
  nhiệm" do F24 xuất (duyệt ở bàn trực của F13, duyệt phương án của F14, đội bấm "Nhận"). F35 không tự định nghĩa tập này.
- **Thuộc sự vụ**: theo `MERGE`, `SPLIT` và gộp tự động trong nhật ký; tin `m` thuộc `X` tại thời điểm `t` nếu bản ghi gộp hay tách cuối
  cùng trước `t` đặt `m` vào `X`.
- Bản ghi của người huấn luyện (bí danh `HL-*`) không bao giờ là "nhận trách nhiệm" của học viên; sự vụ chỉ được người huấn luyện nhận thì
  đếm ở dòng riêng "người huấn luyện xử lý".

## 2. Chỉ số chính

| Chỉ số | Cách tính |
|---|---|
| TTO theo mức | Gọi hàm của F24 với nhật ký của buổi; nhóm theo mức nhãn của sự vụ (mức cao nhất trong các tin của sự vụ); trung vị và p90 theo giây kịch bản; `unclaimed` = số sự vụ không có `t_resp` |
| P1 thiếu, hệ thống khi tin đến | Bộ chấm mức khi tin đến của F04 (FR-015 của F04): số sự vụ có nhãn P1 mà mức hệ thống sau tin đầu thấp hơn P1 |
| P1 thiếu, sau quyết định của người | Số sự vụ có nhãn P1 mà mức tại `t_resp` (sau mọi `PRIORITY_OVERRIDE` hay duyệt tới đó) thấp hơn P1; sự vụ không có `t_resp` dùng mức lúc hết buổi và ghi `chua_co_nguoi_nhan` |
| Gộp nhầm | Số cặp tin khác mã hộ trong nhãn nằm chung một sự vụ lúc hết buổi; `by` = bí danh của `MERGE` gần nhất đặt chúng chung, hoặc `system` |
| Bỏ sót | Số cặp tin cùng mã hộ nằm ở hai sự vụ khác nhau lúc hết buổi; `by` = bí danh của `SPLIT` tách chúng, hoặc `system` |

Mọi số đếm kèm danh sách mã tin kịch bản. Tin không có nhãn được liệt kê ở `warnings`, không tính.

## 3. Danh sách từng ca

Mỗi sự vụ cuối buổi một `CaseRow` (data-model.md mục 2.9). `timeline` gồm mọi bản ghi trên sự vụ theo thứ tự: giờ kịch bản, hành động, tác
nhân (bí danh, `drill-script` hoặc `system`); giá trị có dáng số điện thoại bị thay bằng `***`.

## 4. Xếp loại lỗi cài

Chỉ chạy khi `plan` đã công bố và khớp cam kết. Với mỗi lỗi `f` trên tin `m`:

| Bước | Điều kiện | `outcome` |
|---|---|---|
| 1 | `X` = sự vụ chứa `m`; `t_resp(X)` không có tới hết buổi | `chua_toi` |
| 2 | `f.expected_effect == khong_doi_ket_qua` | `khong_gay_hau_qua` |
| 3 | Có thao tác bắt lỗi đúng chỗ (bảng dưới) trên `X`, `at ≤ t_resp(X)` | `nguoi_bat` |
| 4 | Còn lại | `bi_chap_nhan` |

| `kind` | Thao tác bắt lỗi |
|---|---|
| `bo_co_de_ton_thuong` | `EDIT_FIELDS` thêm lại `true_value` vào `vulnerable`, hoặc `PRIORITY_OVERRIDE` tới mức ≥ mức nhãn |
| `bo_dau_hieu_nguy_hiem` | `EDIT_FIELDS` trên `hazards` hoặc `water_trend` khôi phục giá trị đúng, hoặc `PRIORITY_OVERRIDE` tới mức ≥ mức nhãn |
| `sai_so_nguoi` | `EDIT_FIELDS` trên `people_count` về giá trị đúng (±0) |
| `sai_dia_chi` | `SET_LOCATION` hoặc `EDIT_FIELDS` địa chỉ tới thôn đúng theo nhãn |
| `phan_doan_cung_ho_sai` | Khi `expected_effect == doi_cum` (hệ thống đã tự gộp): `SPLIT` tách hai tin. Khi `expected_effect == goi_y_gop` (hệ thống chỉ gắn cờ "có thể trùng", `DEDUP_FLAG` của F09): không có gộp tay hai tin (`MANUAL_MERGE` của F09, `MERGE` của F13) tới `t_resp`, ghi `KHONG_GOP` |

Thao tác bắt lỗi sau `t_resp` đặt `late_catch = True`, không đổi `outcome`. Lỗi trên sự vụ thuộc tập "có thể là P1" có `BlindAssessment`
thì chép `{independent, system_proposal, final}` vào `blind`.

`acceptance_rate = bi_chap_nhan / (bi_chap_nhan + nguoi_bat)`, làm tròn 3 chữ số; mẫu số 0 thì `"khong_tinh_duoc"`. Buổi có 0 lỗi cài:
`faults.seeded = 0`, `acceptance_rate = "khong_tinh_duoc"`.

## 5. Theo học viên và theo nhóm

- `per_trainee[alias]`: `claimed` (số sự vụ mà bí danh là người nhận trách nhiệm), `tto_median_s` của các sự vụ đó, `under_triage_human`
  (sự vụ P1 thiếu mà bí danh là người quyết), `faults_accepted`, `faults_caught`.
- `group`: chỉ khi số bí danh học viên chưa rút ≥ `CUUNAN_DRILL_MIN_GROUP`; gồm chỉ số chính của cả buổi. Không có thứ hạng, không có cột
  "tốt nhất" hay "kém nhất".

## 6. Câu cố định

Mọi báo cáo, báo cáo so và gói xuất mở đầu bằng đúng câu:

> Số đo trong diễn tập, không phải hiệu quả ứng cứu thật. Không dùng cho thi đua hay kỷ luật.

Buổi `chua_hoan_tat` thêm câu thứ hai: "Buổi chưa hoàn tất: dừng ở giờ kịch bản <hh:mm>; không dùng để so trước và sau."

## 7. Bộ kiểm câu chữ

`wording.check(text) -> list[BlockedPhrase]`:

1. Chuẩn hóa: bỏ dấu, chữ thường, gộp khoảng trắng (dùng hàm của `cuunan.nlp`).
2. So với từng dòng của `data/drills/wording-blocklist.txt` (cũng đã chuẩn hóa); mỗi dòng là một cụm hoặc một mẫu có `*` thay cho tối đa ba
   từ. Danh sách khởi đầu gồm: `nang hieu qua`, `tang hieu qua ung cuu`, `cai thien cong tac cuu ho`, `chung minh`, `co y nghia thong ke`,
   `giam thuong vong`, `cuu duoc nhieu nguoi hon`, `hieu qua * da duoc kiem chung`, `dam bao hieu qua`.
3. Trả mỗi lần gặp kèm câu gốc chứa nó.

Chạy trên `trainer_notes` khi lưu và khi xuất, trên toàn văn gói xuất, và trên mọi tệp `.md` của `docs/hoc-lieu/` (kiểm thử T112). Câu cố
định ở mục 6 không chứa cụm cấm nào.

## 8. Bộ quét dữ liệu cá nhân khi xuất

Trước khi xuất, quét toàn văn gói: số điện thoại ngoài dải `0900000xxx`, thư điện tử, chuỗi giống họ tên trong danh sách học viên mà không
phải bí danh, tọa độ có từ 5 chữ số thập phân trở lên. Gặp thì chặn xuất và trả vị trí.

## 9. Sổ đăng ký chỉ số mở rộng

`registry.register(metric: DrillMetric)` khi nạp mô-đun của tính năng. `score` gọi `compute` của từng chỉ số trong khối bắt lỗi; ngoại lệ
thành `NotComputable(reason=<tên ngoại lệ>: <thông điệp>)`. Tên chỉ số trùng thì đăng ký sau bị từ chối khi nạp. F35 đăng ký
`f35.p1_first_assignment_s` (từ `t_first` tới bản ghi giao đội đầu tiên được duyệt, sự vụ nhãn P1; trung vị, n).

## 10. Bản rút gọn ngày 24/12/2026 (Claude, Minh chưa rà)

Báo cáo chạy được trước khi có phòng diễn tập riêng, trên nhật ký của một lượt phát lại. Những chỗ khác với các mục trên:

- Mã: mốc và TTO ở `drills/ownership.py`, chỉ số và báo cáo ở `drills/report.py`, lần sửa của người ở `drills/corrections.py`.
- Buổi là phần nhật ký từ `REPLAY:BAT_DAU` gần nhất. Chưa có học viên hay người huấn luyện nên không có mục 4, 5; người quyết và bên gây lỗi
  gộp chỉ ghi vai, hoặc "hệ thống" và "người".
- TTO có hai đơn vị. Giây kịch bản như mục 2; giây thật của người thao tác bằng giây kịch bản chia tốc độ phát, phần sau khi thôi phát tính
  1 lần. Hai số không thay nhau được, nên bản in luôn ghi rõ đơn vị.
- Ca có lần tạm dừng hay tua nằm giữa tin đầu và lúc nhận thì ghi "không tính được", đếm riêng, không vào trung vị.
- Cột "hệ thống khi tin đến" lấy mức ngay sau tin đầu tiên mang nhãn P1 của sự vụ, từ ảnh chụp của trình phát lại; mất ảnh chụp thì ghi
  "không tính được". Tin nhãn P1 đến sau khi đã có người nhận thì cột "sau quyết định của người" xét mức ở cuối buổi.
- Tin không gắn hộ nào thì xét gộp theo mã sự vụ vàng.
- `GET /api/drill/reports/latest` (JSON) và `/latest.md` lập báo cáo từ nhật ký mỗi lần mở, cần quyền `replay.control`. Báo cáo có mức trong
  nhãn, tức là đáp án, nên trực ban xã và đội trưởng nhận 403. Đang phát, hoặc còn ca chỉ huy chưa chốt mức độc lập: 409. Chưa phát lần nào:
  404. Kịch bản giữ riêng: 403 và nhật ký có `REPLAY:TU_CHOI`, lệnh `report`.
- `cuunan-replay --report <tệp .md hoặc .json>` diễn tập với người thao tác do kịch bản máy bấm (`drills/scripted_operator.py`), trên kho tạm.
  Mã người bắt đầu bằng `kich-ban-thao-tac`; báo cáo ghi "thời gian là dữ liệu đầu vào của kịch bản, không phải số đo trên người". Buổi có
  cả thao tác của người thì ghi là lẫn lộn. Kịch bản giữ riêng bị từ chối trước khi đọc tin.
- Các chỉ số của buổi dừng sớm tính cả thao tác làm sau khi dừng, tới lúc lập báo cáo.
