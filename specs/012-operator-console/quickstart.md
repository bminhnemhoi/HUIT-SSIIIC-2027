# Hướng dẫn kiểm chứng nhanh (Quickstart): F12 — Bàn trực xã: hàng đợi, bản đồ và bảng bằng chứng

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Lệnh gốc**: `AGENTS.md` mục 8

Trừ bước 2 (tải nền, cần Internet một lần), mọi bước chạy OFFLINE: rút mạng trước khi chạy. Trên Windows, đặt
`PYTHONIOENCODING=utf-8`. Cần máy đủ bộ nhớ cho `uv sync`, `pnpm install` và Playwright; máy yếu chỉ chạy được bước 0.

## 0. Kiểm cấu trúc gói spec (chỉ cần Python chuẩn)

```bash
python tools/check_specs.py --strict specs/012-operator-console
```

Kỳ vọng: 0 lỗi.

## 1. Kiểm thử máy chủ của F12 (GĐ0)

```bash
cd backend
uv sync
uv run pytest -q tests/test_operator_console.py        # AC-F12-03, 04, 05, 06, 08, 09, 10
uv run pytest -q tests/test_api.py tests/test_center_flow.py   # AC-F12-11 và luồng chung
uv run pytest -q                                       # toàn bộ
uv run ruff check --fix . && uv run ruff format .
uv run pyright src
```

Kỳ vọng: xanh. Trước khi cài đặt (T017, T018, T026), các kiểm thử ghi "(đỏ)" trong tasks.md phải đỏ.

## 2. Tải nền bản đồ ngoại tuyến (một lần, cần Internet, Vai E, T001)

```bash
cd web
node scripts/fetch-tiles.mjs --run --assets
```

Kỳ vọng: có `web/public/tiles/vn-dak-lak.pmtiles` và thư mục phông chữ, biểu tượng; `git status` không thấy tệp nền.
Chép tệp nền và thư mục tài nguyên sang USB của buổi demo. Ghi kích thước và ngày tải vào `web/public/tiles/README.md`.

## 3. Chạy máy chủ và bàn trực khi rút mạng

```bash
cd backend && uv run cuunan-api            # http://127.0.0.1:8000
cd web && pnpm install && pnpm dev         # http://localhost:3000
```

Mở `http://localhost:3000`. Kỳ vọng:

- thanh trạng thái ghi "OFFLINE" và "Cập nhật trực tiếp";
- bản đồ có nền thật (không có dòng "Chưa có nền bản đồ ngoại tuyến"), lớp vùng ngập có chú giải "dữ liệu tổng hợp";
- trang `/basemap-status` báo có nền.

## 4. Kiểm tay khung cả nước và gom cụm (AC-F12-12, AC-F12-13, AC-F12-14)

1. Vào màn Diễn tập, phát lại S1.
2. Thu nhỏ hết mức, kéo bản đồ ra biển và sang tây. Kỳ vọng: thấy trọn Việt Nam kèm nhãn Hoàng Sa, Trường Sa; phóng tới
   mức 9 rồi kéo ra từng quần đảo vẫn thấy hình và nhãn; không thấy ranh giới quốc gia, ranh giới biển hay nhãn tên
   biển của nền; bấm nút đưa về địa bàn thì về Đông Đắk Lắk.
3. Ở mức nhìn trọn địa bàn, các sự vụ chồng nhau hiện thành cụm có số; cụm có P1 mang màu P1. Bấm cụm lớn nhất (các sự
   vụ cùng tâm xã): mở danh sách mã phiếu.
4. Chọn một sự vụ có độ phân giải "số nhà" hoặc "thôn": vòng bất định cỡ cả xã, đúng số máy chủ gửi, kèm chú thích
   "vị trí ước lượng theo tâm xã".

## 5. Kiểm tay nối lại sau khi máy chủ khởi động lại (AC-F12-05, bù cho CC-11 ở GĐ0)

1. Bàn trực đang mở, đã phát lại S1.
2. Dừng `uv run cuunan-api` (Ctrl+C). Kỳ vọng: nhãn kết nối đổi sang "Mất luồng, đang nối lại", nhãn chế độ thành
   "MẤT API".
3. Chạy lại `uv run cuunan-api`, rồi gửi một tin mới:

```bash
curl -s -X POST http://127.0.0.1:8000/api/messages -H "Content-Type: application/json" \
  -d '{"text": "cuu voi nuoc len nhanh qua co em be 2 thang o thon My Xuan Hoa Thinh", "phone": "0900000123"}'
```

