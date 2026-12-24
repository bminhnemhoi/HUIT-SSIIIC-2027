# Kiểm chứng nhanh (Quickstart): F23 — Định tuyến tránh đa giác ngập

**Ngày**: 2026-12-10 · Lệnh lấy từ `AGENTS.md` mục 8; chỉ thêm đường dẫn tệp kiểm thử và biến `CUUNAN_*` của F23.
Trên Windows đặt `PYTHONIOENCODING=utf-8`. Mọi bước chạy ở chế độ OFFLINE (mặc định `CUUNAN_MODE=OFFLINE`) và
`CUUNAN_LLM_PROVIDER=none`, không cần mạng.

## A. GĐ0 (trước 16:00 11/12) — phương án nói thật

1. Kiểm thử khóa lời nói thật (sau T002), trong `backend/`:

   ```bash
   uv run pytest -q tests/test_routing_honesty.py
   uv run pytest -q                          # toàn bộ, phải vẫn xanh
   ```

   Mong đợi: `test_plan_without_flood_routing_says_so` xanh.

2. Chạy API rồi phát lại S1 và yêu cầu đề xuất (trong `backend/`):

   ```bash
   uv run cuunan-api                         # http://127.0.0.1:8000
   curl -s -X POST http://127.0.0.1:8000/api/replay/start -H "Content-Type: application/json" -d '{"scenario":"S1-dong-dak-lak-2025-11","speed":600}'
   curl -s -X POST http://127.0.0.1:8000/api/dispatch/propose -H "X-Actor-Id: demo-truc" -H "X-Actor-Role: truc_xa"
   ```

   Mong đợi: `closures_snapshot` nói chưa tính vùng ngập (hiện là `uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung
   ngap)`), không có chuỗi dạng `<lớp>@<mã>`; mọi `route_ref` là `null`. Nhật ký (`GET /api/ledger`) có bản ghi
   `PLAN:DE_XUAT` mang cùng chuỗi ở trường `matrix`.

3. Rà lời trình bày (sau T003): kịch bản demo, slide và báo cáo ngắn không còn "tuyến tránh ngập tính sẵn" hay "ma
   trận tính sẵn"; tuyến tránh ngập chỉ xuất hiện như mục tiêu Chung kết có `[Mục tiêu]`.

## B. GĐ1 — tuyến tránh ngập

1. Dựng đồ thị và chạy bộ định tuyến cục bộ (sau T004, T005; cần Internet MỘT lần để tải bản trích, sau đó ngoại tuyến):

   ```bash
   bash infra/routing/build-tiles.sh          # (mới) cắt bbox 108.6,12.6,109.5,13.8 và dựng ô định tuyến
   docker compose -f infra/docker-compose.yml --profile routing up -d
   ```

2. Kiểm thử không cần dịch vụ (bộ định tuyến giả lập), trong `backend/`:

   ```bash
   uv run pytest -q tests/test_closures.py tests/test_flood_routing.py tests/test_closures_api.py tests/test_routes_api.py tests/test_routing_fallback.py tests/test_routing_report.py
   ```

   Mong đợi: mọi kiểm thử trong ma trận AC → kiểm thử của `tasks.md` xanh.

3. Kiểm thử với dịch vụ thật (tự bỏ qua khi dịch vụ không chạy):

   ```bash
   CUUNAN_ROUTER=valhalla uv run pytest -q tests/test_routing_engine_live.py
   ```

4. Đầu–cuối trên bàn trực, OFFLINE (rút mạng trước bước này):

   ```bash
   CUUNAN_ROUTER=valhalla uv run cuunan-api
   # cửa sổ khác, trong web/
   pnpm dev                                   # http://localhost:3000
   ```

   - Phát lại S1, bấm "Đề xuất". Mong đợi: lệnh đường bộ có tuyến vẽ nét liền, ca nô nét đứt; nhãn "Tránh vùng ngập ·
     phiên bản …"; lệnh có sự vụ trong vùng ngập ghi "đường bộ chỉ tới mép vùng ngập, chặng cuối cần đường thủy".
   - Vẽ một vùng chặn cắt tuyến của một đội xe, nhập lý do. Mong đợi: phương án đang chờ hiện "lớp chặn đường đã đổi
     sau khi lập phương án, nên đề xuất lại"; đề xuất lại cho tuyến mới và `closures_snapshot` mới.
   - Dừng dịch vụ định tuyến (`docker compose -f infra/docker-compose.yml --profile routing stop`), đề xuất lại.
     Mong đợi: phương án vẫn ra, nhãn "ước lượng, chưa tránh vùng ngập", lệnh có cờ "đường thẳng cắt vùng ngập".

5. Kiểm thử giao diện (trong `web/`, API đang chạy):

   ```bash
   pnpm test:e2e                              # gồm web/e2e/routes.spec.ts
   ```

6. Báo cáo so sánh với luật "đội gần nhất" (sau T035):

   ```bash
   uv run cuunan-routing-compare --scenarios ../eval/routing/kich-ban-duong-ngap.yaml --out ../eval/routing/BAO-CAO.md
   ```

   Mong đợi: bảng p95 thời gian tiếp cận của cả hai phương án, số sự vụ không tới được, nguồn và phiên bản dữ liệu, ca
   hỏng; mọi số ghi `[Đã đo: ngày, commit, phiên bản dữ liệu]` hoặc `[Mục tiêu]`.

### Đã chạy phần nào

24/12/2026, máy phát triển (Windows, i5-12450HX), commit 2b4a6c00, chế độ OFFLINE mặc định nhưng **không rút mạng**:

| Bước | Kết quả |
|---|---|
| B2 | 87 kiểm thử xanh, chạy thành hai lượt |
| B3 | bỏ qua đúng như thiết kế: không có dịch vụ ở `127.0.0.1:8002`. Hai kiểm thử không cần dịch vụ thì xanh |
| B6 | sinh được `eval/routing/BAO-CAO.md` ở commit dd621f7f, gọi bằng `python -m cuunan.replay.routing_compare` vì script mới chưa cài vào môi trường |
| B1, B4, B5 | chưa chạy: cần dịch vụ định tuyến thật, laptop demo và rút mạng (T041 còn mở) |

## C. Kiểm cấu trúc spec (ở gốc repo)

```bash
python tools/check_specs.py --strict specs/023-flood-aware-routing
```

Mong đợi: "check_specs: đã kiểm 1 thư mục spec, không có lỗi."
