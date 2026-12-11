# Hợp đồng thành phần dùng chung

**Tính năng**: F41 · **Giai đoạn**: GĐ1 · **Thư mục**: `web/src/components/design/`

Mọi thành phần lấy màu, khoảng cách, cỡ chữ và chuyển động từ token; không nhận `className` để đổi màu (chỉ để đặt vị trí).
Chữ hiển thị lấy từ `web/src/lib/vocab.ts`; Vai A duyệt câu chữ mới. Mỗi thành phần có mặt trên trang mẫu thành phần ở mọi
trạng thái (AC-F41-25).

## 1. Nhãn trung thực

| Thành phần | Props | Hiển thị | Thay cho | AC |
|---|---|---|---|---|
| `SourceLabel` | `source: ResultSource` (kiểu sinh từ OpenAPI của máy chủ, không viết lại thành union cố định; hiện có `live`, `cached`, `rules`) | Chữ nguồn + kiểu viền riêng (đặc, liền, gạch); `aria-label` "Nguồn kết quả: …"; gợi ý qua `Hint`; giá trị mới của `ResultSource` mà chưa có token thì bộ kiểm đồng bộ báo (data-model.md mục 1) | `SourceLabel` ở `web/src/components/console/marks.tsx:46-60` (bỏ `title=`) | AC-F41-22 |
| `ModeBadge` | `mode: OperatingMode` (đúng ba giá trị của F19: `ONLINE`, `DEGRADED`, `OFFLINE`), `connection: "ok" \| "lost"`, `note?: string` | Chữ chế độ trên nền token `mode-*`; `note` là chữ phụ đứng cạnh chữ chế độ, ví dụ "không có mô hình đám mây" thành "ONLINE (không có mô hình đám mây)" (F19, FR-006); `connection` là trạng thái phía trình duyệt (không gọi được máy chủ), tách khỏi chế độ để F41 không thêm giá trị thứ tư vào chế độ của F19: `lost` hiện chữ "MẤT KẾT NỐI" dùng token `danger` (không dùng `p1`) | đoạn nhãn chế độ ở `web/src/components/app-header.tsx:116-126` | AC-F41-22 |
| `SimulatedLabel` | `children?: ReactNode` (mặc định "mô phỏng") | Nhãn viền gạch, chữ nhỏ; luôn đứng cạnh dữ liệu tổng hợp hay kết nối giả lập | nhãn tự làm ở từng màn | AC-F41-22 |
| `TargetLabel` | không có | Chữ "mục tiêu" đứng sau một con số chưa đo | nhãn `[Mục tiêu]` tự làm | AC-F41-22 |
| `StatusBand` `[GĐ2+]` | `kind: "drill"`, `children?: ReactNode` | Dải "DIỄN TẬP" cố định đầu màn, màu token `source-drill` (riêng, không trùng `mode-*`, `p1`, `danger`), cho nguồn `drill` của F35 (`ResultSource.DRILL`). Chỗ giữ cho F35; xác nhận với chủ F35 | mới | AC-F41-22 |
| `PrintMeta` | `anchor: { seq: number; headHash: string; anchoredAt: string }`, `printedAt?: Date` | Chỉ hiện khi in: neo nhật ký (số thứ tự, mã băm của bản ghi cuối chuỗi, thời điểm lấy neo) và, ở dòng riêng có nhãn, thời điểm in. `anchor` lấy từ dữ liệu báo cáo của F17 lúc TẠO báo cáo (AC-F17-16, FR-015), thành phần không tự đọc nhật ký lúc in; F41 chỉ lo hình thức | mới | AC-F41-21 |

## 2. Mức ưu tiên, trạng thái hộ, cấp độ rủi ro

