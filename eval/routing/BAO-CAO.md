# So sánh phương án của hệ thống với luật "đội gần nhất" khi đường ngập

> **Dữ liệu tổng hợp.** Mạng đường, vùng ngập, đội và sự vụ đều do máy sinh. Không có đường thật, đội thật hay người thật.
> Mọi con số trong tệp này: [Đã đo: 24/12/2026, commit 7059b0cab90e, kịch bản tổng hợp duong-ngap-1]. Không phải tập giữ riêng: hiệu quả ngoài thực địa vẫn là [Mục tiêu].

Tệp do lệnh sinh ra, không sửa tay. Thiết kế phép so chốt trước khi có số: `specs/023-flood-aware-routing/research.md` mục R13.

```bash
uv run cuunan-routing-compare
```

## Đọc nhanh

Trên 40 kịch bản rút ngẫu nhiên. [Đã đo: 24/12/2026, commit 7059b0cab90e, kịch bản tổng hợp duong-ngap-1]. Không phải tập giữ riêng: hiệu quả ngoài thực địa vẫn là [Mục tiêu].

- Số chính, p95 thời gian tới tận nơi có trần 240 phút: đội gần nhất 240,0 phút, phương án của hệ thống 162,2 phút. Chênh lệch -77,8 phút, khoảng tin cậy 95% từ -112,0 tới +0,0: khoảng này chứa 0 nên số chính chưa cho phép kết luận bên nào hơn.
- Tới tận nơi: đội gần nhất 240 trên 264 sự vụ, trung bình có trần 68,5 phút; phương án của hệ thống 253 trên 264 sự vụ, trung bình có trần 51,4 phút.
- Phương án của hệ thống chậm hơn đội gần nhất ở 49 sự vụ, danh sách ở cuối tệp.

## Nguồn và phiên bản

| Thành phần | Nguồn | Phiên bản |
| --- | --- | --- |
| Mạng đường | `mang-duong-tong-hop.json`, dữ liệu tổng hợp | mang-duong-tong-hop:luoi-8x8-1, sha256 3debf219054f |
| Vùng ngập và đoạn đứt | `vung-chan-tong-hop.geojson`, dữ liệu tổng hợp | sha256 c846b96247ec |
| Kịch bản | `kich-ban-duong-ngap.yaml`, 53 kịch bản, 301 sự vụ | duong-ngap-1, sha256 e5c400ef540d |
| Bảng kỹ năng | `dispatch_skills.json` | skills-2026.12.19 |
| Bộ giải | `plan_dispatch` | vroom pyvroom-1.15.2+gio-toi-2 |

Tham số [Mục tiêu]: xe 20,0 km/h, ca nô 12,0 km/h trên đường thẳng × 1,4, 15 phút ở mỗi điểm, nhà cách đường còn đi được tối đa 1.000 m, trần 240 phút cho sự vụ chưa tới tận nơi.

## Kết quả chính: 40 kịch bản rút ngẫu nhiên

[Đã đo: 24/12/2026, commit 7059b0cab90e, kịch bản tổng hợp duong-ngap-1]. Không phải tập giữ riêng: hiệu quả ngoài thực địa vẫn là [Mục tiêu].

264 sự vụ. 0 sự vụ không đội nào trong kịch bản tới tận nơi được dù chọn cách nào; các dòng có trần 240 phút tính trên 264 sự vụ còn lại.

