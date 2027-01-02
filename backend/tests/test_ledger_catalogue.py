"""F02 T051: hợp đồng danh mục nhật ký (data-model.md của F02, mục 3 và mục 3.4).

- Mục 3 là tên đầy đủ của các hành động GĐ0, GĐ1 (``CATALOGUE``); ``STATE:A->B`` là một họ tên, mỗi cặp phải là một
  chuyển của ``ALLOWED_ACTORS``.
- Mục 3.4 là sổ tiền tố đã giữ chỗ cho tính năng GĐ2+ (``RESERVED``). ``X:*`` khớp mọi tên bắt đầu bằng ``X:`` (dấu hai
  chấm là một phần của tiền tố), tên không có dấu sao chỉ khớp đúng tên đó. Hai tính năng không giữ tiền tố chồng nhau,
  và không tiền tố nào khớp một tên của mục 3.
- Mọi ``action`` ghi ra trong một lần phát lại S1 và một lượt thao tác tay thuộc mục 3 hoặc khớp một tiền tố của mục 3.4.
  Thêm một loại bản ghi mà không ghi vào danh mục thì kiểm thử này đỏ.

Khi thư mục ``specs/`` có mặt trong cây làm việc (spec F02 đã gộp), hai danh sách dưới đây còn được so với chính
data-model.md: thêm hay bỏ một dòng ở đó mà không sửa ở đây thì đỏ.
"""

from __future__ import annotations

import ast
import re
from itertools import combinations
from pathlib import Path

import pytest

from cuunan.domain.enums import CallbackResult, Channel, IncidentState, Priority
from cuunan.domain.state_machine import ALLOWED_ACTORS
from cuunan.policy import PolicyViolationError
from cuunan.service import PlanDecision
from tests.report_data import signed_cap
from tests.test_center_flow import MSG_A, MSG_OTHER_P1

SRC = Path(__file__).resolve().parents[1] / "src" / "cuunan"
DATA_MODEL = Path(__file__).resolve().parents[2] / "specs" / "002-decision-ledger" / "data-model.md"

