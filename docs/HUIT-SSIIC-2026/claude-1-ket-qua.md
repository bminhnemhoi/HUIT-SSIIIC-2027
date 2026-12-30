# Kết quả F27 T033: ba lượt S1 600× qua API

Ngày 30/12/2026, nhánh `hieuhcod0904/kairos-claude-1`, mã ứng dụng `bccde856`. Dữ liệu tổng hợp, OFFLINE, bộ quy tắc, SQLite, thư mục trạng thái tạm riêng. API ở 8101, web ở 3101. Không đụng cổng 3000 và 8000.

**Kết luận: 3/3 lượt đạt trên máy phát triển khi máy vẫn nối mạng. T033 chưa đóng**, còn chờ lượt trên máy thi đã rút mạng.

## Số đo

| | Lượt 1 | Lượt 2 | Lượt 3 |
|---|---|---|---|
| Bắt đầu | 21:03:48 | 21:07:22 | 21:10:57 |
| **Cả lượt (giây)** | **214,7** | **214,2** | **215,6** |
| Đặt lại | 0,09 | 0,09 | 0,12 |
| Phát S1 | 212,77 | 212,45 | 212,58 |
| Tin thực địa tới lúc hiện trên bàn trực | 0,29 | 0,34 | 0,36 |
| Đề xuất và duyệt | 1,09 | 0,86 | 1,97 |
| Đội nhận / báo an toàn | 0,02 / 0,02 | 0,07 / 0,04 | 0,03 / 0,03 |
| Báo cáo nhanh / lập và duyệt / CAP | 0,01 / 0,03 / 0,03 | 0,03 / 0,06 / 0,01 | 0,02 / 0,04 / 0,03 |
| Xuất và kiểm nhật ký | 0,29 | 0,27 | 0,38 |
| Tin trễ nhất so với lịch | 0,03 | 0,02 | 0,02 |

Cả ba lượt ra cùng số: 78 tin (77 của S1 và 1 tin thực địa), 60 sự vụ, 23 P1, 19 lệnh, 10 sự vụ chưa có đội vì thiếu đội, CAP `Exercise`, nhật ký 745 dòng hợp lệ. Trình phát không báo lỗi tin nào.

- `tools/verify_ledger.py` (viết độc lập với mã sản phẩm) xác nhận cả ba tệp nhật ký xuất ra, mỗi tệp 744 bản ghi. Dòng thứ 745 là bản ghi của chính lần xuất.
- 334 lần lấy mẫu kết nối TCP của tiến trình API và web trong ba lượt: 0 địa chỉ ngoài máy. Đây là lấy mẫu khoảng mỗi 2 giây, không thay được việc rút mạng.
- Chromium, `web/e2e/smoke.spec.ts` trên 3101/8101, chạy ngay sau lượt 3: 6/6 đạt trong 16,6 giây, không bỏ qua ca nào.
- pytest các tệp liên quan (`test_e2e_slice`, `test_offline_start`, `test_offline_bundle`, `test_reset_state`, `test_infra_config`, `test_deploy_smoke`, `test_demo_buoc`, `test_demo_diem_danh`, `test_code_map`): 82 đạt, 18 bỏ qua. 17 ca bỏ qua thuộc `test_offline_start.py` vì cổng 3000 và 8000 đang phục vụ demo. Chưa chạy toàn bộ bộ kiểm thử.

## Lệnh

```bash
# API riêng: CUUNAN_API_PORT=8101, CUUNAN_MODE=OFFLINE, CUUNAN_LLM_PROVIDER=none, CUUNAN_STORE_BACKEND=sqlite,
# CUUNAN_CHECKPOINT_BACKEND=sqlite, CUUNAN_PERSIST_LEDGER=true, CUUNAN_STATE_DIR=<thư mục tạm>
python -X utf8 tools/dien_tap_ba_luot.py --may-chu http://127.0.0.1:8101 --yes --luot 3 --toc-do 600 --ra <thư mục>
python -X utf8 tools/verify_ledger.py <thư mục>/luot-1-nhat-ky.jsonl     # tương tự lượt 2, 3
```

Bằng chứng thô nằm ngoài Git, trong worktree này: `backend/.state/t033-2026-12-30/` (số đo JSON, báo cáo nhanh, CAP, nhật ký từng lượt, kết quả Playwright).

## Vấn đề thấy được

1. **P1 thiếu vị trí không vào phương án.** Mỗi lượt có một P1 ở `NEED_INFO` vì tin không nêu nơi ở. Hệ thống đã gửi câu hỏi vị trí (mô phỏng) và báo quá hạn, nhưng không có lệnh nào cho ca này. Thêm một P1 ở `REVIEW` chờ người xem. Tôi không tính hai ca này là "P1 bị kẹt". Định nghĩa trong spec ("không vào đề xuất, không có đội") đọc sát chữ thì có thể tính, nên cần chủ tính năng chốt. Người trực phải biết để gọi lại.
2. **Quickstart cũ che lỗi CAP.** Lệnh cũ gọi `/api/reports/cap.xml` và bỏ đầu ra. Từ khi có POL-006, lời gọi đó trả 403 nếu chỉ huy chưa duyệt báo cáo. Đã sửa mục 5 theo luồng lập, duyệt rồi xuất.
3. **Quickstart mục 4 ghi sai đường dẫn** `infra/start.sh`. Đã sửa thành `infra/offline/start.sh`.
4. Hai lượt thử 2000× trước đó báo lỗi vì phép kiểm P1 của lệnh còn quá chặt, rồi vì vấn đề 2. Đã sửa lệnh trước khi đo; không tính vào kết quả.
5. Lệnh mới chưa có pytest riêng, vì `backend/tests/` nằm ngoài phạm vi được giao.

## Còn chờ người và máy thi (T033)

1. Trên máy thi, bản đã chốt: tắt Wi-Fi, rút cáp, tắt chia sẻ mạng từ điện thoại. Ghi lại ai xác nhận.
2. Chạy lệnh ở quickstart mục 5 với `--may-chu http://127.0.0.1:8000`. Lệnh xóa phiên đang có, nên cất dữ liệu cần giữ trước.
3. Chạy kiểm thử khói trình duyệt và bấm tay đường chính một lần.
4. Điền ba dòng "máy thi, đã rút mạng" ở quickstart mục 7. Đủ 3/3 mới đánh dấu T033.
