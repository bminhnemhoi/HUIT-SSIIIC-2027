# Hợp đồng: dạng chuẩn hóa của nhật ký quyết định (phiên bản 1)

**Tính năng**: F02 | **Dùng bởi**: `backend/src/cuunan/ledger/ledger.py` và công cụ kiểm chứng độc lập
`tools/verify_ledger.py` (GĐ1) | **Ngày**: 2026-12-10

Đặc tả này là công khai. Bất kỳ ai cũng phải viết lại được bộ kiểm chứng chỉ từ tài liệu này và tệp xuất,
không cần mã của [Tên dự án] và không cần mạng (FR-014, AC-F02-13).

## 1. Tệp xuất

- Mã hóa UTF-8. Mỗi dòng là một đối tượng JSON, kết thúc bằng `\n`.
- Dòng đầu có `"kind": "summary"`; cấu trúc ở `data-model.md` mục 6. Mọi dòng sau là một bản ghi, xếp theo
  `seq` tăng dần, bắt đầu từ 0.
- Tệp JSONL lưu nội bộ của GĐ0 không có dòng tóm tắt. Bộ kiểm chứng PHẢI chấp nhận cả hai dạng: dòng đầu có
  khóa `kind` thì là tóm tắt, không có thì là bản ghi.

## 2. Tính băm của một bản ghi

1. Đọc dòng thành đối tượng JSON `e`.
2. Tạo `body` là bản sao của `e` bỏ khóa `hash`.
3. Bỏ khỏi `body` các khóa `approver_id`, `inputs_hash`, `idempotency_key`, `release_id`, `locale_pack` nếu giá trị
   là `null`. KHÔNG bỏ khóa nào khác, kể cả khi giá trị là `null`. Hai khóa cuối có từ GĐ2+ (`data-model.md` mục
   3.5); bên ghi không ghi hai khóa này ra tệp khi giá trị là `null`, nên bộ kiểm chứng chỉ biết ba khóa đầu vẫn
   kiểm đúng tệp mới.
4. Tuần tự hóa `body`:
   - khóa sắp theo thứ tự điểm mã Unicode, áp dụng ở mọi mức lồng;
   - không có khoảng trắng: dấu phân cách là `,` và `:`;
   - ký tự ngoài ASCII ghi nguyên dạng UTF-8, không thoát `\uXXXX`;
   - chuỗi thoát theo quy tắc JSON chuẩn: `"`, `\`, ký tự điều khiển;
   - số nguyên in dạng thập phân không dấu chấm; số thực in theo cách in số của Python `json` (dạng ngắn nhất
     đọc lại đúng giá trị, có dấu chấm thập phân, dùng số mũ khi giá trị < 1e-4 hoặc ≥ 1e16), ví dụ `0.95`,
     `12.0`, `1e-05`, `1e+16`. KHÔNG giữ nguyên chữ số như trong tệp: tệp lưu nội bộ của GĐ0 ghi số thực theo
     cách in khác (ví dụ `0.00001` thay cho `1e-05`), nên bộ kiểm chứng phải đọc số rồi in lại theo quy tắc này.
     Đối chiếu ngày 10/12/2026: `model_dump_json()` in `0.00001`, còn băm được tính trên `json.dumps` cho
     `1e-05`. Bộ kiểm chứng viết bằng Python chỉ cần đọc bằng `json.loads` rồi in lại như dưới đây; bộ kiểm chứng
     viết bằng ngôn ngữ khác phải tự in số theo quy tắc trên. Kiểm thử của T031 có một bản ghi mang số thực nhỏ
     để giữ điều này.
5. `hash_tính_lại = SHA-256(bytes UTF-8 của chuỗi trên)`, in hex chữ thường, 64 ký tự.

Trong Python, bước 4 tương đương với:

```python
json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
```

## 3. Điều kiện chuỗi hợp lệ

Với mọi bản ghi ở vị trí `i` (đếm từ 0, không tính dòng tóm tắt):

| Kiểm tra | Lỗi nếu sai |
|---|---|
| `e.seq == i` | `seq_gap` |
| `e.prev_hash == "0" * 64` nếu `i == 0`, ngược lại `e.prev_hash == hash` của bản ghi `i-1` | `prev_mismatch` |
| `hash_tính_lại == e.hash` | `hash_mismatch` |
| dòng là JSON hợp lệ và có đủ khóa `seq`, `prev_hash`, `hash` | `parse_error` |

- Bộ kiểm chứng báo lỗi đầu tiên gặp, theo thứ tự `i` tăng dần, dưới dạng `broken_seq = i`.
- Khi có tóm tắt, phải kiểm thêm: `entries` bằng số bản ghi, `head` bằng `hash` của bản ghi cuối, `to_seq`
  bằng `seq` cuối.

## 4. Neo

- Neo là cặp `(seq, hash)` đã công bố ra ngoài chuỗi, ví dụ in trên báo cáo nhanh.
- Chuỗi khớp neo khi chuỗi hợp lệ, có bản ghi `seq` đó, và `hash` của bản ghi đó trùng với neo.
- Chuỗi ngắn hơn `seq + 1` được báo là `missing`. Chuỗi có `hash` khác được báo là `mismatch`.

### 4.1 Hai chuỗi nối nhau sau khi làm mới dữ liệu demo

Lệnh làm mới không sửa chuỗi cũ mà cất nó vào một tệp lưu trữ và mở chuỗi mới (`data-model.md` mục 3.1). Mỗi tệp
được kiểm riêng theo mục 3. Hai tệp nối nhau khi bản ghi `seq` 0 của chuỗi mới có `action` là `LEDGER:CHUOI_MOI`,
`payload.previous_head` bằng `hash` của bản ghi cuối trong tệp lưu trữ (bản ghi `DEMO_RESET`) và
`payload.previous_entries` bằng số bản ghi của tệp đó. Đây là một neo theo mục 4 với `seq = previous_entries - 1`.

## 5. Ví dụ kiểm thử

Bản ghi gốc chuỗi, dữ liệu tổng hợp:

```json
{"seq":0,"at":"2025-11-19T01:00:00Z","actor_kind":"system","actor_id":"cong-tiep-nhan","action":"MSG:RECEIVED","incident_id":null,"payload":{"msg_id":"msg_demo_0001","channel":"zalo","source_ref":"S1#1","pii_masked":1},"ruleset_version":"demo","model_version":null,"prev_hash":"0000000000000000000000000000000000000000000000000000000000000000","hash":"<băm>"}
```

Chuỗi được băm là chính dòng trên, bỏ `"hash":…`, với khóa đã sắp xếp. Giá trị `<băm>` cụ thể được ghim trong
kiểm thử băm cố định `backend/tests/test_ledger.py::test_golden_hash_unchanged_when_new_fields_empty` (T003).
Công cụ kiểm chứng độc lập dùng lại đúng giá trị đó trong `backend/tests/test_verify_ledger_tool.py` (T031), để
hai cách tính không thể lệch nhau.

## 6. Thay đổi phiên bản

Mọi thay đổi làm khác băm của một bản ghi đã có đều là phiên bản mới của dạng chuẩn hóa, và cần:

- một ADR;
- tăng `canonical_version` trong tóm tắt xuất;
- bộ kiểm chứng vẫn đọc được phiên bản cũ.

Thêm trường tùy chọn theo mục 2 bước 3 không phải là thay đổi phiên bản.
