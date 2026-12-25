# Hợp đồng: nhịp kết nối của xã (F33, dùng chung với F34)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/province/link.py`

## 1. Giao diện

```text
CommuneLinkSource
  beats() -> AsyncIterator[Heartbeat]       # luồng nhịp của mọi xã thuộc phạm vi triển khai
  kind: Literal["edge", "sim"]

Heartbeat
  commune_code: str      # cấp xã, có trong cây OrgUnit
  node_id: str           # mã nút biên (F34) hoặc "sim-<mã xã>"
  seq: int               # tăng dần theo node_id
  sent_at: datetime      # có múi giờ, theo đồng hồ của nút
```

Bản thật (`edge`) đọc nhịp do nút biên F34 gửi lên hệ thống chung; bản mô phỏng (`sim`) phát nhịp theo kịch bản ở
`data/province_sim/link_scenario.json` và theo lệnh bật tắt của `POST /api/province/sim/communes/{commune_code}:link`. Chọn bằng
`CUUNAN_COMMUNE_LINK`.

## 2. Trình theo dõi (`LinkTracker`)

- Chu kỳ nhịp mong đợi 30 giây `[Mục tiêu]` (`CUUNAN_PROVINCE_BEAT_S`); một nhịp "lỡ" khi quá 1,5 chu kỳ không có nhịp mới.
- `ket_noi` → `chap_chon` khi lỡ 1 nhịp; → `mat_ket_noi` khi lỡ 3 nhịp liên tiếp; về `ket_noi` sau 3 nhịp đúng hạn liên tiếp.
- Nhịp có `seq` nhỏ hơn hoặc bằng `seq` đã thấy bị bỏ (gửi lại, đảo thứ tự). Nhịp của `commune_code` lạ bị bỏ và đếm.
- Mỗi lần đổi trạng thái: cập nhật `CommuneLinkStatus`, phát `province.link`. Đồng hồ dùng đồng hồ của máy chủ, không dùng `sent_at`.

## 3. Bộ kiểm thử hợp đồng (`backend/tests/test_commune_link_contract.py`)

Tham số hóa theo nguồn: `commune_link_sim` chạy trong CI; `commune_link_edge` đánh dấu `real`, chỉ chạy trên môi trường thử có nút biên.

| Ca | Mong đợi |
|---|---|
| Nhịp đều | `ket_noi` suốt |
| Lỡ 1 rồi có lại | `chap_chon` rồi về `ket_noi` sau 3 nhịp đúng hạn |
| Lỡ 3 liên tiếp | `mat_ket_noi`, `since` là lúc nhịp thứ ba bị lỡ |
| Chập chờn (lỡ 1, đúng 1, lặp 10 lần) | Không bao giờ `mat_ket_noi`; số lần đổi trạng thái ≤ 2 |
| Nhịp gửi lại, đảo thứ tự | Bị bỏ, không làm trạng thái đổi |
| Nhịp của xã lạ | Bị bỏ, bộ đếm tăng |
| Bản mô phỏng | Không mở kết nối mạng ra ngoài; `source = "sim"` |

## 4. Báo cáo của bản thật

`uv run pytest -m real tests/test_commune_link_contract.py --source edge --report ../infra/edge/commune-link-contract.json`. Báo cáo ghi
nguồn, mã commit, ngày, ca đạt và không đạt. `CUUNAN_COMMUNE_LINK=edge` chỉ được nhận khi báo cáo đạt mọi ca và trùng mã commit đang
chạy, cùng cách bật kênh có điều kiện của F30.
