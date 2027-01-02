# Tập 50 cặp chuẩn hóa (F06)

Tập đo độ chính xác của bước chuẩn hóa tin (AC-F06-02, AC-F06-14). Định dạng ở `specs/006-vi-text-normalise/contracts/pair-set-format.md`, cách đo ở `specs/006-vi-text-normalise/research.md` mục R-03.

**Người chỉnh từ điển hay quy tắc chuẩn hóa không mở `cap-chuan-hoa.yaml`** trước khi lần đo đầu (T025) xong.

## Đóng băng

```text
tap: eval/normalise/cap-chuan-hoa.yaml
sha256: cadfdbe2bed7beb1b1ffcb1e28e7fc7caf41b0a2514ad556b0ffc9f75b2d799c
dong_bang: 2026-12-24
nguoi_viet: Vai E
so_cap: 50
```

Băm tính trên nội dung xuống dòng LF. `.gitattributes` giữ tệp ở dạng LF trên mọi máy. Muốn sửa tập thì tạo `cap-chuan-hoa-v2.yaml`, ghi lý do ở đây và giữ nguyên số đo cũ.

## Tập có gì

| Nhóm | Mã | Số cặp |
|---|---|---|
| Không dấu | N01–N15 | 15 |
| Teencode, viết tắt, chữ kéo dài | N16–N30 | 15 |
| Tuổi, tháng, đơn vị sau số | N31–N38 | 8 |
| Số viết bằng chữ | N39–N44 | 6 |
| Tên hành chính cũ | N45–N47 | 3 |
| Nhập nhằng ("ba", "nam", "hông") | N48–N50 | 3 |

- 100% tổng hợp, không có số điện thoại, tên người chỉ dạng "chị H.". Giấy phép CC BY 4.0.
- Không có chuỗi 5 từ nào trùng S1, S3 hay các ca trong `eval/cases/`, `eval/e2e/` có trước ngày 24/12. [Đã đo: script tạm chỉ in số đếm, 24/12/2026]
- Quy ước của bản chuẩn ghi ở đầu tệp: viết đủ chữ, đủ dấu; số viết bằng chữ đứng trước người, cháu, hộ, tuổi, tháng, ngày thì đổi thành chữ số; từ địa phương giữ nguyên.

## Giới hạn cần nói khi dùng số đo

- "Vai E" ở đây là một phiên AI (Claude Code, Opus 5.6), viết cả đầu vào lẫn bản chuẩn. **Chưa có người thứ hai rà** (T022 còn mở). Người rà chỉ cần đọc từng cặp và ghi mã cặp sai; có cặp sai thì lập v2.
- **Người viết không mù hẳn.** Phiên này không mở mã hay kiểm thử của bộ chuẩn hóa và không chạy nó trên tập. Nhưng trước khi viết, phiên có đọc `research.md` mục R-04, R-05 và bảng hiện trạng trong `spec.md` của F06, trong đó có vài quy tắc về đơn vị sau số, số viết bằng chữ và teencode. Nhóm N31–N44 chịu ảnh hưởng nhiều nhất, nên số đo có thể cao hơn thực tế.
- 50 cặp là ít: báo số ca sai kèm con số, không chỉ báo phần trăm.

## Số đo

Đo một lần ngày 02/01/2027 trên tập tổng hợp; bản chuẩn do AI viết, chưa có người thứ hai rà. Mã `a3017d8c`, bộ chuẩn hóa `vi-norm-2026.12.11`, băm tập `cadfdbe2…` khớp mục Đóng băng. Tệp: `eval/results/2027-01-02-do-mot-lan/cap-chuan-hoa.json`. [Đã đo: eval/normalise]

| Số đo | Kết quả | Ngưỡng `[Mục tiêu]` |
|---|---|---|
| Đúng cấp từ | **92,8%** | ≥ 90%: đạt |
| Cặp còn ít nhất một chỗ sai | 18/50 | |
| Cụm từ khóa của bản chuẩn có trong danh sách cụm tự khôi phục dấu | 2,9% | chưa đặt |

Cặp sai: N17–N30 (14 trong 15 câu teencode), N42, N46, N47, N50. Không dấu (N01–N15) và tuổi, tháng, đơn vị (N31–N38) không sai cặp nào. Chưa truy nguyên số 2,9%: muốn biết phải mở tập. Không sửa bộ chuẩn hóa theo các cặp này rồi đo lại; sửa thì lập tập v2.