| Chỉ số | A. Đội gần nhất, đường thẳng | B. Đội gần nhất, tuyến tránh ngập | C. Bộ giải, tuyến bỏ qua vùng ngập | D. Bộ giải, tuyến tránh ngập |
| --- | --- | --- | --- | --- |
| Tới tận nơi | 240 | 245 | 244 | 253 |
| Xe chỉ tới mép nước | 2 | 3 | 2 | 0 |
| Giao cho đội không tới được | 8 | 0 | 8 | 0 |
| Chưa giao đội nào | 14 | 16 | 10 | 11 |
| p95 có trần 240 phút | 240,0 | 240,0 | 240,0 | 162,2 |
| Trung bình có trần 240 phút | 68,5 | 62,0 | 58,6 | 51,4 |
| p95 của sự vụ tới tận nơi (phút) | 144,6 | 142,0 | 121,7 | 129,2 |
| Trung vị của sự vụ tới tận nơi (phút) | 35,3 | 33,8 | 30,8 | 29,9 |

Theo từng kịch bản (tổng số phút có trần): D ít hơn A ở 31 kịch bản, nhiều hơn A ở 2, bằng nhau ở 7.

### Phần hơn hoặc kém đến từ đâu

Số âm ở hai chỉ số phút là nhanh hơn. Khoảng tin cậy lấy mẫu lại 2.000 lần theo kịch bản. [Đã đo: 24/12/2026, commit 7059b0cab90e, kịch bản tổng hợp duong-ngap-1]. Không phải tập giữ riêng: hiệu quả ngoài thực địa vẫn là [Mục tiêu].

| Chỉ số | So sánh | Chênh lệch | Khoảng tin cậy 95% | Đọc là |
| --- | --- | --- | --- | --- |
| p95 có trần (phút) | Tổng cộng: D so với A | -77,8 | -112,0 tới +0,0 | chưa kết luận được |
| p95 có trần (phút) | Phần do tránh ngập: D so với C | -77,8 | -104,1 tới +0,0 | chưa kết luận được |
| p95 có trần (phút) | Phần do bộ giải: D so với B | -77,8 | -97,7 tới +0,0 | chưa kết luận được |
| Trung bình có trần (phút) | Tổng cộng: D so với A | -17,1 | -22,9 tới -11,7 | khác 0 |
| Trung bình có trần (phút) | Phần do tránh ngập: D so với C | -7,2 | -11,5 tới -3,6 | khác 0 |
| Trung bình có trần (phút) | Phần do bộ giải: D so với B | -10,6 | -15,4 tới -6,1 | khác 0 |
| Tỷ lệ tới tận nơi (điểm %) | Tổng cộng: D so với A | +4,9 | +2,4 tới +7,6 | khác 0 |
| Tỷ lệ tới tận nơi (điểm %) | Phần do tránh ngập: D so với C | +3,4 | +1,5 tới +5,9 | khác 0 |
| Tỷ lệ tới tận nơi (điểm %) | Phần do bộ giải: D so với B | +3,0 | +0,4 tới +5,8 | khác 0 |

### Xem thêm, không nằm trong thiết kế ban đầu

Hai phép này thêm vào sau khi thấy số lần đầu, nên chỉ để gợi ý chỗ cần cải tiến, không để kết luận. [Đã đo: 24/12/2026, commit 7059b0cab90e, kịch bản tổng hợp duong-ngap-1]. Không phải tập giữ riêng: hiệu quả ngoài thực địa vẫn là [Mục tiêu].

| Chỉ số | A. Đội gần nhất, đường thẳng | B. Đội gần nhất, tuyến tránh ngập | C. Bộ giải, tuyến bỏ qua vùng ngập | D. Bộ giải, tuyến tránh ngập |
| --- | --- | --- | --- | --- |
| P1: trung bình có trần (107 sự vụ) | 39,7 | 33,0 | 37,1 | 28,9 |
| P1: p95 có trần | 103,2 | 85,0 | 111,0 | 78,8 |
| P2: trung bình có trần (157 sự vụ) | 88,1 | 81,8 | 73,3 | 66,8 |
| P2: p95 có trần | 240,0 | 240,0 | 240,0 | 240,0 |
| Sự vụ mà một đội không có lệnh nào tới được sớm hơn | 11 | 1 | 7 | 0 |

## Từng tình huống: 13 kịch bản dựng tay

