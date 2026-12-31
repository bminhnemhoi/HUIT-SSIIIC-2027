# Dữ liệu sa bàn nước dâng (F40)

Sa bàn trả lời câu "nước lên thêm X cm thì vùng nào ngập" bằng một quy tắc: một điểm ngập ở mực `s` khi độ cao của nó so với
lòng sông gần nhất (HAND) không quá `s`. Thư mục này giữ cấu hình nguồn và mã kiểm; dữ liệu dựng ra **không nằm trong Git**.

## Dựng trên một máy (một lần, cần mạng để tải 116 MB)

```bash
cd backend
uv run python ../data/tools/sandbox/fetch_dem.py    # tải 4 ô độ cao vào data/sandbox/raw/, đối chiếu sha256
uv run python ../data/tools/sandbox/build.py        # khoảng 40 giây, chạy không cần mạng
```

Kết quả: `data/sandbox/build/` (máy chủ đọc) và `web/public/sandbox/` (trình duyệt đọc; phải có **trước** khi `pnpm build`).
Tổng khoảng 60 MB. Muốn mang sang máy khác thì gom bốn tệp ghi trong `CHECKSUMS.txt` và `data/sandbox/build/manifest.json` vào
một thư mục, rồi ở máy kia chạy `fetch.py --from <thư mục đó>`: tệp nào lệch mã kiểm thì dừng, không chép gì. Thiếu dữ liệu thì chỉ màn hình sa bàn báo thiếu, bàn trực chạy bình thường.

## Nguồn

Copernicus DEM GLO-30, bốn ô N12–N13, E108–E109. Giấy phép, câu ghi nguồn và câu miễn trừ nguyên văn ở
`sources.toml`; bộ dựng từ chối nguồn không có giấy phép hoặc câu ghi nguồn. Đây là mô hình **bề mặt** (đo cả mái nhà, tán cây).

## Cách dựng

1. Ghép ô, cắt theo khung khu vực cộng 5 km. Lưới giữ nguyên 1 giây cung, kinh vĩ độ; diện tích ô tính theo vĩ độ.
2. Loang từ mép lưới và mặt biển theo độ cao tăng dần để vùng trũng kín có đường ra, hướng chảy D8, cộng dồn diện tích thượng lưu.
3. Lòng sông là ô có thượng lưu từ 5 km², cộng mặt hồ và mặt sông rộng (nguồn ghi một độ cao cho cả mặt nước nên nhận ra
   được). Dọc lòng sông độ cao không tăng khi đi xuôi dòng. HAND của một ô là chênh cao với ô lòng sông đầu tiên mà nước từ đó
   chảy tới. Biển và ô trống không có HAND.
4. Xuất lưới HAND (cm), địa hình và HAND dạng ô ảnh, bản kê kèm sha256. Cùng đầu vào thì cùng lưới, đổi một bit là lệch mã kiểm.

Mã dựng viết bằng numpy và Pillow, hai thư viện máy chủ đã có, nên kiểm thử chạy được trên CI (`backend/tests/test_sandbox_build.py`
dùng thung lũng nhân tạo có đáp số biết trước).

## Đo với lũ thật

So với vùng ngập Copernicus EMS EMSR848 quan sát ở Đông Hòa (cửa sổ 109,25–109,41 Đông, 12,90–13,07 Bắc), chỉ số trùng khớp
(diện tích giao chia diện tích hợp) ở mực khớp nhất:

| Ngày quan sát | Đang dùng: ngưỡng 5 km², có mặt hồ | 5 km², chưa có mặt hồ | 1 km², chưa có mặt hồ | Mặt nước phẳng nằm ngang |
|---|---|---|---|---|
| 20/11/2025 | 0,75 ở mực 570 cm | 0,76 ở mực 630 cm | 0,71 | 0,77 |
| 22/11/2025 | 0,72 ở mực 530 cm | 0,73 ở mực 590 cm | 0,68 | 0,75 |
| 26/11/2025 | 0,38 ở mực 310 cm | 0,37 ở mực 310 cm | 0,33 | 0,58 |

Đọc bảng này cho đúng:

- Mực khớp nhất được chọn trên chính lớp đang so, nên đây là độ khớp hình dạng, không phải độ chính xác của một dự báo.
- Ở đồng bằng phẳng sát biển, mặt nước nằm ngang khớp ngang hoặc hơn HAND. HAND được giữ vì khu vực còn có sông dốc: một
  mặt nước nằm ngang chạm tới bãi sông ở thượng nguồn thì phải nhấn chìm hạ lưu hàng chục mét.
- Coi mặt hồ là lòng dẫn không làm hình khớp hơn ở Đông Hòa, nhưng không có nó thì một phần hồ sông Hinh hiện ra như đất cao.
- Khi nước rút (26/11), nước đọng trong ô trũng không theo mực sông nên cả hai cách đều khớp kém.

Lớp ngập **minh họa** của kịch bản S1 vẽ quanh tâm xã, trùm cả đồi: chỉ số chỉ 0,21 và tăng tới mép thang tìm. Hệ thống ghi "chưa
hiệu chỉnh" và lấy 0 cm là mực lòng sông. Có lớp quan trắc (`CUUNAN_FLOOD_LAYER_FILE`) thì mực nền tự tính lại.

## Giới hạn

Không có thời gian, dòng chảy, lưu lượng, đê, cống, triều. Sai số độ cao cấu hình 1,5 m `[Mục tiêu]` nên mọi số đi kèm khoảng. Kết
quả chỉ để chuẩn bị rà soát hộ, không phải dự báo và không phải đầu vào của xếp ưu tiên hay điều động.
