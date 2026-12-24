# HUIT SSIIC 2026 — Project Context

Thư mục ngữ cảnh cuộc thi **Huit Smart Software And Information Systems Innovation Challenge 2026** (HUIT SSIIC 2026).

## Dự án của đội: [Tên dự án]

> **Trợ lý AI hỗ trợ điều phối cứu nạn thiên tai** cho Ban Chỉ huy Phòng thủ dân sự cấp xã và các đội cứu hộ. Hệ thống gom, gộp trùng, kiểm chứng, xếp ưu tiên và điều phối yêu cầu cứu nạn từ Zalo, SMS, web và tổng đài. Bản Vòng Loại (12/12/2026) có form web và trình phát lại kịch bản; Zalo, SMS và tổng đài mới ở mức thiết kế, chưa nối. **AI đề xuất, người chỉ huy quyết định.** *Tên sản phẩm chưa chốt; `[Tên dự án]` là chỗ trống để thay sau.*

| File | Nội dung |
|---|---|
| [`docs/DE-AN-SAN-PHAM.md`](docs/DE-AN-SAN-PHAM.md) | **Đề án sản phẩm, tầm nhìn đầy đủ (đọc đầu tiên).** Nền tảng điều hành cứu nạn đa cấp với 7 mô-đun, kiến trúc C4, 14 agent, 8 đổi mới, chỉ tiêu kỹ thuật (NFR/SLO), mô hình kinh doanh, lộ trình 6 giai đoạn (GĐ0–GĐ5) |
| [`reports/Nâng cấp Aegis cho SSIIC 2026.md`](reports/Nâng%20cấp%20Aegis%20cho%20SSIIC%202026.md) | **Bản mô tả dự án đầy đủ**, gồm 14 mục: bài toán, kiến trúc, Smart & Innovation, công nghệ, đánh giá, chi phí, pháp lý, kế hoạch 12/12 và 08/01, câu hỏi vấn đáp, 277 tài liệu tham khảo |
| [`research_notes/Nâng cấp Aegis cho SSIIC 2026/`](research_notes/Nâng%20cấp%20Aegis%20cho%20SSIIC%202026/) | 6 ghi chú nghiên cứu gốc: Aegis và dự án thi, bối cảnh Việt Nam, sản phẩm quốc tế, mã nguồn mở, paper, dữ liệu/API/chi phí |
| [`AGENTS.md`](AGENTS.md) / [`CLAUDE.md`](CLAUDE.md) | Hướng dẫn cho AI coding agent: kiến trúc, bất biến, chính sách giấy phép, stack |
| [`docs/KHAI-BAO-SU-DUNG-AI.md`](docs/KHAI-BAO-SU-DUNG-AI.md) | Khai báo sử dụng AI và phụ thuộc, theo Điều 2.4 thể lệ |
| `.claude/` | Hook (chặn file bí mật/PII, tự chạy ruff, quét PII trong dữ liệu), skill dự án, plugin khuyến nghị |
| [`docs/FEATURES.md`](docs/FEATURES.md) · [`docs/adr/`](docs/adr/) · [`docs/kien-truc/`](docs/kien-truc/README.md) | Danh mục tính năng F01–F37 để chia spec, quyết định kiến trúc, tổng quan kiến trúc |
| [`docs/nghien-cuu/dinh-vi-cuu-nan.md`](docs/nghien-cuu/dinh-vi-cuu-nan.md) | Nghiên cứu định vị người cần cứu: các cách định vị, Kairos làm gì, số đã đo, chỗ chưa được. Bản nháp, trưởng nhóm chưa rà |
| [`docs/POLICY.md`](docs/POLICY.md) | Bộ luật policy-as-code POL-001…011, POL-013 và POL-024, cùng sổ đăng ký mã luật |
| [`backend/`](backend/README.md) · [`web/`](web/README.md) · [`data/`](data/README.md) · [`eval/`](eval/) · [`infra/`](infra/README.md) | Mã nguồn: lõi xử lý Python, bàn trực xã Next.js, kịch bản tổng hợp, bộ ca đánh giá, Docker và schema CSDL |

