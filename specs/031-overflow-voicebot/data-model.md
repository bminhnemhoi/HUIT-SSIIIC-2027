# Mô hình dữ liệu (Phase 1): F31 — Voicebot nhận cuộc gọi tràn

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

## 1. Hợp đồng đã có mà F31 dùng

| Hợp đồng | Của | F31 dùng thế nào |
|---|---|---|
| `RawMessage`, `accept`, `intake_inbox.process_rank` | F01, F05 | Ba phần của cuộc gọi vào cổng với kênh `hotline`, `source_ref = call:<mã phiên>` |
| `ExtractedRequest` | F01, F06 | Trích từ phần sàng lọc (chỉ bằng quy tắc) và phần phiên âm đầy đủ |
| `TriageDecision` | F01, F11 | P1 qua luật `R_TINH_MANG_SANG_LOC_THOAI` (mới) |
| `Transcript`, `TranscriptSegment`, `RereadFlag`, `AudioVault` | F20 | Mỗi lượt có đoạn âm thanh trong kho và đoạn phiên âm có độ tin cậy; trường "chưa rõ" mang cờ "đọc lại" |
| `CitizenMessage` | F16 | Biên nhận có mã phiếu |
| Danh sách cần gọi lại | F10 | Mục gọi lại khi người gọi ở nhánh nguy hiểm gác máy |
| `ProposedAction`, `PolicyVerdict` | F01, F18 | Hành động mới `PHAT_CAU_THOAI` |
| `ChannelHealth`, bật kênh có điều kiện | F30 | Kênh `tong_dai` |
| `DecisionLogEntry` | F01, F02 | Tám loại bản ghi `VOICE:*` (mục 7) |

## 2. Hợp đồng mới (`backend/src/cuunan/voice/models.py`)

### 2.1 `CallSession`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `session_id` | `str` | Mã phiên do hệ thống sinh |
| `provider_call_id` | `str` | Duy nhất theo đường dây |
| `line_id` | `str` | Đường dây của ban chỉ huy |
| `caller_hash` | `str \| None` | Băm HMAC của số người gọi; `None` khi số ẩn |
| `routed_to` | `Literal["nguoi", "bot", "hang_cho_nguoi"]` | Từ `OverflowDecision` |
| `screen_result` | `Literal["co", "khong", "khong_ro"] \| None` | `None` khi chưa tới câu sàng lọc |
| `screen_source` | `Literal["phim", "loi", "im_lang", "tu_nguy_hiem"] \| None` | |
| `branch` | `Literal["nguy_hiem", "thuong"] \| None` | `nguy_hiem` khi `screen_result ∈ {co, khong_ro}` hoặc khi có từ chỉ nguy hiểm lúc thu thập |
| `held_at_head` | `bool` | `True` từ khi vào nhánh nguy hiểm tới khi cán bộ nhận hoặc người gọi gác |
| `dialog_state` | `DialogState` | Mục 5 |
| `incident_id`, `ticket_code` | `str \| None` | Có sau khi phần đầu tiên vào cổng |
| `script_version` | `int` | Phiên bản kịch bản dùng cho cả cuộc gọi |
| `mode` | `Literal["loi_noi", "chi_phim"]` | Chế độ chỉ phím bấm khi nhận dạng hỏng |
| `taken_over_by` | `str \| None` | Mã người dùng của cán bộ nhận |
| `ended_by` | `Literal["nguoi_goi", "can_bo", "bot_chao", "dut_ket_noi"] \| None` | |
| `simulated` | `bool` | `True` với bản giả lập; giao diện ghi "mô phỏng" |
| `started_at`, `ended_at` | `datetime` | Có múi giờ |

Validator: `branch = "nguy_hiem"` thì `ended_by ≠ "bot_chao"`; `taken_over_by` đặt được một lần; `screen_result ∈ {co, khong_ro}` thì
`branch = "nguy_hiem"`.

### 2.2 `CallTurn`

`session_id`, `seq` (tăng dần), `prompt_id`, `audio_ref` (khóa `pii://audio/…` hoặc `None` khi chỉ bấm phím), `segments`
(`list[TranscriptSegment]` của F20), `dtmf` (`str | None`), `parsed` (`str | None`), `attempt` (1 hoặc 2), `at`. Validator: `attempt ≤ 2`.

