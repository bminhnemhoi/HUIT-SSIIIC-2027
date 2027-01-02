# Nghiên cứu (Phase 0): F09 — Gộp trùng và gộp cụm sự vụ

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Plan**: [plan.md](./plan.md)

Mỗi mục ghi quyết định, lý do và phương án bị loại. Số liệu về S1 lấy từ phiên đối chiếu độc lập ngày
10/12/2026 (phát lại S1 bằng bộ quy tắc, không mô hình ngôn ngữ). S1 là tập phát triển, nhãn chưa có người rà.

## Mức nền đã đo (trước khi sửa)

| Chỉ số trên S1 | Giá trị | Nguồn |
|---|---|---|
| Precision gộp theo cặp | 0,958 | Phiên đối chiếu độc lập 10/12/2026, `cuunan-replay --json`, khóa `dedup_pairwise` |
| Recall gộp theo cặp | 0,59 | Như trên |
| F1 gộp theo cặp | 0,73 | Như trên |
| Số sự vụ hệ thống | 59 | Đo lại 23/12/2026 |
| Số tin, số sự vụ vàng, số cụm nhiều tin | 77, 52, 15 | `data/scenarios/S1-dong-dak-lak-2025-11/` |

Đo lại ngày 23/12/2026 trên commit `f79e2cc` dựng ở một bản sao riêng (OFFLINE, chỉ quy tắc): precision 0,958, recall
0,59, F1 0,73, 59 sự vụ hệ thống so với 52 sự vụ vàng. Trùng số của phiên 10/12.

Lỗi gộp nhầm đã tái hiện: "Nhà ông T." với "Nhà anh K." cùng thôn Mỹ Xuân; hai tin ở thôn Phú Thứ và thôn
Phước Mỹ, xã Hòa Thịnh. Precision cao trên S1 không loại trừ hai lỗi này, vì S1 có ít cặp "cùng thôn khác hộ".
Việc đo lại ở commit đóng băng nằm ở tasks.md (Phase 1).

## R1 — Vùng biên và hành vi theo chế độ ở GĐ0

- **Quyết định**: vùng biên gồm cặp có điểm trong [ngưỡng cờ, ngưỡng gộp), cặp đủ điểm gộp nhưng có mâu thuẫn
  mềm, và cặp cùng số liên lạc nhưng khác hộ. Ở GĐ0, cặp vùng biên không bao giờ được gộp ở mọi chế độ; hai sự vụ
  để riêng và gắn cờ hai chiều.
- **Lý do**: danh mục F09 chỉ cho mô hình ngôn ngữ phân xử cặp biên và cấm gộp cặp biên ở OFFLINE. GĐ0 chưa có
  bước phân xử, nên cùng một hành vi cho ba chế độ là đơn giản và an toàn nhất.
- **Bị loại**: tự gộp cặp biên ở ONLINE bằng ngưỡng thấp hơn (trái ý danh mục, tăng gộp nhầm); bỏ hẳn vùng biên
  (cán bộ trực không thấy cặp nghi trùng).

## R2 — Luật mâu thuẫn khóa hộ

- **Quyết định**:
  - Thôn khác nhau là **chặn cứng** (không gộp, không gắn cờ). Hai khóa thôn được coi là cùng thôn khi khóa này
    là tiền tố theo từ của khóa kia, vì tin không dấu "thon My Xuan, Hoa Thinh" sinh khóa "thon my xuan hoa"
    còn tin có dấu sinh "thon my xuan". Thôn đánh số khác số ("thôn 3", "thôn 5") cũng là chặn cứng.
  - Người được nêu khác nhau ("ông T.", "anh K.") khi không có khóa người chung là **mâu thuẫn mềm**: không tự
    gộp, đưa về vùng biên với lý do nêu hai người.
  - Tuổi, quan hệ, mốc gần nhà không phải mâu thuẫn (một hộ có nhiều người, nhiều mốc).
- **Lý do**: người được nêu khác nhau có thể cùng hộ (vợ và chồng, bà và cháu), nên chặn cứng sẽ hạ recall; thôn
  khác tên thì gần như chắc chắn là hai nơi.
- **Bị loại**: so tập khóa thôn rời nhau (chặn nhầm hai cách viết của cùng thôn); chặn cứng khi khác người
  (mất cặp vợ chồng cùng báo).

## R2b — Chỉ so lời của người gửi (24/12/2026)

