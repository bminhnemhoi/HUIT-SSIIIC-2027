# Kết quả chạy demo một người và kiểm thử F07

- Thời điểm: 2026-12-11T12:32:55+07:00
- Bản mã: `1914888`
- Wi-Fi giữ bật. Backend ở chế độ `OFFLINE`. Ollama chạy trên loopback trong phần F07.
- Mô hình `qwen3:1.7b`, digest `8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7`.

## T019 — 21 ca tiếp nhận

Chạy 21 ca đầu trong `eval/cases/tiep-nhan.yaml` qua `run_pipeline` của `eval/provider.py`, rồi chấm bằng `eval/grade.py`.
Bắt đầu bằng bộ đệm rỗng để đo đầu ra trực tiếp từ Ollama. Đây là cùng provider và bộ chấm mà Promptfoo sử dụng.

- Bộ chấm đạt **16/21**. Nguồn: `{'live': 21}`.
- Số trên tập phát triển; không dùng làm kết quả.

- 07 chỉ thiếu nhu yếu phẩm sau lũ — live. mức P2 ∉ P3, thiếu hazards: ['thieu_nhu_yeu_pham']
- 08 đã lên gác, nước đứng, mọi người khỏe — live. mức P1 không được là P1
- 10 tin chia sẻ lại, không rõ nguồn — live. mức P1 ∉ CHO_NGUOI_DUYET, cờ is_reshare=False ≠ True
- 12 phủ định: không ai bị thương — live. mức P1 không được là P1
- 13 giả định: lỡ chuyển dạ — live. mức P1 không được là P1

## T020 — hai tin nhập qua form

| Tin | Ưu tiên | Nguồn | Thời gian gửi | Phản hồi hàng đợi chậm nhất | Lỗi truy vấn |
|---|---|---|---|---|---|
| AC-F07-09 | P1 | live | 4912 ms | 10 ms | 0 |
| Tin có dấu | P1 | live | 1255 ms | 3 ms | 0 |

API kiểm tra nhật ký hợp lệ: True. Yêu cầu trình duyệt ra Internet: 0.
Thời gian phản hồi hàng đợi là phép đo gián tiếp trong lúc xử lý tin. Kết quả không xác nhận thao tác ngắt mạng vật lý.

Hai tin đều ra P1, có người già và người nằm liệt. Mô hình gắn thêm nhãn trẻ sơ sinh cho cả hai tin dù nội dung không nêu. Giữ cấu hình chỉ dùng bộ quy tắc cho demo chính thức theo runbook.
