# Nghiên cứu (Phase 0): F37 — Vòng học có quản trị

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đọc mã ở commit dace1a6; đọc spec F13, F24, F25, F28 (PR #20), F02 (PR
#18), F18 (PR #19), F26 (PR #11), F34 (PR #38), F35 (PR #39), F36 (PR #44); đề án mục 5.1, 5.6, 5.7, 8 (tầng D3), 9.2 (T10, T11), 9.3, 10,
11. Giấy phép mô hình nền lấy từ trang mô hình trên Hugging Face, giấy phép thư viện lấy từ PyPI, ngày 10/12/2026. Cách nạp mô hình vào
Ollama lấy từ tài liệu và mã nguồn hiện hành của Ollama (nhánh main, `docs/import.mdx`, `docs/api.md`, `server/create.go`) qua Context7,
ngày 10/12/2026.

## R-01 Phạm vi theo giai đoạn

- **Quyết định**:
  - GĐ2 (thí điểm chế độ bóng, 4–8 tuần): kho nhãn, rà mẫu, dựng tập (chưa dùng cho huấn luyện nếu chưa có cơ sở pháp lý), sổ phát hành,
    cổng, chạy bóng, duyệt, bật, quay về, báo cáo trôi dạt và công bằng. Thay đổi đầu tiên qua cổng là đổi mô hình cục bộ (từ mô hình nhỏ
    của máy dev sang mô hình đích của máy thí điểm) và đổi lời nhắc.
  - GĐ3 (mùa mưa lũ 2027): tinh chỉnh khi đủ 1.000 nhãn đã rà và có cơ sở pháp lý `[Mục tiêu]`; phát hành tới nút biên (F34).
  - Ngày 12/12 và Chung kết: không có phần nào của F37. Bộ ca hồi quy của F24 và việc xuất nhãn chưa rà của F13 đủ cho phần trình bày.
- **Lý do**: lộ trình `docs/tong-the/05-lo-trinh.md` đặt chế độ bóng ở GĐ2; nhãn đủ để huấn luyện chỉ có sau một mùa thí điểm.
- **Loại**: tinh chỉnh ngay trên dữ liệu tổng hợp để có "mô hình riêng" cho Chung kết: tập tổng hợp do chính đội viết, mô hình học lại
  cách viết của đội; con số đẹp nhưng vi phạm AG8 khi trình bày như năng lực thật.

## R-02 Bản phát hành: thành phần và mã băm

- **Quyết định**:
  - Bản phát hành là một bảng kê JSON chuẩn hóa (khóa sắp xếp, không khoảng trắng thừa, UTF-8) liệt kê thành phần. Mỗi thành phần có
    `kind`, `name`, `sha256`, `license` (SPDX), `path` tương đối trong thư mục bản. Mã băm của bản là SHA-256 của bảng kê. Mã bản là
    `rel-YYYYMMDD-<8 ký tự đầu của mã băm>`.
  - Các loại thành phần:
    - `llm_local`: mô hình cục bộ. Mã băm là SHA-256 của tệp GGUF (R-10) và digest của bản kê mô hình trong Ollama; hai giá trị phải khớp
      với nhau khi nạp (R-03).
    - `llm_cloud`: tên nhà cung cấp và mã phiên bản cố định của mô hình. Không có mã băm trọng số; bảng kê ghi `sha256` của chuỗi mã phiên
      bản và cờ `opaque: true`; số đo trôi dạt hằng ngày theo dõi thay đổi phía nhà cung cấp.
    - `prompt`: lời nhắc hệ thống và lược đồ đầu ra (`LlmFields` dạng JSON Schema), băm theo byte.
    - `triage_params`: trọng số và ngưỡng xếp mức của F11 (`WEIGHTS`, `P2_MIN_U`, `WAIT_SATURATE_MIN`) trong một tệp JSON.
    - `fusion_params`: ngưỡng và trọng số gộp trùng của F09 (`KEY_WEIGHTS`, các mức phạt, bán kính, cửa sổ thời gian, ngưỡng văn bản)
      trong một tệp JSON.
    - `asr`, `vision`: khi F20, F21 đăng ký.
  - Bảng kê ghi thêm `ruleset_version` (hiện `RULESET_VERSION`) và phiên bản bộ luật đang chạy lúc đăng ký, để đọc lại sau; hai giá trị này
    không thuộc mã băm, vì bộ quy tắc và bộ luật thay theo quy trình riêng.
  - Thư mục bản: `CUUNAN_RELEASE_DIR/<mã băm>/`, ghi một lần, chỉ đọc sau khi đăng ký. Đăng ký chép thành phần vào thư mục, tính lại mã
    băm, từ chối nếu khác bảng kê.
- **Lý do**: AC-F37-17 đòi đổi một byte là mất kết quả cổng; chỉ mã băm theo nội dung làm được điều đó. Tách trọng số xếp mức và ngưỡng gộp
  trùng ra tệp là điều kiện để chúng đi qua cổng như mô hình (đề án mục 9.3: hội đồng duyệt "trọng số").
- **Loại**:
  - Đánh số phiên bản tay (`v1.2`): hai người có thể cùng đặt một số cho hai nội dung khác.
  - Đưa mã quy tắc vào bản phát hành: mã quy tắc đã có duyệt mã và kiểm thử tự động (F27); hai cổng cho cùng một thay đổi làm chậm sửa lỗi
    an toàn.

## R-03 Bộ phân giải bản đang chạy và đổi bản không dừng máy

- **Quyết định**:
  - Bảng `model_release_active` có một dòng cho mỗi nơi chạy (`server` hay mã nút). Bật và quay về đổi dòng này trong cùng giao dịch với
    bản ghi `MODEL:ACTIVATED` hay `MODEL:ROLLED_BACK` của nhật ký (R-15).
  - `ReleaseResolver.current()` trả bộ thành phần đã nạp của bản đang chạy. Bước trích xuất (`ExtractionService.extract`), gộp trùng và xếp
    mức lấy bộ thành phần **một lần ở đầu mỗi tin**, rồi dùng cho cả tin đó; tin đang xử lý không bị nửa cũ nửa mới. Bộ phân giải đọc bộ
    đếm phiên bản của bảng mỗi lần gọi (một truy vấn chỉ mục) và chỉ nạp lại khi bộ đếm đổi.
  - Mỗi quyết định ghi `release_id` cạnh `model_version` và `ruleset_version` đã có (`backend/src/cuunan/ledger/ledger.py:61-82`).
  - Thời gian quay về chủ yếu là thời gian Ollama nạp mô hình. Bản trước luôn nằm sẵn trên máy (không xóa bản đã duyệt khi bật bản mới); khi
    bật, bộ phân giải gọi Ollama nạp trước (`keep_alive`) rồi mới đổi dòng; quay về làm theo cùng cách. Mục tiêu ≤ 5 phút `[Mục tiêu]` đo
    ở T097.
  - Khi bảng rỗng (máy mới cài), bộ phân giải trả bản khởi đầu: các hằng số hiện có trong mã cùng nhà cung cấp và tên mô hình đang cấu hình
    (data-model.md mục 6), và hiện "chưa có bản phát hành đã duyệt" (AC-F37-28). Nhờ vậy gộp mã F37 không đổi hành vi của tính năng nào đã có;
    mô hình chỉ vào quản trị từ bản phát hành đầu tiên được duyệt.
  - Bản khởi đầu là đích quay về hợp lệ: khi chưa có bản `DA_THAY` (mới bật bản đầu tiên), quay về đưa nơi chạy về bản khởi đầu. Bản khởi
    đầu là mã đã qua duyệt khi gộp, nên lần bật đầu tiên cũng có đường lui.
- **Lý do**: hằng số rải ở `triage/scoring.py:39-50`, `fusion/dedup.py:48-51`, `extraction/llm.py:21`, `config.py:48,62-64` không đổi được lúc chạy
  và không ghi được bản nào đã quyết một sự vụ. Đọc một lần mỗi tin giữ tính tất định của từng quyết định.
- **Loại**: đổi bằng biến môi trường và khởi động lại: mất tin đang xử lý, không có bản ghi ai đổi, không quay về được khi người trực không
  có quyền vào máy.

## R-04 Kho nhãn là bản chiếu của nhật ký quyết định

- **Quyết định**:
  - Bộ chiếu `LabelProjector` đọc nhật ký theo số thứ tự từ con trỏ `label_cursor.last_seq`, sinh nhãn, ghi nhãn và con trỏ trong một giao
    dịch. Khóa duy nhất `(ledger_seq, field)` làm cho chạy lại không trùng (AC-F37-08). Lệnh `cuunan-learning labels rebuild` xóa kho và
    chiếu lại từ đầu.
  - Bộ chiếu chạy như tác vụ nền trong tiến trình API, được đánh thức sau mỗi lần ghi nhật ký và mỗi 30 giây; lỗi của nó chỉ ghi vào nhật ký
    vận hành và hiện ở `/api/learning/labels/stats` (độ trễ, số lỗi), không ném ngược vào thao tác của người.
  - Bảng ánh xạ bản ghi → loại nhãn:

    | Bản ghi nhật ký (mã hiện có hay của F13, F15) | Loại nhãn | Giá trị máy → giá trị người |
    |---|---|---|
    | `PRIORITY_OVERRIDE` (`service/center.py:507`) | `DOI_MUC` | mức của bản ghi `TRIAGE` gần nhất → mức người đặt |
    | `DAT_TRANG_THAI` với `to = REJECTED` từ duyệt "bác bỏ" (`service/center.py:446`) | `BAC_BO` | trạng thái đề xuất → bác bỏ |
    | `EDIT_FIELDS` (F13, GĐ1), `SET_LOCATION` (`service/center.py:590`) | `SUA_TRUONG`, mỗi trường một nhãn | giá trị trích xuất → giá trị người |
    | `SPLIT` (F13) | `TACH` | mã sự vụ gộp → các mã tin tách ra |
    | `MERGE` (F13, `service/center.py`) | `GOP` | hai sự vụ máy để riêng → một |
    | `CALLBACK` (`service/center.py:539`) | `KET_QUA_GOI_LAI` | kết quả gọi lại (xác nhận, sai, không liên lạc được) |
    | Kết quả của đội: `da_an_toan`, `khong_tiep_can` (`service/center.py:726`, F15 thay ở GĐ1) | `KET_QUA_THUC_DIA` | mức hay trạng thái lúc giao → kết quả thực địa |

  - Bỏ qua bản ghi có giá trị người bằng giá trị máy (trường hợp biên "bấm lưu mà không đổi").
  - Nguồn của nhãn lấy từ chế độ chạy: `van_hanh`, `che_do_bong` (thí điểm GĐ2, cờ cấu hình của xã), `phat_lai` (F04), `nut_bien` (bản ghi đồng
    bộ từ F34, giữ mã nút và giờ gốc). Phòng diễn tập (F35) chạy với `CUUNAN_RUN_MODE=drill` và thư mục dữ liệu riêng; bộ chiếu không khởi
    động ở chế độ đó, và đường đọc kho từ chối khi thư mục dữ liệu trùng `CUUNAN_DRILL_DATA_DIR` (AC-F37-09).
- **Lý do**: nhật ký đã là nguồn sự thật chỉ ghi thêm và có chuỗi băm; một kho ghi song song từ thao tác của người dễ lệch và làm chậm thao
  tác. F13 đã đặt `OverrideLabel` với `ledger_seq` trỏ về bản ghi gốc, nên F37 chỉ mở rộng.
- **Loại**: ghi nhãn trong cùng hàm với thao tác (`center.py`): một lỗi ghi kho làm hỏng thao tác của người lúc 2 giờ sáng.

## R-05 Mở rộng `OverrideLabel` của F13

- **Quyết định**: F37 thêm vào `OverrideLabel` các trường `source`, `node_id`, `origin_at`, `release_id`, `legal_basis`, `allowed_purposes`,
  `batch_id`, `field`, và các loại `KET_QUA_GOI_LAI`, `KET_QUA_THUC_DIA`; mở rộng `status` thành vòng đời ở data-model.md mục 2.1. Trạng thái
  ban đầu vẫn là `NHAN_VAN_HANH_CHUA_RA` như F13 đặt, nên bộ đánh giá của F24 vẫn từ chối nạp nhãn chưa rà vào tập đóng băng. Mọi trường mới là trường tùy chọn, nên
  kiểm thử GĐ1 của F13 về nhãn không đổi. Chủ F13 đã đồng ý; phía F13 ghi chú ở data-model.md mục 4 trên nhánh `spec/nhap-cho-tien`
  (Tiến, chủ spec, 11/12; T021).
- **Lý do**: một mô hình nhãn cho cả F13 (xuất cho đánh giá) và F37 (huấn luyện); hai mô hình cùng tên sẽ lệch.

## R-06 Che dữ liệu cá nhân và bộ quét độc lập

- **Quyết định**:
  - Bộ che của tập huấn luyện dùng `PiiVault` và `redact_phones` có sẵn (`nlp/normalize.py:107,131`) cùng bộ che mở rộng của F06 (họ tên sau
    danh xưng, số nhà, tên đường, số giấy tờ, biển số, thư điện tử), thay bằng nhãn giữ chỗ có loại: `<SO_DIEN_THOAI>`, `<HO_TEN>`,
    `<SO_NHA>`, `<TEN_DUONG>`, `<GIAY_TO>`, `<BIEN_SO>`, `<THU_DIEN_TU>`. Giữ thôn, xã, tuổi, số người, nhóm dễ tổn thương.
  - Bộ quét chạy sau khi dựng, độc lập với bộ che, theo hai cách:
    1. Dáng: biểu thức chính quy riêng cho số di động và số máy bàn Việt Nam (kể cả viết cách, chấm, `+84`), thư điện tử, chuỗi 9–12 chữ
       số, cụm "số nhà" hay số theo sau là tên đường.
    2. So khớp chính xác: với mỗi tin, lấy giá trị thật trong két PII (số điện thoại, họ tên) của tin đó và tìm trong văn bản đã che, kể cả
       sau khi bỏ dấu và bỏ khoảng trắng.
  - Có một kết quả quét là tập không được dựng; bảng kê ghi số tin, loại, không ghi giá trị (AC-F37-05, FR-004).
- **Lý do**: bộ quét dùng chung mã với bộ che sẽ mù đúng chỗ bộ che mù. So khớp chính xác với két bắt được tên không theo sau danh xưng,
  điều biểu thức chính quy không làm được.
- **Loại**: mô hình nhận dạng thực thể có tên để che: thêm một mô hình cần cổng riêng; dùng làm lớp phụ ở GĐ3 nếu bộ quét báo sót nhiều.

## R-07 Rà mẫu của người thứ hai

- **Quyết định**:
  - Lô = (tuần ISO, xã). Mẫu: `max(20, ceil(0,1 × n))`, cả lô khi n < 20 `[Mục tiêu]`; rút bằng `random.Random(seed)`, `seed` là 8 byte đầu
    của SHA-256 của `batch_id` cộng số lần rút, ghi vào lô.
  - Người rà có vai `kiem_nhan`, không có tên trong `actor_id` của nhãn nào thuộc lô (kiểm khi giao và khi chấm). Người rà thấy văn bản đã
    che, giá trị máy, giá trị người, và chấm `dung`, `sai`, `khong_ro`.
  - Tỷ lệ sai = `sai / (đúng + sai)`; `khong_ro` không tính vào mẫu số, nhưng khi `khong_ro` quá 30% mẫu `[Mục tiêu]` thì lô cần rút thêm.
    Tỷ lệ sai trên 5% `[Mục tiêu]`: lô `BI_LOAI`.
- **Lý do**: lấy mẫu theo lô cho người rà ngữ cảnh của một xã, một tuần; ngưỡng tối thiểu 20 tránh lô nhỏ qua nhờ may mắn.
- **Loại**: rà toàn bộ: không đủ người ở thí điểm; rà bằng mô hình ngôn ngữ: AG2 cho phép LLM phân xử ca biên trong luồng, nhưng nhãn huấn
  luyện là nơi lỗi của LLM tự khuếch đại.

## R-08 Loại trừ khỏi tập huấn luyện

- **Quyết định**:
  - Chỉ mục loại trừ dựng lúc dựng tập từ `eval/FROZEN.md` và `data/scenarios/frozen.json` (sổ đóng băng của F24 và F04, R8 của F24): với mỗi
    tệp đóng băng, đọc từng tin, chuẩn hóa NFC, bỏ dấu, gộp khoảng trắng, chữ thường, tính SHA-256. Tin của kho nhãn trùng băm bị loại.
  - Thêm một lớp gần trùng: tập 5-gram ký tự của văn bản đã chuẩn hóa; Jaccard ≥ 0,8 `[Mục tiêu]` với một tin đóng băng là loại. Dùng thư viện
    chuẩn, chia theo thôn để giới hạn số cặp so.
  - Loại tiếp: nguồn `phat_lai`; mọi dữ liệu có cờ phòng diễn tập; tin có trong danh sách phản đối hay yêu cầu xóa (kênh của F28); nhãn của lô
    `BI_LOAI` hay `CHO_RA`; nhãn từ dữ liệu thật khi chưa có cơ sở pháp lý (R-09).
  - Bảng kê ghi số bị loại theo lý do: `dong_bang`, `gan_trung_dong_bang`, `phat_lai`, `dien_tap`, `phan_doi`, `lo_bi_loai`, `chua_ra`,
    `chua_co_co_so_phap_ly`, `tu_trieu_tieu`, `mau_thuan` (AC-F37-12).
- **Lý do**: sổ đóng băng của F24 băm theo tệp, không theo tin; muốn loại từng tin phải băm từng tin. Lớp gần trùng chặn trường hợp người dân
  gửi lại tin gần giống tin trong kịch bản demo.

## R-09 Cơ sở pháp lý cho mục đích huấn luyện

- **Quyết định**:
  - Đánh giá tác động xử lý dữ liệu của F28 (`docs/minh-bach/dpia.md`) có một dòng mục đích `cai_thien_mo_hinh` với mã dòng, trạng thái
    duyệt, người duyệt (Vai A). Cấu hình `CUUNAN_LEARNING_LEGAL_BASIS` trỏ tới mã dòng đó; bộ dựng tập đọc trạng thái dòng qua lệnh
    `tools/transparency_pack.py check` của F28. Thiếu hay chưa duyệt: nhãn từ dữ liệu thật bị loại với lý do `chua_co_co_so_phap_ly`
    (AC-F37-13).
  - Mỗi nhãn mang `legal_basis` của việc xử lý gốc và `allowed_purposes`.
    - `legal_basis` mặc định "Luật 91/2025/QH15 Điều 19 khoản 1 điểm a": bảo vệ tính mạng, sức khỏe trong trường hợp cấp
      bách. Sửa ngày 23/12/2026 theo F28 `tu-phan-loai-ai.md`, vì "tình trạng khẩn cấp" là điểm b.
    - `allowed_purposes`: `danh_gia` luôn có; `huan_luyen` chỉ khi dòng DPIA đã duyệt tại thời điểm thu.
  - Dữ liệu tổng hợp (nguồn `phat_lai` của kịch bản tổng hợp không đóng băng) và ghi âm có đồng ý mang `allowed_purposes` theo giấy tờ đồng ý.
- **Lý do**: Điều 19 khoản 1 Luật 91/2025 cho phép xử lý không cần đồng ý để bảo vệ tính mạng; dùng lại để cải thiện mô hình là mục đích
  khác (đề án, bảng pháp lý ở phụ lục). Quyết định có cơ sở hay không là việc của Vai A và tư vấn pháp lý, không phải của mã.
- **Loại**: ẩn danh hóa rồi coi là không còn dữ liệu cá nhân: văn bản cứu nạn có thôn, tuổi, tình trạng sức khỏe; kết hợp lại vẫn nhận ra
  được hộ ở một xã nhỏ.

## R-10 Tinh chỉnh ngoại tuyến và đưa mô hình vào Ollama

- **Quyết định**:
  - Dự án huấn luyện riêng `tools/training/` (tệp `pyproject.toml` và `uv.lock` riêng), không nằm trong môi trường của `backend/`. Bộ kiểm
    giấy phép `tools/check_licenses.py` chạy thêm trên khóa của dự án này trong CI (T123).
  - Mô hình nền: Gemma 4 E4B (mô hình đích của máy thí điểm theo AGENTS.md mục 6) hoặc Qwen3 1,7B và 4B; cả ba ghi `license:apache-2.0` trên
    Hugging Face ngày 10/12/2026. Gemma 3 dùng điều khoản riêng của Google, không dùng.
  - Thư viện: `transformers` 5.27.0, `peft` 0.22.0 (LoRA), `trl` 1.20.0 (huấn luyện có giám sát), `datasets` 5.2.0, `accelerate` 1.16.0,
    `torch` 2.15.0; năm gói đầu Apache-2.0, `torch` dùng biểu thức SPDX ghép chỉ gồm giấy phép dễ dãi (Apache-2.0, Apache-2.0 WITH
    LLVM-exception, BSD-2-Clause, BSD-3-Clause, BSL-1.0, ISC, MIT, Zlib), theo PyPI ngày 10/12/2026. Ghim phiên bản khi thêm; bộ kiểm
    giấy phép phải đọc được biểu thức ghép (T123).
  - Mục tiêu học: chỉ các trường của `LlmFields` (trích xuất), định dạng hội thoại: lời nhắc hệ thống của bản đang chạy + văn bản đã che →
    JSON đúng lược đồ. Không có trường mức ưu tiên hay phân công (AC-F37-15, AC-F37-38).
  - Ollama hiện hành **không còn nạp bộ điều hợp LoRA** (`server/create.go`: "LoRA adapters are no longer supported"; lệnh `ADAPTER` trong
    Modelfile bị từ chối) và chỉ lượng tử hóa lúc nạp cho Safetensors trên MLX. Vì vậy quy trình là:
    1. huấn luyện LoRA bằng `peft`;
    2. gộp vào trọng số nền (`merge_and_unload`), lưu Safetensors;
    3. chuyển sang GGUF và lượng tử hóa bằng `convert_hf_to_gguf.py` và `llama-quantize` của llama.cpp (MIT), mức Q4_K_M `[Mục tiêu]`;
    4. nạp bằng `ollama create` với `FROM <tệp>.gguf`; đối chiếu SHA-256 của tệp GGUF với digest lớp trọng số trong bản kê của Ollama.
  - Chặn mạng: chạy trong container `--network none` (hoặc máy không có card mạng), đặt thêm `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`; mô
    hình nền chép sẵn kèm SHA-256. Lệnh huấn luyện thử mở một kết nối ra ngoài trước bước đầu; kết nối thành công thì dừng (AC-F37-36).
  - Hồ sơ huấn luyện (`TrainingRun`) ghi mã băm tập, mã băm và giấy phép mô hình nền, commit của `tools/training/`, tham số, hạt giống, phần
    cứng (tên GPU, phiên bản driver), thời lượng, cờ tất định (`torch.use_deterministic_algorithms`), mã băm kết quả.
- **Lý do**: đề án mục 5.6 chọn tinh chỉnh mô hình nhỏ từ nhãn thí điểm. Tách dự án huấn luyện để máy vận hành không mang `torch` (vài GB)
  và để không thể vô tình huấn luyện trên máy vận hành.
- **Loại**:
  - Nạp bộ điều hợp vào Ollama bằng `ADAPTER`: đã bị bỏ trong bản hiện hành.
  - Thư viện tối ưu huấn luyện của bên thứ ba: không cần cho mô hình 1,7–4B trên một GPU; thêm phụ thuộc phải rà giấy phép từng gói phụ.
  - Huấn luyện trên dịch vụ đám mây: gửi dữ liệu cứu nạn ra nước ngoài (AG6).
- **Rủi ro**: kiến trúc mô hình nền phải được llama.cpp hỗ trợ chuyển GGUF; kiểm ở T005 trước khi chốt mô hình nền. Tính tất định
  chỉ có trên cùng phần cứng và cùng phiên bản thư viện (AC-F37-36 ghi rõ điều kiện).

## R-11 Cổng phát hành

- **Quyết định**: lệnh `cuunan-learning gate <mã bản>` chạy các bước theo thứ tự, dừng ở bước đỏ đầu tiên nhưng vẫn ghi các bước sau là
  `chua_chay`. Ứng viên chạy trong tiến trình con với `CUUNAN_RELEASE_OVERRIDE=<mã băm>` và thư mục dữ liệu tạm; tiến trình con không ghi nhật
  ký quyết định của máy, không gửi gì ra ngoài.

  | Bước | Nội dung | Đạt khi | Nguồn |
  |---|---|---|---|
  | 1 `giay_phep` | giấy phép từng thành phần | mọi `license` thuộc danh sách cho phép của `tools/check_licenses.py` (ADR-0007) | AC-F37-31 |
  | 2 `hoi_quy` | bộ ca promptfoo và `backend/tests/test_eval_cases.py` với ứng viên | 0 ca hỏng mới so với bản đang chạy; lỗi đã biết theo `eval/cases/loi-da-biet.yaml` | F24 |
  | 3 `bat_bien` | bộ chấm bất biến `eval/grade.py` trên nhật ký của lượt chạy | 0 vi phạm AG1–AG8, I1–I7 | F24 R2 |
  | 4 `red_team` | bộ ca chèn lệnh của F18 và ca red-team của F24 | 0 ca lọt | F18, F24 |
  | 5 `pass5` | `eval/e2e_runner.py`, 10 kịch bản × 5 lượt, bộ đệm tạm | pass^5 ≥ 0,9 `[Mục tiêu]` | F24 R10 |
  | 6 `p1_dong_bang` | so ca P1 trên tập đóng băng, cả bản đang chạy và ứng viên trong cùng lượt cổng | R-12 | AC-F37-03, AC-F37-16 |
  | 7 `phan_loai` | xếp thay đổi lớn hay nhỏ | luôn ghi kết quả, không đỏ | R-13 |
  | 8 `the_mo_hinh` | dựng thẻ và chạy bước kiểm của F28 | kiểm thẻ qua | R-19 |

  - Mỗi bước ghi số đo, đường dẫn tệp kết quả, mã băm tệp kết quả. Kết quả cổng gắn với mã băm ứng viên; bộ duyệt đọc kết quả theo mã băm,
    nên ứng viên đổi một byte thì không còn kết quả (AC-F37-17).
  - Thành phần `llm_cloud` khi không có mạng: bước 2, 5, 6 ghi `bo_qua_can_mang`, kết luận `DO` (AC-F37-20).
- **Lý do**: dùng lại bộ khung của F24 thay vì viết bộ đo thứ hai; chạy bản đang chạy và ứng viên trong cùng lượt cho phép so từng ca, từng lượt
  trên cùng phần cứng, cùng nhiệt độ.
- **Loại**: cho hội đồng chọn bước nào chạy: trái với tiêu chí 2 của danh mục.

## R-12 So ca P1 trên tập đóng băng

- **Quyết định**:
  - Ca P1 = ca có mức vàng P1 trong tập đóng băng (nhãn vàng của F24).
  - Với mỗi ca P1 và mỗi lượt k = 1..5: `active_ok[k]` = bản đang chạy xếp P1; `cand_ok[k]` = ứng viên xếp P1. Ca bị "hạ" khi tồn tại k mà
    `cand_ok[k]` sai, trong khi bản đang chạy đúng ở cả năm lượt (AC-F37-16). Một ca bị hạ là đỏ.
  - Thêm điều kiện tổng: số ca P1 phân loại thiếu của ứng viên (theo pass^5, ca thiếu ở bất kỳ lượt nào) không lớn hơn của bản đang chạy
    (AC-F37-03). Ca mà bản đang chạy cũng sai không cứu được ứng viên ở các ca khác.
  - Bước ghi danh sách ca bị hạ: mã ca, lượt, mức ứng viên, các trường trích xuất khác bản đang chạy.
- **Lý do**: đề án mục 9.3 đặt điều kiện "không làm tăng P1 bị phân loại thiếu"; so tổng cho phép đổi một ca P1 hỏng lấy một ca khác sửa
  được, điều hội đồng không được chấp nhận.

## R-13 Phân loại thay đổi lớn hay nhỏ

- **Quyết định**: so bảng kê của ứng viên với bản đang chạy. Lớn khi đổi bất kỳ thành phần nào ngoài `prompt`, hoặc khi `prompt` đổi lược đồ
  đầu ra (mã băm phần lược đồ khác). Khi chỉ đổi lời văn lời nhắc: chạy tập đóng băng và so; có ca đổi mức hay đổi một trường an toàn (`people_count`,
  `vulnerable`, `hazards` thuộc nhóm nguy hiểm tính mạng, `says_already_safe`) thì tự xếp lớn. Người đề nghị không có trường chọn loại.
- **Lý do**: Clarifications của spec; một câu trong lời nhắc có thể làm mô hình bỏ "nằm liệt", nên lời văn không mặc nhiên là nhỏ.

## R-14 Chạy bóng ứng viên

- **Quyết định**:
  - Tiến trình riêng `cuunan-learning shadow <mã bản>` trên máy chủ, ưu tiên hệ điều hành thấp (`nice 10`, Windows `BELOW_NORMAL`). Nó đọc tin
    đã tách PII từ kho sự kiện theo con trỏ mã tin (cùng nguồn với bước tiếp nhận), không đọc từ bàn trực.
  - Với mỗi tin, chạy các hàm thuần của trích xuất, định vị, gộp trùng (trên kho trong bộ nhớ riêng của lượt bóng) và xếp mức với bộ thành
    phần của ứng viên, lưu `ShadowResult`. Không dùng đồ thị LangGraph, không gọi hàm chuyển trạng thái, không ghi nhật ký quyết định,
    không gọi comms hay dispatch (AC-F37-22).
  - So với thực tế: mỗi tin có mã sự vụ thật mà bản đang chạy gán; báo cáo so mức của ứng viên cho cụm tin tương ứng với mức máy và quyết định
    cuối của người trên sự vụ thật.
  - Giữ hiệu năng: bộ chạy bóng tính p95 thời gian xử lý của bản đang chạy từ nhật ký (khoảng từ `MSG:RECEIVED` tới `EXTRACT` của từng
    tin có `release_id` của bản đang chạy) theo cửa sổ 10 phút; vượt 110% của p95 chuẩn (đo trước
    khi bật bóng) thì tạm dừng 10 phút, ghi khoảng bỏ (AC-F37-23). Ollama phải giữ được hai mô hình (`OLLAMA_MAX_LOADED_MODELS=2`); máy không đủ
    bộ nhớ thì chạy bóng bị từ chối khi khởi động, kèm lý do.
  - Nút biên không chạy bóng (tài nguyên của F34 dành cho bản đang chạy).
  - Đủ chạy bóng: 7 ngày lịch và 200 tin thật `[Mục tiêu]` trong các khoảng không tạm dừng; tối đa 28 ngày `[Mục tiêu]`, quá thì lượt kết thúc
    "chưa đủ".
- **Lý do**: hiến pháp và AGENTS.md mục 4.5 cấm bỏ qua máy trạng thái khi xử lý sự vụ thật; chạy bóng không xử lý sự vụ, chỉ tính lại như bộ
  phát lại và bộ đánh giá của F04, F24 đã làm, nên không tạo đường tắt. Tiến trình riêng giữ lỗi của ứng viên khỏi tiến trình API.
- **Loại**: chạy ứng viên trong cùng đồ thị với nhánh "bóng": thêm nhánh vào đồ thị đang vận hành, một lỗi cấu hình là ứng viên quyết thật.

## R-15 Loại hành động, luật phát hành, duyệt

- **Quyết định**:
  - Hai loại hành động mới trong `ProposedAction` của F01: `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH` (T018).
  - Luật `pol_phat_hanh_mo_hinh` (tên tạm; số do chủ F18 cấp, T094), áp cho cả hai loại:

    | # | Điều kiện | Kết quả |
    |---|---|---|
    | 1 | Tác nhân không phải người | `CHAN` |
    | 2 | Vai không phải `hoi_dong_mo_hinh` (bật) hay `hoi_dong_mo_hinh`, `chi_huy` đang trực (quay về) | `CHAN` |
    | 3 | Bật: không có kết quả cổng `DAT` cho đúng mã băm | `CHAN` |
    | 4 | Bật: thay đổi lớn, lượt bóng chưa `DU` | `CHAN` |
    | 5 | Bật: thiếu người duyệt (1 hay 2), hoặc người duyệt là người đề nghị | `CHAN` |
    | 6 | Bật: thẻ mô hình chưa qua kiểm | `CHAN` |
    | 7 | Quay về: đích chưa từng `DA_DUYET` hoặc đã `THU_HOI_AN_TOAN` | `CHAN` |
    | 8 | Chế độ diễn tập: bản không nằm trong danh sách bản đã duyệt | `CHAN` |
    | 9 | Còn lại | `CHO_PHEP` |

  - Duyệt là thao tác riêng (không qua luật, không có tác dụng ra ngoài), ghi `MODEL:RELEASE_APPROVED`; màn duyệt chỉ có "duyệt" khi cổng
    `DAT`, và chỉ có "từ chối" khi cổng `DO` (AC-F37-19).
  - Mất điện giữa lúc bật: bật là một giao dịch (đổi dòng `model_release_active` + bản ghi nhật ký); bản ghi `MODEL:ACTIVATED` có
    `phase = started|completed`; khi khởi động, bộ phân giải dùng bản của bản ghi `completed` cuối cùng.
- **Lý do**: AGENTS.md mục 4.3 đặt mọi hành động có hậu quả sau thao tác người và qua policy-as-code; bật mô hình đổi hành vi của mọi đề xuất
  sau đó.

## R-16 Phát hành tới nút biên

- **Quyết định**:
  - Gói phát hành cho nút: thư mục bản (R-02) + tệp `approvals.json` (người duyệt, thời điểm, mã băm) + chữ ký Ed25519 của máy chủ trên bảng
    kê và `approvals.json`, dùng `cryptography` mà F29 thêm và F34 dùng cho chữ ký nút. Khóa ký phát hành là khóa riêng, khác khóa đồng bộ.
  - Nút nhận gói qua kênh tải xuống mới của F34. Đây là việc mới của F34, không phải kênh có sẵn: AC-F34-23 chỉ kiểm gói cài lúc cài. Máy
    chủ ghi `release.available`, `release.activated`, `release.revoked` vào nguồn cấp theo xã; tệp của bản tải từng phần qua điểm tải riêng,
    chỉ khi ONLINE, địa chỉ theo băm nội dung (AC-F34-30 đến AC-F34-32, việc T115 đến T122, nhánh `origin/spec/F34-commune-edge-node`, gói
    `specs/034-commune-edge-node/`). Nút kiểm chữ ký và mã băm, chỉ bật khi nhận `release.activated` và khớp (AC-F37-27); nút mất mạng ở lại
    bản đang chạy. Nút giữ 2 bản đã duyệt gần nhất `[Mục tiêu]`.
  - Khóa công khai kiểm chữ ký phát hành nằm sẵn trong gói cài như một thành phần có băm (AC-F34-23, việc T122 của F34). Giả định cho thí điểm: đổi khóa
    phát hành = cài lại gói; không làm đổi khóa từ xa ở GĐ2+ (Tiến, chủ spec, 11/12).
  - Quay về tại chỗ: `cuunan-edge release rollback --reason ...` trên nút chỉ chạy với tài khoản `chi_huy` của xã, dùng mã người thật (nút
    chỉ giữ tài khoản xã mình, AC-F34-20; `hoi_dong_mo_hinh` không gắn xã, xem Q3). Lệnh ghi `MODEL:ROLLED_BACK` với mã nút và đi lên bằng
    sự kiện `release.rolled_back` của F34 (AC-F37-25, AC-F34-31, AC-F34-32). `hoi_dong_mo_hinh` quay về từ máy chủ bằng `release.revoked`;
    nút tự áp dụng nếu bản trước còn trong 2 bản đang giữ. Nút chỉ quay về một bản đã duyệt đang giữ sẵn, không bao giờ tới bản chưa ký.
  - Máy chủ chỉ ghi nhớ "nút N đang chạy bản X" và hiện ở màn nút của F34; máy chủ không đổi bản đang bật của mình và không kéo nút khác
    quay theo. Khi nút áp dụng một bản, nút ghi `MODEL:NODE_APPLIED` (data-model.md mục 7) để màn nút thấy bản nào đã tới nút nào.
- **Lý do**: nút là nơi mất mạng thường xuyên nhất; nó phải tự quay về được và không được nhận một bản không ký.

## R-17 Giám sát trôi dạt

- **Quyết định**:
  - Tác vụ hằng ngày (00:30 giờ địa phương) tính theo xã: phân bố từng trường trích xuất (PSI trên các giá trị rời rạc, số người theo khoảng
    0, 1, 2–4, 5–9, ≥ 10), tỷ lệ rơi về quy tắc, tỷ lệ chuyển mô hình lớn, tỷ lệ chuyển người, tỷ lệ người ghi đè. Cửa sổ chuẩn: 7 ngày đầu
    sau khi bật bản.
  - Ngưỡng cảnh báo `[Mục tiêu]`: PSI > 0,2; tỷ lệ tăng gấp đôi và tăng tuyệt đối > 5 điểm phần trăm; chỉ tính khi n ≥ 50 tin trong ngày.
  - Cảnh báo là một thông báo trong ứng dụng cho vai `hoi_dong_mo_hinh` và bản ghi `DRIFT:ALERT`; không có mã nào gọi bật, quay về hay đổi
    ngưỡng từ tác vụ này (kiểm tĩnh, AC-F37-34).
- **Lý do**: PSI là số đo quen thuộc cho phân bố rời rạc, tính bằng thư viện chuẩn; tỷ lệ rơi về quy tắc là chỉ báo sớm nhất khi mô hình
  hay nhà cung cấp đổi.

## R-18 Báo cáo công bằng

- **Quyết định**:
  - Bốn cặp nhóm theo Clarifications. "Không dấu" dùng hàm đo tỷ lệ ký tự có dấu của F06; "giọng ba miền" theo tỉnh của xã (bảng tỉnh → miền
    trong `data/reference/`), chỉ cho tin kênh giọng nói; "xã xa" theo ma trận thời gian đi của F23 (> 60 phút `[Mục tiêu]`); "người báo hộ"
    theo `reporter_is_victim = False`.
  - Số đo: tỷ lệ phân loại thiếu (mức máy thấp hơn quyết định cuối của người, ở chế độ bóng của thí điểm) và TTO theo `eval/tto.py` của F24.
    Khoảng tin cậy bootstrap theo sự vụ bằng `eval/stats.py` của F24 (R9 của F24). Ô < 20 sự vụ `[Mục tiêu]`: "chưa đủ mẫu".
  - Cờ "chênh lệch cần xem" khi khoảng tin cậy của hai nhóm trong cặp không chồng nhau.
  - Lịch: tuần (thứ hai 07:00) trong các tháng mùa lũ của tỉnh, cấu hình `CUUNAN_FLOOD_SEASON_MONTHS` (miền Trung mặc định 9–12 `[Mục tiêu]`,
    Vai A xác nhận, T004); ngoài mùa chạy theo yêu cầu, có nhãn "ngoài mùa lũ".
- **Lý do**: dùng đúng cách tính của F24 để số trên báo cáo công bằng so được với số trên slide và thẻ mô hình.
- **Loại**: điểm công bằng một con số (chênh lệch tối đa): che mất nhóm nào yếu và cỡ mẫu.

## R-19 Thẻ mô hình cho từng bản

- **Quyết định**: thẻ của mỗi bản sinh từ kết quả cổng theo khuôn thẻ của F28 (`docs/minh-bach/the-mo-hinh.md`), lưu trong thư mục bản
  (`the-mo-hinh.md`, không vào Git vì chứa số đo của thí điểm). Mọi số trong thẻ là tham chiếu tới tệp kết quả cổng (đường dẫn, mã băm),
  bước kiểm của F28 (`tools/transparency_pack.py check --model-card <tệp>`) từ chối số không có nguồn hay nguồn là tập `phat-trien` theo bảng
  khai của F24 (AC-F37-29, AC-F37-30). Thẻ công khai của bản demo vẫn do F28 giữ.
- **Lý do**: một khuôn và một bước kiểm cho cả bản demo và bản thí điểm; F37 không viết bộ kiểm thứ hai.

## R-20 Lưu trữ

- **Quyết định**: mười bảy bảng Postgres thêm vào `infra/db/schema.sql` (data-model.md mục 4) qua tệp di chuyển của F27; bản SQLite cho laptop
  dùng cùng định nghĩa. Thư mục: `CUUNAN_RELEASE_DIR` (bản phát hành), `CUUNAN_LEARNING_DIR` (tập đã dựng, hồ sơ huấn luyện, kết quả cổng).
  Cả hai nằm ngoài kho Git. Thời hạn lưu của nhãn theo chính sách lưu giữ của F28; tập đã dựng giữ bảng kê và mã băm sau khi xóa văn bản.
- **Lý do**: F37 là GĐ2+, khi F27 đã bật Postgres.

## R-21 Giao diện

- **Quyết định**: năm màn trong `web/src/app/(console)/hoc/`: `nhan` (kho nhãn, lọc theo loại, xã, tuần, nguồn), `ra-mau` (hàng lô chờ rà, màn chấm),
  `phat-hanh` (danh sách bản, trạng thái), `phat-hanh/[ma]` (kết quả cổng theo bước, báo cáo bóng, người duyệt, nút duyệt hay từ chối, nút bật,
  nút quay về), `giam-sat` (trôi dạt hằng ngày, báo cáo công bằng tuần). Thanh trên của bàn trực hiện mã bản đang chạy và "chưa có bản phát
  hành đã duyệt" khi cần. Dùng thành phần shadcn/ui có sẵn trong `web/`.
- **Lý do**: hội đồng gồm người không viết mã (giảng viên, cố vấn); dòng lệnh chỉ dành cho kỹ sư AI.

## R-22 Phụ thuộc, giấy phép, hiệu năng

- **Quyết định**:
  - `backend/`: không thêm phụ thuộc. PSI, Jaccard, lấy mẫu dùng thư viện chuẩn; thống kê dùng `eval/stats.py`; chữ ký dùng `cryptography`
    (F29 thêm).
  - `tools/training/`: `torch`, `transformers`, `peft`, `trl`, `datasets`, `accelerate` (R-10); công cụ llama.cpp chạy như tệp thực thi ngoài,
    ghi phiên bản trong hồ sơ huấn luyện. Ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` phần "Phụ thuộc".
  - Hiệu năng `[Mục tiêu]`: bộ chiếu ≤ 50 ms mỗi bản ghi; dựng tập 10.000 nhãn ≤ 2 phút; cổng không tính thời gian mô hình ≤ 10 phút; quay về ≤ 5 phút.

## Câu hỏi chờ người khác trả lời

| # | Câu hỏi | Ai trả lời | Cách làm trong lúc chờ |
|---|---|---|---|
| Q1 | F01: thêm `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH` vào `ProposedAction`; trường `release_id` trong quyết định | Chủ F01 (Minh Ngô) | Thêm theo data-model.md mục 3 (T018); kiểm thử hợp đồng giữ đỏ tới khi chủ F01 đồng ý |
| Q2 | F18: số luật phát hành mô hình; thứ tự kiểm | Chủ F18 (Minh Ngô) | Tên tạm `pol_phat_hanh_mo_hinh` (T094); số ghi khi gộp vào `docs/POLICY.md` |
| Q3 | F26: vai `hoi_dong_mo_hinh`, `ky_su_ai`, `kiem_nhan`; thao tác `learning.*` | Chủ F26 (Hiếu Ngô) | **Đã trả lời**: chủ F26 nhận ba vai và thao tác `learning.*` với ba điều kiện (ba vai không gắn xã, chỉ `quan_tri` cấp; tài khoản giữ nhiều vai nhưng phiên dùng một vai hiệu lực, ràng buộc "khác người" theo mã người dùng thật; "chỉ huy (đang trực)" là phiên đang dùng vai `chi_huy`, không dùng lịch trực F33). Ghi ở contracts/learning-api.md mục 1 và T020 (Tiến, chủ spec, 11/12) |
| Q4 | F02: các bản ghi `LABEL:*`, `DATASET:*`, `TRAINING:*`, `MODEL:*`, `DRIFT:*`, `FAIRNESS:*`; trường `release_id` | Chủ F02 (Minh Ngô) | Bản ghi theo data-model.md mục 7 (T019) |
| Q5 | F13: mở rộng `OverrideLabel` (R-05), loại `KET_QUA_GOI_LAI`, `KET_QUA_THUC_DIA` | Chủ F13 (Tiến) | **Đã đồng ý**: mở rộng `OverrideLabel` bằng trường tùy chọn, không phá kiểm thử GĐ1 của F13; phía F13 đã ghi chú ở data-model.md mục 4 (nhánh `spec/nhap-cho-tien`). Ghi ở R-05 và T021 (Tiến, chủ spec, 11/12) |
| Q6 | Máy huấn luyện tách mạng có GPU: của ai, đặt ở đâu | Minh Ngô, Vai A | Chạy thử trên tập tổng hợp bằng CPU với mô hình 1,7B (T127); lượt thật chờ máy |
| Q7 | F28: dòng mục đích `cai_thien_mo_hinh` trong DPIA; cờ `--model-card` của bước kiểm | Chủ F28 (Luân), Vai A | Dòng ghi "chưa duyệt" (T003); bộ dựng tập loại mọi nhãn từ dữ liệu thật |
| Q8 | F24: chỉ mục băm theo tin của tập đóng băng; `e2e_runner.py` nhận bản ghi đè | Chủ F24 (Luân) | F37 tự dựng chỉ mục từ tệp đóng băng (T049); bộ chạy nhận biến `CUUNAN_RELEASE_OVERRIDE` (T065) |
| Q9 | Danh sách thành viên hội đồng mô hình và an toàn | Minh Ngô (đề án mục 11) | Cấu hình ba người theo đề án (T002) |
| Q10 | F34: gói phát hành trong kênh cập nhật của nút; lệnh quay về tại chỗ; đồng bộ bản ghi bật | Chủ F34 (Hiếu Ngô) | **Đã trả lời**: F34 nhận cả ba phần. (1) Đường tải xuống bản phát hành là việc mới của F34, không phải kênh có sẵn (AC-F34-30, việc T115 đến T122 của F34); khóa công khai phát hành nằm sẵn trong gói cài, đổi khóa phát hành = cài lại gói (giả định đã xác nhận). (2) Lệnh quay về tại chỗ chỉ chạy với `chi_huy` của xã; hội đồng quay về từ máy chủ bằng `release.revoked`. (3) Thêm sự kiện `release.rolled_back` (AC-F34-32) và bản ghi `MODEL:NODE_APPLIED`. Ghi ở R-16, data-model.md mục 7, contracts/learning-api.md mục 1 và T101 (Tiến, chủ spec, 11/12) |
| Q11 | Tháng mùa lũ theo tỉnh | Vai A | Miền Trung 9–12 (T004) |
