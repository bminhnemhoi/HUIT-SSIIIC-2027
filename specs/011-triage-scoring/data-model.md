# Mô hình dữ liệu (Phase 1): F11 — Xếp ưu tiên: quy tắc, đa tiêu chí, sàn P1 và từ chối

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Nguồn**: `backend/src/cuunan/triage/scoring.py`, `backend/src/cuunan/domain/models.py`, `backend/src/cuunan/service/center.py`

Mục 1–5 mô tả đúng mã hiện tại; phần đánh dấu **(GĐ0, mới)** hay **(GĐ1, mới)** là thay đổi do plan này đề xuất.

## 1. `TriageDecision` (đầu ra, thuộc lõi miền F01)

| Trường | Kiểu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| `incident_id` | chuỗi | bắt buộc | Sự vụ được chấm |
| `urgency` | số thực | 0–100 | U, làm tròn một chữ số thập phân |
| `credibility` | số thực | 0–1 | C lấy từ sổ bằng chứng (F10) |
| `actionability` | số thực | 0–1 | A (mục 3) |
| `criteria` | từ điển | giá trị 0–1 | Đủ sáu khóa `L`, `V`, `W`, `R`, `N`, `I` khi hệ thống chấm (kiểm bằng kiểm thử AC-F11-01, không bằng validator) |
| `category` | `Priority` | `P1`, `P2`, `P3`, `CHO_NGUOI_DUYET` | Mức |
| `abstained` | bool | — | Hệ thống từ chối tự quyết |
| `rule_hits` | danh sách chuỗi | — | Mã luật tính mạng đã kích hoạt, rồi mã phụ |
| `rationale_vi` | chuỗi | ≤ 800 ký tự | Lý do tiếng Việt có dấu |
| `evidence_ids` | danh sách chuỗi | ≥ 1 phần tử | Mã bằng chứng; không có bằng chứng thì `ev-none` |
| `ruleset_version` | chuỗi | — | `RULESET_VERSION` (hiện `rules-2027.01.02.4`); nâng mỗi khi đổi luật hoặc từ vựng của bộ quy tắc |
| `model_version` | chuỗi | — | Phiên bản mô hình chấm: `mcda-v2`, **đổi sang `mcda-v3` khi thêm θ1 (GĐ0, mới)**; `mcda-v4` khi giá trị chỉ do mô hình không còn dựng được P1 và không vào U (F07 T044); `mcda-v5` khi người yếu đã an toàn mà còn thiếu thuốc men được xếp P2; `mcda-v6` khi người còn trú trên gác, lầu trong nhà ngập, chỗ có dấu hiệu sắp sạt lở, người ở vùng ngập không liên lạc được được xếp ít nhất P2; `mcda-v7` khi thêm ba sàn P2 (cần thuốc hay y tế, cần được đưa đi, bị cắt đường ra) và ghi mọi sàn đã kích hoạt, xem research.md R-12; `mcda-v8` khi số người chỉ do mô hình nói ra cũng chờ người duyệt nếu không có luật tính mạng (F18 T062) (cập nhật 24/12, Claude, Minh chưa rà); `mcda-v9` khi mọi giá trị chỉ do mô hình không có căn cứ còn nằm trên sự vụ không có luật tính mạng ("trẻ sơ sinh", "nước đang lên"…) cũng chờ người duyệt thay vì nằm yên trên sự vụ P2/P3 (F18 T062, chủ F07 Luân, 30/12); `mcda-v10` khi vị trí gần đúng mà quanh đó có nước trên ảnh vệ tinh vẫn là dấu hiệu ở trong vùng nước, kèm mã `R_VUNG_NGAP_GAN_DUNG` (F10 T035, Claude, Minh chưa rà) |
| `decided_by` | `ActorKind` | mặc định `system` | `human` khi người đổi mức |
| `override_reason` | chuỗi hoặc rỗng | bắt buộc khi `decided_by = human` | Lý do của người |

Validator ngữ nghĩa đang có (`models.py:182-191`): P1 do hệ thống đặt phải có mã bắt đầu `R_TINH_MANG`; `abstained = true`
thì mức phải là `CHO_NGUOI_DUYET`; quyết định của người phải có lý do. GĐ0 không thêm validator vào hợp đồng chung
(xem research.md R-03).

