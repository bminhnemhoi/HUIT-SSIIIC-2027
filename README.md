# Kairos

> **Trợ lý AI giúp Ban Chỉ huy Phòng thủ dân sự cấp xã điều phối cứu nạn khi có thiên tai.**
> AI đề xuất, con người quyết định, hệ thống ghi lại bằng chứng.

Khi lũ về, tin cầu cứu đổ dồn về xã trong một đêm: không dấu, viết tắt, dùng tên xã cũ, nhiều người báo cho cùng
một nhà. Kairos đọc các tin đó, gộp tin trùng, xếp nhà nguy hiểm tính mạng lên trước, đề xuất đội nào đi đâu, và chờ người chỉ huy
duyệt. Hệ thống chạy trọn trên một laptop khi mất Internet. Nó hỗ trợ tổng đài 112, 113, không thay thế.

*Kairos is an offline-first decision-support system for commune-level disaster rescue desks in Viet Nam. It reads distress messages,
merges duplicates, triages by published rules, and proposes team assignments; a human commander approves every order.*

![Bàn trực xã sau khi phát lại 77 tin của kịch bản S1](docs/anh/ban-truc.webp)

*Bàn trực xã, chụp từ hệ thống thật sau khi phát lại kịch bản tổng hợp S1. Mọi tin, người và vùng ngập trong ảnh là dữ liệu tổng hợp.*

| Đề xuất điều động, chờ chỉ huy duyệt từng lệnh | Trang cho người dân |
|---|---|
| ![Màn điều động](docs/anh/dieu-dong.webp) | <img src="docs/anh/cong-nguoi-dan.webp" alt="Trang gửi yêu cầu cứu hộ trên điện thoại" width="220"> |

## Một tin đi qua hệ thống như thế nào

```mermaid
flowchart LR
  A["Tin tới<br/>web, SMS, Zalo, Telegram"] --> B["Đọc tin<br/>quy tắc, thêm mô hình<br/>cục bộ nếu bật"]
  B --> C["Định vị<br/>tên xã cũ sang mới"]
  C --> D["Gộp trùng<br/>theo từng hộ"]
  D --> E["Xếp mức<br/>P1, P2, P3<br/>hoặc chờ người"]
  E --> F["Đề xuất đội<br/>bộ giải VROOM"]
  F --> G{"Người chỉ huy<br/>duyệt"}
  G --> H["Thẻ cho đội,<br/>tin cho người dân"]
  H --> I["Báo cáo,<br/>bản tin CAP 1.2"]
```

Ba điều hệ thống giữ chặt, mỗi điều có kiểm thử tự động:

- **Máy không tự ra lệnh.** Mức ưu tiên do quy tắc công khai quyết, phân công do bộ giải tính, lệnh do người chỉ huy duyệt. Mô hình ngôn
  ngữ chỉ đọc tin và viết lời giải thích.
- **Chỉ con người được hạ mức P1.** Máy không chắc thì chuyển cho người, không đoán.
- **Mọi quyết định nằm trong nhật ký nối chuỗi băm.** Sửa một dòng là phát hiện được, kể cả bằng công cụ độc lập
  [`tools/verify_ledger.py`](tools/verify_ledger.py).

## Chạy thử

