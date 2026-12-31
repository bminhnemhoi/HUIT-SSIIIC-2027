# Quickstart: kiểm chứng F27 — Đóng gói, triển khai và CI

Lệnh lấy từ `AGENTS.md` mục 8 cộng các lệnh mới của F27 (đánh dấu "(mới)": chưa có trong kho ngày 10/12/2026, có sau khi làm
việc tương ứng ở `tasks.md`). Trên Windows chạy trong Git Bash và đặt `PYTHONIOENCODING=utf-8`.

## 1. Kiểm thử tự động (máy dev, không cần Docker, không cần mạng)

```bash
cd backend
uv run pytest -q                                   # toàn bộ, gồm thanh an toàn S1 và bộ ca eval/
uv run pytest -q tests/test_check_licenses.py      # AC-F27-02, AC-F27-08 (có sẵn + T020)
uv run pytest -q tests/test_infra_config.py        # (mới, T010) AC-F27-04, AC-F27-06, bước bắt buộc
uv run pytest -q tests/test_llm_cache.py           # (mới, T011) AC-F27-05
uv run pytest -q tests/test_deploy_smoke.py        # (mới, T012) AC-F27-07
uv run pytest -q tests/test_e2e_slice.py           # (mới, T030) AC-F27-03, AC-F27-12
uv run pytest -q tests/test_reset_state.py         # (mới, T031) AC-F27-11
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                                 # phải 0 lỗi
uv run cuunan-replay --json                        # phát lại S1 bằng bộ quy tắc, như job CI
```

Kết quả mong đợi: mọi kiểm thử xanh, trừ `test_gd0_slice_no_p1_stuck` báo `xfail` cho tới khi lỗi "P1 kẹt sau ESCALATED" của
F01, F13 được sửa (khi đó nó XPASS và `strict` buộc gỡ đánh dấu).

Kiểm giấy phép như CI (gốc kho):

```bash
uv export --project backend --no-dev --frozen --no-hashes --no-emit-project > "$TMP/req.txt"
uv run --project backend python tools/check_licenses.py python --only "$TMP/req.txt"
pnpm --dir web licenses list --prod --json | python tools/check_licenses.py node
```

Mong đợi: dòng cuối "… 0 bị cấm, … cần xem." và mã thoát 0.

## 2. Tệp khởi động không đòi bí mật (máy có Docker)

```bash
mv infra/.env infra/.env.bak 2>/dev/null || true   # mô phỏng máy sạch: không có tệp biến môi trường
docker compose -f infra/docker-compose.yml config > /dev/null && echo "OK: không đòi biến"   # AC-F27-04
docker compose -f infra/docker-compose.yml -f infra/docker-compose.pilot.yml --profile pilot config > /dev/null \
  || echo "OK: CSDL thí điểm đòi CUUNAN_DB_PASSWORD"                                         # (mới, T013)
mv infra/.env.bak infra/.env 2>/dev/null || true
```

Chạy toàn bộ như hướng dẫn gốc (máy có Internet, dựng ảnh):

```bash
docker compose -f infra/docker-compose.yml --profile web up --build
```

## 3. Dựng gói trên máy chuẩn bị (có Internet, tối 10/12) — (mới, T015, T016)

```bash
cd web && node scripts/fetch-tiles.mjs --run --assets && cd ..   # việc tải nền của F12, nếu chưa có (cần mạng)
bash infra/offline/build-bundle.sh --out /e/cuunan-demo-20261210 --model qwen3:1.7b
cd /e/cuunan-demo-20261210 && sha256sum -c SHA256SUMS --quiet && cat BUNDLE.txt
```

Nếu chưa làm nóng được bộ đệm: thêm `--rules-only` (bàn trực hiện nhãn `rules`; danh sách cắt giảm ở báo cáo mục 10.1).

## 4. Diễn tập máy sạch, AC-F27-01 — (mới, T017)

1. Máy thứ hai đã bật Docker Desktop, không có mã nguồn hay ảnh của dự án. Chép gói từ USB vào ổ đĩa; ghi thời gian chép riêng.
2. Tắt Wi-Fi và rút cáp mạng.
3. Bấm đồng hồ, chạy:

   ```bash
   bash /d/cuunan-demo-20261210/infra/offline/start.sh
   ```

