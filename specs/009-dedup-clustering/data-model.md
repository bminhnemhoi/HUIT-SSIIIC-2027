# Mô hình dữ liệu (Phase 1): F09 — Gộp trùng và gộp cụm sự vụ

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md) | **Đối chiếu mã**: commit `f79e2cc`

Mọi hợp đồng mới kế thừa quy ước hiện có của `backend/src/cuunan/domain/models.py`: cấm trường lạ, kiểm khi gán,
thời điểm có múi giờ. Trường mới của `Incident` có giá trị mặc định nên dữ liệu cũ vẫn đọc được.

## 1. Hợp đồng mới và trường mới

### `DuplicateCandidate` (mới, GĐ0)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `incident_id` | chuỗi | Khác `incident_id` của sự vụ chứa nó |
| `ticket_code` | chuỗi hoặc rỗng | Mã phiếu của sự vụ kia, để bàn trực hiện |
| `score` | số thực | 0 ≤ `score` ≤ 1 |
| `reasons` | danh sách chuỗi | Không rỗng; tiếng Việt có dấu |
| `kind` | `VUNG_BIEN`, `KHAC_NGUOI`, `CUNG_SO_KHAC_HO` | Loại cờ |
| `msg_id` | chuỗi | Tin làm phát sinh cờ |
| `flagged_at` | thời điểm có múi giờ | Theo đồng hồ chung của nhật ký |

### `Incident`: trường mới

| Trường | Kiểu | Mặc định | Ràng buộc |
|---|---|---|---|
| `possible_duplicates` | danh sách `DuplicateCandidate` | rỗng | Mỗi `incident_id` xuất hiện tối đa một lần |
| `split_from` | chuỗi hoặc rỗng | rỗng | Khác chính sự vụ; là sự vụ có thật trong kho |

Cờ luôn hai chiều: khi gắn cờ A với B, cả A và B đều có một `DuplicateCandidate` trỏ sang nhau.

### `SplitIn` (mới, GĐ0): thân lệnh tách

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `report_id` | chuỗi | Phải thuộc sự vụ trong đường dẫn |
| `reason` | chuỗi | Từ 3 tới 500 ký tự sau khi bỏ khoảng trắng hai đầu |

### `MergeIncidentsIn` (mới, GĐ1): thân lệnh gộp tay

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `absorb_incident_id` | chuỗi | Khác sự vụ giữ lại; không ở trạng thái điều động |
| `reason` | chuỗi | Từ 3 tới 500 ký tự |

### `PairVerdict` (mới, GĐ1): đầu ra phân xử của mô hình

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `same_household` | `CO`, `KHONG`, `KHONG_CHAC` | Bắt buộc |
| `quotes_a`, `quotes_b` | danh sách chuỗi | Với `CO`: mỗi bên ít nhất một trích dẫn, mỗi trích dẫn là chuỗi con của tin đã chuẩn hóa; sai thì coi là `KHONG_CHAC` |
| `model_version` | chuỗi | Bắt buộc |
| `source` | `live`, `cached` | Nhãn nguồn hiển thị |

## 2. Quyết định của bộ gộp (nội bộ)

`best_match` hiện trả một `MatchResult` hoặc rỗng. Sau GĐ0, bộ gộp trả `MatchDecision`:

| Trường | Ý nghĩa |
|---|---|
| `kind` | `GOP` (gộp vào một sự vụ), `CO` (sự vụ mới kèm cờ), `MOI` (sự vụ mới, không cờ) |
| `target` | Sự vụ được gộp vào khi `kind = GOP` |
| `candidates` | Danh sách sự vụ cần gắn cờ khi `kind = CO`, mỗi sự vụ có điểm, lý do, loại cờ |
| `score`, `reasons` | Điểm và lý do của ứng viên tốt nhất |

Thứ tự xét cho một tin mới với từng sự vụ đang mở:

1. Sự vụ đã đóng (`RESOLVED`) hoặc nằm ngoài cửa sổ cờ `dedup_flag_window_min` (trừ cùng số liên lạc) thì bỏ qua. Quá cửa
   sổ gộp `dedup_window_min` mà còn trong cửa sổ cờ thì chỉ có thể là ứng viên cờ, lý do ghi "tin trước cách N giờ".