# Mục 3: tên đầy đủ do F02 cấp cho hành động GĐ0, GĐ1. Năm tên cuối có ở mã trước khi vào data-model; nhánh spec F02
# ghi bổ sung cùng đợt với kiểm thử này.
CATALOGUE = frozenset(
    {
        "MSG:RECEIVED",
        "EXTRACT",
        "EXTRACT:LOAI",
        "NEEDS_REVIEW:THEM",
        "NEEDS_REVIEW:CHAY_LAI",
        "MERGE",
        "TRIAGE",
        "OUTBOX",
        "PRIORITY_OVERRIDE",
        "CALLBACK",
        "SET_LOCATION",
        "PLAN:DE_XUAT",
        "PLAN:DA_DUYET",
        "PLAN:TU_CHOI",
        "POLICY:CHAN",
        "POLICY:HOI_NGUOI",
        "ALERT:P1_QUA_HAN",
        "EXPORT",
        "ALERT:P1_CHO_DUYET",
        "ALERT:P1_KHONG_DU_DOI",
        "REPORT:XUAT_CAP",
        "REPLAY:BAT_DAU",
        "REPLAY:DUNG",
        "DEMO_RESET",
        "DEMO_RESET:THAT_BAI",
        "LEDGER:CHUOI_MOI",
        "STORE:KHOI_PHUC",  # F03 T017: dựng lại phiên trước từ kho bền
        "MODE:KHOI_DONG",  # F19: chế độ lúc khởi động, đổi chế độ và lần đổi bị lệch
        "MODE:DOI",
        "MODE:XUNG_DOT",
        # có ở mã, bổ sung vào mục 3 cùng T051
        "AUTH:TU_CHOI",  # F26: sai vai
        "AUTH:DANG_NHAP_SAI",  # F26 GĐ1: sai mật khẩu (chế độ đăng nhập)
        "AUTH:KHOA_TAM",
        "AUTH:XAC_THUC_LAI",  # F26 GĐ1 T023: nhập lại mật khẩu trước khi duyệt điều động
        "AUTH:TAI_KHOAN",  # F26 GĐ1 T019: thay đổi tài khoản có hiệu lực lúc khởi động
        "POLICY_QUEUE:CHO",  # F18 T043: hành động HOI_NGUOI vào hàng chờ
        "POLICY_QUEUE:DA_DUYET",
        "POLICY_QUEUE:TU_CHOI",
        "POLICY_QUEUE:HET_HAN",  # F18 T056: mục chờ quá hạn (Vai A chốt 23/12/2026)
        "REPORT:NHAP",  # F17: bản nháp báo cáo nhanh
        "REPORT:DUYET",  # F17: chỉ huy duyệt đúng dấu vết
        "REPORT:SITREP",  # F17: xuất văn báo cáo nhanh
        "DEDUP_FLAG",  # F09 T017: cờ "có thể trùng", một bản ghi mỗi cặp
        "SPLIT",  # F09 T023: người tách một tin khỏi sự vụ
        "MANUAL_MERGE",  # F09 T029 (GĐ1): người gộp tay hai sự vụ
        "CARD:TAO",  # F15 GĐ1 (#87): thẻ nhiệm vụ tạo khi chỉ huy duyệt
        "CARD:CAP_NHAT",  # F15 GĐ1: thẻ đổi nội dung, tăng phiên bản
        "CARD:THU_HOI",  # F15 GĐ1: thẻ thu hồi khi đổi đội hay sự vụ xong
        "CONTACT:XEM",  # F15 T018 (AC-F15-03): mỗi lần xem số liên lạc trên thẻ
        # bổ sung 17/12/2026 theo lượt quét tĩnh toàn bộ mã (test_every_action_in_the_code_is_catalogued)
        "MSG:DUPLICATE",
        "MSG:IDEMPOTENCY_MISMATCH",
        "MSG:TRUNCATED",  # F05 GĐ1 T016 (AC-F05-09): tin dài, chỉ phần đầu vào trích xuất
        "MSG:FLAGGED_FLOOD",  # F05 GĐ1 T022 (AC-F05-10): cùng một mã liên lạc gửi dồn
        "MSG:PROCESS_FAILED",  # F05 GĐ1 T022: tiến trình nền hết lượt thử, tin vào hàng "Cần xử lý tay"
        "MSG:ATTACHMENT_REJECTED",  # F05 GĐ1 T029: tệp của kênh quá lớn, hỏng hoặc không đọc được, tin vẫn nhận
        "MSG:CHANNEL_ERROR",  # F05 GĐ1 T030: bộ nối kênh lỗi ba lần liên tiếp
        "CALL:ENTERED",  # F05 GĐ1 T041 (AC-F05-20): cán bộ trực nhập tay một cuộc gọi
        # F28 T073: kênh phản ánh của người có dữ liệu bị xử lý (contracts/kenh-phan-anh.md mục 5)
        "DSR:RECEIVED",
        "DSR:RESPONDED",
        "DSR:CONTACT_REVEALED",
        "DSR:CLOSED",
        "TRANSCRIBE",  # F20 T021 (AC-F20-08): một lần phiên âm tin thoại, chỉ mã băm và số đo
        "AUDIO_PURGED",  # F20 T046 (AC-F20-21): quản trị xóa âm thanh gốc của một tin
        "RETENTION:PURGED",  # F28: một lần xóa dữ liệu theo hạn lưu, chỉ có số đếm
        "EDIT_FIELDS",
        "AUTOMATION_STOP",
        "AUTOMATION_RESUME",
        "BLIND_MODE_ON",
        "BLIND_MODE_OFF",
        "BLIND_ASSESSMENT",
        "BLIND_REVEAL",
        "ON_SITE",
        "SOURCE_FLAG",  # F10 T024, T043: nhãn đồng loạt, số từng báo sai
        "MODE:MO_PHONG",  # F19 T022: bật, tắt mô phỏng mất mạng khi diễn tập
        "HANDOVER",
        "TEAM:DA_TOI",
        "TEAM:BAO_MUON",  # F29: đội cũ bấm nút sau khi lệnh đã rút
        "CITIZEN:REPLY",
        "OUTBOX:FAILED",  # F16 GĐ1 T038: hết đường gửi, bàn trực thấy "chưa gửi được"
        "CLOSURE:THEM",
        "CLOSURE:GO",
        "HOUSEHOLD:STATUS",
        "HOUSEHOLD:KIEM_TRA_DE_NGHI",
        "HOUSEHOLD:EPISODE_CLOSED",  # F38 T028 (AC-F38-15), 18/12/2026
        "HOUSEHOLD:CHECK_REQUESTED",  # F38 T022 (AC-F38-03, AC-F38-12), 18/12/2026
        "HOUSEHOLD:LINK",  # F38 T042 (AC-F38-20, AC-F38-21), 18/12/2026
        "HOUSEHOLD:UNLINK",  # F38 T042 (AC-F38-22), 18/12/2026
        # F40 T040: danh sách theo dõi mô phỏng của sa bàn, 31/12/2026
        "SANDBOX:WATCH_CREATED",
        "SANDBOX:WATCH_REPLACED",
        "SANDBOX:WATCH_CLEARED",
        "SANDBOX:WATCH_EXPIRED",
        # F32 điểm danh an toàn, 18/12/2026: vòng đời đợt, câu trả lời (không nguyên văn), bộ giả lập
        "CHECKIN:DRAFT",
        "CHECKIN:APPROVED",
        "CHECKIN:SENT",
        "CHECKIN:REPLY",
        "CHECKIN:CANCELLED",
        "CHECKIN:CLOSED",
        "CHECKIN:SIMULATOR",
        "IMAGE:RECEIVED",
        "IMAGE:DESCRIBED",
        "IMAGE:FLAG",
        "IMAGE:FLAG_REVIEWED",
        "RISK_SNAPSHOT_LOADED",
        "RISK_SNAPSHOT_REJECTED",
        "REPLAY:TUA",
        "REPLAY:TU_CHOI",
        "GEO:CANDIDATES",  # #16 (Goong, gộp 18/12/2026): người trực xin ứng viên vị trí cho một sự vụ
        "RATIONALE_FALLBACK",  # F11 US3 (T021, T022): lý do do mô hình viết rơi về lý do theo mẫu
        "PLAN_EXPLANATION",  # F14 T032: có hỏi mô hình viết lời diễn giải phương án (không ghi văn)
    }
)
STATE_FAMILY = re.compile(r"^STATE:([A-Z_]+)->([A-Z_]+)$")

