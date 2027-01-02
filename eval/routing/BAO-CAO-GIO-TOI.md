# Bộ giải theo giờ tới nơi so với bộ giải trước đó

> **Dữ liệu tổng hợp.** Mạng đường, vùng ngập, đội và sự vụ đều do máy sinh. Không có đường thật, đội thật hay người thật. Hiệu quả ngoài thực địa vẫn là [Mục tiêu].

Tệp do lệnh sinh ra, không sửa tay. Mục tiêu và cách đo chốt trước khi có số: `specs/014-dispatch-proposal/research.md` quyết định 6.

```bash
uv run python ../eval/arrival_compare.py --scenarios ../eval/routing/kich-ban-gio-toi.yaml
```

Bộ giải cũ: commit b6561bab. Kịch bản: 60 kịch bản rút ngẫu nhiên, `kich-ban-gio-toi.yaml`, sha256 a499cd522e96. Mỗi bộ giải chạy 5 lần trên mỗi kịch bản; bộ giải cũ lấy trung bình các lần. Sự vụ chưa tới tận nơi tính 240 phút. Khoảng tin cậy 95%: lấy mẫu lại 2.000 lần theo kịch bản.

## Số đo

[Đã đo: 24/12/2026, commit bf7076817ee8, dữ liệu tổng hợp, kịch bản duong-ngap-2]

| Chỉ số | Bộ giải cũ | Bộ giải mới | Đội gần nhất | Mới trừ cũ | Mới trừ gần nhất |
| --- | --- | --- | --- | --- | --- |
| P1, trung bình (149 sự vụ, phút) | 30,3 | 27,5 | 29,3 | -2,8 (-5,5 tới -0,7) | -1,8 (-5,0 tới -0,2) |
| P1, p95 (149 sự vụ, phút) | 82,7 | 68,4 | 68,1 | -14,4 (-40,5 tới +0,0) | +0,3 (-14,1 tới +6,8) |
| P2, trung bình (225 sự vụ, phút) | 61,5 | 59,5 | 67,4 | -2,0 (-5,6 tới +1,8) | -7,9 (-11,1 tới -4,9) |
| P2, p95 (225 sự vụ, phút) | 188,1 | 193,6 | 240,0 | +5,4 (-45,7 tới +45,0) | -46,4 (-86,4 tới +0,0) |
| Mọi sự vụ, trung bình (374 sự vụ, phút) | 49,1 | 46,7 | 52,2 | -2,3 (-4,4 tới -0,3) | -5,5 (-7,9 tới -3,3) |
| Mọi sự vụ, p95 (374 sự vụ, phút) | 141,5 | 139,5 | 182,1 | -2,0 (-35,1 tới +22,6) | -42,6 (-94,5 tới -16,0) |

Dòng đầu là số chính. Số âm là nhanh hơn.

Trần 240 phút làm một sự vụ chuyển từ chưa tới sang tới nơi nặng hơn nhiều phút đi nhanh hơn. Chỉ tính 148 P1 tới tận nơi ở cả hai bộ giải: mới trừ cũ -1,9 phút (-3,9 tới -0,4).

## Số sự vụ

[Đã đo: 24/12/2026, commit bf7076817ee8, dữ liệu tổng hợp, kịch bản duong-ngap-2]

| Kết quả | Bộ giải cũ | Bộ giải mới | Đội gần nhất |
| --- | --- | --- | --- |
| P1: Tới tận nơi | 148 | 149 | 148 |
| P1: Xe chỉ tới mép nước | 1 | 0 | 1 |
| P1: Giao cho đội không tới được | 0 | 0 | 0 |
| P1: Chưa giao đội nào | 0 | 0 | 0 |
| P2: Tới tận nơi | 215 | 216 | 211 |
| P2: Xe chỉ tới mép nước | 1 | 0 | 1 |
| P2: Giao cho đội không tới được | 0 | 0 | 0 |
| P2: Chưa giao đội nào | 9 | 9 | 13 |

## Ca chậm hơn so với bộ giải cũ

Lệch quá 0,5 phút so với bộ giải cũ: 28 sự vụ tới chậm hơn, trong đó 3 P1; 41 sự vụ tới sớm hơn, trong đó 8 P1. [Đã đo: 24/12/2026, commit bf7076817ee8, dữ liệu tổng hợp, kịch bản duong-ngap-2]