## 2. Sáu tiêu chí của U (đúng như mã)

U = round(100 × (0,30·L + 0,20·V + 0,15·W + 0,15·R + 0,10·N + 0,10·I), 1)

| Khóa | Tên | Cách tính |
|---|---|---|
| L | nguy hiểm tính mạng | 1,0 nếu có mắc kẹt, cấp cứu y tế, sạt lở, hoặc tin nói thẳng có người nguy hiểm tính mạng; nước dâng: 0,8 khi nước đang lên, 0,5 khi khác; chỉ thiếu nhu yếu phẩm: 0,2; còn lại 0,3 |
| V | nhóm dễ tổn thương | 1,0 nếu có trẻ sơ sinh, người nằm liệt hoặc thai phụ; 0,8 nếu có người già, người khuyết tật hoặc bệnh nền; 0,7 nếu có trẻ em; còn lại 0 |
| W | thời gian chờ | min(số phút từ tin đầu tiên / 360, 1), làm tròn ba chữ số |
| R | nguy cơ xấu đi | theo xu hướng nước: đang lên 1,0; đứng 0,4; đang rút 0,1; không rõ 0,5 (GĐ1: thay bằng điểm nguy cơ xã của F22) |
| N | số người | không rõ: 0,3; có số n: min(ln(1+n) / ln(51), 1) |
| I | mức cô lập | mắc kẹt: 1,0; nước đang lên: 0,6; còn lại 0,2 |

Không tiêu chí nào đọc văn bản tự do, dấu, văn phong, kênh hay loại người báo (FR-003).

## 3. Tính khả thi A (tách khỏi U)

A = min(a_vị_trí + 0,3 × [có ít nhất một khóa liên lạc], 1), với a_vị_trí: tọa độ 0,7; số nhà 0,6; thôn, tổ 0,45; xã 0,3;
không rõ 0. A không vào U, không vào thứ tự hàng đợi (`sort_key`), chỉ hiển thị và kích hoạt hỏi lại (sự vụ thiếu vị trí
vào `NEED_INFO`, gửi mẫu hỏi vị trí; vị trí cấp xã hay thôn thì lý do nhắc gọi lại để chốt nhà).

## 4. Luật

### 4.1 Tám luật tính mạng (sàn P1)

Mỗi luật là hàm thuần trên sự vụ nhìn qua các tin chưa báo an toàn. "Đang ở trong nước" = tin nói có nước dâng hoặc mắc
kẹt và nước chưa rút (mắc kẹt thì luôn tính), hoặc sự vụ có bằng chứng vùng ngập và nước chưa rút.

| Mã | Điều kiện |
|---|---|
| `R_TINH_MANG_MAC_KET_NUOC_LEN` | Mắc kẹt và nước dâng, xu hướng không phải đang rút |
| `R_TINH_MANG_TRE_SO_SINH_NUOC` | Có trẻ sơ sinh và đang ở trong nước |
| `R_TINH_MANG_KHONG_TU_DI_CHUYEN` | Có người nằm liệt hoặc khuyết tật và đang ở trong nước |
| `R_TINH_MANG_CAP_CUU_Y_TE` | Có nguy hiểm cấp cứu y tế |
| `R_TINH_MANG_SAT_LO` | Sạt lở và (mắc kẹt hoặc có số người) |
| `R_TINH_MANG_NGUOI_GIA_NUOC_LEN` | Có người già, nước dâng, xu hướng đang lên |
| `R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP` | Người báo mất liên lạc, đang ở trong nước, có người khó tự sơ tán |
| `R_TINH_MANG_NOI_THANG` | Tin nói thẳng có người đang nguy hiểm tính mạng, sắp chết, không sống nổi, kể cả khi không nói vì sao (`life_threat_stated`, `extraction/life_threat.py`) |

### 4.2 Mã phụ (chỉ để giải thích)