4. Dừng đồng hồ khi lệnh in "SẴN SÀNG sau mm:ss" và trang http://127.0.0.1:3000 hiện hàng đợi, nhãn OFFLINE và nền bản đồ.
5. Kiểm nền phục vụ được (research R5):

   ```bash
   curl -s http://127.0.0.1:3000/basemap-status                       # {"tiles":true,"labels":true}
   curl -s -o /dev/null -w "%{http_code}\n" -H "Range: bytes=0-15" http://127.0.0.1:3000/tiles/vn-dak-lak.pmtiles   # 206
   ```

6. Phát S1 từ màn Diễn tập (600x), rồi gửi qua biểu mẫu người dân tin thực địa (AC-F27-07):
   `nuoc len toi mai roi, 3 nguoi ket tren noc nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa`. Bấm giờ tới khi sự vụ hiện trong
   hàng đợi; ghi nhãn nguồn và vị trí.
7. Nếu máy diễn tập có `web/` và Playwright đã cài, chạy kiểm thử khói chặn mạng ngoài trên bàn trực của gói. Kiểm thử dùng lại
   máy chủ đang chạy ở cổng 3000 (`reuseExistingServer`), gửi một tin tổng hợp vào phiên (nên chỉ chạy SAU lượt phát), và tự
   BỎ QUA khi không với tới máy chủ: kết quả phải là "1 passed", không phải "skipped". Máy sạch không có công cụ này thì việc
   rút mạng ở bước 2 đã bảo đảm không tải gì từ Internet; kiểm thử khói chạy ở diễn tập ba lượt (mục 5) trên laptop demo.

   ```bash
   cd web && pnpm test:e2e                                           # Playwright, chặn và đếm yêu cầu ra ngoài
   ```

## 5. Diễn tập ba lượt liên tiếp, AC-F27-03 — (T033)

Trên laptop demo theo đường demo đã chốt (gói hoặc chạy trực tiếp), mạng đã rút. Lệnh dưới chạy đủ ba lượt qua API, mỗi lượt
khoảng bốn phút, và ghi số đo từng bước. Lệnh **xóa phiên đang có** trên máy chủ được chỉ ra (nhật ký cũ được cất vào
`ledger-archive/`), nên phải ghi rõ `--may-chu` và `--yes`:

```bash
python -X utf8 tools/dien_tap_ba_luot.py --may-chu http://127.0.0.1:8000 --yes --ra bang-chung-t033
python -X utf8 tools/verify_ledger.py bang-chung-t033/luot-1-nhat-ky.jsonl   # tương tự lượt 2, 3: kiểm độc lập
```

Mỗi lượt gồm: đặt lại, kiểm OFFLINE và phiên trống, phát S1 600×, gửi tin thực địa ở mục 4, đề xuất, chỉ huy duyệt mọi lệnh,
một đội báo nhận rồi báo an toàn, báo cáo nhanh, cán bộ trực lập nháp và chỉ huy duyệt, xuất CAP, xuất và kiểm nhật ký.
Muốn thử trên máy đang phục vụ demo mà không đụng phiên đó thì bật API riêng: `CUUNAN_API_PORT=8101` và `CUUNAN_STATE_DIR`
trỏ tới một thư mục tạm.

Ba điều cần biết khi đọc kết quả:

- CAP chỉ xuất được sau khi chỉ huy duyệt báo cáo (POL-006). Gọi thẳng `/api/reports/cap` khi chưa duyệt trả 403. Đừng chuyển
  đầu ra vào `/dev/null` mà không xem mã trả về.
- P1 thiếu vị trí (`NEED_INFO`) hoặc chờ người xem lại (`REVIEW`) không vào phương án. Lệnh không tính là "kẹt" nhưng liệt kê
  ở `p1_ngoai_phuong_an`; người trực phải gọi lại hoặc xem lại các ca đó.
- Lệnh không thử giao diện và không biết máy đã rút mạng hay chưa. Người diễn tập ghi hai việc này vào biên bản.

