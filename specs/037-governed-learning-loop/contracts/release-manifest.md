# Hợp đồng: bảng kê bản phát hành, thư mục bản, bộ phân giải, gói cho nút (F37)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/learning/release.py`, `resolver.py`, `bundle.py`

## 1. Bảng kê (`manifest.json`)

```json
{
  "schema": "cuunan.release/v1",
  "components": [
    {"kind": "fusion_params", "name": "dedup", "sha256": "…", "license": "LicenseRef-cuunan", "path": "fusion.json", "opaque": false},
    {"kind": "llm_cloud", "name": "anthropic:claude-haiku-5-5", "sha256": "<sha256 của chuỗi tên>", "license": "LicenseRef-provider-terms", "path": null, "opaque": true},
    {"kind": "llm_local", "name": "extract-gemma4-e4b-ft1", "sha256": "<sha256 của tệp GGUF>", "license": "Apache-2.0", "path": "model.gguf", "opaque": false, "training_run_id": "tr-…"},
    {"kind": "prompt", "name": "extract", "sha256": "…", "license": "LicenseRef-cuunan", "path": "prompt.json", "opaque": false},
    {"kind": "triage_params", "name": "mcda", "sha256": "…", "license": "LicenseRef-cuunan", "path": "triage.json", "opaque": false}
  ],
  "ruleset_version": "rules-2026.12.09",
  "policy_version": "…"
}
```

- `components` sắp xếp theo `(kind, name)`. Mã băm của bản = SHA-256 của JSON chuẩn hóa (khóa sắp xếp, phân cách `,` `:` không khoảng trắng,
  UTF-8, không xuống dòng cuối) của đối tượng `{"schema", "components"}`; `ruleset_version`, `policy_version` không tham gia.
- `prompt.json`: `{"version", "system", "output_schema"}`; `output_schema` là JSON Schema của `LlmFields`. Thành phần `prompt` có thêm trường
  `schema_sha256` để phân loại thay đổi (research.md R-13).
- `triage.json`: `{"weights": {L,V,W,R,N,I}, "p2_min_u", "wait_saturate_min", "model_version"}`; tổng trọng số = 1 (sai số 1e-9).
- `fusion.json`: `{"key_weights", "group_mismatch_penalty", "count_mismatch_penalty", "radius_m", "window_min", "text_threshold"}`.
- Giấy phép: `LicenseRef-cuunan` cho tệp của dự án; `LicenseRef-provider-terms` cho mô hình đám mây; còn lại theo SPDX và danh sách cho phép
  của `tools/check_licenses.py`. Thành phần có `NC`, `AGPL`, `GPL`, `SSPL`, `Elastic`, hay không rõ bị từ chối khi đăng ký (AC-F37-31).
- `llm_local` có `training_run_id` thì `training record` phải có trước, `output.gguf_sha256` khớp `sha256` (AC-F37-36).

## 2. Thư mục bản

```text
RELEASE_DIR/<sha256>/
  manifest.json
  prompt.json  triage.json  fusion.json  model.gguf (nếu có)
  the-mo-hinh.md            # sinh ở bước 8 của cổng
  gate/<gate_id>/…          # tệp kết quả cổng (đường dẫn và mã băm ghi trong GateStep)
```

Thư mục chỉ đọc sau khi đăng ký (quyền tệp); `release register` từ chối khi thư mục đã có với nội dung khác. Không xóa thư mục của bản
từng `DA_DUYET` trừ khi đã `THU_HOI_AN_TOAN` và quá hạn lưu.

## 3. Bộ phân giải (`ReleaseResolver`)

- `current(site="server") -> ReleaseComponents`: đọc `model_release_active.version`; khác bộ nhớ đệm thì nạp thư mục bản, kiểm lại mã băm
  từng tệp (sai thì giữ bản cũ, ghi nhật ký vận hành và trả `load_error` ở `GET /api/learning/active`).
- Người gọi lấy `ReleaseComponents` một lần ở đầu mỗi tin và truyền xuống trích xuất, gộp trùng, xếp mức (T009).
- `CUUNAN_RELEASE_OVERRIDE=<sha256>` thay bản đang chạy trong tiến trình hiện tại; chỉ chấp nhận khi `run_mode` ≠ `ops` hoặc tiến trình là tiến
  trình con của cổng (biến `CUUNAN_GATE_CHILD=1` do cổng đặt).
- Bảng rỗng: trả bản khởi đầu, `release_id = None`, `bootstrap = True`.

## 4. Gói cho nút biên

```text
<release_id>.bundle/
  release/…                 # bản sao thư mục bản
  approvals.json            # {"release_id", "sha256", "approvals": [{approver_id, approver_name, at}], "change_class", "gate_id"}
  signature.ed25519         # chữ ký Ed25519 trên SHA-256 của (manifest.json ‖ approvals.json), dạng base64
  signer.pub                # khóa công khai; nút so với khóa đã ghim lúc cài (F34)
```

Nút từ chối gói khi: chữ ký sai; khóa không phải khóa đã ghim; mã băm thư mục khác `approvals.json`; số người duyệt thiếu theo
`change_class`; máy chủ chưa có bản ghi `MODEL:ACTIVATED` (đã đồng bộ) cho bản đó (AC-F37-27). Nút giữ 2 bản đã duyệt gần nhất `[Mục tiêu]`.