| Mã | Khi nào |
|---|---|
| `R_BAO_DA_AN_TOAN` | Có tin báo đã an toàn |
| `R_NGUY_HIEM_CHUA_RO` | Tin có nhắc nguy hiểm tính mạng hay cái chết nhưng chưa rõ có thật hay đang xảy ra không, hoặc kể ghe chìm, vật nặng đổ, nước cuốn có người ở đó theo cách nói luật chưa biết (từ `rules-2026.12.25.1`) (`life_threat_unclear`): `CHO_NGUOI_DUYET`, không bao giờ tự thành P3. Tên không mang tiền tố `R_TINH_MANG` vì tiền tố đó là căn cứ của P1 |
| `R_NGUOI_DOC_THU_HAI` | **(F07 T053, mặc định tắt, bật ở Chung kết)** Quy tắc xếp P3 nhưng người đọc thứ hai (`extraction/second_reader.py`) nghi có người đang nguy (`second_reader_alarm`): `CHO_NGUOI_DUYET`. Chỉ xét sau khi mọi nhánh khác đã ra P3; `model_version` có thêm hậu tố `+d2` |
| `R_AN_TOAN_CON_THIEU` | Mọi tin đều báo đã an toàn, nhưng còn người cần thuốc hay y tế, hoặc có người khó tự sơ tán còn thiếu đồ dùng: P2 thay vì P3 |
| `R_DIEM_TRANH_TRU` | Người trong mọi tin còn hiệu lực đang ở điểm tránh trú, nước chưa vào hoặc còn tầng trên (`at_shelter`, `extraction/situation.py`): P3 để lo tiếp tế, P2 nếu có sàn P2 (cần thuốc hay y tế, nước tới gần). Không áp các luật "người yếu trong vùng nước" |
| `R_THONG_BAO_CHUNG` | Thông báo chung, báo đường, cảnh báo, không nêu người hay nhà nào đang cần giúp (`general_notice`): P3. Không áp các luật "người yếu trong vùng nước" |
| `R_KE_CHUYEN_DA_XONG` | Từ nguy hiểm chỉ nằm trong câu kể chuyện đã xong, tin cũ, tin đồn hoặc diễn tập (`told_as_over`, `extraction/closed.py`): không mở P1; chỉ để người trực thấy vì sao, không tự đổi mức |
| `R_CAN_THUOC_Y_TE` | Có người ốm, cần thuốc hoặc cần y tế, chưa thành cấp cứu (`needs_care`, `extraction/needs.py`): ít nhất P2 |
| `R_CAN_DUA_DI` | Người khó tự đi cần được đưa đi hoặc ở một mình giữa vùng nước, hoặc nhà tự nói chỗ đang ở không còn an toàn (`needs_moving`): ít nhất P2 |
| `R_BI_CAT_DUONG_RA` | Có người ở đó và nước hay sạt lở đã cắt đường ra (`cut_off`); khi nước đang rút thì chỉ tính nếu có người dễ tổn thương hoặc thiếu ăn uống: ít nhất P2 |
| `R_TRU_TREN_GAC` | Còn người trú trên gác, lầu trong nhà ngập, nước không đang rút, không có luật tính mạng: ít nhất P2 |
| `R_DAU_HIEU_SAT_LO` | Tin kể vết nứt, đồi núi kêu, nước suối đục bất thường, đất đá lăn xuống phía trên chỗ có người ở, chưa ai bị vùi: ít nhất P2 (`extraction/landslide_signs.py`) |
| `R_MAT_LIEN_LAC_CHO_NGAP` | Không liên lạc được với người ở vùng ngập, nước không đang rút, không có luật tính mạng: ít nhất P2 |
| `R_TIN_LAN_TRUYEN` | Mọi tin còn hiệu lực đều là tin chia sẻ lại |
| `R_THIEU_VI_TRI` | Không rõ vị trí |
| `R_CHI_NHU_YEU_PHAM` | Chỉ thiếu nhu yếu phẩm |
| `R_VUNG_NGAP_GAN_DUNG` | **(`mcda-v10`, F10 T035)** Luật tính mạng chỉ đứng được nhờ ảnh vệ tinh thấy nước trong vòng sai số của một vị trí gần đúng (tâm xã, tâm thôn). Cùng vai với `R_VUNG_NGAP_MINH_HOA`: không tự là căn cứ của P1, chỉ nói căn cứ yếu, cần gọi lại xác minh |
| `R_U_VUOT_NGUONG` | **(GĐ0, mới)** U ≥ θ1 mà không có luật tính mạng |
| `R_CHI_DO_MO_HINH` | **(GĐ1, F07 T044)** Luật tính mạng chỉ đứng được nhờ giá trị mô hình đọc ra mà tin không có căn cứ. **(`mcda-v8`, `mcda-v9`, F18 T062)** Hoặc không có luật tính mạng nào mà còn bất kỳ giá trị chỉ do mô hình nói ra không có căn cứ (số người, nhóm dễ tổn thương, mối nguy, nước đang lên, mất liên lạc) nằm trên sự vụ |
| `R_CONFORMAL_NHIEU_MUC` | **(GĐ1, mới)** Tập dự đoán có từ hai mức trở lên |

