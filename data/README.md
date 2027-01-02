# data/: dữ liệu tổng hợp cho demo và đánh giá

> Mọi thứ trong thư mục này là **dữ liệu TỔNG HỢP**. Tin nhắn do trợ lý AI viết theo mẫu hình báo chí, không phải tin của người thật. Nhãn vàng là bản đề xuất của AI và **phải được con người rà soát** trước khi dùng để báo cáo số đo.

## Cấu trúc

```
data/
├── README.md
├── scenarios/
│   ├── S1-dong-dak-lak-2025-11/   Đông Đắk Lắk (vùng Phú Yên cũ), lũ 19–21/11/2025
│   │   ├── messages.jsonl         77 tin kêu cứu, sắp theo t_offset_s (giây từ mốc gốc)
│   │   ├── labels.jsonl           nhãn vàng, khóa theo msg_id (định dạng skill + hazards, water_trend,
│   │   │                          reporter_is_victim, ward_code, tags, household_id)
│   │   ├── scenario.json          mốc thời gian gốc, seed, địa bàn, phiên bản gói, trạng thái rà soát
│   │   └── datasheet.md           mục đích, nguồn mẫu hình, cách sinh, quy ước nhãn, phân bố, giới hạn
│   ├── S2-yagi-bac-bo-2024-09/    lũ sau bão Yagi 9–11/9/2024 (Yên Bái, Bảo Yên, Hà Nội), 109 tin; tập GIỮ RIÊNG,
│   │                              không dùng để chỉnh quy tắc; có households.json và reference/ riêng của địa bàn
│   ├── S3-lu-mien-trung-2025-10/  lũ Huế, Đà Nẵng, Quảng Nam cũ, Quảng Ngãi 26/10–5/11/2025, 120 tin; tập HIỆU CHUẨN:
│   │                              được dùng để chỉnh quy tắc và ngưỡng, không báo cáo như số giữ riêng
│   ├── S4-ngap-ha-noi-2025-09/    ngập đô thị Hà Nội sau bão Bualoi 30/9–1/10/2025, 108 tin; tập GIỮ RIÊNG
│   └── S5-anh-kem-tin-2025-11/    tin kèm ảnh trên địa bàn S1, 24 tin, 10 hình vẽ bằng mã; tập PHÁT TRIỂN (F21)
├── reference/
│   ├── teams.json                 8 đội cứu hộ tổng hợp (id uuid4 tất định, ca_no hoặc duong_bo)
│   ├── flood_zones.geojson        10 đa giác ngập minh họa (source = minh_hoa_tong_hop): bằng chứng hiện ra
│   │                              nhưng không tính vào độ tin cậy; dùng cho S5 và kiểm thử
│   ├── flood_zones_emsr848.geojson 584 vùng nước thật từ ảnh Sentinel-1 lúc 05:36 ngày 21/11/2025 (Copernicus EMS,
│   │                              EMSR848 AOI17, đã cắt và đơn giản hóa); chỉ S1 dùng, qua suggested_env
│   ├── rainfall_s1.json           mưa 6 giờ của 11 xã S1, 19–21/11/2025, từ Open-Meteo (CC BY 4.0); số mô hình
│   └── admin_aliases.csv          77 biến thể tên cũ, không dấu, viết tắt -> xã, phường mới, mã, tọa độ
├── sandbox/                       sa bàn nước dâng (F40): nguồn độ cao, mã kiểm; dữ liệu dựng tại máy, không ở Git
└── tools/
    ├── build_s1.py                sinh S1 và reference, tất định (seed 20251119)
    ├── build_s2.py                sinh S2, tất định (seed 20240910); --check chạy bộ kiểm với địa bàn S2
    ├── build_s3.py                sinh S3, tất định (seed 20251027); --check còn tìm câu trùng với S1, S2
    ├── build_s4.py                sinh S4, tất định (seed 20250930)
    ├── build_flood_layer.py       dựng flood_zones_emsr848.geojson từ gói EMSR848 AOI17 tải sẵn, tất định
    ├── cache_rainfall.py          tải mưa theo giờ của S1 từ Open-Meteo một lần; mạng hỏng thì không ghi tệp
    ├── build_s5.py                sinh S5 và vẽ ảnh, tất định (seed 20251224); --draw vẽ lại ảnh
    └── check_scenario.py          kiểm tra định dạng, PII, thẻ, reference, phân bố; chỉ dùng thư viện chuẩn
```

Tên mới, mã xã và tâm đơn vị lấy từ gói `vietnamadminunits` (MIT). Trong `admin_aliases.csv`, `lat, lon` là tâm đơn vị **cũ**, `new_lat, new_lon` là tâm đơn vị mới, `pkg_parse_ok` cho biết gói có tự phân tích đúng biến thể đó không.

## Quy ước PII (bắt buộc)

- **Số điện thoại** chỉ có dạng `0900000xxx` (được viết `0900.000.xxx`). Mọi số khác bị `check_scenario.py` và hook `.claude/hooks/scan_pii.py` chặn.
- **Email** chỉ dùng `@example.com`.
- **Tên người** là cách gọi kèm chữ cái đầu: "ông T.", "anh Q.". Không có họ tên đầy đủ.
- **Không có** đường dẫn mạng xã hội, ảnh hay video thật. Tệp đính kèm dùng đường dẫn giữ chỗ `synthetic://...`; riêng S5 có hình vẽ bằng mã, không có người.
- **Tọa độ hộ dân** là tâm xã cũ cộng nhiễu ngẫu nhiên tối đa 1,5 km, không phải địa chỉ thật.
- Dữ liệu thật của người dân, nếu sau này có, **không** được đặt trong `data/`.

## Lệnh

```bash
export PYTHONIOENCODING=utf-8
# sinh lại S1 và dữ liệu tham chiếu (cần vietnamadminunits)
uv run --no-project --with vietnamadminunits python data/tools/build_s1.py
# kiểm tra; thêm --update-datasheet để ghi lại bảng phân bố vào datasheet.md
uv run --no-project --with vietnamadminunits python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11
```

`check_scenario.py` cũng chạy được bằng `python` thường; khi đó nó bỏ qua bước đối chiếu với `vietnamadminunits`. Mã thoát 0 nghĩa là không có lỗi và mọi phân bố nằm trong mục tiêu của skill.

Kịch bản ngoài địa bàn S1 khai khối `check` trong `scenario.json` (`bbox`, `old_name_patterns`, `phases`) và đường dẫn `reference` riêng; thiếu khối này thì bộ kiểm dùng địa bàn Phú Yên cũ. `cuunan-replay --scenario <mã>` tự lấy địa bàn từ `suggested_env` và `reference/` của kịch bản.

**Ai chỉnh quy tắc, ngưỡng hay lời nhắc thì không mở tin và nhãn của S2, S4.** Xem vai trò từng tập ở `eval/PROTOCOL.md` mục 2. Sinh lại S2–S4 bằng `backend/.venv/Scripts/python.exe data/tools/build_s3.py` (cần venv của backend).

## Thêm kịch bản mới

Làm theo `.claude/skills/tao-kich-ban-phat-lai/SKILL.md`: viết script sinh riêng trong `tools/`, chạy `check_scenario.py` cho tới khi đạt, viết `datasheet.md`, rồi thêm một dòng vào `docs/KHAI-BAO-SU-DUNG-AI.md` (công cụ AI nào sinh, ai rà soát nhãn).

## Giấy phép

Dữ liệu tổng hợp của đội: CC BY 4.0. Dữ liệu đơn vị hành chính: từ `vietnamadminunits` (MIT).
