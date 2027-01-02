# Hợp đồng dữ liệu: tập 50 cặp chuẩn hóa và báo cáo đo (F06, GĐ1)

**Ngày**: 2026-12-10 | **Tệp**: `eval/normalise/cap-chuan-hoa.yaml` (mới), `eval/normalise/README.md` (mới)

## Tập cặp

```yaml
# 50 cặp TỔNG HỢP, viết riêng cho F06; không lấy từ S1, không lấy từ eval/cases/tiep-nhan.yaml.
# Không có số điện thoại. Tên người chỉ dạng "chị H.". Người viết: Vai E. Người chỉnh từ điển không xem trước khi đóng băng.
- id: N01
  input: "nha co 4 nguoi, ong noi 82t, nuoc len toi mai"
  reference: "Nhà có 4 người, ông nội 82 tuổi, nước lên tới mái"
  tags: [khong_dau, tuoi_viet_tat]
  key_phrases: ["4 người", "ông nội 82 tuổi", "nước lên tới mái"]
- id: N02
  input: "mn oi nc ngap toi hong r, e ko ra dc"
  reference: "Mọi người ơi nước ngập tới hông rồi, em không ra được"
  tags: [teencode, nhap_nhang]
```

Hai cặp trên chỉ minh họa định dạng. Người chỉnh từ điển đã đọc chúng, nên chúng KHÔNG được vào tập đóng băng; Vai E
viết 50 cặp mới.

Ràng buộc:

- đúng 50 phần tử, `id` từ `N01` tới `N50`, duy nhất;
- mỗi cặp có ít nhất một thẻ trong `khong_dau`, `teencode`, `tuoi_viet_tat`, `don_vi_sau_so`, `so_bang_chu`, `ten_cu`,
  `nhap_nhang`, `chu_keo_dai`;
- `reference` là tiếng Việt có dấu, chữ thường hay hoa đều được (bộ chấm gấp chữ trước khi so);
- hook `.claude/hooks/scan_pii.py` và `python data/tools/check_scenario.py` không được báo dữ liệu cá nhân.

## Đóng băng

`eval/normalise/README.md` có khối:

```text
tap: eval/normalise/cap-chuan-hoa.yaml
sha256: <64 ký tự hex của tệp>
dong_bang: 2026-12-dd
nguoi_viet: Vai E
so_cap: 50
```

Bộ chấm đọc `sha256`; khác băm tính lại thì dừng với lỗi "tập đã đổi sau khi đóng băng" (AC-F06-14). Sửa tập sau khi đóng
băng phải tạo tập mới (`cap-chuan-hoa-v2.yaml`) và ghi lý do; số đo cũ giữ nguyên trong README.

## Lệnh đo

```bash
cd backend
uv run python -m cuunan.nlp.evaluate ../eval/normalise/cap-chuan-hoa.yaml --readme ../eval/normalise/README.md --json
```

## Báo cáo

JSON theo `data-model.md` mục 5. Phần tóm tắt chép vào `eval/normalise/README.md`:

```text
Đo ngày 2026-12-dd, bộ chuẩn hóa vi-norm-…, tập sha256 …
Độ chính xác cấp từ (dạng không dấu): …% [Đã đo: eval/normalise, 50 cặp tổng hợp]
Độ đúng cụm từ khóa có dấu: …%
Ca sai: N07 (…), N23 (…)
Nhãn: đo trên tập tổng hợp, không phải số thực địa.
```

Chưa đo thì mọi chỗ nhắc ngưỡng 90% ghi `[Mục tiêu]`.