- **Lỗi đã gặp**: bộ gộp chỉ đọc ô nội dung. Ba trường hợp làm mất một hộ, tái hiện được trên khung trước khi sửa:
  - hai nhà khác thôn cùng bấm nút "Mắc kẹt, không ra được": điểm 0,75 (cùng xã, văn bản giống 1,00), tự gộp;
  - hai người lạ gửi tin thoại hệ thống không tải được: nhãn "[Tin thoại không tải được]" giống nhau 1,00, điểm 0,60, tự
    gộp dù không biết ai ở đâu;
  - một số báo hai nhà ở hai thôn, tên thôn nằm ở ô địa chỉ: coi là "tin cập nhật", nhà thứ hai biến mất.
- **Quyết định**:
  - độ giống văn bản và dấu nghĩa chỉ tính trên lời của người gửi (`cuunan.nlp.own_words`): bỏ nhãn trong ngoặc vuông và
    câu bấm sẵn của biểu mẫu. Một kiểm thử so danh sách câu bấm sẵn với tệp giao diện;
  - khóa hộ đọc cả ô địa chỉ; ô này không tính vào độ giống văn bản, vì hai nhà cùng xã có địa chỉ gần giống nhau;
  - đủ ngưỡng gộp mà không có khóa nào hẹp hơn thôn và quá ít lời để so thì gắn cờ;
  - chưa rõ xã mà chỉ trùng tên thôn thì gắn cờ, vì xã nào cũng có "thôn 3".
- **Đo**: S1 (tập phát triển) không đổi số nào; S3 (hiệu chuẩn) thấy thêm một tin trùng qua cờ (8 tin sót thay vì 9),
  precision và recall gộp giữ nguyên. Hai kịch bản không có tin nào dùng ô địa chỉ hay nút bấm, nên chúng không đo được
  phần lỗi vừa sửa; bằng chứng là kiểm thử.
- **Bị loại**: ghép ô địa chỉ vào nội dung rồi so chung (hai nhà "xã Hòa Thịnh" thành giống nhau); bỏ hẳn độ giống văn
  bản (mất tin chia sẻ lại nguyên văn).

## R2c — Điều nhà nào cũng có không phải bằng chứng cùng hộ (24/12/2026)

- **Lỗi đã gặp**, tái hiện với ngưỡng mặc định trước khi sửa:
  - "Thôn Mỹ Xuân có ông nội yếu lắm, nước tới bậc thềm" và "Mẹ già bị kẹt trên gác, hết thuốc huyết áp, nhà ở thôn Mỹ
    Xuân": tự gộp ở điểm 0,675. Cùng xã, cùng thôn và cùng có người già đã là 0,60, trong khi một thôn có hàng trăm hộ;
  - "nhà gần cầu có bà cụ ở một mình" và "gần cầu có ông cụ ở một mình", chưa rõ xã: tự gộp ở 0,786;
  - cặp chỉ chung xã và cùng có trẻ em bị gắn cờ; tin báo an toàn bị gắn cờ tới một thông báo cho cả vùng.
- **Quyết định**:
  - (điều kiện gộp ở gạch này đã thay bằng luật chặt hơn ở R2d) chỉ chung thôn hay mốc thì muốn gộp phải có thêm một điều khớp trong lời kể: cùng số người, cùng nhóm hiếm hơn trẻ em
    và người già, hoặc độ giống văn bản từ `SAME_STORY_SIM = 0,2` `[Mục tiêu]`. Không có thì gắn cờ;
  - chưa rõ hai tin cùng nơi thì mốc và quan hệ ("mẹ con") cũng không đủ để gộp; tuổi hay tên người thì đủ;
  - khi xét cờ, bỏ điểm của mốc nếu chưa rõ cùng nơi, và điểm của nhóm trẻ em, người già nếu không có gì riêng đi kèm;
  - tin báo tiếp chỉ gắn cờ tới sự vụ có kể về một hộ.
- **Chọn mức 0,2**: đo 0; 0,15; 0,2; 0,25 trên S1 và S3. Tới 0,2 không mất lần gộp đúng nào; ở 0,25 recall gộp S1 giảm từ
  0,59 xuống 0,487.
- **Giới hạn**: S1 và S3 không có cặp hàng xóm nào bị gộp nhầm kiểu này, nên hai kịch bản chỉ cho thấy luật mới không làm
  hại; bằng chứng cho lỗi là kiểm thử. Hai nhà cùng thôn, cùng số người vẫn có thể bị gộp.
