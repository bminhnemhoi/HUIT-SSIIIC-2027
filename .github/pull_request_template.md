## Thay đổi gì, vì sao

<!-- 2–4 câu. Liên kết spec/issue: specs/NNN-…/spec.md, #… -->

## Định nghĩa hoàn thành (AGENTS.md §9)

- [ ] Có schema Pydantic cho dữ liệu mới
- [ ] Có kiểm thử pytest; `uv run pytest -q` qua
- [ ] Dùng LLM? Có ít nhất một ca trong `eval/` (promptfoo)
- [ ] Ra quyết định? Có ghi nhật ký quyết định (ledger)
- [ ] Chạy được ở chế độ OFFLINE (không cần mạng, không cần khóa API)
- [ ] Đã cập nhật `docs/KHAI-BAO-SU-DUNG-AI.md` (dùng AI đáng kể, phụ thuộc mới + giấy phép)

## Bất biến (đánh dấu nếu có chạm tới)

- [ ] Không có đầu ra LLM nào rời hệ thống mà chưa qua schema và validator
- [ ] LLM không quyết định mức ưu tiên hay phân công
- [ ] Tác dụng phụ ra ngoài đặt sau `interrupt()` và đi qua policy-as-code
- [ ] Chỉ con người hạ P1; mọi ghi đè đều có lý do và được ghi nhật ký
- [ ] Không gửi PII thật ra API nước ngoài; dữ liệu demo là dữ liệu tổng hợp
- [ ] Không trình bày mục tiêu như kết quả (số chưa đo gắn nhãn `[Mục tiêu]`)

## Chỉ số phát lại S1 (nếu đổi trích xuất, gộp trùng, vị trí hoặc triage)

<!-- dán kết quả `uv run cuunan-replay --json` trước/sau: incident_p1_recall, dedup_pairwise, location_commune_accuracy -->

## Ảnh chụp giao diện (nếu đổi web/)
