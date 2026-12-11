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

Lệnh kiểm gói, chỗ trống và cổng 8000, 3000, 11434; nạp ảnh còn thiếu; khởi động không dựng, không kéo ảnh; chờ
`/health` (OFFLINE, sổ cái hợp lệ) và `/basemap-status` (nền và nhãn), rồi in "SẴN SÀNG sau mm:ss".
Đặt lại phiên demo: `bash infra/offline/reset.sh`.

## Số đo

| Ngày | Gói | Dung lượng | Tệp | Khởi động trên máy sạch | Ghi chú |
|---|---|---|---|---|---|
| 11/12/2026 | `--rules-only`, commit `d253933` | 0,29 GB | 806 | 00:21 | Máy sạch là VM Ubuntu (Docker 29.10), nạp lại cả hai ảnh; `/basemap-status` `tiles=true, labels=true`; Range trả 206 |
| 11/12/2026 | kèm mô hình `qwen3:1.7b`, `--skip-warm` (bộ đệm 77 mục sẵn có), commit `dc2464b` | 4,79 GB | 809 | 00:51 | Dựng mất 8 phút 8 giây. VM sạch: nạp ba ảnh và vùng lưu mô hình; ollama báo `qwen3:1.7b` digest `8f68893c…` (khớp D5); `/health` OFFLINE, sổ cái hợp lệ, 77 mục bộ đệm |

Lưu ý: trên máy dùng Docker trong VM qua SSH, cổng và thư mục gắn nằm trong VM, nên hãy chạy `start.sh` ngay trong VM.
Bộ đệm và vùng lưu mô hình đi qua `docker cp`, nên `build-bundle.sh` chạy được cả khi Docker nằm ở máy khác.
Chưa đo: khởi động khi tắt hẳn mạng của máy demo (T017).