- **Bị loại**: nhận thông báo cả vùng bằng cụm từ ("đội mình có", "bà con ai cần"): trên S1 nó nhận nhầm một hộ thật (S1-0046)
  là thông báo. Bỏ cờ báo tiếp khi tin đã được gộp: bớt một cờ sai ở S1 nhưng bỏ lỡ thêm một tin trùng ở S3.

## R2d — Hai hộ cùng thôn bị gộp nhầm: số nhà, tên người, câu chữ giống nhau (24/12/2026)

Nối tiếp R2c, phần của luan0217091310-gif (nhánh `feat/luan-f09-flag-rate`). R2c chặn hai nhà kể hai chuyện khác nhau và bớt cờ
thừa. Mục này lo hai nhà kể chuyện GIỐNG nhau, là lúc một hộ biến mất khỏi hàng đợi.

**Lỗi đã gặp.** Đo trước khi sửa trên `eval/cases/cap-ho.yaml` (52 cặp hai hộ, 51 cặp một hộ báo hai lần, tin tổng hợp, nhãn đề
xuất do AI, chưa rà): 42 trên 52 cặp hai hộ bị tự gộp. 14 cặp chỉ khác số nhà, hẻm, lô, phòng hay tên đường; 12 cặp nêu hai
người khác nhau ("ông Tư" và "ông Ba", "anh Minh" và "anh Thành"); 16 cặp chỉ tả cùng cảnh ngập.

**Quyết định.**

- Số nhà là khóa hộ (`fusion/house_number.py`): số nhà, hẻm, ngõ, kiệt, lô, phòng, kể cả ở ô địa chỉ. Hai số khác nhau, hoặc
  cùng số mà khác tên đường, là mâu thuẫn mềm: hai sự vụ và một cờ, lý do nói rõ hai số nhà. Cùng số chỉ là bằng chứng khi còn
  cùng thôn, cùng đường hay cùng xã.
- Tên gọi trùng từ thường khi bỏ dấu ("Ba", "Minh", "Thành", "Chi") và tên theo thứ viết chữ thường ("ông tư") được nhận khi ngữ
  pháp đủ rõ (`fusion/named_people.py`). Người chỉ được nhắc để chỉ đường ("sát nhà chị Hoa") không phải người của hộ đó.
- Câu chữ giống nhau không còn là bằng chứng cùng hộ. Điều kiện "độ giống từ 0,2" của R2c được thay bằng luật sau. Hai số khác
  nhau chỉ tự gộp khi có một điều riêng của hộ (cùng người, cùng số nhà, cùng tuổi, cùng nhóm hiếm hơn trẻ em và người già, hai
  ghim cách nhau tối đa 100 m), một bài dài chép lại gần nguyên văn, cùng số người kèm cùng nhóm người, hoặc hai trong năm điều
  yếu hơn: cùng mốc hay hẻm, cùng số người, cùng quan hệ, tuổi lệch tối đa 2 năm, câu chép lại. Không đủ thì gắn cờ.
- Các luật còn lại của R2c giữ nguyên: mốc và quan hệ không đủ khi chưa rõ nơi, luật bỏ điểm chung khi xét cờ, tin báo tiếp chỉ
  gắn với sự vụ kể về một hộ.
- Cùng một số điện thoại (R3): nhà số 6 rồi nhà số 14 thành hai sự vụ kèm cờ. Tin nói rõ là sửa địa chỉ, và tin chỉ cho thêm số
  nhà, vẫn cập nhật sự vụ cũ.
- Tên thôn có chữ "Thành" ở cuối không còn bị cắt ("Phước Thành" từng còn "Phước" rồi khớp với "Phước Mỹ").

**Số đo.** Ba cột cùng tập, cùng lệnh, chạy OFFLINE, chỉ quy tắc, bộ quy tắc `rules-2026.12.24.2`. Trước: `b1923219`. Chỉ R2c:
`b1923219` với `dedup.py` của `21c93c4e`. Cả hai: `f502d4e8`. Lệnh, trong `backend/`:
`uv run --no-sync python ../eval/household_pairs.py` (thêm `--same-phone`, `--cases ../eval/cases/<tệp>`) và
`uv run --no-sync cuunan-replay --scenario <mã> --json`.