# Mục 3.4: tiền tố đã giữ chỗ → tính năng chủ.
RESERVED = {
    "FIELD:*": "F29",
    "TEAM:SILENT*": "F29",
    "CHANNEL:*": "F30",
    "ZBS:*": "F30",
    "PIN:USED": "F30",
    "VOICE:*": "F31",
    "PROVINCE:*": "F33",
    "ACCESS:CROSS_SCOPE_DENIED": "F33",
    "EDGE:*": "F34",
    "DRILL:*": "F35",
    "INTEROP:*": "F36",
    "LABEL:*": "F37",
    "DATASET:*": "F37",
    "TRAINING:*": "F37",
    "MODEL:*": "F37",
    "DRIFT:*": "F37",
    "FAIRNESS:*": "F37",
    "COMPANION:*": "F42",
    "RELATIVE:*": "F42",
    "DEVICE:*": "F42",
    "RELAY:*": "F42",
    "LOCALE:*": "F43",
}


def _matches(pattern: str, action: str) -> bool:
    return action.startswith(pattern[:-1]) if pattern.endswith("*") else action == pattern


def _overlap(p: str, q: str) -> bool:
    ps, qs = p.endswith("*"), q.endswith("*")
    bp, bq = p.rstrip("*"), q.rstrip("*")
    if ps and qs:
        return bp.startswith(bq) or bq.startswith(bp)
    if ps:
        return q.startswith(bp)
    if qs:
        return p.startswith(bq)
    return p == q


def _catalogued(action: str) -> bool:
    if action in CATALOGUE:
        return True
    m = STATE_FAMILY.match(action)
    if m:
        try:
            pair = (IncidentState(m.group(1)), IncidentState(m.group(2)))
        except ValueError:
            return False
        return pair in ALLOWED_ACTORS
    return any(_matches(p, action) for p in RESERVED)