Sau ba lượt, chạy kiểm thử khói trình duyệt như mục 4 bước 7. Lượt bị coi là lỗi theo định nghĩa ở spec (Clarifications, câu 2).

## 6. Bảo vệ nhánh, AC-F27-09, AC-F27-17 — (T022, T054)

Chỉ quản trị kho (Vai A) bật được; tài khoản quyền ghi không gọi được lệnh này. Quy tắc nằm ở `.github/ruleset-bao-ve-nhanh.json`,
áp cho `feat/khung-du-an` và `main`: đủ bảy bước trong `.github/required-checks.txt`, một người khác tác giả duyệt, không đẩy thẳng,
không ghi đè lịch sử, không xóa nhánh. Đẩy thêm mã sau khi duyệt thì phải duyệt lại, và người đẩy cuối không tự duyệt được. Quản trị kho chỉ vượt được qua PR, và ghi lý do trong PR đó.

**Trước khi bật:**

1. PR #276 chia job `e2e` thành ba phần và đổi tên hiển thị, nên bước `web e2e (Playwright, máy chủ giả)` không còn. Thêm vào nhánh
   đó một job gộp giữ tên cũ, như job `backend` ở cùng nhánh. Đổi id job chia phần thành `e2e-parts`:

   ```yaml
     e2e:
       name: web e2e (Playwright, máy chủ giả)
       needs: [e2e-parts]
       if: ${{ !cancelled() }}
       runs-on: ubuntu-latest
       steps:
         - run: '[ "${{ needs.e2e-parts.result }}" = success ]'
   ```

2. Báo cả nhóm: từ lúc bật, mọi thay đổi vào hai nhánh phải qua PR. Ngày 31/12/2026 `main` vẫn nhận đẩy thẳng.

**Bật** (hoặc *Settings → Rules → Rulesets → Import a ruleset* rồi chọn tệp):

```bash
gh api -X POST repos/bminhnemhoi/HUIT-SSIIIC-2027/rulesets --input .github/ruleset-bao-ve-nhanh.json
```

**Kiểm** (ai có quyền đọc cũng chạy được):

```bash
for b in feat%2Fkhung-du-an main; do
  gh api "repos/bminhnemhoi/HUIT-SSIIIC-2027/rules/branches/$b" \
    --jq '.[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context'
done
```

Mong đợi: bảy tên cho mỗi nhánh. Điểm `/branches/<nhánh>/protection` chỉ đọc bảo vệ kiểu cũ nên vẫn trả 404 khi dùng ruleset. Sau đó
mở một PR thử có bước đỏ, xác nhận không gộp được rồi đóng. Ngày 31/12/2026 cả hai nhánh trả danh sách rỗng: chưa bật.

## 7. Biên bản