| | Trước | Chỉ R2c | Cả hai |
|---|---|---|---|
| `cap-ho.yaml`: hai hộ bị gộp nhầm (52 cặp) | 42 | 42 | 3 |
| `cap-ho.yaml`: một hộ gộp đúng (51 cặp), còn lại gắn cờ | 44 | 44 | 42 |
| Cùng một số, 33 cặp nêu rõ hai nhà: nhập im lặng | 27 | 27 | 0 |
| `cap-ho-kiem-2.yaml`, chạy một lần: hai hộ bị gộp nhầm (16 cặp) | 14 | 14 | 0 |
| `cap-ho-kiem-2.yaml`: một hộ gộp đúng (14 cặp), còn lại gắn cờ | 11 | 11 | 8 |
| `cap-ho-kiem.yaml`, tập đã thấy: hai hộ bị gộp nhầm (24 cặp) | 17 | 17 | 1 |
| `cap-ho-kiem.yaml`: một hộ gộp đúng / gắn cờ / không cờ (20 cặp) | 8 / 10 / 2 | 7 / 11 / 2 | 9 / 9 / 2 |
| S1: precision / recall gộp | 0,958 / 0,59 | 0,958 / 0,59 | 0,958 / 0,59 |
| S1: sự vụ mang cờ; cặp cờ đúng / tổng | 25/59; 2/17 | 15/59; 2/11 | 15/59; 2/11 |
| S1: recall P1 theo tin / theo sự vụ | 1,0 / 1,0 | 1,0 / 1,0 | 1,0 / 1,0 |
| S3: precision / recall gộp | 0,929 / 0,232 | 0,929 / 0,232 | 0,929 / 0,232 |
| S3: sự vụ mang cờ; cặp cờ đúng / tổng | 43/107; 23/28 | 40/107; 22/25 | 40/107; 22/25 |
| S3: recall P1 theo tin / theo sự vụ | 1,0 / 0,741 | 1,0 / 0,741 | 1,0 / 0,741 |

Đảo thứ tự hai tin cho cùng kết quả ở cả ba tập khi hai số khác nhau.

**Bị loại: so phần lời kể riêng.** Bản đầu bỏ tên nơi và một danh sách từ tả cảnh ngập rồi so phần còn lại. Trên tập phát triển nó
cũng còn 3 cặp gộp nhầm, nhưng lần chạy đầu trên 44 cặp mới viết (`199c9d75`) nó gộp nhầm 8 trên 24. Bảy trong tám cặp là do vài từ
thường sót lại ("vách", "rẫy", "vườn"): không liệt kê hết được từ mà nhà nào trong vùng ngập cũng nói. Vì vậy phần đó bị bỏ hẳn, và tập
44 cặp từ đó là tập đã thấy.

**Giới hạn.**

- Ba cặp còn gộp nhầm: hai nhà trong một thôn cùng có mẹ 80 tuổi; cùng là ba má, hai người; cùng 5 người và có trẻ em. Chữ
  trong tin không phân biệt được. Ở tập 44 cặp còn một: hai nhà cùng thôn đều có người chạy thận.
- Cái giá: hai người báo cùng một nhà mà chỉ nêu thôn và cảnh ngập thì thành hai dòng có cờ, người trực gộp tay.
- S1 và S3 không có số nhà nào, nên hai kịch bản chỉ cho thấy luật mới không làm hại. Bằng chứng cho lỗi là các cặp và kiểm thử.
- Người viết cặp cũng là người sửa luật, và cặp hai hộ cố ý viết gần giống nhau. Các tỉ lệ trên không phải tỉ lệ ngoài đời. Không
  đo trên S2, S4.
- "cô Lành Phước Đồng" (tên người viết liền tên thôn, không có chữ "thôn") bị đọc thành một tên dài: thành cờ, không thành gộp nhầm.

## R3 — Luật cùng số liên lạc (issue #13 mục 6.2)

- **Quyết định**: cùng số liên lạc không còn là điểm 1,0 vô điều kiện, và tự nó không phải lý do gộp.
  - Có bằng chứng dương là cùng hộ hoặc gần nhau (chung ít nhất một khóa hộ mà không mâu thuẫn; hoặc hai tọa độ
    chính xác trong bán kính): gộp, lý do "cùng số liên lạc" kèm khóa chung hoặc khoảng cách.
  - Có mâu thuẫn (khác xã, khác thôn, khác người được nêu, tọa độ chính xác xa hơn bán kính), hoặc không mâu thuẫn
    nhưng không có bằng chứng dương: không gộp, gắn cờ loại "cùng số liên lạc nhưng khác hộ".
  - Tin cập nhật (không nêu khóa hộ nào, vị trí không mâu thuẫn: không có xã hoặc cùng xã): gộp khi số đó có đúng
    một sự vụ còn mở; từ hai trở lên thì gắn cờ tới mọi ứng viên.
  - Bước này đứng trước chặn cứng: cặp cùng số mà khác xã hoặc khác thôn vẫn được gắn cờ (AC-F09-11), không bị bỏ
    qua như cặp khác số.
