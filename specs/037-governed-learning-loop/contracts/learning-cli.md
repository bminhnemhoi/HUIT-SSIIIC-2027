# Hợp đồng: lệnh `cuunan-learning` và `cuunan-edge release` (F37)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/learning/cli.py` (điểm vào `cuunan-learning` trong
`backend/pyproject.toml`)

Mọi lệnh đọc cấu hình `CUUNAN_*`, ghi nhật ký quyết định qua F02 với tác nhân là người gọi (`--actor`, kiểm với F26 như phiên đăng nhập dòng
lệnh), in kết quả dạng bảng hay `--json`. Lệnh ghi bị từ chối ở `run_mode = drill` (mã thoát 4).

## 1. Lệnh

| Lệnh | Vai | Việc |
|---|---|---|
| `labels rebuild [--from-seq N]` | `ky_su_ai` | Xóa kho nhãn (hoặc từ `N`) và chiếu lại từ nhật ký; in số nhãn theo loại |
| `labels project-once` | `ky_su_ai` | Chạy bộ chiếu một lần tới đầu nhật ký (dùng khi API không chạy) |
| `batches close --week YYYY-Www` | `ky_su_ai` | Đóng lô của tuần theo xã, rút mẫu, ghi `LABEL:BATCH_CLOSED` |
| `labels exclude --message-id ID --reason phan_doi\|yeu_cau_xoa` | `quan_tri` | Đánh dấu nhãn của tin bị loại trừ (kênh phản đối của F28) |
| `dataset build --purpose huan_luyen\|danh_gia --weeks A..B [--communes ...] --out DIR` | `ky_su_ai` | Dựng tập theo contracts/training-dataset.md; in bảng kê |
| `training record --run-json PATH --gguf PATH` | `ky_su_ai` | Nạp hồ sơ huấn luyện, kiểm mã băm tệp, ghi `TRAINING:RECORDED` |
| `release register --manifest PATH` | `ky_su_ai` | Chép thành phần vào `RELEASE_DIR/<sha256>/`, kiểm giấy phép và mã băm, nạp mô hình vào Ollama; ghi `MODEL:CANDIDATE_REGISTERED` hay `MODEL:CANDIDATE_REFUSED` |
| `release bootstrap-manifest --out PATH` | `ky_su_ai` | In bảng kê của bản khởi đầu (data-model.md mục 6) làm điểm xuất phát cho ứng viên; chỉ có thành phần mô hình của `llm_provider` đang cấu hình |
| `gate RELEASE_ID [--offline]` | `ky_su_ai` | Chạy cổng (contracts/gate-and-shadow.md mục 1) |
| `shadow start RELEASE_ID`, `shadow stop SHADOW_ID --reason`, `shadow report SHADOW_ID` | `ky_su_ai` | Chạy bóng (contracts/gate-and-shadow.md mục 3) |
| `release activate RELEASE_ID --reason` | `hoi_dong_mo_hinh` | Như điểm API `activate` |
| `release rollback [--to RELEASE_ID] --reason` | `hoi_dong_mo_hinh`, `chi_huy` | Như điểm API `rollback`; chạy được khi API dừng (ghi thẳng vào kho và nhật ký) |
| `release revoke RELEASE_ID --reason` | `hoi_dong_mo_hinh` | Thu hồi vì an toàn |
| `release bundle RELEASE_ID --out PATH` | `hoi_dong_mo_hinh` | Gói cho nút: thư mục bản + `approvals.json` + chữ ký (contracts/release-manifest.md mục 4) |
| `drift run --day YYYY-MM-DD` | hệ thống, `ky_su_ai` | Tính số đo trôi dạt của ngày |
| `fairness run --from --to` | hệ thống, `ky_su_ai` | Dựng báo cáo công bằng |

Trên nút biên (thêm vào lệnh của F34, T101):

| Lệnh | Vai | Việc |
|---|---|---|
| `cuunan-edge release list` | `chi_huy` của xã | Bản có trên nút, bản đang chạy |
| `cuunan-edge release install BUNDLE` | `quan_tri` của nút | Kiểm chữ ký và mã băm, chép vào nút; chỉ bật khi máy chủ đã bật bản đó (bản ghi đồng bộ) |
| `cuunan-edge release rollback [--to] --reason` | `chi_huy` của xã | Quay về tại chỗ khi mất mạng; bản ghi đi theo đồng bộ của F34 |

## 2. Mã thoát

| Mã | Ý nghĩa |
|---|---|
| 0 | xong; với `gate`: kết luận `DAT` |
| 1 | lỗi đầu vào (thiếu tệp, sai định dạng) |
| 2 | `gate`: kết luận `DO`; `dataset build`: bộ quét thấy dữ liệu cá nhân hay thiếu cơ sở pháp lý |
| 3 | luật hay ràng buộc chặn (`POLICY_BLOCKED`, `SELF_APPROVAL`, `ROLLBACK_TARGET_INVALID`, …), mã lỗi in ra như contracts/learning-api.md mục 6 |
| 4 | lệnh ghi ở chế độ diễn tập |
| 5 | đăng ký bị từ chối (giấy phép, mã băm, thiếu hồ sơ huấn luyện) |