Nhóm này để xem hệ thống làm gì, không tính vào số chính. [Đã đo: 24/12/2026, commit 7059b0cab90e, kịch bản tổng hợp duong-ngap-1]. Không phải tập giữ riêng: hiệu quả ngoài thực địa vẫn là [Mục tiêu].

| Kịch bản | Tình huống | Sự vụ | A. Đội gần nhất | D. Phương án của hệ thống |
| --- | --- | --- | --- | --- |
| T01 | Có vùng ngập nhưng chưa cắt đường nào | sv-1 (P1) | xe-1, 13,9 phút | xe-1, 13,9 phút |
| T01 | Có vùng ngập nhưng chưa cắt đường nào | sv-2 (P2) | xe-2, 7,9 phút | ca-no-1, 50,0 phút |
| T01 | Có vùng ngập nhưng chưa cắt đường nào | sv-3 (P2) | ca-no-1, 113,6 phút | xe-2, 36,4 phút |
| T02 | Cầu gần nhất ngập, mọi xe phải vòng cầu khác | sv-1 (P1) | xe-1, 39,4 phút | xe-2, 31,3 phút |
| T02 | Cầu gần nhất ngập, mọi xe phải vòng cầu khác | sv-2 (P2) | xe-2, 30,5 phút | xe-1, 10,0 phút |
| T03 | Đội gần nhất ở bên kia cầu ngập, đội xa hơn ở cùng bờ | sv-1 (P1) | xe-1, 39,4 phút | xe-2, 24,1 phút |
| T04 | Thôn bị cô lập, không có ca nô: P1 không đội nào tới được | sv-1 (P1) | xe-1 không tới được | chưa giao đội nào |
| T04 | Thôn bị cô lập, không có ca nô: P1 không đội nào tới được | sv-2 (P2) | xe-2, 9,7 phút | xe-1, 7,3 phút |
| T05 | Thôn bị cô lập, có một ca nô ở xa | sv-1 (P1) | xe-1 không tới được | ca-no-1, 117,8 phút |
| T05 | Thôn bị cô lập, có một ca nô ở xa | sv-2 (P2) | xe-2, 9,7 phút | xe-1, 7,3 phút |
| T06 | Sự vụ trong vùng ngập, chỉ có xe | sv-1 (P1) | xe-2, 5,8 phút, chỉ tới mép nước | xe-2, 5,8 phút, chỉ tới mép nước |
| T06 | Sự vụ trong vùng ngập, chỉ có xe | sv-2 (P2) | xe-1, 6,8 phút | xe-1, 6,8 phút |
| T07 | Sự vụ trong vùng ngập, xe ở gần và ca nô ở xa | sv-1 (P1) | xe-1, 14,5 phút, chỉ tới mép nước | ca-no-1, 73,8 phút |
| T07 | Sự vụ trong vùng ngập, xe ở gần và ca nô ở xa | sv-2 (P2) | ca-no-1, 34,3 phút | xe-1, 8,8 phút |
| T08 | Căn cứ của đội xe gần nhất bị ngập | sv-1 (P1) | xe-1 không tới được | xe-2, 67,4 phút |
| T09 | Ngập cả ba cầu, chỉ có ca nô | sv-1 (P1) | ca-no-1, 17,4 phút | ca-no-1, 17,4 phút |
| T09 | Ngập cả ba cầu, chỉ có ca nô | sv-2 (P1) | ca-no-2, 19,6 phút | ca-no-2, 19,6 phút |
| T09 | Ngập cả ba cầu, chỉ có ca nô | sv-3 (P2) | ca-no-1, 48,6 phút | ca-no-1, 48,6 phút |
| T09 | Ngập cả ba cầu, chỉ có ca nô | sv-4 (P2) | ca-no-2, 68,6 phút | ca-no-2, 68,6 phút |
| T10 | Nhiều sự vụ, ít đội | sv-1 (P1) | xe-1, 13,8 phút | xe-1, 13,8 phút |
| T10 | Nhiều sự vụ, ít đội | sv-2 (P1) | xe-2, 23,2 phút | xe-2, 23,2 phút |
| T10 | Nhiều sự vụ, ít đội | sv-3 (P1) | ca-no-1, 23,1 phút | ca-no-1, 23,1 phút |
| T10 | Nhiều sự vụ, ít đội | sv-4 (P2) | ca-no-1, 97,6 phút | ca-no-1, 97,6 phút |
| T10 | Nhiều sự vụ, ít đội | sv-5 (P2) | chưa giao đội nào | chưa giao đội nào |
| T10 | Nhiều sự vụ, ít đội | sv-6 (P2) | chưa giao đội nào | chưa giao đội nào |
| T10 | Nhiều sự vụ, ít đội | sv-7 (P2) | chưa giao đội nào | chưa giao đội nào |
| T10 | Nhiều sự vụ, ít đội | sv-8 (P2) | chưa giao đội nào | chưa giao đội nào |
| T11 | Hai sự vụ cùng gần một đội | sv-1 (P1) | xe-1, 9,0 phút | xe-2, 22,1 phút |
| T11 | Hai sự vụ cùng gần một đội | sv-2 (P1) | xe-2, 35,2 phút | xe-1, 7,8 phút |
| T12 | Đường đứt rải rác nhiều nơi | sv-1 (P1) | xe-1, 24,4 phút | xe-1, 24,4 phút |
| T12 | Đường đứt rải rác nhiều nơi | sv-2 (P1) | xe-3, 15,2 phút | xe-3, 15,2 phút |
| T12 | Đường đứt rải rác nhiều nơi | sv-3 (P2) | xe-2, 10,4 phút | xe-2, 10,4 phút |
| T12 | Đường đứt rải rác nhiều nơi | sv-4 (P2) | ca-no-1, 59,7 phút | ca-no-1, 99,7 phút |
| T12 | Đường đứt rải rác nhiều nơi | sv-5 (P2) | ca-no-1, 119,1 phút | ca-no-1, 40,3 phút |
| T12 | Đường đứt rải rác nhiều nơi | sv-6 (P2) | chưa giao đội nào | chưa giao đội nào |
| T13 | Sạt lở cần đội có kỹ năng, hai cầu ngập | sv-1 (P1) | xe-2, 42,4 phút | xe-3, 35,2 phút |
| T13 | Sạt lở cần đội có kỹ năng, hai cầu ngập | sv-2 (P2) | xe-1, 10,0 phút | xe-1, 10,0 phút |