- **Lý do**: tình nguyện viên và người thân dùng một số báo cho nhiều nhà; tin cập nhật ngắn của chính nạn nhân
  vẫn phải vào đúng sự vụ.
- **Bị loại**: bỏ hẳn tín hiệu cùng số (mất tin cập nhật không địa chỉ); giữ điểm 1,0 (gộp ba hộ của một tình
  nguyện viên làm một); gộp mọi cặp cùng số "không mâu thuẫn" (bản nháp đầu): lỏng hơn issue #13 mục 6.2, vì tin
  về hộ thứ hai chỉ nêu xã sẽ bị gộp vào hộ thứ nhất. Kiểm thử luồng AC-F01-14 của F01 đã dùng hai tin cùng số và
  cùng thôn để vẫn gộp theo luật này.
- **Chờ xác nhận**: cách hiểu này nằm trong câu hỏi cho trưởng nhóm (Q1).
- **Câu trả lời chỉ nêu thôn** — Cập nhật 24/12 (Claude, Minh chưa rà): số đó có đúng một sự vụ đang mở, sự vụ mới biết tới
  xã và chưa nêu hộ nào, tin sau không nói gì ngoài một thôn của đúng xã đó ("thon my dien"), còn trong cửa sổ gộp: gộp với
  lý do `bo_sung_vi_tri` và lấy vị trí thôn; tách ra thì sự vụ trở về vị trí cấp xã. Thôn phải có trong danh bạ của xã,
  hoặc tin tự nêu xã. Tin có thêm người, nguy hiểm, tên ai hay "nhà khác" vẫn chỉ gắn cờ. Thôn biết được theo cách này không
  là bằng chứng cùng hộ cho tin sau nêu tên một người. FR-005 chưa kể ngoại lệ này nên cần trưởng nhóm xác nhận. Bằng chứng:
  `backend/tests/test_place_reply.py`.
- **Nhà người thân không có tên hay thôn** — Cập nhật 24/12 (Claude, Minh chưa rà): "nhà chị gái em cũng kẹt", "nhà ngoại em",
  "nhà đối diện", "thêm 1 nhà nữa" từ số đã báo nhà mình là tin nêu một hộ khác, gắn cờ như "nhà hàng xóm" chứ không gộp như
  tin cập nhật. Tin sau về đúng nhà người thân đã báo ("nhà dì em nước lên nữa") vẫn gộp. Bằng chứng:
  `backend/tests/test_other_house_same_phone.py`.

## R4 — Ngưỡng cờ ban đầu

- **Quyết định**: `CUUNAN_DEDUP_FLAG_THRESHOLD=0.35`, đặt tay, ghi `[Mục tiêu]`. Chỉnh trên S1 sao cho số sự vụ
  mang cờ ≤ 15% số sự vụ, để cờ không thành báo động thừa.
- **Bị loại**: ngưỡng cờ bằng ngưỡng gộp trừ một khoảng cố định (khó giải thích hơn một số công khai).

## R4b — Tỉ lệ cờ trên S1 (24/12/2026)

- Tỉ lệ tăng từ 12/59 (20%) lên 24/59 (41%) ở `d46d7fc9` ngày 17/12, rồi 25/59 (42%), mà không kiểm thử nào đỏ, vì kiểm thử
  mục tiêu 15% là xfail. Nay có thêm `test_s1_flags_do_not_creep_up` chốt mức đang đạt.

| | S1 trước | S1 sau | S3 trước | S3 sau | S3, nâng ngưỡng cờ lên 0,45 |
|---|---|---|---|---|---|
| Sự vụ mang cờ | 25/59 (42%) | 15/59 (25%) | 43/107 (40%) | 40/107 (37%) | 26/107 (24%) |
| Cặp cờ đúng / tổng số cặp | 2/17 | 2/11 | 23/27 | 22/24 | 15/15 |
| Tin trùng người trực không được nhắc | 6 | 6 | 8 | 8 | 15 |
| Precision / recall gộp | 0,958 / 0,59 | 0,958 / 0,59 | 0,929 / 0,232 | 0,929 / 0,232 | 0,929 / 0,232 |

- **Quyết định**: giữ ngưỡng cờ 0,35. Nâng lên 0,45 vẫn chưa đạt 15% trên S1 (16,9%) mà S3 bỏ lỡ gần gấp đôi số tin trùng.
- S1 là tập phát triển, S3 là tập hiệu chuẩn, nhãn chưa có người thứ hai rà. Không đo trên S2, S4 để giữ hai tập đó sạch.