| Thành phần | Props | Hiển thị | AC |
|---|---|---|---|
| `PriorityMark` | `priority: Priority \| null`, `size?: "sm" \| "lg"` | Ký hiệu riêng theo mức + chữ mức; gợi ý chữ dài qua `Hint` | AC-F41-10, AC-F41-17 |
| `PRIORITY_PIN` (hằng, không phải thành phần) | — | Định nghĩa bốn hình ghim (ảnh vẽ bằng canvas như #47) và tên ảnh cho lớp ký hiệu của MapLibre; P1 có viền dày và hình khác tròn nhất; không mức nào là hình vuông (hình của đội); nhãn "P1" ở mọi mức zoom, P1 không bao giờ bị giấu | AC-F41-10 |
| `HouseholdStateMark` | `state: HouseholdState` | Biểu tượng + chữ + màu token `household-*` | AC-F41-12 |
| `RiskLevelSwatch` | `level: 1 \| 2 \| 3 \| 4 \| 5 \| null`, `hazard?: string` | Ô màu `risk-*` có số cấp và loại thiên tai (cấp độ rủi ro tính theo từng loại thiên tai, Quyết định 18/2021); không có cấp 0; `null` là "chưa có dữ liệu": họa tiết `pattern-no-data` kèm chữ, không tô màu cấp nào | AC-F41-11, AC-F41-30 |
| `MapLegend` | `layers: ("priority" \| "risk" \| "hazard" \| "water" \| "household" \| "silent")[]` | Chú giải dùng đúng các thành phần trên. Mở rộng `MapLegend` đã có ở `web/src/components/map/map-legend.tsx` (#47), không tạo thành phần thứ hai | AC-F41-10, AC-F41-11 |

## 3. Hành động có hậu quả

`ConfirmAction` dựng trên `AlertDialog` của shadcn (đã có ở `web/src/components/ui/alert-dialog.tsx`, từ #47). Nó là `ConfirmDialog` đã có
(`web/src/components/console/confirm-dialog.tsx`, #47) chuyển sang `web/src/components/design/` và giữ API cũ: `consequence` là `children` của
`ConfirmDialog`; `cancelLabel`, `confirmClassName`, `describe` giữ nguyên; thêm `tone`. Không có thành phần xác nhận thứ hai.

| Prop | Kiểu | Ràng buộc |
|---|---|---|
| `title` | `string` | Động từ + kết quả, ví dụ "Giao 3 nhiệm vụ cho 2 đội" |
| `consequence` | `ReactNode` | Hậu quả và người chịu trách nhiệm, ví dụ "Hai đội nhận thẻ nhiệm vụ ngay. Người duyệt: …" |
| `confirmLabel` | `string` | Động từ + kết quả, không dùng "OK", "Có" |
| `tone` | `"default" \| "destructive"` | `destructive` cho hạ P1, bác bỏ: nút nền `danger` có chữ |
| `onConfirm` | `() => Promise<void>` | Nút chính khóa trong lúc chờ; lỗi hiện ngay trong hộp, không đóng hộp |
| `trigger` | `ReactNode` | Phần tử mở hộp |
| `entered` | `{ label: string; value: string }[]` (tùy chọn) | Chữ người dùng đã nhập ở form của tính năng chủ, hiện lại trong phần thân, ví dụ "Lý do: …" khi hạ P1 (POL-001). `ConfirmAction` không thay ô nhập: ô lý do và lời nhắc "Không ghi họ tên, số điện thoại" vẫn của F13 (AC-F13-01, AC-F13-09) |

Bước xác thực lại ngay trước khi duyệt điều động có hiệu lực (F26, AC-F26-16, GĐ1) do tính năng chủ gọi bên trong `onConfirm`; lỗi xác thực hiện trong hộp như mọi lỗi khác. Cách nối vào `ConfirmAction` chờ chủ F26 (research.md, "Câu hỏi chờ người khác trả lời"); chưa thêm prop cho việc này.

Hành vi: tiêu điểm đầu ở nút hủy; Esc là hủy, bấm ra ngoài không đóng hộp (như `ConfirmDialog` đã có); trả tiêu điểm về phần tử mở; hộp là chỗ người chịu trách nhiệm đọc hậu quả ở phía giao diện, không phải cổng an toàn: cổng chặn là Policy Guardian và `interrupt()` ở máy chủ (F18); tiêu đề nối với hộp bằng
`aria-labelledby`, hậu quả bằng `aria-describedby` (AC-F41-23).

## 4. Trạng thái dữ liệu và gợi ý

| Thành phần | Props | Hành vi | AC |
|---|---|---|---|
| `DataState` | `status: "loading" \| "empty" \| "error" \| "ready"`, `skeleton: ReactNode`, `empty: { text, action? }`, `onRetry?: () => void`, `children` | Khung xương hiện sau 150–200 ms và giữ ≥ 300 ms khi đã hiện; vùng có `aria-busy` khi tải; trống có câu hướng dẫn; lỗi có nút "Thử lại" và `role="alert"`; không có chỉ báo xoay toàn màn | AC-F41-24 |
| `Hint` | `content: ReactNode`, `children: ReactElement` | Dựng trên `Tooltip` đã có; trễ 300 ms; mở khi phần tử nhận tiêu điểm bàn phím; đóng bằng Esc; theo chủ đề | AC-F41-14 |
| `ThemeToggle` | không có | Nút đổi chủ đề ở thanh trên; ghi `localStorage["theme.console"]`; chỉ có ở màn nội bộ; nhãn trợ năng "Chủ đề: tối" hoặc "Chủ đề: sáng" | AC-F41-19 |

## 5. Trang mẫu thành phần

Đường dẫn `/he-thiet-ke` (`web/src/app/(console)/he-thiet-ke/page.tsx`). Chỉ dựng khi `CUUNAN_SHOW_DESIGN_GALLERY=1`; khi không
bật trả 404 (AC-F41-25, FR-015). Nội dung: bảng token có ô màu, mọi thành phần ở mọi trạng thái, hai chủ đề cạnh nhau (một khối
có lớp `dark`), chuỗi dài nhất của `web/src/design/fixtures/long-strings.ts`. Không chứa dữ liệu thật.

## Kiểm thử

| Kiểm thử | AC |
|---|---|
| `web/e2e/design-gallery.spec.ts` (ca "confirm action", "data states", "visual regression", "axe has no violations") | AC-F41-23, AC-F41-24, AC-F41-25 |
| `web/e2e/design-honesty.spec.ts` (ca "offline labels on every route") | AC-F41-22 |
| `web/e2e/design-priority.spec.ts` (ca "priority readable in grayscale", "legend shows numbers") | AC-F41-10, AC-F41-11 |