## 5. Thứ tự nhánh quyết định

```text
hits = luật tính mạng kích hoạt trên các tin chưa báo an toàn
       (tin điểm tránh trú và thông báo chung: bỏ bốn luật "người yếu trong vùng nước")
1. hits và mọi tin còn hiệu lực là tin chia sẻ lại      → CHO_NGUOI_DUYET, abstained
2. hits                                                 → P1
2b. hits chỉ có khi tính cả giá trị chỉ do mô hình,
    không có căn cứ trong tin (F07 T044)                → CHO_NGUOI_DUYET, abstained, R_CHI_DO_MO_HINH
2b'. không có hits, còn giá trị chỉ do mô hình nói ra không có căn cứ
    (số người, nhóm yếu, mối nguy, nước đang lên, mất liên lạc;
    F18 T062, `mcda-v8`/`mcda-v9`; xét sau 2c, 4, 4b)   → CHO_NGUOI_DUYET, abstained, R_CHI_DO_MO_HINH
2c. có nhắc nguy hiểm tính mạng mà chưa rõ có thật       → CHO_NGUOI_DUYET, abstained, R_NGUY_HIEM_CHUA_RO
3. mọi tin đều báo đã an toàn, đã xong, đã rút lời nhờ  → P3 (P2 nếu còn cần thuốc, y tế: R_AN_TOAN_CON_THIEU)
4. mâu thuẫn, hoặc độ tin cậy trích xuất < ngưỡng (0,5),
   hoặc C < 0,25                                        → CHO_NGUOI_DUYET, abstained
4b. kêu cứu mà không đọc ra nguy hiểm                   → CHO_NGUOI_DUYET, R_KEU_CUU
4c. mọi tin đều là tin điểm tránh trú, hoặc đều là
    thông báo chung                                     → P2 nếu có sàn P2, không thì P3;
                                                          R_DIEM_TRANH_TRU, R_THONG_BAO_CHUNG
5. U ≥ θ1                     (GĐ0, mới)                → CHO_NGUOI_DUYET, abstained, R_U_VUOT_NGUONG, "xem xét P1"
5a. sàn P2 (bảng P2_FLOORS), mọi mã kích hoạt đều ghi:
    có người ốm, cần thuốc hay y tế                     → P2, R_CAN_THUOC_Y_TE;
    người khó tự đi cần được đưa đi                     → P2, R_CAN_DUA_DI;
    bị nước, sạt lở cắt đường ra                        → P2, R_BI_CAT_DUONG_RA;
    còn người trú trên gác, lầu, nước không đang rút    → P2, R_TRU_TREN_GAC;
    dấu hiệu sắp sạt lở trên chỗ có người ở             → P2, R_DAU_HIEU_SAT_LO;
    mất liên lạc với người ở vùng ngập, nước chưa rút   → P2, R_MAT_LIEN_LAC_CHO_NGAP
5b. tập dự đoán ≥ 2 mức       (GĐ1, mới)                → CHO_NGUOI_DUYET, abstained, R_CONFORMAL_NHIEU_MUC
6. chỉ nhu yếu phẩm, không nhóm dễ tổn thương          → P3
7. U ≥ θ2                                               → P2, ngược lại P3
8. kết quả là P3 và người đọc thứ hai nghi có người
   đang nguy (F07 T053, mặc định tắt)                   → CHO_NGUOI_DUYET, abstained, R_NGUOI_DOC_THU_HAI
```

