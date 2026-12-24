# Gói demo ngoại tuyến (F27)

Hợp đồng lệnh: `specs/027-deploy-ci/contracts/cli-offline-bundle.md`. Mọi lệnh chạy trong Git Bash (Windows) hoặc bash.

## Máy chuẩn bị (có Internet)

Cần Docker, Python 3 và nền bản đồ của F12 (`web/public/tiles/vn-dak-lak.pmtiles`, `web/public/basemaps-assets/fonts/`).
Thiếu nền thì chạy `node scripts/fetch-tiles.mjs --run --assets` trong `web/`.

```bash
bash infra/offline/build-bundle.sh --out /d/cuunan-goi --rules-only   # chỉ bộ quy tắc, không có mô hình
bash infra/offline/build-bundle.sh --out /d/cuunan-goi                # kèm ollama, mô hình qwen3:1.7b và làm nóng bộ đệm
bash infra/offline/build-bundle.sh --out /d/cuunan-goi --skip-warm    # kèm mô hình, dùng bộ đệm data/cache/llm_cache.json sẵn có
```

Lệnh ghi `manifest.json`, `BUNDLE.txt` và `SHA256SUMS`, rồi tự kiểm gói bằng `tools/check_offline_bundle.py`.
Gói không chứa `.env`, khóa, sổ cái hay thư mục `state`: bộ kiểm chặn các tệp này.

## Máy demo (không cần Internet)

Chép cả thư mục gói ra máy demo, bật Docker Desktop, rồi:

```bash
bash infra/offline/start.sh            # chạy từ thư mục gói
```

Bản Chung kết chạy chỉ bộ quy tắc (Vai A chọn ngày 24/12/2026). Gói có kèm mô hình thì trình diễn mô hình riêng bằng:

```bash
CUUNAN_LLM_PROVIDER=ollama bash infra/offline/start.sh
```

Lệnh kiểm gói, chỗ trống, cổng 8000 và 3000 (thêm 11434 khi bật mô hình); nạp ảnh còn thiếu; khởi động không dựng, không kéo ảnh; chờ
`/health` (OFFLINE, sổ cái hợp lệ) và `/basemap-status` (nền và nhãn), rồi in "SẴN SÀNG sau mm:ss".
Đặt lại phiên demo: `bash infra/offline/reset.sh`.

## Số đo

| Ngày | Gói | Dung lượng | Tệp | Khởi động trên máy sạch | Ghi chú |
|---|---|---|---|---|---|
| 11/12/2026 | `--rules-only`, commit `d253933` | 0,29 GB | 806 | 00:21 | Máy sạch là VM Ubuntu (Docker 29.10), nạp lại cả hai ảnh; `/basemap-status` `tiles=true, labels=true`; Range trả 206 |
| 11/12/2026 | kèm mô hình `qwen3:1.7b`, `--skip-warm` (bộ đệm 77 mục sẵn có) | 4,79 GB | 810 | 00:53, **mạng ra bị chặn** | Dựng mất khoảng 8 phút. VM sạch (xóa mọi ảnh và vùng lưu của dự án), chặn mạng ra bằng iptables cả ở máy và vùng chứa; nạp ba ảnh và vùng lưu mô hình; ID ảnh khớp trường `pinned`; ollama báo `qwen3:1.7b`; `/health` OFFLINE, sổ cái hợp lệ; nền `tiles=true, labels=true`; Range 206 |

Lưu ý: trên máy dùng Docker trong VM qua SSH, cổng và thư mục gắn nằm trong VM, nên hãy chạy `start.sh` ngay trong VM.
Bộ đệm và vùng lưu mô hình đi qua `docker cp`, nên `build-bundle.sh` chạy được cả khi Docker nằm ở máy khác.
Ảnh ollama trong gói mang thẻ thường (`docker load` không giữ digest); `compose.offline.yml` dùng thẻ đó và `start.sh` đối chiếu ID ảnh với `manifest.json`.
Chưa đo: diễn tập T017 trên máy thứ hai thật có Docker Desktop, bấm giờ tới khi bàn trực có hàng đợi và phát S1.