2. Cặp nằm trong danh sách không gắn cờ lại sau khi tách (mục 5) thì bỏ qua: không gộp, không gắn cờ.
3. Cùng số liên lạc: áp luật R3 và dừng ở đây cho cặp này. Bước này đứng trước chặn cứng, nên cặp cùng số mà khác
   xã, khác thôn hay xa hơn bán kính thành ứng viên cờ `CUNG_SO_KHAC_HO` thay vì bị bỏ qua (AC-F09-11).
4. Chặn cứng (chỉ cho cặp khác số): khác xã đã giải được; hai tọa độ chính xác xa hơn bán kính; thôn khác nhau
   theo R2. Chặn cứng thì không gộp và không gắn cờ. Khác xã không chặn trong hai trường hợp (23/12/2026, F08 R-06): một bên
   có tọa độ và bên kia chỉ biết xã, mà khoảng cách còn trong 3 lần bán kính xã (người ở sát ranh hay nêu tên xã bên cạnh);
   hoặc một bên mang câu báo vị trí chưa chắc (`doubt_vi`).
5. Tính điểm như hiện có (mục 3); hai khóa thôn trùng tiền tố theo từ được tính là một khóa chung.
6. Điểm ≥ ngưỡng gộp và không có mâu thuẫn mềm thì là ứng viên gộp; điểm ≥ ngưỡng gộp mà có mâu thuẫn mềm, hoặc
   ngưỡng cờ ≤ điểm < ngưỡng gộp, thì là ứng viên cờ. Tin tự nói là báo tiếp ("hồi sáng có nhắn", "báo lại") hoặc báo đã
   an toàn, cùng xã với sự vụ, được cộng 0,15 điểm chỉ để xét cờ, và chỉ gắn cờ tới một sự vụ khớp nhất.
7. Có ứng viên gộp thì `GOP` vào ứng viên điểm cao nhất; nếu không có mà có ứng viên cờ thì `CO`; còn lại `MOI`.

## 3. Điểm gộp

Giữ công thức hiện có ở `backend/src/cuunan/fusion/dedup.py:148-194`. Mọi điểm cộng và trừ đều ghi một lý do.

| Tín hiệu | Điểm |
|---|---|
| Hai tọa độ chính xác trong bán kính | +0,25 |
| Cùng xã (khi không có hai tọa độ chính xác) | +0,15 |
| Mỗi loại khóa hộ chung | thôn +0,35; số nhà +0,35 (chỉ khi còn cùng thôn, cùng đường hay cùng xã); người +0,35; mốc +0,3; tuổi +0,3; quan hệ +0,15; hẻm +0,15 |
| Độ giống từ ngữ đã bỏ dấu > 0,12 | +0,6 × độ giống |
| Cùng số người | +0,1 |
| Số người lệch nhiều (chênh ≥ 3 và gấp ≥ 1,5 lần) | −0,2 |
| Một bên là tin cả nhóm hộ | −0,4 |
| Cùng nhóm dễ tổn thương | +0,1 |
| GĐ1: độ giống theo nghĩa trong khối | +0,4 × độ giống `[Mục tiêu]`, hiệu chỉnh trên S1 |

Điểm được kẹp trong [0, 1] và làm tròn 3 chữ số.

Đủ điểm chưa chắc đã gộp hay gắn cờ: phần điểm mà nhà nào cũng có (cùng thôn, cùng mốc, nhóm trẻ em và người già) phải đi kèm
một điều riêng về hộ (research.md R2c). Hai số khác nhau, đủ điểm gộp, chỉ tự gộp khi có ít nhất một điều sau, không thì gắn cờ
(research.md R2d, `Deduplicator._tells_household`):

- cùng người được nêu, cùng số nhà, cùng tuổi, hoặc hai ghim chính xác cách nhau tối đa 100 m;
- cùng nhóm dễ tổn thương hiếm hơn trẻ em và người già, hoặc cùng số người kèm cùng một nhóm bất kỳ;
- một bài dài chép lại gần nguyên văn (độ giống từ 0,85 và từ 20 từ chung `[Mục tiêu]`);
- hai trong năm điều: cùng mốc hay cùng hẻm; cùng số người; cùng quan hệ; tuổi cùng lứa lệch tối đa 2 năm; câu chép lại (độ giống
  từ 0,85, hoặc từ 0,4 khi một bên là tin chia sẻ lại `[Mục tiêu]`).

## 4. Khóa hộ và mâu thuẫn