## R5 — Tách cụm: tính lại sự vụ gốc

- **Quyết định**:
  - Sự vụ gốc được dựng lại từ các tin còn lại: vị trí tốt nhất, số người lớn nhất, hợp nhóm dễ tổn thương và
    loại nguy hiểm. Mức P1 không bị hạ (dựa vào hàm giữ sàn P1 khi xếp lại của F01, `specs/001-domain-state-machine/`
    T022, T023; nếu bản sửa đó chưa vào thì lệnh tách không xếp lại sự vụ gốc).
  - Sự vụ gốc đang `PROPOSED`, `ASSIGNED`, `EN_ROUTE`, `BLOCKED` hoặc `ESCALATED` giữ nguyên vị trí và đội, và
    trả cảnh báo cho bàn trực.
  - Vị trí người trực đã ghim không phải của tin nào nên không bị dựng lại: sự vụ gốc giữ điểm ghim và trả cảnh báo.
    Gộp tay thì điểm ghim của mỗi sự vụ đi theo tin của nó. Trường người trực đã sửa (F13) cũng không bị dựng lại.
  - Tách tin cuối của một sự vụ từng gộp tay là đảo ngược lần gộp đó: kết quả gọi lại, xác nhận tại chỗ, lời báo an
    toàn, pin và mã phiếu cũ của nó theo sang sự vụ mới; sự vụ một tin từng ở P1 thì sự vụ mới vẫn ở P1 (I3).
  - Sự vụ mới đi `RECEIVED → NORMALISED → CLUSTERED → UNCONFIRMED` (hoặc `NEED_INFO`), có mã phiếu mới, được xếp
    mức, và người báo nhận tin "đã nhận yêu cầu".
  - Hồ sơ so khớp của sự vụ gốc được dựng lại; cặp (gốc, mới) được ghi vào danh sách không gắn cờ lại.
- **Bị loại**: chuyển cả tin sang một sự vụ đã có (người chọn sai thì khó gỡ); xóa bản ghi gộp cũ (trái nhật ký
  chỉ ghi thêm).

## R6 — Đóng sự vụ bị gộp tay (GĐ1)

- **Quyết định đề xuất**: sự vụ bị gộp đi `TRIAGED → REVIEW → REJECTED` do chính người gộp, lý do "đã gộp vào
  <mã phiếu giữ lại>". Tra cứu mã phiếu cũ trả trạng thái của sự vụ giữ lại. Nếu sự vụ bị gộp đang trong quá
  trình điều động thì lệnh gộp bị từ chối.
- **Lý do**: không cần thêm trạng thái mới vào máy 16 trạng thái; `REJECTED` mở lại được theo I6 nếu có tin mới.
- **Bị loại**: thêm trạng thái `MERGED` (đổi máy trạng thái, việc của F01); xóa sự vụ (mất dấu vết).
- **Đã xác nhận ngày 19/12/2026** (Minh, Vai A và chủ F01; T028): một phương án duy nhất là đường trên. F13 không cài
  lệnh gộp thứ hai mà nối vào `merge_incidents` của F09 (F13 T047), trường `Incident.merged_into` giữ ghi chú "đã gộp vào".

## R7 — So khớp theo nghĩa (GĐ1)

- **Quyết định**: vector nhúng bge-m3 (MIT) tính cục bộ qua runtime mô hình đã có, lưu bộ đệm theo mã băm văn bản
  đã che; độ giống chuỗi ký tự 3 ký tự tự viết làm tín hiệu phụ và làm đường lui khi tắt mô hình nhúng. Độ giống
  theo nghĩa chỉ cộng điểm trong khối (cùng xã hoặc trong bán kính), không vượt qua chặn cứng.
- **Bị loại**: thêm thư viện băm tập con (thêm phụ thuộc cho vài chục dòng mã); gọi dịch vụ nhúng đám mây (trái
  AG6, AG7).
- **Cài đặt 23/12/2026** (`fusion/semantic.py`, T043): độ giống theo nghĩa chỉ đưa cặp lên vùng biên thành cờ "có thể
  trùng", nhiều nhất một cờ mỗi tin, và **không bao giờ** đủ để tự gộp. Từ chối mô hình nhúng chạy ngoài máy. Vector tính
  ngoài khóa kho; lúc quyết định chỉ đọc bộ đệm.
