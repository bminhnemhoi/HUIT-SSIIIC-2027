# ADR-0006: Offline-first với Ollama, PMTiles và bộ đệm có nhãn `cached`/`live`

- **Trạng thái:** Chấp nhận
- **Ngày:** 2026-12-09
- **Người quyết định:** Trưởng nhóm; Backend/điều phối; AI/dữ liệu; Frontend/bản đồ
- **Liên quan:** hiến pháp nguyên tắc VII, VIII; ADR-0005; đề án mục 4.4, 5.5, 7.3; báo cáo mục 5.8

## Bối cảnh và vấn đề

Lũ cắt điện và mạng đúng lúc cần hệ thống nhất. Mạng hội trường ngày thi cũng không đáng tin. Hệ thống phải
tiếp tục chạy khi mất Internet, nhưng mô hình cục bộ chậm và chất lượng tiếng Việt chưa được đo. Đồng thời
không được để hội đồng tưởng kết quả lưu sẵn là kết quả chạy trực tiếp.

## Yếu tố quyết định

- Lát cắt GĐ0 chạy đầu–cuối khi rút mạng (`AGENTS.md`, bất biến 7).
- Trung thực: mọi kết quả nhìn thấy phải cho biết nguồn.
- Không gửi dữ liệu cá nhân ra nước ngoài; có đường cục bộ cho đơn vị không cho chuyển dữ liệu.
- Độ trễ chấp nhận được trong demo.

## Các phương án đã xem xét

1. **Chỉ đám mây**, dự phòng bằng video quay sẵn.
2. **Chỉ cục bộ** cho mọi bước.
3. **Lai, offline-first**: ONLINE dùng mô hình nhỏ đám mây; OFFLINE dùng Ollama `gemma4:e4b`; kết quả mô hình
   đệm theo băm; bản đồ PMTiles phục vụ cục bộ; geocode, ma trận và tuyến tính sẵn; nhãn nguồn và nhãn chế độ.

## Quyết định

Chọn **phương án 3**, với ba chế độ ONLINE, DEGRADED, OFFLINE (đề án mục 4.4):

- **Mô hình.** ONLINE: mô hình nhỏ đám mây, ca khó lên mô hình lớn, ghim phiên bản. OFFLINE: Ollama
  `gemma4:e4b` (dự phòng `gemma4:e2b` khi thiếu RAM). Giọng nói ngoại tuyến đi qua faster-whisper hoặc
  PhoWhisper (GĐ1).
- **Bộ đệm.** Khóa = băm(nhà cung cấp, mã mô hình, phiên bản prompt, dấu vân tay của prompt và lược đồ đầu
  ra, đầu vào đã che PII). Mỗi kết quả mang `ResultSource`: `live`, `cached` hoặc `rules` (bộ trích xuất quy
  tắc không dùng LLM). Đổi prompt, lược đồ hoặc mô hình làm khóa đổi, nên không dùng nhầm kết quả cũ; bộ đệm
  demo phải làm nóng lại sau mỗi lần đổi như vậy.
- **Bản đồ.** Nền PMTiles cắt theo khung tỉnh, phục vụ từ máy cục bộ cùng nguồn với ứng dụng; lớp ngập
  Copernicus EMS và dữ liệu mưa Open-Meteo lưu sẵn trong `data/`.
- **Tính sẵn.** Geocode cho mọi địa chỉ kịch bản, ma trận thời gian, tuyến tránh ngập (ADR-0004).
- **Giao diện.** Nhãn nguồn trên từng kết quả và nhãn chế độ toàn cục luôn hiển thị.
- **Demo.** Chỉ 1–2 tin chạy trực tiếp bằng mô hình cục bộ; phần còn lại dùng kết quả lưu sẵn có nhãn.
- Khi quá tải hay xuống cấp: chậm đi nhưng không bỏ tin, không tắt bất biến; thứ tự xuống cấp theo đề án mục 4.5.

## Hệ quả

**Tích cực**

