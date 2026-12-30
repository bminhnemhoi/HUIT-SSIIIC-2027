# Kết quả F27 T033, T016, T017

Ngày 30/12/2026, nhánh `hieuhcod0904/kairos-claude-1`, mã ứng dụng `bccde856`. Dữ liệu tổng hợp, OFFLINE, bộ quy tắc, SQLite, thư mục trạng thái tạm riêng. API ở 8101, web ở 3101. Không đụng cổng 3000 và 8000.

**Kết luận: 3/3 lượt đạt trên máy phát triển khi máy vẫn nối mạng. T033 chưa đóng**, còn chờ lượt trên máy thi đã rút mạng.

## T033: số đo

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
- pytest các tệp liên quan (`test_e2e_slice`, `test_offline_start`, `test_offline_bundle`, `test_reset_state`, `test_infra_config`, `test_deploy_smoke`, `test_demo_buoc`, `test_demo_diem_danh`, `test_code_map`): 82 đạt, 18 bỏ qua. 17 ca bỏ qua thuộc `test_offline_start.py` vì cổng 3000 và 8000 đang phục vụ demo. Chạy lại lúc 22:30 khi hai cổng trống: 17/17 đạt. Toàn bộ backend, chạy 22:30–22:55 trên mã `55211708`, chia phần song song: 8.466 ca, 8.418 đạt, 35 bỏ qua, 13 thất bại dự kiến, 0 lỗi.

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
5. Lệnh diễn tập nay có `backend/tests/test_dien_tap_ba_luot.py`, 18 ca: hai lượt trọn vẹn phải ra cùng số; máy chủ lỗi, CAP không phải diễn tập, nhật ký đứt đều làm lượt hỏng; không gửi gì khi thiếu `--yes` hoặc khi máy chủ không ở máy này.

## Còn chờ người và máy thi (T033)

1. Trên máy thi, bản đã chốt: tắt Wi-Fi, rút cáp, tắt chia sẻ mạng từ điện thoại. Ghi lại ai xác nhận.
2. Chạy lệnh ở quickstart mục 5 với `--may-chu http://127.0.0.1:8000`. Lệnh xóa phiên đang có, nên cất dữ liệu cần giữ trước.
3. Chạy kiểm thử khói trình duyệt và bấm tay đường chính một lần.
4. Điền ba dòng "máy thi, đã rút mạng" ở quickstart mục 7. Đủ 3/3 mới đánh dấu T033.

## T016 và T017: gói ngoại tuyến

**Phần làm được trên máy này đã qua; cả hai việc vẫn mở** vì chưa có USB và máy thứ hai.

| Việc | Kết quả |
|---|---|
| Dựng gói `--rules-only` từ `71c19a00` | 0,39 GB, 809 tệp, 3 phút 40 giây. `check_offline_bundle.py` và `sha256sum -c` qua. `BUNDLE.txt` có commit, chế độ, `PROMPT_VERSION` `extract-v2`, thẻ ảnh |
| Máy sạch giả lập | Docker lồng (dind 29.10.2) trong VM `Docker-Local`: 0 ảnh, 0 vùng lưu, đã ngắt mạng, `curl` ra ngoài thất bại |
| `start.sh` | SẴN SÀNG sau 32 giây, mã ảnh khớp bảng kê. `/basemap-status` đủ nền và nhãn, Range 206, `/health` OFFLINE |
| Một lượt S1 2000× qua API trong gói | Đạt sau 67,8 giây, cùng số với ba lượt T033. Tin thực địa hiện sau 0,33 giây |
| `reset.sh --yes` | 16 giây; phiên cũ nằm trong `/state/archive/`, phiên mới trống |
| Bản dự phòng `demo-assets/chung-ket-30-12` | 793/793 tệp nền khớp `SHA256SUMS.txt`; gói Git có đủ lịch sử, trỏ `bccde856` |

Gói nằm ở `backend/.state/goi-t016/` trong worktree này, ngoài Git.

```bash
bash infra/offline/build-bundle.sh --out backend/.state/goi-t016 --rules-only
bash infra/offline/start.sh && bash infra/offline/reset.sh --yes      # trong thư mục gói, trên máy sạch
```

Giới hạn: Docker lồng trên Linux không phải Docker Desktop trên Windows, và gói chưa được mở bằng trình duyệt. Gói không kèm `dien_tap_ba_luot.py`; lệnh đó cần chép riêng cùng `demo_diem_danh.py` và cần Python 3.12.

### Cần USB hoặc máy thứ hai

1. **T016.** Khi nhóm chốt commit bản thi, dựng lại gói từ commit đó. Chép ra USB, chạy `sha256sum -c SHA256SUMS --quiet` ngay trên USB, ghi dung lượng vào quickstart mục 7.
2. **T017.** Máy thứ hai có Docker Desktop, chưa có mã hay ảnh của dự án. Chép gói từ USB, tắt mạng, chạy `bash infra/offline/start.sh` trong Git Bash và bấm giờ.
3. Mở bàn trực bằng trình duyệt, phát S1 600×, gửi tin thực địa qua biểu mẫu, bấm giờ tới khi sự vụ hiện.
4. Nếu báo "Ảnh … không khớp bảng kê", xem mục Lỗi mã ghim ở `infra/offline/README.md`. Lần này cả hai phía đều dùng kho containerd nên chưa thử được ca đó.

Runbook Chung kết hiện chọn đường chạy thẳng, không Docker. Gói này là phương án phụ cho tới khi T017 đạt trên máy thật.