4. Kỳ vọng: không tải lại trang, trong ≤ 10 giây (mục tiêu) hàng đợi chỉ còn sự vụ của phiên mới, có sự vụ vừa gửi; nhãn
   "Cập nhật trực tiếp" trở lại.

## 6. Kiểm tay bảng bằng chứng (AC-F12-04, AC-F12-09, AC-F12-10)

Gửi tin không dấu có tên cũ:

```bash
curl -s -X POST http://127.0.0.1:8000/api/messages -H "Content-Type: application/json" \
  -d '{"text": "Cuu voi nuoc len toi mai roi, nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen, co ba 85 tuoi nam liet. SDT 0900000123"}'
```

Chọn sự vụ vừa tạo, nhấn J. Kỳ vọng:

- nguyên văn tin có "[SĐT]";
- dòng "Tên cũ người dân dùng";
- bằng chứng được trích có dấu "được trích trong lý do";
- phiên bản bộ luật, phiên bản mô hình, nhãn nguồn `rules`, nhãn chế độ;
- tìm "0900000123" trên trang (Ctrl+F) không thấy.

## 7. Kiểm thử trình duyệt (Playwright)

```bash
cd web
pnpm exec playwright install chromium      # lần đầu
NEXT_PUBLIC_E2E=1 pnpm test:e2e            # smoke, operator-console, offline-map (cần máy chủ ở bước 3 và tệp nền)
```

Kỳ vọng: xanh, 0 yêu cầu ra Internet. Ca "tre cap nhat" in số đo trễ của 10 lần; ghi vào bảng ở bước 8. Nếu máy chủ
không chạy, các kiểm thử cần máy chủ báo bỏ qua có thông báo, không báo xanh giả.

## 8. Diễn tập rút mạng trước Vòng Loại (Vai E, T054)

Tiến quyết 02/01/2027: bỏ buổi này vì buổi thi luôn có mạng. Các ô "chưa đo" bên dưới giữ nguyên.

Rút mạng, chạy lại bước 3 đến 7 trên laptop demo bằng bản đã đóng băng lúc 16:00 11/12, rồi ghi:

| Chỉ số | Mục tiêu | Đo được | Ngày, người đo |
|---|---|---|---|
| SC-001: số lần ≤ 2 giây trên 10 lần, lần chậm nhất | ≥ 9, ≤ 5 giây | 30/30 lần ≤ 2 giây (3 lượt × 10), chậm nhất 1454 ms; OFFLINE, máy cá nhân, không LLM, kiểm thử tự động | 15/12/2026 |
| SC-002: số yêu cầu ra Internet; số lớp có đối tượng | 0; 4 | chưa đo | |
| SC-004: thời gian nối lại sau khi khởi động lại máy chủ | ≤ 10 giây | chưa đo | |
| SC-006: số thông báo lỗi bản đồ, số yêu cầu ra Internet khi chạy hết S1 | 0; 0 | chưa đo | |

Sau khi đo, cập nhật mục "Hiện trạng" của spec.md và chạy lại bước 0.

## Chịu tải (AC-F12-23, T064 đến T066)

Ca "chiu tai" của `web/e2e/console-load.spec.ts`: máy chủ giả trả 2.000 sự vụ rồi đẩy 600 sự kiện, 20 sự kiện mỗi giây, trong lúc ca
cuộn hàng đợi, bấm J/K 40 lần và kéo bản đồ. Số lấy là giá trị xấu nhất của mỗi nhóm, không phải trung vị. Phải chạy trên bản build:
bản `pnpm dev` chậm hơn nhiều nên không dùng để kết luận.

```bash
cd web && NEXT_PUBLIC_E2E=1 pnpm build && pnpm exec next start -p 3000   # cửa sổ 1
cd web && E2E_MOCK=1 pnpm exec playwright test e2e/console-load.spec.ts -g "chiu tai"   # cửa sổ 2
```

| Ngày, máy | Cuộn (ms) | J/K (ms) | Kéo bản đồ (ms) | Tác vụ dài nhất (ms) | P1 mới hiện (ms) |
|---|---|---|---|---|---|
| 02/01/2027, máy phát triển, lượt 1 | 176 | 168 | 96 | 192 | 328 |
| lượt 2 | 144 | 216 | 112 | 189 | 196 |
| lượt 3 | 112 | 152 | 104 | 199 | 268 |
| 02/01/2027, CI (không card đồ họa) | 256 | 600 | 376 | 313 | 1.090 |

Mục tiêu 200 ms: cuộn và kéo bản đồ đạt cả ba lượt, J/K đạt hai trong ba. [Mục tiêu] trên laptop demo chưa đo.