## Ca mà phương án của hệ thống chậm hơn đội gần nhất

52 trên 301 sự vụ: chậm hơn quá 0,5 phút, hoặc đội gần nhất tới tận nơi còn phương án của hệ thống thì không. [Đã đo: 24/12/2026, commit 7059b0cab90e, kịch bản tổng hợp duong-ngap-1]. Không phải tập giữ riêng: hiệu quả ngoài thực địa vẫn là [Mục tiêu].

| Sự vụ | Mức | A. Đội gần nhất | D. Phương án của hệ thống | Chậm hơn (phút) |
| --- | --- | --- | --- | --- |
| T01/sv-2 | P2 | xe-2, 7,9 phút | ca-no-1, 50,0 phút | 42,2 |
| T11/sv-1 | P1 | xe-1, 9,0 phút | xe-2, 22,1 phút | 13,1 |
| T12/sv-4 | P2 | ca-no-1, 59,7 phút | ca-no-1, 99,7 phút | 40,0 |
| R01/sv-5 | P2 | xe-3, 19,1 phút | ca-no-2, 24,8 phút | 5,7 |
| R02/sv-4 | P2 | xe-4, 79,6 phút | ca-no-1, 181,8 phút | 102,3 |
| R02/sv-6 | P2 | xe-3, 77,5 phút | xe-2, 85,5 phút | 8,0 |
| R04/sv-2 | P2 | xe-3, 19,6 phút | xe-4, 33,4 phút | 13,8 |
| R05/sv-1 | P2 | ca-no-3, 84,4 phút | ca-no-3, 115,9 phút | 31,4 |
| R05/sv-2 | P2 | ca-no-1, 29,8 phút | ca-no-2, 57,3 phút | 27,5 |
| R05/sv-4 | P2 | xe-3, 11,1 phút | ca-no-3, 50,8 phút | 39,7 |
| R05/sv-6 | P1 | xe-1, 5,2 phút | ca-no-1, 21,1 phút | 15,8 |
| R06/sv-2 | P2 | xe-3, 45,0 phút | ca-no-2, 52,9 phút | 7,9 |
| R09/sv-3 | P1 | xe-4, 31,2 phút | ca-no-1, 33,5 phút | 2,4 |
| R09/sv-8 | P2 | ca-no-2, 49,0 phút | ca-no-3, 69,1 phút | 20,1 |
| R09/sv-9 | P2 | ca-no-1, 65,7 phút | ca-no-2, 142,3 phút | 76,7 |
| R10/sv-1 | P2 | ca-no-2, 52,7 phút | ca-no-3, 103,1 phút | 50,4 |
| R11/sv-4 | P2 | ca-no-1, 55,3 phút | ca-no-2, 62,5 phút | 7,1 |
| R13/sv-4 | P2 | xe-2, 32,8 phút | xe-1, 51,5 phút | 18,7 |
| R14/sv-3 | P2 | ca-no-1, 51,6 phút | ca-no-1, 122,8 phút | 71,2 |
| R14/sv-5 | P1 | xe-3, 14,6 phút | xe-2, 44,4 phút | 29,7 |
| R15/sv-1 | P2 | xe-3, 19,9 phút | xe-4, 29,8 phút | 9,9 |
| R18/sv-1 | P2 | ca-no-1, 153,4 phút | ca-no-1, 168,9 phút | 15,5 |
| R19/sv-6 | P1 | xe-1, 42,2 phút | ca-no-3, 45,0 phút | 2,8 |
| R20/sv-2 | P2 | xe-4, 19,9 phút | xe-2, 21,2 phút | 1,3 |
| R21/sv-6 | P2 | xe-4, 57,2 phút | ca-no-1, 91,3 phút | 34,1 |
| R22/sv-3 | P2 | xe-4, 52,6 phút | ca-no-2, 67,4 phút | 14,7 |
| R24/sv-1 | P2 | xe-2, 20,3 phút | xe-3, 35,0 phút | 14,7 |
| R24/sv-4 | P2 | xe-3, 20,7 phút | xe-4, 43,6 phút | 22,9 |
| R24/sv-5 | P2 | xe-4, 56,5 phút | xe-1, 68,7 phút | 12,3 |
| R25/sv-5 | P1 | xe-3, 14,3 phút | xe-5, 24,2 phút | 9,9 |
| R27/sv-2 | P2 | ca-no-1, 17,9 phút | xe-4, 20,1 phút | 2,1 |
| R27/sv-4 | P2 | xe-5, 8,7 phút | xe-2, 21,6 phút | 12,8 |
| R28/sv-3 | P2 | ca-no-2, 23,0 phút | chưa giao đội nào | không tới tận nơi |
| R29/sv-2 | P2 | xe-3, 44,9 phút | ca-no-2, 142,4 phút | 97,5 |
| R29/sv-5 | P2 | ca-no-2, 66,3 phút | ca-no-1, 81,5 phút | 15,2 |
| R31/sv-7 | P1 | xe-1, 28,4 phút | ca-no-3, 56,8 phút | 28,3 |
| R32/sv-1 | P2 | xe-2, 21,7 phút | ca-no-1, 127,1 phút | 105,4 |
| R32/sv-8 | P1 | xe-5, 14,2 phút | ca-no-2, 20,2 phút | 6,0 |
| R34/sv-4 | P2 | xe-2, 25,6 phút | ca-no-1, 69,2 phút | 43,6 |
| R34/sv-7 | P2 | xe-1, 127,7 phút | ca-no-1, 155,2 phút | 27,5 |
| R35/sv-4 | P1 | xe-4, 47,2 phút | xe-1, 61,5 phút | 14,3 |
| R35/sv-5 | P2 | xe-2, 100,1 phút | xe-3, 107,2 phút | 7,1 |
| R36/sv-1 | P1 | ca-no-1, 30,4 phút | ca-no-1, 46,5 phút | 16,1 |
| R36/sv-4 | P1 | xe-2, 22,0 phút | xe-1, 27,1 phút | 5,1 |
| R36/sv-6 | P2 | ca-no-1, 48,5 phút | ca-no-2, 51,1 phút | 2,6 |
| R36/sv-7 | P2 | xe-1, 55,4 phút | ca-no-3, 60,3 phút | 5,0 |
| R37/sv-5 | P2 | xe-2, 3,0 phút | xe-1, 33,4 phút | 30,5 |
| R38/sv-1 | P2 | ca-no-1, 20,9 phút | xe-3, 28,6 phút | 7,7 |
| R39/sv-1 | P2 | ca-no-1, 27,6 phút | ca-no-1, 45,7 phút | 18,1 |
| R39/sv-4 | P1 | xe-1, 20,4 phút | xe-4, 30,1 phút | 9,6 |
| R40/sv-1 | P2 | xe-5, 67,3 phút | ca-no-2, 76,2 phút | 8,9 |
| R40/sv-5 | P2 | xe-1, 44,5 phút | xe-5, 86,0 phút | 41,5 |