| Ngày | Việc | Máy | Kết quả | Thời gian | Người (vai) |
|---|---|---|---|---|---|
| 10/12/2026 | Đọc mã, chưa dựng thử (Docker không chạy trên máy đối chiếu) | máy dev | AC-F27-01: Chưa | — | Vai E |
| 11/12/2026 | T017, kiểm một phần trên máy sạch | VM Ubuntu, Docker 29.10, chặn mạng ra | Nạp ba ảnh và vùng lưu mô hình, `/basemap-status` có nền và nhãn, truy vấn Range trả 206. Còn phát S1 và gửi tin hiện trường trên máy thứ hai. | 53 giây tới thông báo SẴN SÀNG | Vai E |
| 11/12/2026 | T033, lượt chạy sơ bộ theo ghi nhận issue #42 | laptop demo, OFFLINE, bộ quy tắc | 3/3 lượt qua luồng API. Mỗi lượt có 77 tin, 59 sự vụ, 24 P1, 23 lệnh, 7 sự vụ chưa có đội, nhật ký hợp lệ. Còn kiểm trình duyệt và xác nhận rút mạng. | Khoảng 215 giây/lượt | Vai E |
| 30/12/2026 | T033, lượt 1/3 qua API, **chưa rút mạng** | máy phát triển, API riêng 8101, OFFLINE, SQLite, bộ quy tắc | Đạt. 78 tin (77 của S1, 1 tin thực địa), 60 sự vụ, 23 P1, 19 lệnh, 10 chưa có đội (`THIEU_DOI`), CAP `Exercise`, nhật ký 745 dòng hợp lệ. Ngoài phương án: 1 P1 thiếu vị trí, 1 P1 chờ người xem | 214,7 giây (phát S1 212,8 giây) | Vai E |
| 30/12/2026 | T033, lượt 2/3 qua API, **chưa rút mạng** | máy phát triển, API riêng 8101, OFFLINE, SQLite, bộ quy tắc | Đạt. 78 tin (77 của S1, 1 tin thực địa), 60 sự vụ, 23 P1, 19 lệnh, 10 chưa có đội (`THIEU_DOI`), CAP `Exercise`, nhật ký 745 dòng hợp lệ. Ngoài phương án: 1 P1 thiếu vị trí, 1 P1 chờ người xem | 214,2 giây (phát S1 212,5 giây) | Vai E |
| 30/12/2026 | T033, lượt 3/3 qua API, **chưa rút mạng** | máy phát triển, API riêng 8101, OFFLINE, SQLite, bộ quy tắc | Đạt. 78 tin (77 của S1, 1 tin thực địa), 60 sự vụ, 23 P1, 19 lệnh, 10 chưa có đội (`THIEU_DOI`), CAP `Exercise`, nhật ký 745 dòng hợp lệ. Ngoài phương án: 1 P1 thiếu vị trí, 1 P1 chờ người xem | 215,6 giây (phát S1 212,6 giây) | Vai E |
| 30/12/2026 | T033, kiểm thử khói Chromium sau ba lượt | như trên, web riêng 3101 | `smoke.spec.ts` 6/6 đạt, không bỏ qua ca nào | 16,6 giây | Vai E |
| 30/12/2026 | T016, dựng gói `--rules-only` từ `71c19a00`, **chưa chép ra USB** | máy phát triển, Docker 29.10 trong VM Ubuntu | 0,39 GB, 809 tệp; `sha256sum -c` qua trên ổ máy | Dựng 3 phút 40 giây | Vai E |
| 30/12/2026 | T017, kiểm một phần, **chưa phải máy thứ hai** | Docker lồng trong VM, trống, không mạng | SẴN SÀNG, nền và nhãn, Range 206, OFFLINE. Một lượt S1 2000× qua API cùng số với T033; tin thực địa hiện sau 0,33 giây, P1, Xã Hòa Thịnh. `reset.sh` cất phiên cũ. Chưa mở bằng trình duyệt | 32 giây tới SẴN SÀNG | Vai E |
| | Diễn tập máy sạch (T017), máy thứ hai có Docker Desktop | | | ≤ 10 phút `[Mục tiêu]` | Vai E |
| | Lượt 1/3 (T033), máy thi, đã rút mạng | | | | Vai E |
| | Lượt 2/3 (T033), máy thi, đã rút mạng | | | | Vai E |
| | Lượt 3/3 (T033), máy thi, đã rút mạng | | | | Vai E |

Khi có số đo thật, ghi vào spec ở SC tương ứng dạng `[Đã đo: biên bản quickstart F27, <ngày>]`.

Các dòng 30/12 chưa thay được nghiệm thu T033: máy còn nối mạng và chưa phải máy thi. Trong ba lượt, 334 lần lấy mẫu kết nối
TCP của tiến trình API và web không thấy địa chỉ nào ngoài máy.

Hai dòng 11/12 ghi lại bằng chứng trước nghiệm thu để phân biệt thời gian khởi động gói và thời gian đi hết luồng.
Nguồn cho T017 là ghi chú cùng mã việc trong `tasks.md`. Nguồn cho ba lượt API là
[cập nhật trong issue #42](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/issues/42).

**Xác nhận ngày 31/12/2026:** Hiếu báo đã hoàn thành T016, T017 và T033, nên ba ô việc đã được đánh dấu xong trong `tasks.md`.
Biên bản ở trên vẫn chỉ chứa các phép đo đến ngày 30/12; chưa có số đo, mã băm USB và thời gian của các lượt chạy mới để ghi vào
các dòng còn trống. Không dùng các số đo ngày 30/12 làm bằng chứng cho lượt trên máy thi đã rút mạng.