### 2.3 `ConfirmedField`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `session_id` | `str` | |
| `field` | `Literal["location", "people_count", "vulnerable", "water_trend", "onsite_contact"]` | |
| `heard` | `str \| None` | Giá trị bộ đọc lấy được; `None` khi "chưa rõ" |
| `read_back` | `str \| None` | Giá trị đã đọc lại; `None` khi không đọc lại được (tên ngoài danh mục) |
| `outcome` | `Literal["xac_nhan", "sua", "chua_ro", "khong_doc_lai"]` | |
| `before`, `after` | `str \| None` | Bắt buộc khi `outcome = "sua"` |

### 2.4 `VoiceScript` và `ScriptPrompt`

`VoiceScript`: `version` (`int ≥ 1`), `status` (`nhap` | `da_duyet` | `ngung_dung`), `prompts` (`list[ScriptPrompt]`), `vocab`
(`dict[str, list[str]]`: tên danh sách đóng → giá trị), `authored_by`, `approved_by` (vai `chi_huy`), `approved_at`.
`ScriptPrompt`: `prompt_id`, `text_vi`, `audio_sha256`, `slots` (tên chỗ điền → tên danh sách đóng), `dtmf_variant_id` (câu thay thế ở
chế độ chỉ phím, tùy chọn). Validator: `da_duyet` cần `approved_by` và `approved_at`; mọi chỗ điền trỏ tới một danh sách có trong
`vocab`; có đủ các câu bắt buộc `GIOI_THIEU`, `SANG_LOC`, `TRAN_AN`, `Y_TE`, `NGOAI_KICH_BAN`, `CHUYEN_NGUOI`, `DOC_MA_PHIEU`.

### 2.5 `OverflowDecision`

`session_id`, `line_id`, `free_agents` (`int ≥ 0`), `queue_len` (`int ≥ 0`), `threshold`, `bot_sessions`, `max_sessions`, `routed_to`,
`reason` (`co_can_bo_ranh` | `duoi_nguong` | `het_phien_bot` | `tran`), `at`.

## 3. Thay đổi ở hợp đồng của tính năng khác (mỗi dòng có việc riêng; cùng chủ spec trừ F01)

| Chỗ | Thay đổi | Chủ |
|---|---|---|
| Enum `Hazard` | Giá trị mới `nguy_hiem_tinh_mang` ("người báo xác nhận có nguy hiểm tính mạng, chưa rõ loại") | F01 (Minh Ngô) |
| `intake_inbox.process_rank` | Hạng `-1` (khẩn) cho phần sàng lọc của cuộc gọi | F05 |
| Bước trích xuất | Cờ "chỉ trích xuất bằng quy tắc" cho phần sàng lọc | F06 |
| Gộp trùng | Khóa gộp chắc chắn "cùng phiên cuộc gọi" | F09 |
| Luật tính mạng | `R_TINH_MANG_SANG_LOC_THOAI`: `nguy_hiem_tinh_mang` có trong dấu hiệu | F11 |
| Danh sách cần gọi lại | Lý do `cuoc_goi_nguy_hiem_gac_may`, xếp đầu danh sách | F10 |

## 4. Bảng Postgres (khi F27 bật Postgres)

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| `voice_call_session` | các trường của 2.1 | Chỉ mục `(line_id, started_at)`; duy nhất `(line_id, provider_call_id)` |
| `voice_call_turn` | các trường của 2.2 | Khóa chính `(session_id, seq)` |
| `voice_confirmed_field` | các trường của 2.3 | Khóa chính `(session_id, field)` |
| `voice_script` | `version`, `status`, `prompts jsonb`, `vocab jsonb`, `authored_by`, `approved_by`, `approved_at` | Một dòng `da_duyet` hiệu lực mỗi đường dây |
| `voice_overflow_decision` | các trường của 2.5 | |
| `call_message_link` | `msg_id`, `session_id`, `part` (`sang_loc`, `thu_thap`, `phien_am`) | Điểm bổ sung sau trích xuất đọc bảng này |