**Thiết lập máy cho thành viên mới:** chạy `pre-commit install`, sau đó mở repo bằng Claude Code và đồng ý cài các plugin được đề xuất.

## Chạy thử nhanh (máy dev, không cần mạng sau khi cài)

Cần [uv](https://docs.astral.sh/uv/) và Node 24 với `corepack enable`. Không cần khóa API: mặc định hệ thống chạy OFFLINE bằng bộ trích xuất quy tắc.

```bash
cd backend
uv sync                      # Python 3.12 + phụ thuộc
uv run pytest -q             # kiểm thử, gồm thanh an toàn trên kịch bản S1 và 71 ca eval (tập phát triển)
uv run cuunan-replay --json  # phát lại 77 tin của kịch bản S1, in chỉ số
uv run cuunan-api            # API: http://127.0.0.1:8000/docs

cd ../web                    # cửa sổ thứ hai
pnpm install && pnpm dev     # bàn trực xã: http://localhost:3000
```

Bật LLM cục bộ: `ollama pull qwen3:1.7b` (giá trị mặc định của `CUUNAN_OLLAMA_MODEL`, mô hình đang dùng trên máy dev), rồi đặt `CUUNAN_LLM_PROVIDER=ollama` (xem `backend/env.example`). `gemma4:e4b` là mô hình đích của ADR-0006, chưa có trên máy dev đã kiểm (11/12); muốn thử thì kéo về rồi đặt `CUUNAN_OLLAMA_MODEL=gemma4:e4b`. Bản demo Vòng Loại không bật LLM. Chạy bằng Docker: `docker compose -f infra/docker-compose.yml --profile web up --build`. Lệnh đầy đủ ở `AGENTS.md` mục 8.
Bản demo Vòng Loại chạy bằng `uv` và `pnpm`, không dùng Docker: xem [`docs/HUIT-SSIIC-2026/08-runbook-demo.md`](docs/HUIT-SSIIC-2026/08-runbook-demo.md).

Bản đồ trực tuyến Goong (tùy chọn, mặc định tắt): đặt `CUUNAN_GEO_PROVIDER=goong` và `CUUNAN_GOONG_API_KEY` trong `backend/.env` (không commit), kiểm bằng `uv run cuunan-geo-check`. Hệ thống chỉ gọi Goong khi `CUUNAN_MODE=ONLINE`; demo 12/12 vẫn chạy OFFLINE. Hướng dẫn ở [`backend/README.md`](backend/README.md) mục "Cấu hình Goong (tùy chọn)", lý do và pháp lý ở [ADR-0009](docs/adr/0009-cong-dich-vu-ban-do-goong-tuy-chon.md).

**Chỉ số hiện tại** (chỉ bộ quy tắc, không LLM, đo ngày 10/12/2026 trên S1). S1 là tập **đã dùng để chỉnh quy tắc**, nhãn **chưa được người rà soát**. Vì vậy đây là số đo trên tập phát triển, không phải kết quả đánh giá độc lập. Số để báo cáo phải đo trên kịch bản S2 giữ riêng.

| Chỉ số | Giá trị |
|---|---|
| Recall P1 theo sự vụ (không bỏ sót ca nguy hiểm tính mạng) | 1,00 |
| Precision P1 theo sự vụ | 0,67 |
| Gộp trùng theo cặp: precision / recall / F1 | 0,96 / 0,59 / 0,73 |
| Đúng xã (trên các tin giải được vị trí) | 0,955 |
| Nhận diện nhóm dễ tổn thương (F1) | 0,87 |

## Tài liệu gốc trong thư mục

| File | Ngày | Trạng thái |
|---|---|---|
| `TheLeCuocThi01_Final_03.12.2026.pdf` | Ký 25/11/2026 | ✅ **Thể lệ chính thức — nguồn chuẩn** |
| `ThongBaoSo1_CuoithiSo1_03.12.2026.pdf` | 03/12/2026 | ⚠️ Thông báo kế hoạch (có mâu thuẫn ngày thi) |
| `Thể lệ cuộc thi HUIT SSIIC 2026.pdf` | Không ngày ký | ❌ Bản nháp cũ, chỉ để đối chiếu |

## Đọc nhanh

| File | Nội dung |
|---|---|
| [`docs/HUIT-SSIIC-2026/00-CONTEXT.md`](docs/HUIT-SSIIC-2026/00-CONTEXT.md) | Tóm tắt ngữ cảnh + cảnh báo phiên bản |
| [`docs/HUIT-SSIIC-2026/01-the-le-day-du.md`](docs/HUIT-SSIIC-2026/01-the-le-day-du.md) | Toàn văn thể lệ Final (12 điều) |
| [`docs/HUIT-SSIIC-2026/02-du-lieu-cau-truc.json`](docs/HUIT-SSIIC-2026/02-du-lieu-cau-truc.json) | Dữ liệu có cấu trúc cho code/agent |
| [`docs/HUIT-SSIIC-2026/03-goi-y-chuan-bi.md`](docs/HUIT-SSIIC-2026/03-goi-y-chuan-bi.md) | Checklist, khung slide, Q&A, đếm ngược |
| [`docs/HUIT-SSIIC-2026/04-nguon-va-cap-nhat.md`](docs/HUIT-SSIIC-2026/04-nguon-va-cap-nhat.md) | So sánh phiên bản, mâu thuẫn, quy trình cập nhật |
| [`docs/HUIT-SSIIC-2026/08-runbook-demo.md`](docs/HUIT-SSIIC-2026/08-runbook-demo.md) | Runbook demo 12/12: việc tối trước, lệnh khởi động, đường demo 2 phút, xử lý sự cố, giới hạn cần nói, dự phòng |
| [`docs/HUIT-SSIIC-2026/source/xac-nhan-btc-2026-12-08.md`](docs/HUIT-SSIIC-2026/source/xac-nhan-btc-2026-12-08.md) | Email xác nhận của BTC (Vòng Loại 12/12, đăng ký không cần GVHD) |
| [`docs/HUIT-SSIIC-2026/source/web-crawl-2026-12-08.md`](docs/HUIT-SSIIC-2026/source/web-crawl-2026-12-08.md) | Kết quả crawl web (form đăng ký, website Khoa, cuộc thi liên quan) |
| `docs/HUIT-SSIIC-2026/source/` | Text trích xuất + diff giữa các bản |

## Mốc quan trọng

- **Đăng ký:** 01/12/2026 → **hết ngày 08/12/2026** — https://forms.gle/9jc5hbxnWng8gx969 *(form bắt buộc điền Tên đề tài + Giảng viên hướng dẫn)*
- **Vòng Loại:** **Thứ Bảy 12/12/2026**, 07:30–11:30, Hội trường C ✅ *(BTC xác nhận bằng email 08/12/2026; Thông báo mục 1 ghi 13/12 là sai)*
- **Chung kết & Trao giải:** **Thứ Sáu 08/01/2027**, 07:30–11:30, Hội trường C ⏳ *(Thông báo mục 1 ghi 17/01 — BTC chưa xác nhận)*
- **Chưa có giảng viên hướng dẫn:** BTC xác nhận vẫn được đăng ký (email 08/12/2026)
- **Liên hệ:** ThS. Vũ Văn Vinh — `vinhvv@huit.edu.vn` — Phòng B107

## Nguyên tắc dữ liệu

- Nội dung quy định lấy từ **Thể lệ Final 25/11/2026**; phần phân tích/khuyến nghị được đánh dấu rõ.
- Khi BTC phát hành văn bản mới, cập nhật theo `04-nguon-va-cap-nhat.md`.