def test_matching_rules():
    """Ví dụ của mục 3.4: dấu hai chấm là một phần của tiền tố."""
    assert _matches("LABEL:*", "LABEL:BATCH")
    assert not _matches("LABEL:*", "LABELS:X")
    assert not _matches("FIELD:*", "FIELD_EDIT")
    assert _matches("TEAM:SILENT*", "TEAM:SILENT_30")
    assert not _matches("TEAM:SILENT*", "TEAM:ONLINE")
    assert _matches("PIN:USED", "PIN:USED")
    assert not _matches("PIN:USED", "PIN:LOST")
    assert _overlap("PIN:*", "PIN:USED")
    assert not _overlap("LABEL:*", "LABELS:*")


def test_reserved_prefixes_do_not_overlap():
    for (p, fp), (q, fq) in combinations(RESERVED.items(), 2):
        assert not _overlap(p, q), f"{p} ({fp}) chồng {q} ({fq})"
    for p in RESERVED:
        hit = sorted(a for a in CATALOGUE if _matches(p, a))
        assert not hit, f"{p} khớp tên của mục 3: {hit}"
        assert not _matches(p, "STATE:TRIAGED->PROPOSED"), p


def _section(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return text[i : text.index(end, i + len(start))]


@pytest.mark.skipif(
    not DATA_MODEL.exists(), reason="spec F02 chưa gộp vào nhánh này (specs/ nằm ở nhánh spec)"
)
def test_reserved_prefixes_match_data_model():
    text = DATA_MODEL.read_text(encoding="utf-8")
    reserved = dict(
        re.findall(r"^\| `([^`]+)` \| (F\d{2}) \|", _section(text, "### 3.4", "### 3.5"), flags=re.MULTILINE)
    )
    assert reserved == RESERVED
    names: set[str] = set()
    for first_cell in re.findall(r"^\| (`[^|]+) \|", _section(text, "## 3.", "### 3.1"), flags=re.MULTILINE):
        names |= set(re.findall(r"`([A-Z0-9_:>-]+)`", first_cell))
    names.discard("STATE:A->B")
    assert names == set(CATALOGUE), {
        "chỉ ở data-model": names - CATALOGUE,
        "chỉ ở kiểm thử": CATALOGUE - names,
    }


def _written_actions() -> dict[str, list[str]]:
    """Mọi tên hành động mà mã nguồn ghi vào nhật ký, đọc tĩnh: ``…ledger.append(action=…)`` và ``rotate``.

    Tên là biến thì lấy mọi chuỗi gán cho biến đó trong cùng tệp; tên ghép (f-string) thì trả mẫu có ``*``.
    """
    out: dict[str, list[str]] = {}
    for path in sorted(SRC.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assigned: dict[str, set[str]] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    pairs = (
                        zip(target.elts, node.value.elts, strict=True)
                        if isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple)
                        else [(target, node.value)]
                    )
                    for t, v in pairs:
                        if (
                            isinstance(t, ast.Name)
                            and isinstance(v, ast.Constant)
                            and isinstance(v.value, str)
                        ):
                            assigned.setdefault(t.id, set()).add(v.value)
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                continue
            if node.func.attr not in {"append", "rotate"}:
                continue
            value = next((k.value for k in node.keywords if k.arg == "action"), None)
            if value is None:
                continue
            where = f"{path.relative_to(SRC)}:{node.lineno}"
            if isinstance(value, ast.Constant):
                names = {str(value.value)}
            elif isinstance(value, ast.JoinedStr):
                parts = [str(v.value) if isinstance(v, ast.Constant) else "*" for v in value.values]
                names = {"".join(parts)}
            elif isinstance(value, ast.Name):
                names = assigned.get(value.id) or {f"?{value.id}"}
            else:
                names = {f"?{ast.unparse(value)}"}
            for name in names:
                out.setdefault(name, []).append(where)
    return out


def test_every_action_in_the_code_is_catalogued():
    """Đọc mã nguồn thay vì chờ một kịch bản chạy tới: hành động hiếm (ảnh, đánh giá mù, vùng cấm) cũng bị kiểm."""
    written = _written_actions()
    assert len(written) > 40, "lượt quét không thấy chỗ ghi nhật ký; mẫu nhận ra lệnh ghi đã đổi"
    # tên do hàm ghi chung nhận qua tham số: giá trị truyền vào được kiểm ở ``test_every_logged_action_is_catalogued``
    passed_in = {"?action", "?DENIAL_ACTION"}
    known = {"STATE:*->*", "POLICY:*", "PLAN:*", "POLICY_QUEUE:*"}
    missing = {
        name: where
        for name, where in written.items()
        if name not in passed_in and name not in known and not _catalogued(name)
    }
    assert missing == {}, "thêm vào mục 3 của specs/002-decision-ledger/data-model.md và CATALOGUE"


def _manual_session(center, clock, commander, operator) -> set[str]:
    """Một lượt thao tác tay: đổi mức, gọi lại, ghim vị trí, duyệt kế hoạch, báo cáo và CAP, hàng chờ, xuất nhật ký,
    cảnh báo, sai vai, rồi làm mới dữ liệu demo."""
    a = center.ingest(MSG_A, Channel.ZALO)
    b = center.ingest(MSG_OTHER_P1, Channel.ZALO)
    center.set_priority(a.incident_id, Priority.P2, "gọi lại: đã lên nhà văn hóa thôn", operator)
    center.record_callback(b.incident_id, CallbackResult.XAC_NHAN, "còn kẹt trên gác", operator)
    loc = center.incident(b.incident_id).location
    if loc.lat is not None and loc.lon is not None:
        center.set_location(b.incident_id, loc.lat, loc.lon, operator, "ghim lại đúng mái nhà")
    clock.advance(minutes=center.settings.p1_escalation_minutes + 1)
    center.tick()  # P1 còn ở TRIAGED quá T phút: một ALERT:P1_QUA_HAN
    plan = center.propose_dispatch(commander)
    center.decide_plan(
        plan["plan_id"], PlanDecision(approve=[x["incident_id"] for x in plan["assignments"]]), commander
    )
    signed_cap(center, commander)
    report = center.create_report(commander)
    center.approve_report(report.report_id, report.fingerprint, commander)
    center.export_report(report.report_id, "sitrep", "cap_tren", commander)
    with pytest.raises(PolicyViolationError) as info:
        center.export_cap(operator)
    assert info.value.pending_action_id
    center.decide_pending(info.value.pending_action_id, False, "chưa cần gửi", commander)
    center.export_ledger(commander)
    with pytest.raises(PermissionError):
        center.export_ledger(operator)
    before = {e.action for e in center.ledger}
    center.reset_demo(commander)
    archives = sorted((center.settings.state_dir / "ledger-archive").glob("*.jsonl"))
    archived = set()
    for path in archives:
        archived |= set(re.findall(r'"action":\s*"([^"]+)"', path.read_text(encoding="utf-8")))
    return before | archived | {e.action for e in center.ledger}


def test_every_logged_action_is_catalogued(center, clock, commander, operator):
    from tests.test_replay import S1, _s1_rules_replay

    seen = _manual_session(center, clock, commander, operator)
    # lượt thao tác tay phải thật sự chạm tới các loại bản ghi nó nhắm tới
    for expected in (
        "PRIORITY_OVERRIDE",
        "CALLBACK",
        "PLAN:DA_DUYET",
        "REPORT:NHAP",
        "REPORT:DUYET",
        "REPORT:XUAT_CAP",
        "REPORT:SITREP",
        "POLICY_QUEUE:CHO",
        "POLICY_QUEUE:TU_CHOI",
        "EXPORT",
        "AUTH:TU_CHOI",
        "ALERT:P1_QUA_HAN",
        "DEMO_RESET",
        "LEDGER:CHUOI_MOI",
    ):
        assert expected in seen, expected
    s1_center, _ = _s1_rules_replay()
    seen |= {e.action for e in s1_center.ledger}
    assert S1
    stray = sorted(a for a in seen if not _catalogued(a))
    assert not stray, f"hành động chưa có trong danh mục (data-model mục 3 hoặc 3.4): {stray}"