- **Tắt mặc định** (`CUUNAN_DEDUP_EMBED_PROVIDER=none`). Mức nền `VECTOR_FLOOR` 0,6 và `GRAM_FLOOR` 0,4 đặt tay, chưa hiệu
  chuẩn; bge-m3 thật chưa được chạy. Thử đường lui so chuỗi ký tự trên S1 (tập phát triển, 77 tin, không phải số giữ
  riêng): mức nền 0,3 thêm 10 cờ mà chỉ 2 cờ nối đúng hai tin cùng sự vụ; mức 0,4 không thêm cờ nào. Vậy đường lui này
  chưa nâng được recall trên S1, và hạ mức nền thì chủ yếu thêm việc cho người trực.

## R8 — Phân xử cặp biên bằng mô hình ngôn ngữ (GĐ1)

- **Quyết định**: `PairVerdict` có `same_household` (có, không, không chắc) và trích dẫn nguyên văn từ cả hai tin;
  bộ kiểm trích dẫn so chuỗi đã chuẩn hóa. Chỉ chạy ở ONLINE và DEGRADED; mô hình cục bộ trước, mô hình đám mây
  chỉ khi văn bản đã che và POL-003 cho phép. Kết luận "có" hợp lệ thì gộp với tác nhân `MODEL`; mọi trường hợp
  khác giữ cờ. Có bộ ca promptfoo riêng.
- **Bị loại**: để mô hình chấm điểm số (khó kiểm, dễ trôi); để mô hình gộp cả cặp bị chặn cứng.
- **Cài đặt 23/12/2026** (`fusion/adjudicate.py`, T044): phân xử chạy **trước** khi gộp và ngoài khóa kho, rồi bộ gộp
  quyết lại từ đầu dưới khóa; nhờ vậy mô hình không bao giờ phải đóng một sự vụ. Chỉ cặp `VUNG_BIEN` được gửi; cặp nêu hai
  người khác nhau và cặp cùng số khác hộ để người trực quyết. Trích dẫn phải dài từ hai từ. Nhật ký chỉ ghi mã lý do, không
  ghi trích dẫn hay văn bản của mô hình.