## Sự vụ không đội nào tới tận nơi được

2 sự vụ, giống nhau với mọi cách chọn đội. [Đã đo: 24/12/2026, commit 7059b0cab90e, kịch bản tổng hợp duong-ngap-1]. Không phải tập giữ riêng: hiệu quả ngoài thực địa vẫn là [Mục tiêu].

| Sự vụ | A. Đội gần nhất | D. Phương án của hệ thống |
| --- | --- | --- |
| T04/sv-1 | xe-1 không tới được | chưa giao đội nào |
| T06/sv-1 | xe-2, 5,8 phút, chỉ tới mép nước | xe-2, 5,8 phút, chỉ tới mép nước |

## Giới hạn

- Đường là lưới giả, xe đi mọi đoạn cùng một tốc độ. Đường thật có đường lớn, đường nhỏ và cầu hẹp.
- Ca nô được coi là đi thẳng tới mọi nơi, kể cả chỗ khô, vì bộ giải đang tính như vậy. Điều này làm mọi cách chọn đội trông tốt hơn thực tế ở sự vụ giao cho ca nô.
- Xe tới mép nước chưa phải là tới người bị nạn, nên không tính là tới nơi. Bộ giải ưu tiên đội tới tận nơi; luật đội gần nhất trên tuyến tránh ngập (B) vẫn coi thời gian tới mép như thời gian tới nơi khi chọn đội.
- Bộ giải theo giờ tới nơi (24/12/2026) được làm trên chính bộ kịch bản `kich-ban-duong-ngap.yaml`, nên số của C và D trên bộ này không phải bằng chứng độc lập. Số trên bộ kịch bản chưa xem ở `eval/routing/BAO-CAO-GIO-TOI.md`.
- Giải lại 10 lần trên cùng đầu vào, phương án của hệ thống không đổi ở kịch bản nào. Số lần này chưa đủ để nói là luôn như vậy.
- Phép so chỉ xét một lần lập phương án. Ngoài đời, đội không tới được sẽ báo lại và người trực đề xuất lại.
