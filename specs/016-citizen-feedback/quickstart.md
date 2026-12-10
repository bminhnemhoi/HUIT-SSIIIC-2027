# Hướng dẫn nhanh (Quickstart): kiểm chứng F16 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` về các tệp của F16). Không cần mạng, không cần mô hình ngôn ngữ:
mặc định `mode=OFFLINE`, `llm_provider=none`. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.

## 1. Cài và chạy kiểm thử (trong `backend/`)

```bash
uv sync
uv run pytest -q tests/test_citizen_feedback.py tests/test_api.py tests/policy/
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong các việc GĐ0 (T006–T022):

- Trong `tests/test_citizen_feedback.py` xanh: `test_en_route_message_sent`, `test_assigned_message_has_no_eta`,
  `test_replay_messages_not_deliverable`, `test_citizen_safe_reply_closes_stale`, `test_citizen_danger_reply_requeues_stale`,
  `test_safe_reply_never_closes_active_incident`.
- Trong `tests/test_api.py` xanh: `test_ticket_reply_has_only_public_fields`, `test_ticket_lookup_normalises_and_404_vi`,
  `test_reply_endpoint_contract`.
- Kiểm thử đã có vẫn xanh: `test_full_rescue_flow`, `test_tick_raises_p1_alert_and_stale`, `test_post_message_and_ticket`,
  toàn bộ `tests/policy/`, `tests/test_replay.py::test_s1_scenario_safety_bar`.

## 2. Đo trước và sau (trong `backend/`)

Chạy đoạn sau một lần trên commit trước khi sửa (T001) và một lần sau khi xong GĐ0 (T054); ghi ba con số vào bảng R-07 của
research.md cùng mã commit (`git rev-parse --short HEAD`).

```bash
uv run python - <<'PY'
from datetime import datetime, timedelta, timezone
from cuunan.config import LlmProvider, OperatingMode, Settings
from cuunan.domain.enums import ActorKind, Channel, Role, SenderKind
from cuunan.domain.state_machine import Actor
from cuunan.service.center import CommandCenter, PlanDecision

now = [datetime(2025, 11, 19, 21, 0, tzinfo=timezone(timedelta(hours=7)))]
c = CommandCenter(Settings(mode=OperatingMode.OFFLINE, llm_provider=LlmProvider.NONE), clock=lambda: now[0])
r = c.ingest("me toi o thon 3 xa Hoa Thinh, nuoc len toi mai roi, 2 nguoi gia ket tren mai", Channel.ZALO,
             sender_kind=SenderKind.NGUOI_THAN)
cmd = Actor(ActorKind.HUMAN, "chi-huy-1", Role.CHI_HUY)
lead = Actor(ActorKind.HUMAN, "doi-truong-1", Role.DOI_TRUONG)
plan = c.propose_dispatch()
c.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), cmd)
eta_msgs = [m for m in c.store.outbox if "phút" in m.body_vi]   # mọi tin tới lúc này đều trước EN_ROUTE
team = c.incident(r.incident_id).assigned_team_id
c.team_update(team, r.incident_id, "nhan", lead)
print("trạng thái:", c.incident(r.incident_id).state)
print("tin có số phút trước EN_ROUTE:", len(eta_msgs))
print("có DOI_DANG_DEN:", any(m.template_id == "DOI_DANG_DEN" for m in c.store.outbox))
print("người báo đóng được phiếu STALE:", hasattr(c, "citizen_reply"))
PY
```

Đoạn trên đã chạy được trên commit `c100e01` (10/12/2026). Nếu tên vai trong mã đổi (ví dụ sau khi F26 đổi vai), sửa đoạn đo
cho khớp và ghi lại sửa gì vào research.md R-07; không đổi cách đếm.

## 3. Thử tay trang tra cứu khi chặn mạng ngoài

1. Chạy API (`uv run cuunan-api`) và web (`cd web && pnpm dev`); tắt Wi-Fi hoặc chặn mạng ngoài.
2. Ở trang người dân, gửi một tin, ghi lại mã phiếu.
3. Tra mã ở dạng viết thường có khoảng trắng: thấy trạng thái, không thấy vị trí, mức ưu tiên hay tên đội.
4. Đưa sự vụ sang `STALE` (bàn trực: tua đồng hồ phát lại quá ngưỡng báo hộ, hoặc trong kiểm thử dùng đồng hồ giả).
5. Bấm "Tôi đã an toàn": câu "Đã ghi nhận bạn an toàn" hiện ra; bàn trực thấy sự vụ đã đóng với lý do "người dân báo an toàn";
   trang Nhật ký có bản ghi chuyển trạng thái với tác nhân `dan:<mã>`.
6. Tra một mã không có: thấy "Không tìm thấy mã này".

## 4. Kiểm trình duyệt (trong `web/`, cần API đang chạy)

```bash
pnpm test:e2e e2e/citizen-reply.spec.ts
pnpm lint && pnpm typecheck
```

## 5. Kiểm spec

```bash
python tools/check_specs.py --strict specs/016-citizen-feedback
```