| Loại khóa | Ví dụ | Mâu thuẫn khi hai tin có khóa khác nhau |
|---|---|---|
| `thon` | `thon my xuan`, `thon 3` | Chặn cứng nếu không khóa nào là tiền tố theo từ của khóa kia; thôn số khác số là chặn cứng. Hai khóa trùng tiền tố (`thon my xuan` và `thon my xuan hoa`, sinh ra vì tin không dấu viết "thon My Xuan, Hoa Thinh") là một khóa chung: cộng điểm và hiện trong lý do |
| `nha` | `14`, `27/4`, `lo b3`, `phong 5` | Mâu thuẫn mềm nếu hai tin nêu hai số khác nhau. "45" và "45a", số nhà và số lô thì chưa so được |
| `hem` | `27` | Mâu thuẫn mềm nếu khác hẻm |
| `duong` | `le loi` | Mâu thuẫn mềm nếu khác tên đường. Không cộng điểm |
| `nguoi` | `ba h`, `ong t`, `anh k` | Mâu thuẫn mềm nếu hai tin có khóa người mà không chung khóa nào, trừ khi cùng số nhà |
| `ten` | `ong tu`, `anh minh`, `ong ba lanh` | Như `nguoi`. Không cộng điểm; lý do không ghi tên (ADR-0008) |
| `moc` | gần trường, cạnh chợ | Không |
| `tuoi` | `85` | Không |
| `than` | `ba ngoai`, `vo con` | Không |

## 5. Hồ sơ so khớp

Hồ sơ hiện là phần hợp văn bản của mọi tin trong sự vụ. Từ GĐ0, bộ gộp giữ hồ sơ theo từng tin, và hồ sơ sự vụ
là phần hợp hồ sơ các tin. Nhờ vậy, sau khi tách có thể dựng lại hồ sơ sự vụ gốc từ các tin còn lại. Bộ gộp cũng
giữ tập cặp sự vụ không gắn cờ lại (cặp đã tách, cặp đã được người xem và bỏ cờ ở GĐ1).

## 6. Bản ghi nhật ký

| `action` | `actor_kind` | `actor_id` | `incident_id` | `payload` |
|---|---|---|---|---|
| `MERGE` (đã có) | `SYSTEM` (mô hình không bao giờ gộp: Vai A quyết ngày 23/12/2026, F09 research Q2) | `hop-nhat` | sự vụ được gộp vào | `msg_id`, `score`, `reasons`; GĐ1 thêm `changed` (trường bị đổi) |
| `DEDUP_FLAG` (mới) | `SYSTEM` | `hop-nhat` | sự vụ mới | `msg_id`, `other_incident_id`, `score`, `kind`, `reasons` |
| `SPLIT` (mới) | `HUMAN` | danh tính người | sự vụ gốc | `report_id`, `new_incident_id`, `new_ticket_code`, `reason`, `role`, `origin_kept_location` |
| `MANUAL_MERGE` (mới, GĐ1) | `HUMAN` | danh tính người | sự vụ giữ lại | `absorbed_incident_id`, `absorbed_ticket_code`, `moved_report_ids`, `reason`, `role` |

FR-023: `reasons` trong nhật ký chỉ giữ loại lý do (`ReasonCode` ở `backend/src/cuunan/fusion/reasons.py`); câu đọc
được nằm trong chi tiết sự vụ (`requests[].merge_reasons` theo từng tin, `possible_duplicates[].reasons` theo từng cờ).

## 7. Luồng trạng thái

- **Tách (GĐ0)**: sự vụ gốc không đổi trạng thái. Sự vụ mới đi `RECEIVED → NORMALISED → CLUSTERED → UNCONFIRMED`,
  hoặc `RECEIVED → NORMALISED → NEED_INFO` khi tin không có vị trí, rồi qua bước xếp mức như tin mới.
- **Gộp tay (GĐ1)**: sự vụ giữ lại không đổi trạng thái, trừ khi nó đang `STALE` hoặc chờ vị trí (`NEED_INFO`) mà tin
  vừa dời sang mở lại được nó (như dòng "Mở lại" dưới đây); mức của nó được nâng bằng mức cao nhất của hai sự vụ (một
  lần đổi mức có bản ghi, tác nhân là người), và lần xếp lại do gộp không hạ mức của chính nó. Sự vụ giữ lại nhận kết
  quả gọi lại, xác nhận tại chỗ, lời báo an toàn và trường người trực đã sửa của sự vụ bị gộp. Sự vụ bị
  gộp đi `TRIAGED → REVIEW → REJECTED` do người (R6).
- **Mở lại (đã có)**: tin gộp vào sự vụ `REJECTED` hoặc `STALE` mà không nói đã an toàn thì sự vụ về `TRIAGED`.
