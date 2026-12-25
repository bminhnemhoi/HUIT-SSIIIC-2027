# Hợp đồng: điểm nội bộ cho kho nhãn, rà mẫu, phát hành và giám sát (F37)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/learning/api.py` (gắn vào `cuunan-api`)

Mọi điểm dưới `/api/learning/*` đòi danh tính và thao tác theo bảng quyền của F26; từ chối thì 403 và `AUTH:TU_CHOI`. Thân lỗi theo RFC 9457
(`application/problem+json`, trường `code` như mục 6). Không điểm nào trả văn bản tin chưa che, số liên lạc hay họ tên người dân.

## 1. Thao tác và vai (đề nghị chủ F26 thêm, T020)

| Thao tác | `hoi_dong_mo_hinh` | `ky_su_ai` | `kiem_nhan` | `chi_huy` | `quan_tri` |
|---|---|---|---|---|---|
| `learning.label.read` | có | có | có | — | — |
| `learning.batch.review` | — | — | có | — | — |
| `learning.dataset.build` | — | có | — | — | — |
| `learning.release.propose` | — | có | — | — | — |
| `learning.release.read` | có | có | — | có | có |
| `learning.release.approve` | có | — | — | — | — |
| `learning.release.activate` | có | — | — | — | — |
| `learning.release.rollback` | có | — | — | có (phiên đang dùng vai `chi_huy`) | — |
| `learning.release.revoke` | có | — | — | — | — |
| `learning.monitor.read` | có | có | — | — | có |
| `learning.config.set` | — | — | — | — | có (cần hội đồng duyệt) |

Ba vai `hoi_dong_mo_hinh`, `ky_su_ai`, `kiem_nhan` không gắn phạm vi xã; chỉ `quan_tri` cấp bằng lệnh, như mọi vai khác. Một tài khoản có thể
giữ nhiều vai, nhưng một phiên chỉ dùng một vai hiệu lực; thao tác nào cũng kiểm theo vai hiệu lực của phiên. Các ràng buộc "khác người"
(mục 2: người rà khác người sửa; mục 3: người duyệt khác người đề nghị) kiểm theo mã người dùng thật của tài khoản, không theo vai.
Ô "có (phiên đang dùng vai `chi_huy`)" của `learning.release.rollback` nghĩa là phiên đang dùng vai hiệu lực `chi_huy`; không dùng lịch
trực của F33 và không có dòng quyền riêng cho "đang trực". "Cần hội đồng duyệt" của `learning.config.set` là bước nghiệp vụ của F37, không
phải một vai trong bảng quyền.

Bảng trên áp dụng ở máy chủ. Trên nút biên, `cuunan-edge release rollback` chỉ chạy với tài khoản `chi_huy` của xã đó, dùng mã người thật,
vì nút chỉ giữ tài khoản của xã mình và `hoi_dong_mo_hinh` không gắn xã (contracts/learning-cli.md). `hoi_dong_mo_hinh` quay về từ máy
chủ bằng `learning.release.revoke`; nút tự áp dụng nếu bản trước còn trong hai bản đang giữ.

## 2. Kho nhãn và rà mẫu

| Điểm | Thao tác | Kết quả |
|---|---|---|
| `GET /api/learning/labels?kind=&commune=&week=&source=&status=` | `learning.label.read` | Danh sách nhãn (mục 2.1 của data-model.md), phân trang theo `ledger_seq`; không trả `message_ids` |
| `GET /api/learning/labels/stats` | `learning.label.read` | Số nhãn theo loại, nguồn, trạng thái, xã, tuần; độ trễ bộ chiếu (`ledger_head - last_seq`) |
| `GET /api/learning/batches?status=` | `learning.label.read` | Lô và trạng thái |
| `POST /api/learning/batches/{id}/claim` | `learning.batch.review` | Giao lô cho người gọi; 409 `REVIEWER_IS_EDITOR` khi người gọi có trong `editor_ids` |
| `GET /api/learning/batches/{id}/sample` | `learning.batch.review` | Các mục mẫu: văn bản đã che, giá trị máy, giá trị người, loại, trường; chỉ người đã nhận lô |
| `POST /api/learning/batches/{id}/sample/{label_id}` | `learning.batch.review` | Thân `{verdict: "dung"\|"sai"\|"khong_ro", note}`; chấm mục cuối thì tính `wrong_rate` và đổi trạng thái lô |

**Đang chạy từ 24/12/2026** (bản rút gọn, chưa có kho nhãn; mã ở `backend/src/cuunan/service/label_export.py`):

| Điểm | Quyền | Kết quả |
|---|---|---|
| `GET /api/learning/labels/export` | `ledger.export` (chỉ huy, quản trị) | Tệp JSONL chỉ dùng nội bộ. Dòng đầu `kind = "summary"`, mỗi dòng sau là một nhãn theo thứ tự nhật ký. Mọi dòng, kể cả dòng đầu, có `status = NHAN_VAN_HANH_CHUA_RA`. Ghi đúng một `EXPORT` (`report = nhan_van_hanh`) |
| `GET /api/learning/labels/stats` | `ledger.export` | Số lần sửa theo loại, trường, phiên bản quy tắc và nguồn; mỗi nhóm kèm số thứ tự bản ghi làm bằng chứng và một câu gợi ý nên xem lại gì. Không ghi nhật ký, không đổi quy tắc hay mức nào |