Lý do theo mẫu: dòng mức kèm các luật đã kích hoạt; dòng "U=…/100 (từng tiêu chí). C=…"; dòng từ chối nếu có; dòng tin
"đã an toàn" nếu có; dòng cấp vị trí. **(GĐ0, mới)** P1 có C < 0,25 thêm câu "Độ tin cậy thấp: giữ P1, xác minh song song
(gọi lại, hỏi tổ trưởng), không chờ xác minh xong mới đề xuất đội."

## 6. Tham số cấu hình

| Tham số | Biến môi trường | Mặc định | Ràng buộc |
|---|---|---|---|
| `abstain_below_extraction_confidence` | `CUUNAN_ABSTAIN_BELOW_EXTRACTION_CONFIDENCE` | 0,5 | 0–1 (đã có) |
| `second_reader` | `CUUNAN_SECOND_READER` | `false` | bật thì tin P3 bị nghi sang người trực (F07 T053); cấu hình Chung kết đặt `true` |
| `triage_theta1` **(GĐ0, mới)** | `CUUNAN_TRIAGE_THETA1` | 65 | θ2 < θ1 ≤ 100 |
| `triage_theta2` **(GĐ0, mới)** | `CUUNAN_TRIAGE_THETA2` | 40 | 0 ≤ θ2 < θ1 |

Giá trị là minh họa, hiệu chuẩn ở GĐ1 (research.md R-01, R-09, R-10).

## 7. Bản ghi nhật ký `TRIAGE`

`DecisionLogEntry` với `actor_kind = system`, `actor_id = "triage"`, `action = "TRIAGE"`, `model_version` = phiên bản mô
hình chấm. Dữ liệu kèm hiện có: `category`, `urgency`, `credibility`, `credibility_parts`, `rule_hits`, `abstained`,
`decided_by`. **(GĐ0, mới)**: `theta1`, `theta2`. Phần của F01 thêm `kept_p1_floor` và `proposed` khi giữ sàn P1. Không có
dữ liệu cá nhân thô trong dữ liệu kèm.

## 8. Hợp đồng mới ở GĐ1

### 8.1 `TriageRationale` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `incident_id` | chuỗi | khớp quyết định |
| `text_vi` | chuỗi | 1–800 ký tự, tiếng Việt, không có dáng số điện thoại |
| `cited_evidence_ids` | danh sách chuỗi | ≥ 1 phần tử, mọi phần tử thuộc bằng chứng của sự vụ |
| `source` | `ResultSource` | `live`, `cached` hoặc `rules` |
| `model_version` | chuỗi | tên mô hình hoặc `template` |

Validator sai → dùng lý do theo mẫu (`source = rules`), ghi bản ghi `RATIONALE_FALLBACK` (mã lỗi, không có văn bản mô hình).
`category`, U, `rule_hits`, `abstained` của `TriageDecision` không bao giờ đọc từ hợp đồng này.

### 8.2 `ConformalThresholds` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `version` | chuỗi | đổi khi hiệu chuẩn lại |
| `calibration_set` | chuỗi | tên tập và danh sách sự vụ (băm) |
| `alpha` | số thực | mức sai cho phép, mặc định 0,05 [Mục tiêu] |
| `qhat` | từ điển mức → số thực | ngưỡng điểm không phù hợp theo mức |
| `created_at` | thời điểm | có múi giờ |

Ràng buộc: tập hiệu chuẩn và tập kiểm thử không chung sự vụ.

## 9. Chuyển trạng thái

| Từ | Sang | Tác nhân | Điều kiện |
|---|---|---|---|
| `UNCONFIRMED`, `CONFIRMED` | `TRIAGED` | hệ thống | sau mỗi lần chấm |
| `TRIAGED` | `REVIEW` | hệ thống | `abstained = true` |
| `REVIEW` | `TRIAGED`, `REJECTED` | người (F13) | quyết định ở hàng chờ duyệt |

Mọi chuyển đi qua `transition()` (`center.py:198-200`). `NEED_INFO` giữ nguyên khi chấm. Lần xếp lại không đổi trạng thái
khi giữ sàn P1 (F01).