| Sự vụ | Mức | Bộ giải cũ | Bộ giải mới | Chậm hơn (phút) |
| --- | --- | --- | --- | --- |
| G50/sv-9 | P2 | xe-2, 16,2 phút | chưa giao đội nào | 223,8 |
| G25/sv-3 | P2 | xe-2, 24,4 phút | ca-no-2, 194,3 phút | 169,9 |
| G44/sv-3 | P2 | xe-2, 34,8 phút | ca-no-1, 190,6 phút | 155,8 |
| G08/sv-2 | P2 | xe-3, 82,8 phút | ca-no-1, 170,6 phút | 87,8 |
| G21/sv-1 | P2 | xe-3, 19,0 phút | ca-no-1, 102,6 phút | 83,7 |
| G25/sv-4 | P2 | ca-no-2, 85,9 phút | ca-no-1, 138,7 phút | 52,8 |
| G19/sv-2 | P2 | ca-no-1, 38,8 phút | ca-no-2, 91,4 phút | 52,6 |
| G19/sv-4 | P2 | ca-no-2, 32,5 phút | ca-no-1, 81,5 phút | 48,9 |
| G60/sv-6 | P2 | xe-3, 34,6 phút | ca-no-3, 72,2 phút | 36,0 |
| G55/sv-1 | P2 | xe-2, 77,1 phút | ca-no-2, 110,9 phút | 33,8 |
| G46/sv-5 | P2 | ca-no-1, 30,5 phút | ca-no-2, 62,6 phút | 32,1 |
| G12/sv-4 | P2 | xe-3, 67,8 phút | xe-1, 99,8 phút | 32,1 |
| G34/sv-7 | P2 | xe-5, 25,6 phút | ca-no-1, 54,8 phút | 29,2 |
| G55/sv-5 | P2 | xe-5, 37,5 phút | xe-1, 64,3 phút | 26,7 |
| G28/sv-2 | P2 | ca-no-1, 41,0 phút | xe-5, 62,0 phút | 21,0 |
| G50/sv-6 | P1 | xe-1, 27,3 phút | xe-2, 47,6 phút | 20,3 |
| G46/sv-4 | P2 | ca-no-2, 64,6 phút | ca-no-2, 81,0 phút | 16,3 |
| G26/sv-7 | P2 | xe-5, 22,4 phút | xe-2, 32,5 phút | 10,1 |
| G21/sv-7 | P2 | ca-no-1, 143,8 phút | ca-no-1, 153,6 phút | 9,8 |
| G46/sv-3 | P2 | ca-no-2, 132,1 phút | ca-no-1, 140,9 phút | 8,9 |
| G39/sv-6 | P1 | xe-2, 10,4 phút | ca-no-2, 18,9 phút | 8,6 |
| G31/sv-9 | P2 | xe-4, 47,1 phút | xe-3, 54,9 phút | 7,8 |
| G42/sv-4 | P2 | xe-4, 4,3 phút | xe-1, 11,8 phút | 7,5 |
| G29/sv-3 | P2 | xe-1, 19,4 phút | xe-2, 26,5 phút | 7,1 |
| G60/sv-3 | P2 | xe-1, 46,1 phút | xe-2, 51,5 phút | 7,0 |
| G04/sv-9 | P2 | xe-1, 26,8 phút | xe-4, 32,8 phút | 6,0 |
| G46/sv-2 | P2 | ca-no-1, 195,0 phút | ca-no-2, 199,2 phút | 4,2 |
| G12/sv-2 | P1 | ca-no-1, 17,2 phút | xe-3, 19,4 phút | 2,1 |

## Giải lại và thời gian giải

[Đã đo: 24/12/2026, commit bf7076817ee8, dữ liệu tổng hợp, kịch bản duong-ngap-2]

- Bộ giải cũ: đổi phương án giữa 5 lần giải ở 1 trên 60 kịch bản (G60); mỗi lần giải trung vị 15 mili giây, lâu nhất 329 mili giây.
- Bộ giải mới: đổi phương án giữa 5 lần giải ở 0 trên 60 kịch bản; mỗi lần giải trung vị 12 mili giây, lâu nhất 42 mili giây.
