# Góp ý đề án sản phẩm và nghiên cứu kiểm chứng (Issue #3)

- **Người thực hiện:** Luân (`@luan0217091310-gif`)
- **Ngày lập:** 10/12/2026
- **Phạm vi thực hiện theo Issue #3:**
  - **Phần 1:** Review [`docs/DE-AN-SAN-PHAM.md`](../DE-AN-SAN-PHAM.md) và [`reports/Nâng cấp Aegis cho SSIIC 2026.md`](../../reports/N%C3%A2ng%20c%E1%BA%A5p%20Aegis%20cho%20SSIIC%202026.md) (PR #1) theo 3 câu hỏi trọng tâm.
  - **Phần 2.1:** Kiểm chứng toàn bộ **20 mục** trong mục 14.2 của báo cáo nghiên cứu, ưu tiên các số liệu dự kiến đưa lên slide.
  - **Phần 2.2:** Kiểm tra pháp lý: `[Tên dự án]` có thuộc **Danh mục hệ thống AI rủi ro cao** theo **QĐ 33/2026/QĐ-TTg** và **NĐ 142/2026/NĐ-CP** không.

> *Lưu ý:* Nội dung pháp lý trong tài liệu này là kết quả tra cứu văn bản và nguồn công khai phục vụ cuộc thi, không phải tư vấn pháp lý chính thức. Các mục chưa đo thực tế vẫn giữ nhãn `[Mục tiêu]` hoặc `[Giả định]`.

---

## Phần 1. Review bản mô tả idea (PR #1)

*(Các điểm chính bên dưới cũng được gắn góp ý trực tiếp vào từng dòng trên PR #1).*

### 1.1 Giám khảo sẽ hỏi vặn chỗ nào?

1. **Che dữ liệu cá nhân (PII) trước khi gọi API LLM nước ngoài — làm thế nào với văn bản tự do?**
   - *Vị trí:* `DE-AN-SAN-PHAM.md` mục 5.5, 7.4 (dòng 1116), 9.1; `reports` mục 5.9, 9.3.
   - *Vấn đề:* Đề án cam kết *"0 bản ghi dữ liệu cá nhân thô gửi tới API nước ngoài"*. Với tin cầu cứu tự do kiểu `"me toi Nguyen Thi Lan o so 15 hem 3 xa Hoa Xuan bi tai bien, goi 0900000123"`, biểu thức chính quy (regex) chỉ che được số điện thoại — **không che chắc chắn được tên người viết không dấu, số nhà/địa chỉ cụ thể và tình trạng bệnh lý** (tình trạng sức khỏe và dữ liệu vị trí là **dữ liệu cá nhân nhạy cảm** theo NĐ 356/2025/NĐ-CP). Nếu gọi LLM đám mây nước ngoài ở bước L0 để trích xuất, dữ liệu nhạy cảm đã đi ra nước ngoài *trước khi* được trích xuất.
   - *Đề xuất sửa:* Nêu rõ hai phương án thành thật cho vận hành thật: (a) chạy trích xuất L0 bằng **mô hình cục bộ/đám mây đặt tại Việt Nam** (vLLM / Ollama / GPU trong nước) để không phát sinh chuyển dữ liệu ra nước ngoài; hoặc (b) nếu dùng API nước ngoài ở bước trích xuất thì chỉ dùng cho **dữ liệu tổng hợp** trong demo/eval, còn khi chạy dữ liệu thật phải lập hồ sơ đánh giá tác động chuyển dữ liệu xuyên biên giới theo Điều 22 Luật 91/2025/QH15.

2. **Mâu thuẫn trực tiếp giữa Đề án và Báo cáo nghiên cứu về Hội Chữ thập đỏ**
   - *Vị trí:* `reports` mục 9.4 (dòng 969) viết rõ: **"Không viện dẫn Hội Chữ thập đỏ. Không tìm thấy nguồn nào về hệ thống thông tin hay vai trò điều phối yêu cầu cứu nạn của Hội Chữ thập đỏ, nên hồ sơ không nêu đơn vị này như khách hàng hay nhà tài trợ đã xác định."** Trong khi đó `DE-AN-SAN-PHAM.md` lại đưa Hội Chữ thập đỏ vào mục 0 (dòng 98), bảng 2.5 (dòng 230), mục 10.4 (dòng 1338) và 12.2 (dòng 1442) kèm nguồn mới `baoquocte.vn` [46].
   - *Đề xuất sửa:* Thống nhất một lập trường giữa hai tài liệu (nếu giữ Hội Chữ thập đỏ nhờ nguồn hội nghị 24/4/2026 về chuyển đổi số và đội ứng phó 24/7 thì cập nhật lại dòng 969 của báo cáo, ghi rõ vai trò là *đối tác thử nghiệm cứu trợ/ứng phó tiềm năng [Giả định]*, chưa liên hệ).

3. **Modem SMS cục bộ trên nút biên cấp xã khi sập trạm BTS**
   - *Vị trí:* `DE-AN-SAN-PHAM.md` mục 4.4 (dòng 594, 614, 627).
   - *Vấn đề:* Đề án vẽ luồng `Người dân --(SMS khi đám mây không tới được)--> Modem SMS cục bộ` ở chế độ OFFLINE. Giám khảo mảng viễn thông sẽ hỏi ngay: *"Mất điện, sập trạm BTS di động (báo cáo tự dẫn 552 trạm BTS gián đoạn) thì modem SMS cắm SIM đặt tại UBND xã cũng mất sóng, nhận SMS bằng cách nào?"*
   - *Đề xuất sửa:* Tách rõ hai tình huống mất kết nối:
     - **Mất cáp quang / mạng truyền số liệu chuyên dùng nhưng còn sóng 4G/VoLTE:** modem SMS cục bộ và router 4G tại nút biên vẫn hoạt động.
     - **Sập cả trạm BTS khu vực:** SMS không qua được; chỉ còn đường vệ tinh (Starlink) tại nút biên, nhập tay từ cán bộ/tổ trưởng và tuần tra theo hàng rà soát (vấn đề #6).

4. **Schema `TriageDecision` chặn con người tự nâng sự vụ lên P1 khi quy tắc không kích hoạt**
   - *Vị trí:* `reports` mục 5.4 (dòng 377–385); `DE-AN-SAN-PHAM.md` mục 5.3 (dòng 922–926).
   - *Vấn đề:* Validator `p1_requires_life_rule` bắt buộc mọi ca `category == "P1"` phải có ít nhất một mã luật bắt đầu bằng `R_TINH_MANG_*`. Nhưng mục 5.3 lại có nhánh *"U ≥ θ1 mà không luật tính mạng nào kích hoạt → CHO_NGUOI_DUYET, gợi ý 'xem xét P1'"*. Nếu cán bộ trực đồng ý nâng ca đó lên P1 (hoặc gặp tình huống đặc thù ngoài danh sách luật cứng), validator này sẽ chặn!
   - *Đề xuất sửa:* Cho phép một mã nguồn duyệt rõ ràng như `R_TINH_MANG_CHI_HUY_NANG_MUC` (kèm bắt buộc `approver_id` và lý do) khi con người chủ động nâng lên P1; còn hệ thống/AI vẫn bị khóa chặt bởi `R_TINH_MANG_*`.

5. **Lỗ hổng đóng sự vụ ở cạnh `STALE --> RESOLVED` và lệch máy trạng thái giữa hai tài liệu**
   - *Vị trí:* `reports` mục 5.5 (13 trạng thái, thiếu `BLOCKED`, `ESCALATED`, `REJECTED`) so với `DE-AN-SAN-PHAM.md` mục 4.6 (16 trạng thái, dòng 757–802).
   - *Vấn đề:*
     - Cạnh `STALE --> RESOLVED: người dân báo an toàn` (dòng 798): nếu một người thân ở xa hiểu nhầm hoặc kẻ xấu nhắn "an toàn rồi" thì có đóng oan một ca P1 chưa? Nên quy định: với sự vụ P1, chỉ chuyển `RESOLVED` khi có xác nhận từ đúng mã phiếu của nạn nhân, hoặc gọi lại thành công, hoặc đội cứu hộ/tổ trưởng xác nhận.
     - Cạnh `ESCALATED --> ASSIGNED` (dòng 795) không cho quay lại `TRIAGED`/`PROPOSED` nếu đội của xã rảnh trước khi tỉnh điều quân (khớp lỗi thực tế số 2 đã ghi nhận ở #13).
     - `REJECTED` vừa đi về trạng thái kết thúc `[*]` (dòng 801) vừa có cạnh mở lại `REJECTED --> TRIAGED` (dòng 799) — cần ghi chú rõ trong sơ đồ là "đóng mềm, mở lại được nếu có bằng chứng mới".

6. **Không được hưởng ân hạn 5 năm của Luật BVDLCN 91/2025/QH15**
   - *Vị trí:* `reports` mục 9.6 (dòng 1010).
   - *Vấn đề:* Nếu giám khảo doanh nghiệp/pháp lý hỏi *"Nhóm sinh viên/startup có được miễn DPIA trong 5 năm đầu không?"* — câu trả lời sau khi kiểm tra nguyên văn là **KHÔNG**. Khoản 2 Điều 38 Luật 91/2025/QH15 loại trừ thẳng doanh nghiệp nhỏ/khởi nghiệp trực tiếp xử lý **dữ liệu cá nhân nhạy cảm** (vị trí GPS, sức khỏe). Cần sửa ngay ghi chú trong báo cáo để trả lời dứt khoát.

7. **Vấn đề "người không lên tiếng" ngoài danh sách hộ (mở rộng góp ý của #6)**
   - *Vị trí:* `DE-AN-SAN-PHAM.md` mục 2.2 (F5), mục 3.3 (M1/M3).
   - *Vấn đề:* Ngay cả khi bổ sung sổ trạng thái hộ (#6), du khách, người lao động tạm trú/công nhân nhà trọ hoặc người đi đường mắc kẹt sẽ không nằm trong danh sách hộ di dời của xã. Nên chuẩn bị sẵn câu trả lời: kết hợp **hai tầng của F38** (tầng vùng đông mái nhà nhưng im lặng + tầng sổ hộ) cùng danh sách cơ sở lưu trú/nhà trọ do Công an xã quản lý.

8. **Rủi ro chính trị/chủ quyền trên bản đồ nền OSM**
   - *Vị trí:* `DE-AN-SAN-PHAM.md` mục 4.8 (dòng 850); `reports` mục 7.4 (dòng 728).
   - *Vấn đề:* Dùng PMTiles cắt từ OpenStreetMap mà không khóa khung nhìn (`maxBounds`, `minZoom`) có thể hiển thị sai tên/biên giới quần đảo Hoàng Sa, Trường Sa — lỗi tối kỵ khi trình chiếu tại cuộc thi đại học Việt Nam. Cần đưa việc khóa khung nhìn vào tỉnh/xã demo (và ghi rõ nguyên tắc này trong đề án). *(Đã trùng khớp với ghi nhận ở #13 mục 9).*

---

### 1.2 Chỗ nào chưa thuyết phục hoặc thiếu số liệu?

1. **Phép tính chi phí cấu hình lai B và dòng "có cache" không khớp giả định ngay phía trên**
   - *Vị trí:* `reports` mục 9.1 (dòng 868–890); `DE-AN-SAN-PHAM.md` mục 10.3 (dòng 1303–1309).
   - *Chi tiết lỗi tính toán:*
     - Phía trên bảng nêu rõ mỗi yêu cầu tốn **7.500 token vào** và **900 token ra**. Khi chuyển 15% yêu cầu (150 yêu cầu/1.000) lên mô hình lớn đơn giá `4/20 USD/1M token`, chi phí phần mô hình lớn đúng ra là:
       `0,15 × (7,5 × 4 + 0,9 × 20) = 0,15 × (30 + 18) = 7,20 USD` (gồm `4,50` vào + `2,70` ra).
     - Nhưng bảng dòng 888 lại ghi `(2,70 + 1,20) = 3,90 USD`, tức ngầm giả định mô hình lớn chỉ dùng ~4.500 token vào và 400 token ra (chỉ chạy lại 1–2 bước chứ không chạy lại cả 4 bước), mà **không hề giải thích trong phần giả định**. Nếu tính đủ theo giả định đã công bố, cấu hình B là `1,20 + 7,20 + 1,10 = 9,50 USD/1.000 yêu cầu` (**≈ 247 đ/yêu cầu**). Hoặc nếu mô hình lớn chỉ chạy lại bước trích xuất/phân xử (4.500 vào, 400 ra), phải ghi tường minh điều đó ngay trên bảng!
     - Tương tự, dòng 885 (cấu hình A có cache): 4,5M token cache × 10% đơn giá 4 USD = **1,80 USD** (bảng đang ghi `0,90`, tức chỉ 5%), và chưa tính phí ghi cache (1,25× trên Claude).
   - *Khuyến nghị:* Ghi rõ giả định token cho 15% ca khó, hoặc cập nhật khoảng giá thành **6–10 USD / 1.000 yêu cầu (160–260 đ/yêu cầu)** — vẫn rẻ hơn hẳn một tin SMS!

2. **Đơn giá SMS Brandname đang lấy theo khung thương mại thay vì khung Hành chính công, và tỷ lệ 20% SMS thiếu phân tích độ nhạy**
   - *Vị trí:* `reports` mục 9.1 (dòng 895); `DE-AN-SAN-PHAM.md` mục 10.3 (dòng 1314).
   - *Chi tiết:* Biểu giá công bố của VNPT/Viettel cho **SMS Brandname nhóm Hành chính công** là khoảng **500 đ/tin** (chưa VAT; cộng phí duy trì tên định danh ~50.000 đ/tháng/nhà mạng), thấp hơn mức 650–900 đ/tin của nhóm thương mại/ngân hàng. Ngược lại, giả định chỉ 20% người dân cần SMS là lạc quan trong bối cảnh lũ cắt mạng dữ liệu; nên bổ sung cột độ nhạy ở mức **50% SMS** để bảng tài chính vững hơn.

3. **Thiếu chữ "đã hiệu chỉnh" khi trích −14 điểm phần trăm thiên lệch tự động hóa**
   - *Vị trí:* `reports` mục 4.1 (dòng 183); `DE-AN-SAN-PHAM.md` mục 1.2 (dòng 125).
   - *Chi tiết:* Văn bản viết *"giảm 14 điểm phần trăm (73,3% so với 84,9%)"*, nhưng `84,9 − 73,3 = 11,6`. Tra cứu bản gốc (Qazi và cs., *medRxiv* 2025 / *NEJM AI*) cho thấy **−14,0 điểm phần trăm** là *chênh lệch trung bình đã hiệu chỉnh (adjusted mean difference, P < 0,0001)*. Cần thêm cụm *"chênh lệch đã hiệu chỉnh"* để tránh bị bắt lỗi cộng trừ.

4. **Bỏ lỡ số liệu cực đắt về kỹ năng số người cao tuổi từ cùng nguồn Cục Thống kê 2025**
   - *Vị trí:* `DE-AN-SAN-PHAM.md` mục 7.4 (dòng 1120); `reports` mục 12 câu 13 (dòng 1264).
   - *Chi tiết:* Khảo sát mức sống dân cư 2025 của Cục Thống kê cho thấy 68,6% người ≥60 tuổi dùng Internet, nhưng **chỉ khoảng 19,4% có kỹ năng CNTT**. Bổ sung con số 19,4% này giúp giải thích thuyết phục hơn nhiều vì sao không được bắt người dân cài ứng dụng mới và phải giữ SMS/thoại/báo hộ.

5. **Mâu thuẫn độ dài Báo cáo ngắn Vòng Loại**
   - *Vị trí:* `reports` mục 10.1 (dòng 1085) gợi ý **6–8 trang**, trong khi gợi ý chuẩn bị của nhóm và Issue #13 ghi **2–4 trang** (và đề xuất của Hiếu ở #1 ghi 4 trang). Cần chốt một con số thống nhất.

6. **Chưa thống nhất tên nhà cung cấp LLM giữa tài liệu và đề xuất triển khai thực tế**
   - *Vị trí:* `DE-AN-SAN-PHAM.md` mục 4.8 ghi Gemini 2.5 Flash-Lite / Claude Haiku 5.5; `reports` mục 7.6 nêu thêm Gemini 3.8/3.6 Flash, Gemini 4 Argon/Carbon; trong khi ở #2 nhóm đang bàn thêm provider tương thích OpenAI (DeepRelay `deepseek-v4.1-flash`). Cần giữ đúng nguyên tắc POL-003 (chỉ dùng cho dữ liệu tổng hợp) và ghim một cấu hình thống nhất trong báo cáo nộp.

---

### 1.3 Chỗ nào làm không kịp?

Tính đến sáng **10/12/2026**, chỉ còn **~34 giờ** trước mốc đóng băng mã (**16:00 ngày 11/12/2026**). So với danh sách 12 hạng mục GĐ0 ở `reports` mục 10.1 và `DE-AN-SAN-PHAM.md` mục 11.1, các điểm sau có rủi ro trễ cao nhất:

1. **Chạy trực tiếp `gemma4:e4b` trên CPU khi thuyết trình Vòng Loại (5 phút)**
   - Tải mô hình nặng 6,6–9,5 GB, tốc độ suy luận trên CPU laptop khoảng 20–40 giây/tin, và chất lượng tiếng Việt chưa được kiểm thử. Trong phần demo chỉ dài 2–3 phút, chờ một tin chạy 30–40 giây sẽ phá vỡ nhịp thuyết trình.
   - *Đề xuất:* Áp dụng sẵn cắt giảm #4 của mục 10.1: demo OFFLINE bằng **bộ quy tắc (`rules`) + kết quả lưu sẵn (`cached`)** hiển thị rõ nhãn; chỉ quay video/chạy `gemma4:e4b` nếu đã thử thành công trước tối 10/12.

2. **Kênh sống Zalo Bot / Telegram qua điểm phát 4G**
   - Hiện nhánh `feat/khung-du-an` chưa có bot và còn vướng thông tin tài khoản/API Zalo (câu hỏi ở #2).
   - *Đề xuất:* Dùng **form web công dân sẵn có** để giám khảo gõ trực tiếp tin không dấu (hoặc quét mã QR qua mạng cục bộ/4G); chỉ nối Zalo/Telegram nếu xong trước trưa 11/12.

3. **Lớp ngập Copernicus EMSR848 thật + nền bản đồ PMTiles + sửa 3 lỗi an toàn**
   - Hiện `feat/khung-du-an` chưa tải file PMTiles (bản đồ đang là lưới trơn), còn 3 lỗi an toàn cứng (#13 mục 5: `_retriage` tự hạ P1, kẹt `ESCALATED`, 2 ca P2 chiếm chỗ 1 ca P1), và 10 vùng ngập hiện là đa giác tổng hợp (làm 44/59 ca S1 tự xác nhận).
   - *Đề xuất ưu tiên trước 16:00 ngày 11/12:* (1) sửa 3 lỗi an toàn, (2) tải PMTiles + khóa `maxBounds` Đắk Lắk + gom cụm + chặn tọa độ ngoài địa bàn + sửa nhãn ma trận, (3) hoàn thiện báo cáo ngắn, slide và video dự phòng 3 phút. Lớp ngập EMSR848 thật có thể để sang GĐ1 (như #13 mục 6.3 đã đề xuất) nhưng trên GĐ0 phải tắt/điều chỉnh việc đa giác tổng hợp tự sinh bằng chứng `vung_ngap` cho mọi ca.

4. **Hồ sơ nộp Vòng Loại đang trống trong repo**
   - Chưa có báo cáo ngắn, slide, video dự phòng 3 phút, và chưa chốt tên sản phẩm thay `[Tên dự án]` (kèm email xin BTC cập nhật tên đề tài / xác nhận tính nguyên gốc). Đây là điểm nghẽn có rủi ro cao nhất vì **hạn chốt tên + báo cáo là ngày mai 11/12**.

5. **Phạm vi GĐ1 (4 tuần tới 08/01/2027) đang bị phình thêm so với báo cáo gốc**
   - Ngoài danh sách rất dày ở mục 10.2 (300–1.000 tin 2 người gán nhãn + kappa, ghi âm 3 miền, PhoWhisper, VLM ảnh, Valhalla `exclude_polygons`, conformal, baseline người, 2–3 phỏng vấn, DPIA/hồ sơ AI), nhóm vừa bàn thêm sổ hộ (#6), nút GPS, sa bàn 3D (F40) và voicebot mô phỏng.
   - *Đề xuất:* Phân tầng rõ cho 08/01: **Bắt buộc** (tập S2 đóng băng + baseline người + đếm nguồn độc lập theo gốc + Valhalla/EMSR848 + sổ hộ/nút GPS + hồ sơ pháp lý nháp); **Bổ sung nếu kịp** (sa bàn 3D F40, voicebot trực tiếp, mô-đun ảnh).

---

## Phần 2.1. Kiểm chứng 20 dữ kiện trong mục 14.2 của báo cáo

**Quy ước trạng thái:**
- ✅ **Xác nhận:** Khớp nguồn gốc/văn bản chính thức, dùng được cho slide.
- ⚠️ **Cần sửa / làm rõ:** Có điểm sai ngày/số/điều luật hoặc dễ gây hiểu nhầm, cần chỉnh trước khi lên slide.
- 🔍 **Giữ thận trọng / Cần tự đo:** Nguồn nhà cung cấp `[NCC]`, nguồn đơn lẻ, hoặc hạng mục kỹ thuật cần đội tự đo.

| # | Dữ kiện (mục 14.2) | Trạng thái | Kết quả kiểm chứng & nguồn đối chiếu | Khuyến nghị cho slide |
|---|---|---|---|---|
| 1 | **Phụ lục QĐ 33/2026/QĐ-TTg, Điều 8 khoản 2 NĐ 142/2026, mốc 1/3/2027** | ⚠️ **Cần sửa** | **Đính chính quan trọng:** (a) **NĐ 142/2026/NĐ-CP** ban hành **30/4/2026**, hiệu lực **01/5/2026** (không phải 15/8/2026); (b) **QĐ 33/2026/QĐ-TTg** ban hành **30/6/2026**, hiệu lực **15/8/2026**, gồm **46 hệ thống AI rủi ro cao thuộc 6 lĩnh vực** (Giao thông 31, Dân tộc & tôn giáo 7, Giáo dục 3, Y tế 2, Ngân hàng 2, Tố tụng 1) — **chưa có lĩnh vực ứng phó khẩn cấp/cứu nạn**; (c) **khoản 2 Điều 8 NĐ 142/2026** loại trừ khỏi rủi ro cao nếu có *giám sát thực chất của con người* hoặc chỉ là tác vụ phụ trợ dữ liệu; (d) mốc **01/3/2027** áp dụng cho hệ thống thuộc Danh mục đã hoạt động trước 15/8/2026 (nhóm Giao thông, Dân tộc–Tôn giáo, Tố tụng; nhóm Y tế–Giáo dục–Tài chính là **01/9/2027**) và hệ thống thuộc Danh mục ra mắt trong 6 tháng sau 15/8/2026. *(Chi tiết ở Phần 2.2).* Nguồn: `chinhphu.vn`, `phapluat.gov.vn`, `thuvienphapluat.vn`, `vnexpress.net`, `tuyenquang.gov.vn`. | **Lên slide với lập luận chuẩn xác hơn:** chưa nằm trong 46 hệ thống của QĐ 33/2026 và thiết kế đáp ứng điều kiện loại trừ tại khoản 2 Điều 8 NĐ 142/2026, nhưng vẫn chủ động chuẩn bị hồ sơ theo chuẩn rủi ro cao (tương đồng EU AI Act). |
| 2 | **Ngày đợt mưa 115 TP.HCM "14–22/9" (15.684 cuộc; kỷ lục 2.003 cuộc ngày 19/9)** | ✅ **Xác nhận năm 2026** | Khớp hoàn toàn với bản tin chính thức từ Cổng thông tin Sở Y tế TP.HCM (`medinet.gov.vn`) và *Tiền Phong*: giai đoạn **14–22/09/2026**, Tổng đài 115 TP.HCM nhận **15.684 cuộc gọi** (tăng gần 16%, trung bình >1.740 cuộc/ngày), xuất **1.242 lượt xe**, ngày **19/09/2026** lập kỷ lục **2.003 cuộc** (lần đầu vượt 2.000 cuộc/ngày). | **Rất nên lên slide** (móc nối mạnh với giám khảo TP.HCM); ghi rõ *"14–22/9/2026, nguồn Sở Y tế TP.HCM / Tiền Phong"*. |
| 3 | **Chế tài Luật AI "tới 2 tỷ đồng"** | ✅ **Xác nhận (cần nêu rõ tổ chức/cá nhân)** | Khung xử phạt hành chính gắn với Luật AI 134/2025/QH15 (thông qua 10/12/2025, hiệu lực 01/3/2026) có mức phạt tiền tối đa **2 tỷ đồng đối với tổ chức** (1 tỷ đồng đối với cá nhân), và có thể áp dụng mức phạt theo tỷ lệ doanh thu năm trước liền kề với vi phạm rất nghiêm trọng (`danviet.vn`, `vietcetera.com`). | Nếu nêu trên slide, ghi chính xác: *"phạt tối đa 2 tỷ đồng với tổ chức"* (không chỉ ghi chung chung "tới 2 tỷ"). |
| 4 | **Luật BVDLCN 91/2025/QH15, NĐ 356/2025, NĐ 330/2026: Điều 19, 72 giờ, ân hạn 5 năm, phạt 5% doanh thu** | ⚠️ **Cần sửa điều luật & kết luận ân hạn** | (a) Luật 91/2025/QH15 (thông qua 26/6/2025, hiệu lực 01/1/2026) và NĐ 356/2025/NĐ-CP (ban hành 31/12/2025, hiệu lực 01/1/2026): **Điều 19** quy định xử lý không cần đồng ý trong trường hợp cấp bách bảo vệ tính mạng/sức khỏe; **Điều 23** quy định thông báo vi phạm chậm nhất **72 giờ**; (b) Ân hạn 5 năm cho doanh nghiệp nhỏ/khởi nghiệp nằm ở **khoản 2 Điều 38 Luật 91/2025/QH15** (báo cáo ghi nhầm Điều 41), và **loại trừ thẳng trường hợp trực tiếp xử lý dữ liệu cá nhân nhạy cảm** hoặc số lượng lớn chủ thể dữ liệu → `[Tên dự án]` **không được miễn 5 năm**; (c) **NĐ 330/2026/NĐ-CP** (ban hành và hiệu lực 19/8/2026) quy định phạt tổ chức tới **5% tổng doanh thu** năm trước với vi phạm nghiêm trọng (như chuyển dữ liệu xuyên biên giới trái quy định). Nguồn: `chinhphu.vn`, `luatvietnam.vn`, `ey.com`, `lntpartners.com`. | **Sửa mục 9.6** (đổi Điều 41 → khoản 2 Điều 38; khẳng định không thuộc diện miễn 5 năm do xử lý dữ liệu vị trí/sức khỏe nhạy cảm). |
| 5 | **NĐ 53/2022 và NĐ 85/2016 sau Luật An ninh mạng 116/2025/QH15; hồ sơ cấp độ 3** | ✅ **Xác nhận (cập nhật trạng thái)** | Luật An ninh mạng **116/2025/QH15** thông qua 10/12/2025, hiệu lực **01/7/2026** (thay Luật An ninh mạng 2018). Tính đến thời điểm kiểm tra, cả **NĐ 53/2022/NĐ-CP** (lưu trữ dữ liệu tại Việt Nam) và **NĐ 85/2016/NĐ-CP** (bảo đảm an toàn hệ thống thông tin theo 5 cấp độ, cùng Thông tư 12/2022/TT-BTTTT) **vẫn còn hiệu lực** trong lúc chờ nghị định hướng dẫn thay thế đồng bộ. Mức "cấp độ 3" cho hệ thống dữ liệu khẩn cấp công dân giữ nguyên nhãn `[Giả định]`. Nguồn: `chinhphu.vn`, `mst.gov.vn`, `antoanthongtin.vn`. | Đưa lên slide ngắn gọn: *"Lưu trú dữ liệu tại Việt Nam (Luật 116/2025, NĐ 53/2022); thiết kế hướng tới cấp độ 3 (NĐ 85/2016) [Giả định]"*. |
| 6 | **Luật PTDS 18/2023 Điều 3 khoản 7; NQ 57 (≥3%); Luật 71/2025 sandbox; phạt tin giả 5–10 triệu** | ✅ **Xác nhận đầy đủ** | (a) **Điều 3 khoản 7 Luật 18/2023/QH15** (hiệu lực 01/7/2024) quy định nguyên văn: *"Hoạt động phòng thủ dân sự phải bảo đảm tính nhân đạo, công bằng, minh bạch, bình đẳng giới và ưu tiên đối tượng dễ bị tổn thương."* (`luatvietnam.vn`); (b) **Nghị quyết 57-NQ/TW** (22/12/2024) đặt mục tiêu đến 2030 bố trí **ít nhất 3% tổng chi ngân sách hằng năm** cho KH&CN, ĐMST và CĐS (`chinhphu.vn`); (c) **Luật Công nghiệp công nghệ số 71/2025/QH15** (hiệu lực đầu 2026) có cơ chế thử nghiệm có kiểm soát (sandbox) (`luatvietnam.vn`); (d) **Điều 101 NĐ 15/2020/NĐ-CP** phạt tổ chức 10–20 triệu đ, suy ra cá nhân **5–10 triệu đ** cho hành vi đăng tin giả trên MXH (`luatvietnam.vn`). | **Dùng trực tiếp được trên slide** (đặc biệt Điều 3 khoản 7 Luật PTDS làm căn cứ pháp lý cho trọng số nhóm dễ tổn thương). |
| 7 | **Thiệt hại thiên tai 2020–2024; chuỗi lũ miền Trung 10–12/2025 (Bạch Mã 1.739,6 mm; ≥219 người); mức nền 2006–2025** | ✅ **Xác nhận (bổ sung nguồn báo chính thống thay Wikipedia)** | (a) **2020:** 356 người chết/mất tích, >35.181 tỷ đ (*Tuổi Trẻ*); (b) **2022:** 175 người, gần 19.500 tỷ đ (*Báo Lào Cai*); (c) **2024:** 514 người chết/mất tích, khoảng **88.748 tỷ đ** (*SGGP*); riêng bão Yagi khoảng 318–329 người chết/mất tích tùy mốc chốt, ~3,3 tỷ USD; (d) **2006–2025:** trung bình **1–1,5% GDP/năm** (và trung bình 314 người/năm theo *Thời báo Tài chính*); (e) **Bạch Mã cuối 10/2025:** mưa 24h kỷ lục **1.739,6 mm** — lớn nhất lịch sử Việt Nam, đứng thứ hai thế giới (*Tuổi Trẻ*, thay nguồn Wikipedia bằng báo chính thống!). | **Lên slide với nguồn chính thống** (thay Wikipedia bằng *Tuổi Trẻ* cho mốc 1.739,6 mm Bạch Mã; luôn ghi rõ mốc thời gian thống kê cho số Yagi/2025). |
| 8 | **Bằng chứng quá tải & tin giả lũ 11/2025 (552 trạm BTS, 75/301 xã mất mạng chuyên dùng)** | ✅ **Xác nhận** | Khớp thống kê chính thức từ Cục Quản lý đê điều và PCTT trong đợt mưa lũ lịch sử miền Trung – Tây Nguyên cuối tháng 11/2025: **75/301 xã, phường** mất kết nối mạng truyền số liệu chuyên dùng cấp 2 và **552 trạm BTS** gián đoạn (tập trung tại Đắk Lắk và Khánh Hòa). Nguồn: *Tiền Phong*, *Đại biểu Nhân dân*, *Báo Pháp luật Việt Nam*. | **Rất nên lên slide** để chứng minh F5 (hạ tầng sập đúng lúc cần) và lý do phải có chế độ OFFLINE. |
| 9 | **Cảnh báo của Bộ KH&CN về bản đồ cứu hộ tự phát (cuối 2025)** | ✅ **Xác nhận** | *Báo Nông nghiệp và Môi trường* và *Tuổi Trẻ* cuối 2025 đều ghi nhận cảnh báo về rủi ro thông tin chưa kiểm chứng, sai lệch tọa độ, chậm cập nhật từ các bản đồ cứu hộ tự phát có thể làm chậm trễ hoặc gây nguy hiểm trực tiếp cho đội cứu hộ và người mắc kẹt. | **Nên lên slide** để định vị `[Tên dự án]` không phải thêm một bản đồ tự phát, mà là lớp kiểm chứng cho Ban Chỉ huy. |
| 10 | **Số liệu quốc tế (Noto 10% / 104 bài; McKee SALT 52% / START 36%; Colorado Springs $170k; Onondaga $350k; Seoul 119 720/240; SOCDA; SACHET; Houston survey; NFPA 78s)** | ✅ **Xác nhận gần như toàn bộ (1 lưu ý nhỏ về NFPA)** | (a) **Noto 2024 (NICT / Nippon.com):** ~10% (**104 bài**) xin cứu trên X trong 24h đầu là tin sai/địa chỉ không tồn tại; (b) **McKee và cs. (2020, *Prehospital Emergency Care*):** SALT đúng **52%**, START đúng **36%**; (c) **Colorado Springs (9/2026):** chatbot S.A.R.A.H. (Axon/Prepared) hợp đồng **$170.000/năm** (*The Gazette*); (d) **Onondaga County (NY):** **$350.000** cho bộ công cụ AI 911 (*Central Current*); (e) **Seoul 119:** 720 đường dây, bot xử lý đồng thời tới 240 cuộc chờ (*Korea Herald*, *Korea JoongAng Daily*); (f) **SOCDA** (NICT/NIED/Weathernews trên LINE) và **SACHET** (C-DOT Ấn Độ theo chuẩn CAP) đều đúng; (g) **Khảo sát Houston 2020** (Mihunov, Lam, Zou và cs., *Int. J. Digital Earth*, n = 195 người dùng Twitter bão Harvey) đúng; (h) **NFPA:** chuẩn NFPA 1225/1710 đặt mục tiêu ≤60–64 giây, còn 78 giây (1 phút 18 giây) là số thực đo trung bình ở nghiên cứu thực địa — càng đúng lý do báo cáo nói phải thay bằng baseline người do đội tự đo. | Dùng Noto (10% / 104 bài) và giá Mỹ ($170k–$350k) làm đối chiếu; **không** dùng số NFPA 78 giây làm baseline chính của Việt Nam. |
| 11 | **Tuyên bố nhà cung cấp `[NCC]` (Spectee, Motorola/Hexagon, gipformer, GreenNode)** | 🔍 **Giữ nhãn `[NCC]`** | Spectee Pro đã được giới thiệu tại Việt Nam qua hội thảo cùng Hội Đập lớn và WATEC (Thái Nguyên, Gia Lai đang tiếp cận/nghiên cứu, *Tiền Phong*), đồng thời chuyên gia nhận định vẫn cần hoàn thiện xử lý tiếng Việt địa phương. Các con số hiệu năng (80% / 30 giờ, >1.100 hợp đồng, ~1 phút) và gipformer/GreenNode chưa có đánh giá độc lập. | Khi nhắc trên slide, **bắt buộc ghi rõ "theo nhà cung cấp công bố"**; nhấn mạnh điểm yếu xử lý tiếng Việt địa phương của sản phẩm ngoại. |
| 12 | **Kết quả nghiên cứu gắn `[S]` (medRxiv −14pp & +7,6pp; τ-bench pass^k; Careless Whisper; Yadkori conformal; Zhang MAD; Ramani TLA+)** | ✅ **Xác nhận (cập nhật 2 chi tiết quan trọng)** | (a) **Qazi và cs. (medRxiv 2025 → đã xuất bản *NEJM AI*):** 84,9% (không lỗi) vs 73,3% (gợi ý LLM sai), **chênh lệch trung bình đã hiệu chỉnh = −14,0 điểm phần trăm** ($P < 0,0001$) — bổ sung từ *"đã hiệu chỉnh"* và bỏ chữ "tiền ấn phẩm" vì đã đăng *NEJM AI*; (b) **medRxiv 6/2026 (`26354596`):** behavioral nudges tăng **+7,6 điểm phần trăm** (giữ ghi chú tiền ấn phẩm); (c) **τ-bench (`2406.12045`, ICLR 2025):** chỉ số `pass^k` xác nhận; (d) **Careless Whisper (`2402.08021`, ACM FAccT 2024):** ~1% mẫu có ảo giác phiên âm gây hại; (e) **Yadkori (`2405.01563`):** conformal abstention xác nhận; (f) **Zhang (`2502.08788`):** *"Stop Overvaluing Multi-Agent Debate"* xác nhận MAD không vượt ổn định CoT/self-consistency nếu mô hình đồng nhất; (g) **Ramani (`2510.03469`):** kiểm chứng hình thức TLA+ xác nhận. | Rất mạnh để bảo vệ thiết kế chống thiên lệch tự động hóa và không dùng "bầy tác tử". Sửa cách trích Qazi và cs. cho rõ *"chênh lệch đã hiệu chỉnh −14,0 điểm phần trăm (NEJM AI)"*. |
| 13 | **Chuẩn và hệ sinh thái (CAP = ITU-T X.1303; OCHA ngừng HXL 31/1/2026; phê bình what3words)** | ✅ **Xác nhận đầy đủ** | (a) CAP = **ITU-T X.1303** xác nhận từ `itu.int`; (b) OCHA Centre for Humanitarian Data chính thức **ngừng hỗ trợ HXL từ 31/01/2026** (`humdata.org`); (c) Nghiên cứu của TS. Rudy Arthur (ĐH Exeter, đưa tin trên *The Register* 2023) chứng minh **what3words** tạo nhiều bộ ba từ phát âm/nhìn gần giống nhau ở gần nhau về địa lý, gây rủi ro cho cứu hộ. | Đưa lên slide kỹ thuật/Q&A để bảo vệ lựa chọn **CAP 1.2 + Plus Code** (mã mở, tránh what3words và HXL). |
| 14 | **Giá & phiên bản mô hình; SMS 650–900 đ; FPT.AI 700 đ/phút; tỷ giá & token** | ⚠️ **Xác nhận phần LLM, cần sửa giá SMS & lỗi tính toán** | (a) **Xác nhận:** Gemini 3.8/3.6 Flash tăng gấp đôi từ **01/01/2027** ($0,75/$3,75 → $1,50/$7,50); `gemini-4-argon` dừng 15/12/2026 và chuyển hướng sang Carbon (`google.com`); bộ tách từ mới của Claude (từ 4.7+) sinh nhiều hơn **~30–35% token** (`claude.com`). (b) **Cần sửa:** SMS Brandname khung **Hành chính công** của VNPT/Viettel khoảng **~500 đ/tin** (chưa VAT), không phải 650–900 đ/tin (khung thương mại/ngân hàng); và phép tính cấu hình B ở mục 9.1 bị lệch giả định token (xem mục 1.2 #1). Tỷ giá 26.000 đ/USD và số token vẫn là giả định cần thay bằng log `usage` thật trước Chung kết. | Trên slide 12/12 ghi khoảng an toàn **"khoảng 160–260 đ/yêu cầu (ước tính), thấp hơn một tin SMS hành chính công (~500 đ)"**. |
| 15 | **Thị trường & khách hàng (3.321 xã; Viettel >40 IOC; Đồng Nai ~62 tỷ; APAC $3,69→7,71 tỷ)** | ✅ **Xác nhận số đếm (giữ thận trọng báo cáo APAC)** | (a) Từ **01/7/2025**, cả nước có **3.321 đơn vị hành chính cấp xã** thuộc **34 tỉnh, thành** (giảm từ >10.035 đơn vị; `thuvienphapluat.vn`, `vnexpress.net`, `vneconomy.vn`); (b) **Viettel Solutions** đã triển khai **hơn 40 IOC** trên toàn quốc (`nhandan.vn`, `viettel.vn`); (c) Quỹ PCTT Đồng Nai ~62 tỷ đ xác nhận qua *Đại biểu Nhân dân*; (d) Số APAC 3,69→7,71 tỷ USD là nguồn thương mại, giữ đúng khuyến nghị "chỉ tham khảo". | **Ưu tiên số đếm trên slide:** *"3.321 Ban Chỉ huy PTDS cấp xã, 34 tỉnh/thành (từ 01/7/2025)"*. |
| 16 | **Viễn thông & dân số (tắt 2G; 68,6% người ≥60t dùng Internet; 14,2 triệu người ≥60t; triều 1,88 m)** | ✅ **Xác nhận (2 chi tiết làm rõ)** | (a) Việt Nam tắt sóng 2G toàn quốc từ **0h ngày 16/9/2026** (ngắt trạm đất liền từ 15/9/2026; trừ Trường Sa, Hoàng Sa, nhà giàn DK; *VietnamPlus*, *Thanh Niên*); (b) Khảo sát mức sống dân cư 2025 (`nso.gov.vn`): **68,6%** người ≥60 tuổi dùng Internet, nhưng **chỉ ~19,4% có kỹ năng CNTT**; (c) Năm 2024 Việt Nam có **14,2 triệu người ≥60 tuổi** (`nso.gov.vn`, UNFPA); (d) Đỉnh triều đầu 11/2025 tại trạm Thủ Dầu Một (sông Sài Gòn – Đồng Nai) đạt kỷ lục **1,88 m** (Phú An 1,78 m; *Tuổi Trẻ*, *Thanh Niên*). | Rất chắc để lên slide; ghi chuẩn *"tắt 2G từ 0h 16/9/2026"* và thêm *"chỉ 19,4% người ≥60t có kỹ năng CNTT"*. |
| 17 | **Kỹ thuật chưa kiểm thử (`Valhalla exclude_polygons`, `gemma4` audio trên Ollama, chất lượng tiếng Việt Gemma 4/Qwen3.5, độ phủ OSM VN)** | ⚠️ **Xác nhận 1 phần, còn lại phải tự đo** | (a) **`Valhalla exclude_polygons`:** **Xác nhận qua tài liệu chính thức** (`valhalla.github.io`) — hỗ trợ truyền mảng đa giác/GeoJSON để loại trừ cạnh đường cắt vùng ngập; (b) **`gemma4` trên Ollama:** Gemma 4 E2B/E4B có năng lực âm thanh gốc, nhưng phía Ollama/`llama.cpp` vẫn có lỗi/phụ thuộc bản build với đầu vào âm thanh trực tiếp → giữ quyết định đúng của báo cáo là **đi qua `faster-whisper`/PhoWhisper cho giọng nói**; (c) Chất lượng tiếng Việt của Gemma 4/Qwen3.5, tốc độ CPU 8–15 tok/s, độ phủ OSM vùng demo vẫn phải tự đo ở tuần 1–2 (GĐ1). | Đánh dấu đã xác minh `Valhalla exclude_polygons`; không hứa dùng trực tiếp audio của `gemma4` qua Ollama. |
| 18 | **Năm của dự án "Cứu hộ miền Trung" (VietTimes)** | ✅ **Xác nhận tháng 10/2020** | Xác nhận từ *VietTimes* và *VnExpress*: nền tảng `cuuhomientrung.info` được nhóm kỹ sư xây dựng trong đợt lũ lịch sử miền Trung **tháng 10/2020**, khớp với kho mã GitHub `Cuuhomientrung`. | Ghi chính xác *"Cứu hộ miền Trung (lũ tháng 10/2020)"*. |
| 19 | **CogniCity "được cho là đã dùng ở Việt Nam"** | 🔍 **Giữ khuyến nghị không lên slide** | Chỉ thấy nhắc thoáng qua trong bài viết nước ngoài (Rest of World 2021), không tìm thấy nguồn cơ quan hay báo chí Việt Nam xác nhận triển khai thực tế. | **Bỏ khỏi slide**, chỉ nêu CogniCity/PetaBencana gắn với Jakarta/BNPB (Indonesia). |
| 20 | **Bản tin KTTV PDF và kích hoạt Copernicus EMSR754 / EMSR844 / EMSR848** | ⚠️ **Xác nhận 3 mã, lưu ý mốc ngày EMSR848** | Cả 3 mã kích hoạt Copernicus EMS Rapid Mapping tại Việt Nam đều có thật (`copernicus.eu`): **EMSR754** (bão Yagi 9/2024 miền Bắc), **EMSR844** (lũ 10/2025 lưu vực sông Cầu, Thương — khớp S2 Thái Nguyên), **EMSR848** (*Flood in central Viet Nam*, kích hoạt **30/10/2025**, phủ nhiều AOI miền Trung, >100 bản đồ trên cổng EMS). **Lưu ý:** Khi dựng lớp ngập S1 Đông Đắk Lắk (19–21/11/2025), cần tải đúng gói vector AOI Tuy Hòa (ảnh Sentinel-1 ngày 20/11/2025 như #13 ghi nhận) từ `emergency.copernicus.eu/mapping/list-of-components/EMSR848` và ghi nguồn Copernicus. | Dùng đúng mã EMSR754 / EMSR844 / EMSR848; kiểm tra đúng AOI và ngày ảnh vệ tinh trước khi ghép vào bản đồ demo. |

---

## Phần 2.2. Nghiên cứu pháp lý: `[Tên dự án]` có thuộc Danh mục AI rủi ro cao theo QĐ 33/2026/QĐ-TTg và NĐ 142/2026/NĐ-CP không?

### 1. Khung văn bản gốc và mốc hiệu lực chính xác

| Văn bản | Ngày ban hành | Ngày hiệu lực | Nội dung cốt lõi liên quan |
|---|---|---|---|
| **Luật Trí tuệ nhân tạo 134/2025/QH15** | 10/12/2025 | **01/03/2026** | Phân loại AI theo 3 mức rủi ro (thấp, trung bình, cao); buộc gắn nhãn minh bạch khi người dùng tương tác với AI; quy định cơ quan nhà nước dùng AI không được thay thế thẩm quyền quyết định của con người; chế tài phạt hành chính tối đa 2 tỷ đ (tổ chức) / 1 tỷ đ (cá nhân) hoặc tỷ lệ doanh thu. |
| **Nghị định 142/2026/NĐ-CP** | **30/04/2026** | **01/05/2026** *(báo cáo ghi nhầm 15/8/2026)* | Quy định chi tiết thi hành Luật AI: phân loại trước khi đưa vào sử dụng, Cổng thông tin một cửa về AI, yêu cầu minh bạch/giải trình, và **khoản 2 Điều 8 về các trường hợp loại trừ khỏi danh mục rủi ro cao**. |
| **Quyết định 33/2026/QĐ-TTg** | **30/06/2026** | **15/08/2026** | Ban hành **Danh mục hệ thống AI có rủi ro cao** gồm **46 hệ thống** thuộc **6 lĩnh vực** trọng điểm, kèm lộ trình chuyển tiếp **01/03/2027** và **01/09/2027**. |

### 2. Phân tích Danh mục 46 hệ thống AI rủi ro cao (QĐ 33/2026/QĐ-TTg)

Danh mục kèm theo QĐ 33/2026/QĐ-TTg hiện phủ **6 lĩnh vực** (`chinhphu.vn`, `phapluat.gov.vn`, `vnexpress.net`, `thuvienphapluat.vn`):

1. **Giao thông vận tải (31 hệ thống):** đánh giá tự động an toàn công trình/hạ tầng giao thông trọng yếu; hệ thống điều khiển tự động quyết định hạn chế/dừng khai thác; xử lý tình huống khẩn cấp trên phương tiện tự hành cấp độ cao, cảnh báo và tránh va chạm...
2. **Dân tộc và tôn giáo (7 hệ thống):** tự động chấm điểm, phân loại, xếp hạng hồ sơ để xác định đối tượng/địa bàn hưởng chính sách, xác thực tính hợp pháp.
3. **Giáo dục (3 hệ thống):** tự học dùng nguồn không kiểm soát; tự động chấm điểm/xếp hạng người học; giám sát, phân tích hành vi người học.
4. **Y tế (2 hệ thống):** hệ thống AI tích hợp vào robot phẫu thuật hoặc thiết bị trực tiếp thực thi/can thiệp y tế lên người bệnh.
5. **Ngân hàng (2 hệ thống):** tự động thực hiện giao dịch điện tử giá trị lớn không qua phê duyệt của con người; tự quyết định cấp tín dụng.
6. **Tố tụng (1 hệ thống):** hệ thống hỗ trợ trong hoạt động tố tụng pháp lý.

**So sánh với Đạo luật AI của EU (EU AI Act):** Trong khi Phụ lục III điểm 5(d) của EU AI Act liệt kê đích danh *"hệ thống phân loại cuộc gọi khẩn cấp và ưu tiên điều động lực lượng ứng cứu khẩn cấp"* là rủi ro cao, **QĐ 33/2026/QĐ-TTg của Việt Nam hiện CHƯA có lĩnh vực "ứng phó khẩn cấp / cứu nạn thiên tai / phòng thủ dân sự"** trong danh mục 46 hệ thống.

### 3. Cơ chế loại trừ tại khoản 2 Điều 8 NĐ 142/2026/NĐ-CP

Ngay cả khi một hệ thống chạm vào tiêu chí hoặc lĩnh vực nhạy cảm, **khoản 2 Điều 8 NĐ 142/2026/NĐ-CP** quy định rõ căn cứ **loại trừ khỏi nhóm rủi ro cao** nếu đáp ứng điều kiện ngoại lệ (`luatvietnam.vn`, `savvycom.vn`, `hethongphapluat.com`, `mst.gov.vn`):

- **Có sự giám sát thực chất của con người:** người giám sát có đủ thẩm quyền, năng lực và công cụ để xem xét, can thiệp, từ chối, bác bỏ hoặc thay đổi kết quả của AI *trước khi quyết định có hiệu lực thi hành hoặc tạo tác động*.
- **Chỉ làm tác vụ phụ trợ dữ liệu:** thu thập, chuẩn hóa, phân loại đơn thuần hoặc dịch thuật, **không trực tiếp** đưa ra quyết định làm ảnh hưởng đến quyền, lợi ích hợp pháp của con người.
- **Mục đích nội bộ hoặc nghiên cứu, thử nghiệm có kiểm soát** chưa cung cấp rộng rãi ra công chúng.

### 4. Kết luận trực tiếp và cách trả lời giám khảo

1. **Ở thời điểm 12/2026, `[Tên dự án]` KHÔNG nằm đích danh trong Danh mục 46 hệ thống AI rủi ro cao của QĐ 33/2026/QĐ-TTg** (lĩnh vực cứu nạn thiên tai/PTDS chưa có trong 6 ngành ban hành đợt đầu).
2. **Thiết kế của `[Tên dự án]` cũng phù hợp với điều kiện loại trừ tại khoản 2 Điều 8 NĐ 142/2026/NĐ-CP:** AI chỉ thực hiện khâu trích xuất/chuẩn hóa phụ trợ (L0) và diễn giải; ưu tiên do luật minh bạch, phân công do solver, còn **quyết định điều động bắt buộc qua `interrupt()` có `approver_id` của chỉ huy**, kèm nút dừng tự động hóa và giao diện chống thiên lệch tự động hóa (bảo đảm *giám sát thực chất*, không chỉ bấm duyệt hình thức).
3. **Tuy nhiên, lập trường "chuẩn bị hồ sơ như thể rủi ro cao" trong đề án vẫn rất hợp lý — chỉ cần sửa cách diễn đạt cho chính xác:**
   - Danh mục QĐ 33/2026 có thể được Thủ tướng rà soát, bổ sung thêm lĩnh vực ứng phó khẩn cấp (tiệm cận EU AI Act Phụ lục III 5(d)).
   - Nếu dự án triển khai tại Ban Chỉ huy PTDS xã (cơ quan nhà nước), hệ thống **vẫn bắt buộc tuân thủ** quy định của Luật 134/2025/QH15 về việc AI không thay thế thẩm quyền quyết định của con người và gắn nhãn minh bạch tương tác AI.
   - **Chỉnh mốc 01/03/2027 trong báo cáo (mục 9.6) và đề án (mục 11.1):** Mốc `01/03/2027` trong QĐ 33/2026 áp dụng cho hệ thống *thuộc Danh mục 46 hệ thống* đã chạy trước 15/8/2026 (nhóm Giao thông, Dân tộc–Tôn giáo, Tố tụng; nhóm Y tế–Giáo dục–Tài chính là `01/09/2027`) và hệ thống *thuộc Danh mục* ra mắt trong 6 tháng sau 15/8/2026. Do đó đây là **mốc tham chiếu tự đặt để hoàn thiện hồ sơ tuân thủ trước mùa thí điểm**, không phải hạn bắt buộc pháp lý ngay lúc này cho phần mềm cứu nạn chưa nằm trong Danh mục.
4. **Ràng buộc pháp lý cấp bách nhất thực tế lại nằm ở Luật BVDLCN 91/2025/QH15 + NĐ 356/2025/NĐ-CP:** Do xử lý tọa độ GPS và tình trạng sức khỏe (**dữ liệu cá nhân nhạy cảm**), dự án **không** được hưởng ân hạn 5 năm theo khoản 2 Điều 38 Luật 91/2025/QH15; bắt buộc có DPIA (Điều 21), nhân sự/bộ phận bảo vệ dữ liệu (khoản 2 Điều 33), quy trình thông báo sự cố trong **72 giờ** (Điều 23), và cơ chế giám sát kèm theo Điều 19 khoản 2 khi xử lý dữ liệu khẩn cấp không cần đồng ý.

---

## Phần 3. Danh sách việc đề xuất cập nhật vào PR #1 / slide trước 12/12

- [ ] Sửa mốc hiệu lực **NĐ 142/2026/NĐ-CP** (01/05/2026) và kết luận phân loại **QĐ 33/2026/QĐ-TTg** (46 hệ thống / 6 ngành, chưa có cứu nạn; cơ chế loại trừ khoản 2 Điều 8 NĐ 142/2026) tại `reports` mục 9.6 và `DE-AN` mục 9.1, 11.1.
- [ ] Sửa **Điều 41 → khoản 2 Điều 38** Luật 91/2025/QH15 và ghi rõ **không thuộc diện ân hạn 5 năm** do trực tiếp xử lý dữ liệu cá nhân nhạy cảm (`reports` mục 9.6).
- [ ] Giải thích rõ giả định token cho 15% ca khó ở cấu hình B (hoặc sửa số thành 6–10 USD / 1.000 yêu cầu) và chỉnh giá SMS Brandname về khung Hành chính công (~500 đ/tin) tại `reports` mục 9.1 và `DE-AN` mục 10.3.
- [ ] Thống nhất lập trường về **Hội Chữ thập đỏ** giữa `reports` mục 9.4 và `DE-AN` mục 0, 2.5, 10.4, 12.2.
- [ ] Thêm cụm *"chênh lệch trung bình đã hiệu chỉnh"* và cập nhật nguồn *NEJM AI* cho nghiên cứu thiên lệch tự động hóa (−14,0 điểm phần trăm, 73,3% vs 84,9%); bổ sung con số **19,4% người ≥60 tuổi có kỹ năng CNTT**.
- [ ] Thay nguồn Wikipedia cho mốc 1.739,6 mm tại Bạch Mã bằng báo *Tuổi Trẻ*; ghi rõ mốc 14–22/09/2026 (115 TP.HCM) và 0h ngày 16/09/2026 (tắt 2G).
- [ ] Sửa sơ đồ/mô tả modem SMS cục bộ (phân biệt mất Internet còn sóng 4G vs sập trạm BTS), cho phép con người nâng tay lên P1 trong schema `TriageDecision`, siết điều kiện đóng `STALE --> RESOLVED` cho ca P1, và đồng bộ máy trạng thái 16 trạng thái giữa báo cáo và đề án.
- [ ] Thống nhất phạm vi demo 12/12 an toàn trước mốc đóng băng 16:00 ngày 11/12 (ưu tiên sửa 3 lỗi an toàn + bản đồ PMTiles + hồ sơ nộp; cắt Ollama CPU trực tiếp và bot 4G sang dự phòng nếu chưa kịp).

---

<sub>Nội dung rà soát, kiểm chứng nguồn mở và tra cứu văn bản pháp lý được soạn cùng trợ lý AI (Antigravity), do Luân rà soát. Ghi chú khai báo AI dự kiến bổ sung vào `docs/KHAI-BAO-SU-DUNG-AI.md` (tách riêng khi gộp để tránh xung đột với PR #5 và PR #12): `| 10/12/2026 | Trợ lý AI (Antigravity) | Rà soát PR #1 (đề án & báo cáo), kiểm chứng 20 mục phần 14.2 và tra cứu QĐ 33/2026, NĐ 142/2026, Luật 91/2025 | docs/gop-y/luan.md | Luân | Đính chính ngày hiệu lực NĐ 142, danh mục 46 hệ thống QĐ 33, khoản 2 Điều 38 Luật 91/2025 và phép tính chi phí 9.1 |`</sub>