Cả hai trả 409 khi chuỗi nhật ký đứt (không có tệp, không ghi `EXPORT`) hoặc khi người gọi còn ca chưa chốt ở chế độ đánh giá độc lập.
Tài khoản theo xã chỉ nhận nhãn của sự vụ mình được xem. Chưa có tham số lọc, phân trang và độ trễ bộ chiếu.

## 3. Bản phát hành

| Điểm | Thao tác | Kết quả |
|---|---|---|
| `GET /api/learning/releases?status=` | `learning.release.read` | Danh sách bản: mã, trạng thái, loại thay đổi, người đề nghị, kết luận cổng mới nhất, trạng thái chạy bóng |
| `GET /api/learning/releases/{id}` | `learning.release.read` | Bảng kê, kết quả cổng theo bước (contracts/gate-and-shadow.md), báo cáo bóng, thẻ mô hình, người duyệt, các lần bật |
| `GET /api/learning/releases/{id}/actions` | `learning.release.read` | Thao tác hiện có cho người gọi, tính ở máy chủ: tập con của `duyet`, `tu_choi`, `bat`, `quay_ve`, `thu_hoi` |
| `POST /api/learning/releases/{id}/approve` | `learning.release.approve` | Thân `{reason}`; 409 `GATE_NOT_PASSED`, `SHADOW_INCOMPLETE`, `SELF_APPROVAL`, `ALREADY_DECIDED` |
| `POST /api/learning/releases/{id}/reject` | `learning.release.approve` | Thân `{reason}` (bắt buộc); `BI_TU_CHOI` |
| `POST /api/learning/releases/{id}/activate` | `learning.release.activate` | Tạo `ProposedAction` `BAT_BAN_PHAT_HANH`, qua luật (contracts/activation-and-policy.md); trả `ReleaseActivation` |
| `POST /api/learning/rollback` | `learning.release.rollback` | Thân `{target_release_id?, reason}`; rỗng thì về bản `DA_THAY` gần nhất; qua luật; trả `ReleaseActivation` |
| `POST /api/learning/releases/{id}/revoke` | `learning.release.revoke` | Thân `{reason}`; 409 `ACTIVE_RELEASE` khi bản đang chạy (quay về trước) |
| `GET /api/learning/active` | đã đăng nhập | `{site, release_id \| null, sha256, activated_at, bootstrap: bool, load_error: str \| null}` cho thanh trên của bàn trực |

Không có điểm nào nhận `waive`, `override`, `force` hay đổi `change_class` (AC-F37-19). Kiểm thử tĩnh liệt kê đường dẫn và tham số của
bộ định tuyến (T061).

## 4. Giám sát

| Điểm | Thao tác | Kết quả |
|---|---|---|
| `GET /api/learning/drift?from=&to=&commune=` | `learning.monitor.read` | `DriftReport` theo ngày |
| `GET /api/learning/fairness?period=` | `learning.monitor.read` | `FairnessReport`; ô `insufficient` không có tỷ lệ |
| `POST /api/learning/fairness/run` | `learning.monitor.read` | Dựng báo cáo theo yêu cầu; ngoài mùa lũ có `in_flood_season = false` |
| `POST /api/learning/config` | `learning.config.set` | Thân `{key, value}`; tạo đề nghị, có hiệu lực khi một thành viên hội đồng duyệt; `DRIFT:CONFIG_SET` |

## 5. Sự kiện

Luồng sự kiện hiện có của bàn trực thêm `release.active` (`{site, release_id}`) khi bật hay quay về, và `learning.alert` (`{kind: "drift"\|
"fairness", commune, metric}`) chỉ gửi cho phiên có vai `hoi_dong_mo_hinh`.

## 6. Mã lỗi

| `code` | HTTP | Khi |
|---|---|---|
| `REVIEWER_IS_EDITOR` | 409 | người rà đã sửa một nhãn trong lô |
| `BATCH_NOT_CLAIMED` | 403 | chấm lô của người khác |
| `GATE_NOT_PASSED` | 409 | không có kết quả cổng `DAT` cho đúng mã băm |
| `SHADOW_INCOMPLETE` | 409 | thay đổi lớn, lượt bóng chưa `DU`; `detail` ghi số ngày và số tin |
| `SELF_APPROVAL` | 409 | người duyệt là người đề nghị |
| `ALREADY_DECIDED` | 409 | người này đã duyệt hay từ chối bản này |
| `POLICY_BLOCKED` | 409 | luật chặn; `detail` có số dòng luật |
| `ROLLBACK_TARGET_INVALID` | 409 | đích chưa từng duyệt hay đã thu hồi |
| `ACTIVE_RELEASE` | 409 | thu hồi bản đang chạy |
| `DRILL_MODE` | 409 | gọi điểm ghi của kho nhãn khi `run_mode = drill` |