Cần [uv](https://docs.astral.sh/uv/) và Node 24 (`corepack enable`). Không cần khóa API, không cần mạng sau khi cài.

```bash
# Cửa sổ 1: máy chủ
cd backend
uv sync
uv run cuunan-api            # http://127.0.0.1:8000, tài liệu API ở /docs

# Cửa sổ 2: giao diện
cd web
pnpm install
pnpm dev                     # http://localhost:3000
```

Ở góc phải thanh trên, chọn vai **Người chỉ huy** (vai mặc định là cán bộ trực, không được phát kịch bản). Mở **Diễn tập** (`/dien-tap`), chọn kịch bản S1, tốc độ 2000×, bấm **Bắt đầu phát**. Sau khoảng một phút, bàn trực có 59 sự vụ. Muốn gửi
tin của mình thì vào `/gui-yeu-cau`.

Nền bản đồ chi tiết không nằm trong Git. Thiếu thì bản đồ vẫn hiện ranh giới xã và vị trí sự vụ; cách tải ở [`web/README.md`](web/README.md).

Kiểm thử và đo:

```bash
cd backend
uv run pytest -q             # hơn 8.400 ca, tự chặn mọi kết nối ra ngoài máy
uv run cuunan-replay --json  # phát lại S1 và in chỉ số
```

## Đã đo được gì

Kịch bản S1 (77 tin tổng hợp, bám trận lũ 19–21/11/2025 ở phía đông Đắk Lắk), chỉ dùng quy tắc, đo ngày 25/12/2026:

| Chỉ số | Giá trị |
|---|---|
| Sự vụ nguy hiểm tính mạng được xếp P1 (recall) | 1,00 |
| Trong các sự vụ xếp P1, tỉ lệ đúng là P1 (precision) | 0,73 |
| Gộp trùng theo cặp tin: precision / recall / F1 | 0,96 / 0,59 / 0,73 |
| Đúng xã | 0,955 |
| Nhận ra người già, trẻ nhỏ, người bệnh (F1) | 0,90 |

**Đọc số này cho đúng.** S1 là tập đã dùng để viết quy tắc, và nhãn do AI đề xuất, chưa có người rà. Đây chưa phải độ chính xác ngoài đời.
Khi thử 240 tin mới do hai mô hình AI viết riêng để làm khó hệ thống (không được xem quy tắc; nhãn cũng do AI đặt, chưa có người rà), quy tắc vẫn xếp thấp 23 trong 120 tin khẩn cấp và báo thừa
17 trong 80 tin vô hại.

**Trên tập giữ riêng, kết quả thấp hơn và không đạt ngưỡng an toàn** (đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người thứ hai rà). Sự vụ nguy hiểm tính mạng được xếp P1 ngay: 19/22 ở kịch bản bão Yagi, 11/19 ở kịch bản ngập Hà Nội, mục tiêu 95%. Chuyển người trực 2 và 7, xếp thấp 1 và 1. Gộp trùng F1 0,61 và 0,14. Lần đo đã chạm điều kiện dừng; nguyên nhân và bảng đầy đủ ở [`eval/results/2027-01-02-do-mot-lan.md`](eval/results/2027-01-02-do-mot-lan.md).

## Có gì trong kho mã

| Thư mục | Nội dung |
|---|---|
| [`backend/`](backend/README.md) | Lõi xử lý và API: Python 3.12, FastAPI, LangGraph, Pydantic, VROOM |
| [`web/`](web/README.md) | Bàn trực, màn điều động, trang đội, trang người dân: Next.js, MapLibre |
| [`data/`](data/README.md) | Năm kịch bản tổng hợp, danh bạ xã và thôn, công cụ sinh dữ liệu |
| [`eval/`](eval/README.md) | Bộ ca đánh giá, giao thức đo, sổ đóng băng, kết quả |
| [`specs/`](specs/README.md) | Đặc tả của từng tính năng: tiêu chí, việc, bằng chứng |
| [`docs/`](docs/) | Kiến trúc, quyết định, hồ sơ minh bạch, tài liệu thi |
| [`infra/`](infra/README.md) | Docker Compose, lược đồ Postgres, gói chạy ngoại tuyến |

Mới vào dự án thì đọc theo thứ tự này:

1. [`docs/BAN-DO-MA.md`](docs/BAN-DO-MA.md): bản đồ mã nguồn, mỗi bước nằm ở tệp nào, muốn sửa gì thì mở đâu.
2. [`docs/kien-truc/README.md`](docs/kien-truc/README.md): kiến trúc, máy trạng thái 16 trạng thái, các bất biến.
3. [`AGENTS.md`](AGENTS.md): quy tắc làm việc trong kho mã, cho người và cho trợ lý AI.
4. [`docs/adr/`](docs/adr/README.md): vì sao chọn từng công nghệ.

Muốn hiểu sâu một phần:

- [`docs/DE-AN-SAN-PHAM.md`](docs/DE-AN-SAN-PHAM.md): tầm nhìn sản phẩm; [`docs/FEATURES.md`](docs/FEATURES.md): danh mục tính năng.
- [`docs/nghien-cuu/dinh-vi-cuu-nan.md`](docs/nghien-cuu/dinh-vi-cuu-nan.md): cách định vị người cần cứu, số đã đo, chỗ chưa làm được.
- [`docs/POLICY.md`](docs/POLICY.md): các luật chặn việc máy không được tự làm.
- [`docs/minh-bach/`](docs/minh-bach/README.md): dữ liệu cá nhân, thẻ mô hình, giấy phép, quy trình sự cố.

## Chưa có, nói trước

- Chưa thử với cán bộ xã, đội cứu hộ hay người dân thật. Dữ liệu là tổng hợp.
- Bàn 113, tin SMS và một phần kênh nhắn tin là bản **mô phỏng**, trên màn hình có nhãn.
- Tổng đài tự động gọi thoại, đồng bộ hai máy, ứng dụng cài trên điện thoại đội và bản cho nước khác mới có thiết kế.
- Mô hình ngôn ngữ không bật trong bản Chung kết; hệ thống chạy bằng quy tắc.

## Cuộc thi

Sản phẩm dự thi **HUIT SSIIC 2026** (đề tài DT38, *Kairos: Autonomous Multi-Agent Crisis Command*). Chung kết ngày 08/01/2027.
Thể lệ, mốc thời gian và liên hệ: [`docs/HUIT-SSIIC-2026/00-CONTEXT.md`](docs/HUIT-SSIIC-2026/00-CONTEXT.md). Dự án có dùng AI để viết mã và tài
liệu; từng lần dùng được ghi ở [`docs/KHAI-BAO-SU-DUNG-AI.md`](docs/KHAI-BAO-SU-DUNG-AI.md).

Thành viên mới: chạy `pre-commit install`, rồi đọc [`AGENTS.md`](AGENTS.md). Không đưa dữ liệu của người thật vào kho mã.