- Demo không phụ thuộc mạng hội trường; đúng tinh thần nút biên cấp xã.
- Trung thực với hội đồng nhờ nhãn nguồn.
- Đường cục bộ đồng thời là đường bảo mật cho dữ liệu nhạy cảm.

**Tiêu cực và rủi ro**

- Mô hình 8B lượng tử chạy khoảng 8–15 token/giây trên CPU laptop, tức 20–40 giây mỗi lần trích xuất [S];
  phải nói rõ tốc độ khi trình diễn.
- Thẻ mô hình Gemma 4 không nhắc tiếng Việt; chất lượng phải tự đo trên tập của đội.
- Gói demo lớn (mô hình tải về 6,6–9,5 GB, PMTiles, ma trận); cần chuẩn bị USB và kiểm dung lượng.
- Bộ đệm phải được tạo lại khi đổi prompt; quên tạo lại sẽ làm demo rơi về `rules` hoặc chạy chậm.

## Xác nhận tuân thủ

- Kiểm thử OFFLINE chạy với mạng bị chặn: `backend/tests/conftest.py` cài bộ chặn (`backend/tests/netguard.py`)
  cho cả tiến trình pytest: thay các hàm socket, thêm móc kiểm toán PEP 578 cho phân giải tên và gửi gói (`connect`,
  `sendto`, `sendmsg`), và trên Windows chặn ở vòng lặp asyncio Proactor. Kiểm thử nào thử kết nối ra ngoài máy thì
  báo lỗi; lần thử ngoài khoảng chạy của một kiểm thử (luồng nền của thư viện) cũng báo.
  `backend/tests/test_offline_network.py` kiểm giải địa chỉ, phát lại S1 OFFLINE và cổng người dân qua API.
  Playwright chặn mọi yêu cầu ra Internet khi mở bàn trực.
- Phụ thuộc có đường ra mạng riêng bị tắt trong mã: geocoder ArcGIS của `vietnamadminunits`
  (`geo/admin.py`, mọi chế độ) và vết chạy LangSmith của LangGraph (`graph/pipelines.py`, khi OFFLINE). Lần
  tích hợp 10/12/2026 phát hiện bản OFFLINE gọi `geocode.arcgis.com` khi máy có mạng; đây là lý do có bộ chặn.
- Kiểm thử: mọi `ExtractedRequest` hiển thị có `ResultSource`.
- Diễn tập rút mạng trước mỗi buổi demo; điều kiện hoàn thành GĐ0 gồm "OFFLINE chạy khi rút mạng".

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. Chỉ đám mây | Chất lượng tốt nhất, đơn giản | Hỏng khi mất mạng; video không chứng minh được hệ thống chạy |
| 2. Chỉ cục bộ | Không phụ thuộc mạng, riêng tư | Chậm; chất lượng tiếng Việt chưa đo; không gánh được tải mùa lũ |
| 3. Lai, offline-first | Bền bỉ, trung thực, có đường bảo mật | Thêm độ phức tạp: bộ đệm, nhãn, gói ngoại tuyến |

## Bằng chứng và tham khảo

- Protomaps: PMTiles đặt trên mạng vẫn cần yêu cầu HTTP range, nên phải phục vụ cục bộ —
  [docs.protomaps.com](https://docs.protomaps.com/guide/getting-started).
- Ước tính tốc độ mô hình 8B Q4 trên CPU laptop [S] —
  [PromptQuorum](https://www.promptquorum.com/prompt-bites/best-local-llm-16gb-ram-laptop).
- [google/gemma-4-E4B-it](https://huggingface.co/google/gemma-4-E4B-it); [Ollama gemma4](https://ollama.com/library/gemma4).
- Lũ cắt điện và mạng —
  [VietTimes](https://viettimes.vn/pho-thu-tuong-khong-de-nguoi-dan-phai-keu-cuu-tren-mai-nha-trong-dem-post191755.html).
- [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing): chỉ có tùy chọn lưu trú suy luận ở Mỹ.