## 5. Máy trạng thái hội thoại (`DialogState`)

| Từ | Sự kiện | Tới |
|---|---|---|
| `GIOI_THIEU` | phát xong | `SANG_LOC` |
| `SANG_LOC` | kết quả `co` hoặc `khong_ro` | `NGUY_HIEM_GIU` |
| `SANG_LOC` | kết quả `khong` | `THU_THAP` |
| `NGUY_HIEM_GIU` | đã gửi phần sàng lọc, đưa vào đầu hàng | `HOI_TRONG_LUC_CHO` |
| `HOI_TRONG_LUC_CHO` | hết câu hỏi hoặc quá 2 phút `[Mục tiêu]` | `TRAN_AN` |
| `TRAN_AN` | hết chu kỳ | `TRAN_AN` |
| `THU_THAP` | hết câu hỏi | `DOC_LAI` |
| `THU_THAP` | có từ chỉ nguy hiểm | `NGUY_HIEM_GIU` |
| `DOC_LAI` | phát xong | `XAC_NHAN` |
| `XAC_NHAN` | bấm 2 (sai) | `DOC_LAI` (sau khi hỏi lại trường sai) |
| `XAC_NHAN` | bấm 1 (đúng) hoặc hết lượt | `KET_THUC_THUONG` |
| mọi trạng thái | cán bộ nhận | `CAN_BO_NHAN` |
| mọi trạng thái | người gọi gác máy | `NGUOI_GOI_GAC` |
| mọi trạng thái | mất kết nối với tổng đài | `DUT_KET_NOI` |
| mọi trạng thái trừ nhánh nguy hiểm | bấm 0 | `CHUYEN_NGUOI` |
| `NGUY_HIEM_GIU`, `HOI_TRONG_LUC_CHO`, `TRAN_AN` | bấm 0 | giữ nguyên (đã ở đầu hàng) |

Bất biến của bảng: không có đường nào từ `NGUY_HIEM_GIU`, `HOI_TRONG_LUC_CHO`, `TRAN_AN` tới `KET_THUC_THUONG`.

## 6. Vòng đời kịch bản thoại

`nhap → da_duyet` (chỉ `chi_huy`, ghi `VOICE:SCRIPT_APPROVED`); `da_duyet → ngung_dung` khi phiên bản sau được duyệt. Cuộc gọi đang diễn ra
giữ `script_version` lúc bắt đầu.

## 7. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Tác nhân | Payload (không số thô, không nguyên văn lời người gọi) |
|---|---|---|
| `VOICE:ROUTED` | `system` | `session_id`, `free_agents`, `queue_len`, `threshold`, `routed_to`, `reason` |
| `VOICE:SCREENED` | `system` | `session_id`, `screen_result`, `screen_source`, độ tin cậy, `incident_id` |
| `VOICE:TAKEN_OVER` | `human` | `session_id`, người nhận, `dialog_state` lúc nhận, thời gian dừng phát |
| `VOICE:CALLBACK_SCHEDULED` | `system` | `session_id`, `ticket_code`, lý do |
| `VOICE:PROMPT_BLOCKED` | `system` | `session_id`, `prompt_id`, `script_version`, lý do của luật |
| `VOICE:MODE_DTMF` | `system` | `session_id`, lý do (lỗi nhận dạng, quá tải) |
| `VOICE:CALL_CLOSED` | `system` | `session_id`, `ended_by`, `branch`, `script_version`, số lượt |
| `VOICE:SCRIPT_APPROVED` | `human` | `version`, người duyệt, mã băm bộ âm thanh |

## 8. Tệp dữ liệu

| Tệp | Nội dung |
|---|---|
| `data/voice/kich-ban.toml` | Kịch bản phiên bản 1: câu chữ, chỗ điền, danh sách đóng, mã băm âm thanh; trạng thái `nhap` |
| `data/voice/sim_calls.jsonl` | 200 cuộc gọi tổng hợp có nhãn: từng lượt là chữ kèm độ tin cậy giả và phím; nhãn sàng lọc đúng |
| `data/voice/README.md` | Nơi để âm thanh câu thoại (ngoài kho mã), cách kiểm mã băm |