- **Thử với mô hình thật 23/12/2026** (8 cặp tổng hợp ở `eval/cases/gop-trung.yaml`, tập phát triển, một lượt,
  `qwen3-vl:4b-instruct` trên máy phát triển của Vai C; không phải mô hình của laptop demo): 3/3 cặp cùng hộ được gộp,
  nhưng **2/5 cặp khác hộ bị gộp nhầm** (ca 04, 07: mô hình trích đúng nguyên văn một chi tiết chung chung như "hai người
  già"). Mỗi cặp mất 10–54 giây, quá thời hạn 5 giây, nên trên máy đó lúc chạy thật cờ sẽ luôn được giữ. Cổng trích dẫn
  chặn được trích dẫn bịa, không chặn được suy luận sai. Đề nghị cho Q2: không bật `gop`; nếu cần thì chỉ `goi_y`.
- **Đã quyết ngày 23/12/2026 (Vai A, qua câu hỏi): chỉ gợi ý** (Q2). Chế độ `gop` bị bỏ: công tắc
  `CUUNAN_DEDUP_ADJUDICATION` chỉ còn `tat` (mặc định) và `goi_y`; cấu hình cũ đặt `gop` thì hệ thống không khởi động.
- **Đo lại với mô hình ghim `qwen3:1.7b` ngày 30/12/2026** (`npx promptfoo@0.126.0 eval -c eval/dedup-pairs.yaml -j 1 --no-cache`, commit `476823ef`, máy Intel i7-11850H / 31,7 GB RAM / NVIDIA T1200 4 GB, tập phát triển): lượt `gia-lap` đạt **8/8**; lượt `ollama` đạt **6/8**, mất 1,2–1,9 giây mỗi cặp sau khi nạp mô hình (dưới hạn 5 giây). Trên 3 cặp cùng hộ chỉ 1/3 ra `CO` (ca 08), 2/3 ra `KHONG_CHAC` (giữ cờ an toàn); trên 5 cặp khác hộ vẫn **gộp nhầm 2/5** (ca 03 và 07). Kết quả này củng cố quyết định Q2 của Vai A là giữ tắt mặc định và không cho phép tự gộp.

## R9 — Đo trên kịch bản giữ riêng (GĐ1)

- **Quyết định**: S2 (Thái Nguyên, 10/2025, giọng Bắc) là kịch bản giữ riêng, không dùng để chỉnh luật. Hai người
  gán nhãn cụm độc lập; báo hệ số đồng thuận. Báo cáo precision, recall, F1 theo cặp, tỉ lệ giảm hàng đợi, số cờ,
  và so với hai cách làm cơ sở "không gộp" và "chỉ gộp khi trùng số".
- **Bị loại**: đo trên S1 (đã dùng để chỉnh luật, nhãn chưa rà).
- **Số đo ngày 02/01/2027**: đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người thứ hai rà. Commit `a3017d8c`, `rules-2027.01.02.4`, hai cấu hình cho cùng số. S2 nay là kịch bản bão Yagi ở Bắc Bộ, S4 là ngập Hà Nội. [Đã đo: `eval/results/2027-01-02-do-mot-lan/`]

  | | S2 | S4 | Mục tiêu |
  |---|---|---|---|
  | Precision theo cặp | 0,917 (n = 24) | 0,556 (n = 9) | ≥ 0,95: không đạt |
  | Recall theo cặp | 0,458 (n = 48) | 0,077 (n = 65) | ≥ 0,80: không đạt |
  | F1 theo cặp | 0,611 | 0,135 | ≥ 0,85: không đạt |
  | Tin trùng: gộp / gắn cờ / sót | 17 / 12 / 6 trên 35 | 4 / 9 / 24 trên 37 | |
  | Cờ; cờ thừa | 21; 7 | 14; 2 | |
  | Tin trên sự vụ | 1,20 (91 sự vụ, nhãn 74) | 1,06 (102 sự vụ, nhãn 71) | |
  | Không gộp; chỉ gộp khi trùng số (F1) | 0; 0 | 0; 0 | |

  Chưa có hệ số đồng thuận vì chưa có người gán nhãn thứ hai. Không sửa luật gộp theo kết quả này rồi đo lại trên cùng tập.

## Câu hỏi chờ trưởng nhóm (mặc định nếu chưa có trả lời)

- **Q1** Cách hiểu luật "chỉ tự gộp khi trùng số và cùng hộ hoặc vị trí gần" ở R3. Mặc định: làm theo R3 (cần
  bằng chứng dương; ngoại lệ duy nhất là tin cập nhật khi số đó có đúng một sự vụ còn mở). Kiểm thử
  `test_same_contact_always_merges` khẳng định điều ngược lại nên được thay (T012).
- **Q2** Ở GĐ1, mô hình ngôn ngữ được tự gộp cặp biên không bị chặn cứng, hay chỉ gợi ý để người bấm gộp tay.
  **Đã quyết ngày 23/12/2026 (Vai A): chỉ gợi ý.** Lần thử 23/12 gộp nhầm 2/5 cặp khác hộ; gộp nhầm là một hộ cần cứu
  bị nuốt vào sự vụ khác. AC-F09-22 sửa theo.
- **Q3** Cách đóng sự vụ bị gộp tay (R6), và spec nào cài lệnh tách, gộp tay: bản nháp F13 (User Story 8,
  AC-F13-26, AC-F13-27) cũng mô tả hai lệnh này, với trường "đã gộp vào" và không chuyển trạng thái. Mặc định:
  `REVIEW → REJECTED` do người; **đã xác nhận 19/12/2026** (R6, T028). Phần "spec nào cài lệnh" đã chốt khi tích hợp ngày
  10/12: lệnh tách và gộp tay chỉ cài ở F09, F13 nối và kiểm theo AC của mình.
- **Q4** Gắn sự vụ với sổ trạng thái hộ (issue #13 mục 6.1, đang chờ quyết). Mặc định: không thuộc F09; khóa hộ
  của F09 dùng lại được.
- **Q5** Người gán nhãn cụm S2 và hạn. Đã chốt khi tích hợp ngày 10/12: nhãn cụm S2 do hai người gán của F04 làm cùng
  nhãn mức khẩn (F04 T031, T032), người gán thứ hai không chỉnh luật; F09 chỉ gửi định dạng (T032). Hạn: trước 27/12/2026.
- **Q6** Giữ lệnh tách trong GĐ0 khi Vai B và Vai D đã nhiều việc. Mặc định: giữ; là phần cắt đầu tiên nếu trễ.
- **Q7** Khóa hộ đọc được trong nhật ký ở GĐ0 (vi phạm CC-08). Mặc định: chấp nhận vì dữ liệu tổng hợp, băm ở GĐ1;
  Chờ Vai A duyệt; đề xuất duyệt chỉ cho GĐ0, kèm điều kiện ghi ở plan.md (Theo dõi độ phức tạp).
