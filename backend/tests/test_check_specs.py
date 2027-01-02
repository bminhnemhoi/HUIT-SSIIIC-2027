"""Bộ kiểm cấu trúc spec (tools/check_specs.py): spec hợp lệ thì qua, mỗi luật có một ca hỏng.

Thư mục chỉ có spec.md là bản nháp: chỉ luật cứng (thuật ngữ cấm, PII, "Priority: P1") là LỖI, còn lại là
CẢNH BÁO. Có plan.md hoặc tasks.md (hoặc --strict) là gói đầy đủ: mọi luật là LỖI. F-MAP luôn là CẢNH BÁO.
"""

import importlib.util
import re
import sys
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[2] / "tools" / "check_specs.py"
_spec = importlib.util.spec_from_file_location("check_specs", _PATH)
assert _spec is not None
assert _spec.loader is not None
check_specs = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = check_specs  # dataclass cần tìm thấy module khi nạp
_spec.loader.exec_module(check_specs)

SPEC_DIR = "specs/001-domain-state-machine"
ERROR, WARNING = check_specs.ERROR, check_specs.WARNING

FEATURES = """# Danh mục tính năng (bản thu nhỏ cho kiểm thử)

## 2. Bảng giai đoạn

| ID | Tính năng | Mô-đun | GĐ0 (12/12/2026) | GĐ1 (08/01/2027) | GĐ2+ | Cỡ | Phụ trách gợi ý | Tên ngắn spec |
|---|---|---|---|---|---|---|---|---|
| F01 | Lõi miền | M2 | Đủ hợp đồng | Kiểm thử thuộc tính | Kiểm chứng hình thức | M | Backend | `domain-state-machine` |
| F21 | Đầu vào hình ảnh | M1, M2 | Không | Mô tả ảnh | Mực nước | M | AI/dữ liệu | `image-intake` |

## 3. Đặc tả tóm tắt từng tính năng

### F01. Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ

| Trường | Nội dung |
|---|---|
| Bất biến | I1–I3; AG5 |
| Phụ thuộc | Không |

1. **Given** sự vụ ở `TRIAGED`, **When** gọi chuyển thẳng sang `ASSIGNED`, **Then** hệ thống từ chối.
2. **Given** 1.000 chuỗi chuyển ngẫu nhiên, **When** chạy, **Then** thời gian ≤ 5 ms `[Mục tiêu]`.

### F21. Đầu vào hình ảnh

| Trường | Nội dung |
|---|---|
| Bất biến | AG1 |
| Phụ thuộc | F01 |

1. **Given** một ảnh, **When** nhận, **Then** gắn cờ cần người xem.

## 5. Hướng dẫn chia spec

### 5.5 Bảng ánh xạ spec

| ID | Thư mục spec | Vai phụ trách | Người phụ trách | Trạng thái spec |
|---|---|---|---|---|
| F01 | `specs/001-domain-state-machine/` | Vai B | | Nháp |
| F21 | `specs/021-image-intake/` | Vai C | | Chưa tạo |
"""

SPEC = """# F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ

**Mã tính năng**: F01
**Mô-đun**: M2
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai B (backend và điều phối)
**Nhánh spec**: `docs/speckit-specs`
**Ngày tạo**: 2026-12-10

## Tóm tắt

Lõi miền chặn mọi chuyển trạng thái sai và ghi nhật ký cho mỗi chuyển hợp lệ.

## Clarifications

Chưa có câu hỏi làm rõ.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Chặn chuyển trạng thái sai [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: lập trình viên của cả đội

Mọi bước chỉ đổi trạng thái qua hàm chuyển trung tâm.

**Kịch bản chấp nhận**:

1. **AC-F01-01** — **Given** sự vụ ở `TRIAGED`, **When** gọi chuyển thẳng sang `ASSIGNED`,
   **Then** hệ thống từ chối.
2. **AC-F01-02** — **Given** 1.000 chuỗi chuyển ngẫu nhiên, **When** chạy, **Then** thời gian ≤ 5 ms `[Mục tiêu]`.

### User Story 2 — Kiểm thử thuộc tính [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá

**Kịch bản chấp nhận**:

1. **AC-F01-03** — **Given** tin "nuoc len toi mai", **When** chạy chuỗi ngẫu nhiên, **Then** không chuỗi nào vi phạm I1.

### Trường hợp biên (Edge Cases)

- Tin không dấu vẫn đi qua cùng một hàm chuyển.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI từ chối chuyển không hợp lệ (AC-F01-01).

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `TriageDecision` | `category` | P1 phải có luật tính mạng |
| Ra | `DecisionLogEntry` | `hash` | chuỗi không đứt |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `PROPOSED` | `ASSIGNED` | người có vai trò `chi_huy` | I1 |

## Bất biến liên quan

| Mã | Cách giữ | Kịch bản |
|---|---|---|
| I1, I2, I3 | hàm chuyển kiểm trước khi ghi | AC-F01-01 |
| AG5 | không gán trạng thái trực tiếp | AC-F01-03 |

## Vai trò của LLM

Tính năng không dùng LLM.

## Hành động có hậu quả và người phê duyệt

Tính năng không sinh hành động có hậu quả: chỉ kiểm và ghi nhật ký.

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | như nhau | `rules` |
| DEGRADED | như nhau | `rules` |
| OFFLINE | như nhau | `rules` |

## Dữ liệu cá nhân

Không xử lý dữ liệu cá nhân; liên hệ mẫu 0900000123, demo@example.com.

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% chuyển sai bị chặn trong tập kiểm thử [Mục tiêu]

## Phụ thuộc

Không phụ thuộc tính năng khác.

## Ngoài phạm vi

- Kiểm chứng mô hình hình thức (GĐ2+).

## Giả định (Assumptions)

- Kịch bản tổng hợp S1 đủ đại diện.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F01-01 | Đạt | `backend/tests/test_state.py::test_rejects_skip`; `backend/src/cuunan/domain/state_machine.py:2` (Python, SQLite) | — |
| AC-F01-02 | Một phần | `backend/src/cuunan/domain/state_machine.py:1-2` | T003 |
| AC-F01-03 | Chưa | — | T005 |
"""

_GATE_PROOF = "`backend/tests/test_state.py::test_rejects_skip`"
_GATES = "\n".join(f"| CC-{i:02d} | … | … | ĐẠT | {_GATE_PROOF} |" for i in range(2, 13))
PLAN = f"""# Kế hoạch triển khai (Implementation Plan): F01 — Lõi miền

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

## Tóm tắt (Summary)

Giữ bảng chuyển hiện có, thêm kiểm thử thuộc tính cho AC-F01-03.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12
**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2
**Lưu trữ (Storage)**: kho bộ nhớ
**Kiểm thử (Testing)**: pytest
**Nền tảng đích (Target Platform)**: laptop demo
**Loại dự án (Project Type)**: ứng dụng web
**Mục tiêu hiệu năng (Performance Goals)**: ghi ≤ 5 ms [Mục tiêu]
**Ràng buộc (Constraints)**: chạy OFFLINE
**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1

### Phụ thuộc mới và giấy phép (CC-09)

Không thêm phụ thuộc mới.

## Kiểm tra hiến pháp (Constitution Check)

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng |
|---|---|---|---|---|
| CC-01 | I | … | KHÔNG ÁP DỤNG | Tính năng không sinh hành động có hậu quả |
{_GATES}

## Cấu trúc dự án (Project Structure)

```text
backend/src/cuunan/domain/state_machine.py
backend/tests/test_state.py
```

## Theo dõi độ phức tạp (Complexity Tracking)

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- Không có câu hỏi mở.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- data-model.md giữ nguyên.
"""

TASKS = """# Tasks: F01 — Lõi miền

## Phase 1: Chuẩn bị (Setup)

- [x] T001 [GĐ0] [Vai B] [~1h] Tạo khung mô-đun — backend/src/cuunan/domain/state_machine.py — bằng chứng: backend/tests/test_state.py::test_rejects_skip

## Phase 2: User Story 1 — Chặn chuyển trạng thái sai [GĐ0] (Ưu tiên story: Cao)

### Kiểm thử (viết trước)

- [ ] T002 [P] [US1] [GĐ0] [Vai B] [~1h] Viết kiểm thử AC-F01-02 đo thời gian — backend/tests/test_state.py — DoD: kiểm thử đỏ

### Cài đặt

- [ ] T003 [US1] [GĐ0] [Vai B] [~2h] Tối ưu chuyển trạng thái — backend/src/cuunan/domain/state_machine.py — DoD: T002 xanh

## Phase 3: User Story 2 — Kiểm thử thuộc tính [GĐ1] (Ưu tiên story: Trung bình)

### Kiểm thử (viết trước)

- [ ] T004 [US2] [GĐ1] [Vai C] [~2h] Viết kiểm thử thuộc tính AC-F01-03 — backend/tests/test_props.py — DoD: chạy 1.000 chuỗi

### Cài đặt

- [ ] T005 [US2] [GĐ1] [Vai C] [~3h] Sinh chuỗi ngẫu nhiên — backend/tests/strategies.py — DoD: T004 xanh

## Phase 4: Hoàn thiện (Polish)

- [ ] T006 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo AI — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F01

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0)

- T002 · Vai B · ~1h
- T003 · Vai B · ~2h
- T006 · Vai A · ~0.5h

### GĐ1 (13/12 → 07/01)

- T004 · Vai C · ~2h
- T005 · Vai C · ~3h

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F01-01 | `backend/tests/test_state.py::test_rejects_skip` | T001 |
| AC-F01-02 | `backend/tests/test_state.py::test_latency` | T002 |
| AC-F01-03 | `backend/tests/test_props.py::test_random_chains` | T004 |
"""

FILE_KEYS = {
    "features": "docs/FEATURES.md",
    "spec": f"{SPEC_DIR}/spec.md",
    "plan": f"{SPEC_DIR}/plan.md",
    "tasks": f"{SPEC_DIR}/tasks.md",
}


def valid_files() -> dict[str, str]:
    return {
        FILE_KEYS["features"]: FEATURES,
        FILE_KEYS["spec"]: SPEC,
        FILE_KEYS["plan"]: PLAN,
        FILE_KEYS["tasks"]: TASKS,
        "backend/tests/test_state.py": "def test_rejects_skip():\n    assert True\n",
        "backend/src/cuunan/domain/state_machine.py": '"""Máy trạng thái (giả lập)."""\nALLOWED = {}\n',
    }


def build(root: Path, files: dict[str, str]) -> Path:
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


def mutate(files: dict[str, str], target: str, old: str, new: str) -> dict[str, str]:
    key = FILE_KEYS[target]
    assert old in files[key], f"ca kiểm thử hỏng: không thấy {old!r} trong {key}"
    files[key] = files[key].replace(old, new, 1)
    return files


def codes(report) -> set[str]:
    return {f.code for f in report.findings}


def explain(report) -> str:
    return "\n".join(str(f) for f in report.findings)


def severities(report, code: str) -> set[str]:
    return {f.severity for f in report.findings if f.code == code}


def draft_files() -> dict[str, str]:
    """Gói nháp: chỉ spec.md (cùng FEATURES và tệp bằng chứng), chưa có plan.md, tasks.md."""
    files = valid_files()
    del files[FILE_KEYS["plan"]], files[FILE_KEYS["tasks"]]
    return files


# ------------------------------------------------------------------ ca hợp lệ
def test_valid_spec_dir_passes(tmp_path):
    report = check_specs.run(build(tmp_path, valid_files()))
    assert report.findings == [], explain(report)
    assert report.checked == 1


def test_repo_without_specs_passes(tmp_path):
    features = FEATURES.replace("| Vai B | | Nháp |", "| Vai B | | Chưa tạo |")
    report = check_specs.run(build(tmp_path, {"docs/FEATURES.md": features}))
    assert report.findings == [], explain(report)
    assert report.checked == 0


def test_threshold_change_with_written_reason_passes(tmp_path):
    files = mutate(
        valid_files(),
        "spec",
        "≤ 5 ms `[Mục tiêu]`.",
        "≤ 8 ms `[Mục tiêu]`. Lý do đổi ngưỡng: đo trên máy yếu.",
    )
    report = check_specs.run(build(tmp_path, files))
    assert "S-AC-SRC" not in codes(report), explain(report)


@pytest.mark.parametrize(
    ("note", "flagged"),
    [
        ("Phụ thuộc: F02-T099 cài kho nhật ký; F03-T015 nối đồ thị.", False),
        ("Phụ thuộc: F02-T099 cài kho nhật ký; xong thì làm T099.", True),
    ],
)
def test_cross_feature_task_refs_are_not_local(tmp_path, note, flagged):
    """`F02-T099` trỏ việc của tính năng khác; chỉ `T099` đứng riêng mới là việc của spec này."""
    files = mutate(valid_files(), "tasks", "## Lịch theo mốc", f"{note}\n\n## Lịch theo mốc")
    report = check_specs.run(build(tmp_path, files))
    assert ("T-REF" in codes(report)) is flagged, explain(report)


def test_violation_waiting_for_leader_is_listed_not_failed(tmp_path):
    files = mutate(valid_files(), "plan", "| CC-05 | … | … | ĐẠT |", "| CC-05 | … | … | VI PHẠM |")
    files = mutate(
        files,
        "plan",
        "| — | Không có vi phạm | — | — | — |",
        "| CC-05 | Chưa có khóa idempotency | demo chạy một lần | khóa cần kho bền | Vai A — chờ duyệt |",
    )
    report = check_specs.run(build(tmp_path, files))
    assert report.findings == [], explain(report)
    assert len(report.pending_violations) == 1


def test_subset_mode_skips_mapping_status(tmp_path):
    files = mutate(valid_files(), "features", "| Vai B | | Nháp |", "| Vai B | | Chưa tạo |")
    root = build(tmp_path, files)
    assert check_specs.run(root, [root / SPEC_DIR]).findings == []
    assert "F-MAP" in codes(check_specs.run(root))


def test_no_evidence_flag_skips_path_existence(tmp_path):
    files = mutate(valid_files(), "spec", "state_machine.py:2`", "state_machine.py:99`")
    root = build(tmp_path, files)
    assert "S-EVIDENCE" in codes(check_specs.run(root))
    assert "S-EVIDENCE" not in codes(check_specs.run(root, evidence=False))


# ------------------------------------------------------------------ mỗi luật một ca hỏng
MUTATIONS = [
    ("spec", "# F01 — Lõi miền", "# Lõi miền", "S-TITLE"),
    ("spec", "**Cỡ**: M\n", "", "S-META"),
    ("spec", "**Cỡ**: M", "**Cỡ**: L", "S-META"),
    ("spec", "**Mô-đun**: M2", "**Mô-đun**: M3", "S-META"),
    ("spec", "**Vai phụ trách**: Vai B", "**Vai phụ trách**: Vai C", "S-META"),
    ("spec", "**Giai đoạn**: GĐ0 + GĐ1", "**Giai đoạn**: GĐ0", "S-META"),
    ("spec", "## Ngoài phạm vi", "## Phạm vi khác", "S-SECTION"),
    ("spec", "- **SC-001**:", "- SC-001:", "S-SECTION"),
    ("spec", "sai [GĐ0] (Ưu tiên story: Cao)", "sai (Ưu tiên story: Cao)", "S-STORY"),
    ("spec", "**Vai trò người dùng**: người đánh giá", "", "S-STORY"),
    ("spec", "(Ưu tiên story: Cao)", "(Priority: P1)", "S-PRIORITY"),
    ("spec", "**AC-F01-03** — **Given**", "**AC-F01-3** — **Given**", "S-AC"),
    ("spec", "**AC-F01-03** — **Given** tin", "**AC-F01-03** — tin", "S-AC"),
    ("spec", "2. **AC-F01-02**", "2. **AC-F01-01**", "S-AC"),
    ("spec", "(AC-F01-01).", "(AC-F01-07).", "S-AC"),
    ("spec", "thời gian ≤ 5 ms", "thời gian ≤ 50 ms", "S-AC-SRC"),
    ("spec", "ms `[Mục tiêu]`.", "ms.", "S-AC-SRC"),
    ("spec", "2. **AC-F01-02**", "2. **AC-F01-04**", "S-AC-SRC"),
    ("spec", "trong tập kiểm thử [Mục tiêu]", "trong tập kiểm thử", "S-TARGET"),
    ("spec", "| AG5 |", "| AG9 |", "S-INVARIANT"),
    ("spec", "| I1, I2, I3 |", "| I1, I3 |", "S-INVARIANT"),
    ("features", "| Phụ thuộc | Không |", "| Phụ thuộc | F21 |", "S-DEP"),
    ("spec", "| DEGRADED | như nhau | `rules` |\n", "", "S-MODES"),
    ("spec", "`DecisionLogEntry`", "`DecisionLog`", "S-CONTRACT"),
    ("spec", "Lõi miền chặn mọi", "Lõi miền dùng PostGIS để chặn mọi", "S-TECH"),
    ("spec", "| AC-F01-03 | Chưa | — | T005 |\n", "", "S-STATUS"),
    ("spec", "| AC-F01-03 | Chưa |", "| AC-F01-03 | Xong |", "S-STATUS"),
    ("spec", "| AC-F01-03 | Chưa | — | T005 |", "| AC-F01-03 | Chưa | — | — |", "S-STATUS"),
    ("spec", "| AC-F01-03 | Chưa | — | T005 |", "| AC-F01-03 | Chưa | — | T099 |", "S-STATUS"),
    ("spec", "`backend/tests/test_state.py::test_rejects_skip`; ", "", "S-STATUS"),
    ("spec", "## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)", "## Hiện trạng", "S-STATUS"),
    ("spec", "state_machine.py:2`", "state_machine.py:99`", "S-EVIDENCE"),
    ("spec", "test_state.py::test_rejects_skip`;", "test_state.py::test_missing`;", "S-EVIDENCE"),
    ("spec", "domain/state_machine.py:1-2", "domain/khong_co.py", "S-EVIDENCE"),
    ("spec", "Kịch bản tổng hợp S1 đủ đại diện.", "Gọi 0912 345 678 để hỏi.", "X-PII"),
    ("spec", "demo@example.com", "an.nguyen@gmail.com", "X-PII"),
    ("spec", "Kịch bản tổng hợp S1 đủ đại diện.", "Tên tạm [[chưa đặt]].", "X-PLACEHOLDER"),
    ("spec", "Kịch bản tổng hợp S1 đủ đại diện.", "Hạn [NEEDS CLARIFICATION: bao lâu?].", "X-CLARIFY"),
    ("plan", "Không thêm phụ thuộc mới.", "Tham khảo Aegis.", "X-BANNED"),
    ("tasks", "Sinh chuỗi ngẫu nhiên", "Sinh chuỗi Autonomous", "X-BANNED"),
    ("plan", f"| CC-07 | … | … | ĐẠT | {_GATE_PROOF} |\n", "", "P-GATE"),
    ("plan", "| CC-03 | … | … | ĐẠT |", "| CC-03 | … | … | OK |", "P-GATE"),
    ("plan", f"| CC-04 | … | … | ĐẠT | {_GATE_PROOF} |", "| CC-04 | … | … | ĐẠT | đã xem xét kỹ |", "P-GATE"),
    ("plan", "| CC-05 | … | … | ĐẠT |", "| CC-05 | … | … | VI PHẠM |", "P-COMPLEXITY"),
    ("plan", "## Phase 0: Nghiên cứu", "## Nghiên cứu", "P-SECTION"),
    ("plan", "**Lưu trữ (Storage)**: kho bộ nhớ\n", "", "P-SECTION"),
    ("plan", "### Phụ thuộc mới và giấy phép (CC-09)", "### Thư viện", "P-SECTION"),
    ("plan", "ghi ≤ 5 ms [Mục tiêu]", "ghi ≤ 5 ms", "S-TARGET"),
    ("tasks", "# Tasks: F01 — Lõi miền", "# Danh sách việc", "T-FORMAT"),
    ("tasks", "T003 [US1] [GĐ0] [Vai B] [~2h]", "T003 [US1] [GĐ0] [~2h]", "T-FORMAT"),
    ("tasks", " — DoD: T002 xanh", "", "T-FORMAT"),
    ("tasks", " — bằng chứng: backend/tests/test_state.py::test_rejects_skip", "", "T-FORMAT"),
    (
        "tasks",
        "## Lịch theo mốc",
        "## Phase 5: Convergence\n\n- [ ] T042 Add latency guard per AC-F01-02 (partial)\n\n## Lịch theo mốc",
        "T-FORMAT",
    ),
    ("tasks", "[~2h] Tối ưu", "[~5h] Tối ưu", "T-HOURS"),
    ("tasks", "- [ ] T005", "- [ ] T004", "T-ID"),
    ("tasks", "T003 [US1] [GĐ0]", "T003 [GĐ0]", "T-STORY"),
    ("tasks", "T005 [US2] [GĐ1]", "T005 [US2] [GĐ0]", "T-STORY"),
    ("tasks", "T002 [P] [US1]", "T002 [P] [US7]", "T-STORY"),
    ("tasks", "## Phase 3: User Story 2", "## Phase 3: Thuộc tính", "T-STORY"),
    ("tasks", "### Kiểm thử (viết trước)\n\n- [ ] T002", "### Ghi chú\n\n- [ ] T002", "T-ORDER"),
    (
        "tasks",
        "(Ưu tiên story: Cao)\n\n### Kiểm thử",
        "(Ưu tiên story: Cao)\n\n### Cài đặt sớm\n\n### Kiểm thử",
        "T-ORDER",
    ),
    ("tasks", "- T003 · Vai B · ~2h\n", "", "T-SCHEDULE"),
    ("tasks", "- T002 · Vai B · ~1h\n", "- T002 · Vai B · ~1h\n- T004 · Vai C · ~2h\n", "T-SCHEDULE"),
    ("tasks", "## Lịch theo mốc", "## Lịch", "T-SCHEDULE"),
    ("tasks", "| AC-F01-03 | `backend/tests/test_props.py::test_random_chains` | T004 |\n", "", "T-MATRIX"),
    ("tasks", "`backend/tests/test_props.py::test_random_chains`", "sẽ viết sau", "T-MATRIX"),
    (
        "tasks",
        "`backend/tests/test_state.py::test_rejects_skip` | T001",
        "`backend/tests/test_x.py::test_y` | T001",
        "T-MATRIX",
    ),
    ("tasks", "| T004 |", "| T099 |", "T-REF"),
    ("tasks", "Viết kiểm thử AC-F01-02", "Viết kiểm thử AC-F01-09", "T-REF"),
    ("tasks", "- T006 · Vai A · ~0.5h", "- T006 · Vai A · ~0.5h\n- T077 · Vai A · ~1h", "T-REF"),
    ("tasks", "docs/KHAI-BAO-SU-DUNG-AI.md", "docs/README.md", "T-AI-DECL"),
    ("features", "| Vai B | | Nháp |", "| Vai B | | Chưa tạo |", "F-MAP"),
    ("features", "`specs/001-domain-state-machine/`", "`specs/001-domain/`", "F-MAP"),
    ("features", "| F21 | `specs/021-image-intake/` | Vai C | | Chưa tạo |\n", "", "F-MAP"),
    ("features", "| M2 | Đủ hợp đồng |", "| M2 | Không |", "S-STORY"),
]


@pytest.mark.parametrize(
    ("target", "old", "new", "code"),
    MUTATIONS,
    ids=[f"{m[3]}-{i:02d}" for i, m in enumerate(MUTATIONS)],
)
def test_rule_violation_is_reported(tmp_path, target, old, new, code):
    report = check_specs.run(build(tmp_path, mutate(valid_files(), target, old, new)))
    assert code in codes(report), explain(report)
    # Gói đầy đủ: mọi luật là LỖI, riêng bảng ánh xạ 5.5 chỉ là CẢNH BÁO.
    assert severities(report, code) == {WARNING if code == "F-MAP" else ERROR}, explain(report)


DRAFT_MUTATIONS = [m for m in MUTATIONS if m[0] in ("spec", "features")]


@pytest.mark.parametrize(
    ("target", "old", "new", "code"),
    DRAFT_MUTATIONS,
    ids=[f"{m[3]}-{i:02d}" for i, m in enumerate(DRAFT_MUTATIONS)],
)
def test_draft_stage_downgrades_all_but_hard_rules(tmp_path, target, old, new, code):
    report = check_specs.run(build(tmp_path, mutate(draft_files(), target, old, new)))
    assert report.stages == {SPEC_DIR: check_specs.STAGE_DRAFT}
    for finding in report.findings:
        want = ERROR if finding.code in check_specs.HARD_RULES else WARNING
        assert finding.severity == want, explain(report)
    if code in check_specs.HARD_RULES:
        assert severities(report, code) == {ERROR}, explain(report)


@pytest.mark.parametrize("missing", ["plan", "tasks"])
def test_plan_or_tasks_alone_makes_the_package_full(tmp_path, missing):
    files = valid_files()
    del files[FILE_KEYS[missing]]
    report = check_specs.run(build(tmp_path, files))
    assert report.stages == {SPEC_DIR: check_specs.STAGE_FULL}
    assert severities(report, "D-FILES") == {ERROR}, explain(report)
    assert any(f.path == FILE_KEYS[missing] for f in report.errors), explain(report)


# ------------------------------------------------------------------ giai đoạn nháp và --strict
UPSTREAM_DRAFT = """# Feature Specification: F01 — Lõi miền

**Feature Branch**: `spec/F01-domain-state-machine`

**Status**: Draft

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Chặn chuyển trạng thái sai [GĐ0] (Ưu tiên story: Cao)

1. **Given** sự vụ ở `TRIAGED`, **When** chuyển thẳng sang `ASSIGNED`, **Then** bị từ chối.
   [NEEDS CLARIFICATION: có ghi nhật ký lần bị chặn không?]

## Requirements *(mandatory)*

- **FR-001**: Hệ thống PHẢI từ chối chuyển không hợp lệ và lưu lần bị chặn vào PostgreSQL.

## Success Criteria *(mandatory)*

- **SC-001**: 100% chuyển sai bị chặn.
"""


def upstream_draft_files(spec: str = UPSTREAM_DRAFT) -> dict[str, str]:
    """Bản nháp viết theo mẫu gốc của Spec Kit, như các PR spec đầu tiên của đội."""
    return {
        FILE_KEYS["features"]: FEATURES,
        FILE_KEYS["spec"]: spec,
        f"{SPEC_DIR}/checklists/requirements.md": "# Checklist\n\n- [ ] CHK001 Đủ kịch bản chấp nhận\n",
    }


def test_valid_spec_alone_is_a_clean_draft(tmp_path):
    report = check_specs.run(build(tmp_path, draft_files()))
    assert report.findings == [], explain(report)
    assert report.stages == {SPEC_DIR: check_specs.STAGE_DRAFT}


def test_upstream_template_draft_only_warns(tmp_path, capsys):
    root = build(tmp_path, upstream_draft_files())
    report = check_specs.run(root)
    assert report.errors == [], explain(report)
    assert {"S-TITLE", "S-SECTION", "S-META", "X-CLARIFY", "S-TECH", "S-TARGET"} <= codes(report)
    assert not any(f.code == "D-FILES" for f in report.findings), explain(report)
    assert check_specs.main(["--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert f"CẢNH BÁO {SPEC_DIR}/spec.md:1: [S-TITLE]" in out
    assert (
        f"check_specs: đã kiểm 1 thư mục spec (0 đầy đủ, 1 nháp), 0 lỗi, {len(report.warnings)} cảnh báo."
        in out
    )


HARD_DRAFT_CASES = [
    ("[GĐ0] (Ưu tiên story: Cao)", "[GĐ0] (Priority: P1)", "spec", "S-PRIORITY"),
    ("Chặn chuyển trạng thái sai", "Chặn chuyển kiểu Aegis", "spec", "X-BANNED"),
    ("**Status**: Draft", "**Status**: Draft, hỏi chị Lan 0912 345 678", "spec", "X-PII"),
    ("**Status**: Draft", "**Status**: Draft, góp ý gửi an.nguyen@gmail.com", "spec", "X-PII"),
    ("Đủ kịch bản chấp nhận", "Không nhắc Spotlight Protocol", "checklist", "X-BANNED"),
    ("Đủ kịch bản chấp nhận", "Gọi thử +84 912 345 678", "checklist", "X-PII"),
]


@pytest.mark.parametrize(
    ("old", "new", "where", "code"),
    HARD_DRAFT_CASES,
    ids=[f"{c[3]}-{c[2]}-{i}" for i, c in enumerate(HARD_DRAFT_CASES)],
)
def test_hard_rules_stay_errors_in_draft_stage(tmp_path, old, new, where, code):
    files = upstream_draft_files()
    key = FILE_KEYS["spec"] if where == "spec" else f"{SPEC_DIR}/checklists/requirements.md"
    assert old in files[key]
    files[key] = files[key].replace(old, new, 1)
    root = build(tmp_path, files)
    report = check_specs.run(root)
    assert report.stages == {SPEC_DIR: check_specs.STAGE_DRAFT}
    assert {f.code for f in report.errors} == {code}, explain(report)
    assert check_specs.main(["--root", str(root)]) == 1


def test_synthetic_contacts_are_allowed_in_drafts(tmp_path):
    spec = UPSTREAM_DRAFT.replace(
        "**Status**: Draft", "**Status**: Draft, liên hệ mẫu 0900000123, demo@example.com"
    )
    report = check_specs.run(build(tmp_path, upstream_draft_files(spec)))
    assert report.errors == [], explain(report)


@pytest.mark.parametrize(
    ("text", "flagged"),
    [
        ("chạy npx promptfoo@0.127.0 eval", False),
        ("ghim pnpm@10.4.1-rc.2", False),
        ("góp ý gửi an.nguyen@gmail.com", True),
        ("góp ý gửi an@mail2.huit.edu.vn", True),
        ("góp ý gửi an@163.com", True),
    ],
)
def test_pinned_package_version_is_not_an_email(tmp_path, text, flagged):
    """`tên@phiên bản` không phải email: nhãn cuối của tên miền thật luôn bắt đầu bằng chữ."""
    spec = UPSTREAM_DRAFT.replace("**Status**: Draft", f"**Status**: Draft, {text}")
    report = check_specs.run(build(tmp_path, upstream_draft_files(spec)))
    assert {f.code for f in report.errors} == ({"X-PII"} if flagged else set()), explain(report)


def test_strict_flag_checks_drafts_as_full_packages(tmp_path, capsys):
    root = build(tmp_path, upstream_draft_files())
    report = check_specs.run(root, strict=True)
    assert report.stages == {SPEC_DIR: check_specs.STAGE_FULL}
    assert {f.path for f in report.errors if f.code == "D-FILES"} == {FILE_KEYS["plan"], FILE_KEYS["tasks"]}
    assert {"S-TITLE", "S-SECTION", "X-CLARIFY", "S-TECH", "S-TARGET"} <= {f.code for f in report.errors}
    assert report.warnings == [], explain(report)
    assert check_specs.main(["--root", str(root), str(root / SPEC_DIR)]) == 0
    capsys.readouterr()
    assert check_specs.main(["--root", str(root), "--strict", str(root / SPEC_DIR)]) == 1
    out = capsys.readouterr().out
    assert f"LỖI {SPEC_DIR}/spec.md:1: [S-TITLE]" in out
    assert "(1 đầy đủ, 0 nháp)" in out


def test_strict_draft_status_table_needs_tasks(tmp_path):
    root = build(tmp_path, draft_files())
    assert check_specs.run(root).findings == []
    messages = [f.message for f in check_specs.run(root, strict=True).errors if f.code == "S-STATUS"]
    assert any("T003 không có trong tasks.md" in m for m in messages), messages


@pytest.mark.parametrize("strict", [False, True])
def test_mapping_table_findings_are_only_warnings(tmp_path, capsys, strict):
    files = mutate(valid_files(), "features", "| Vai B | | Nháp |", "| Vai B | | Chưa tạo |")
    root = build(tmp_path, files)
    report = check_specs.run(root, strict=strict)
    assert report.errors == [], explain(report)
    assert severities(report, "F-MAP") == {WARNING}, explain(report)
    assert check_specs.main(["--root", str(root), *(["--strict"] if strict else [])]) == 0
    out = capsys.readouterr().out
    assert "CẢNH BÁO docs/FEATURES.md:" in out
    assert "0 lỗi, 1 cảnh báo." in out


def test_missing_features_file_is_only_a_warning(tmp_path):
    files = valid_files()
    del files[FILE_KEYS["features"]]
    report = check_specs.run(build(tmp_path, files))
    assert report.errors == [], explain(report)
    assert severities(report, "F-MAP") == {WARNING}


def test_directory_must_match_feature_number_and_short_name(tmp_path):
    files = {k.replace(SPEC_DIR, "specs/002-domain-state"): v for k, v in valid_files().items()}
    report = check_specs.run(build(tmp_path, files))
    messages = [f.message for f in report.findings if f.code == "D-NAME"]
    assert any("001" in m for m in messages), explain(report)
    assert any("domain-state-machine" in m for m in messages), explain(report)


def test_checklists_are_scanned_for_banned_terms(tmp_path):
    files = valid_files()
    files[f"{SPEC_DIR}/checklists/requirements.md"] = (
        "# Checklist\n\n- [ ] CHK001 Không nhắc Spotlight Protocol\n"
    )
    report = check_specs.run(build(tmp_path, files))
    assert "X-BANNED" in codes(report), explain(report)


def test_every_rule_code_has_a_failing_case():
    emitted = set(re.findall(r'"([DSXPTF]-[A-Z][A-Z-]*[A-Z])"', _PATH.read_text(encoding="utf-8")))
    covered = {m[3] for m in MUTATIONS} | {"D-FILES", "D-NAME", "X-BANNED"}
    assert emitted - covered == set()


# ------------------------------------------------------------------ dòng lệnh
def test_cli_exit_codes_and_message_format(tmp_path, capsys):
    root = build(tmp_path, valid_files())
    assert check_specs.main(["--root", str(root), str(root / SPEC_DIR)]) == 0
    capsys.readouterr()
    spec = root / FILE_KEYS["spec"]
    spec.write_text(SPEC.replace("Lõi miền chặn mọi", "Lõi miền dùng Ollama để chặn mọi"), encoding="utf-8")
    features = root / FILE_KEYS["features"]
    features.write_text(FEATURES.replace("| Vai C | | Chưa tạo |", "| Vai C | | Xong |"), encoding="utf-8")
    assert check_specs.main(["--root", str(root)]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == (
        f"LỖI {SPEC_DIR}/spec.md:13: [S-TECH] spec không được chứa tên công nghệ 'Ollama' (để ở plan.md)"
    )
    assert lines[1].startswith("CẢNH BÁO docs/FEATURES.md:"), lines  # lỗi in trước cảnh báo
    assert "[F-MAP]" in lines[1]
    assert lines[-1] == "check_specs: đã kiểm 1 thư mục spec (1 đầy đủ, 0 nháp), 1 lỗi, 1 cảnh báo."


def test_cli_rejects_unknown_directory(tmp_path):
    root = build(tmp_path, valid_files())
    with pytest.raises(SystemExit) as excinfo:
        check_specs.main(["--root", str(root), str(root / "specs" / "999-khong-co")])
    assert excinfo.value.code == 2


def test_cli_summary_reports_open_hours_by_role(tmp_path, capsys):
    root = build(tmp_path, valid_files())
    assert check_specs.main(["--root", str(root), "--summary"]) == 0
    out = capsys.readouterr().out
    assert "| Vai B | 3h | 0h |" in out
    assert "| Vai C | 0h | 5h |" in out
    assert "| Vai A | 0.5h | 0h |" in out


# ------------------------------------------------------------------ giai đoạn GĐ2+ (sau Chung kết)
STORY_LATER = """### User Story 3 — Kiểm chứng hình thức [GĐ2+] (Ưu tiên story: Thấp)

**Vai trò người dùng**: người đánh giá

**Kịch bản chấp nhận**:

1. **AC-F01-04** — **Given** mô hình máy trạng thái, **When** kiểm chứng, **Then** không tìm thấy chuỗi vi phạm I1.

"""

PHASE_LATER = """## Phase 4: User Story 3 — Kiểm chứng hình thức [GĐ2+] (Ưu tiên story: Thấp)

### Kiểm thử (viết trước)

- [ ] T007 [US3] [GĐ2+] [Vai B] [~2h] Viết kiểm thử AC-F01-04 trên mô hình — backend/tests/test_model.py — DoD: chạy hết không gian trạng thái

"""


def later_stage_files() -> dict[str, str]:
    """Gói đủ có thêm User Story 3 [GĐ2+] và việc T007 [GĐ2+] ở khối lịch riêng."""
    files = valid_files()
    mutate(files, "spec", "**Giai đoạn**: GĐ0 + GĐ1", "**Giai đoạn**: GĐ0 + GĐ1 + GĐ2+")
    mutate(
        files, "spec", "### Trường hợp biên (Edge Cases)", STORY_LATER + "### Trường hợp biên (Edge Cases)"
    )
    mutate(
        files,
        "spec",
        "| AC-F01-03 | Chưa | — | T005 |\n",
        "| AC-F01-03 | Chưa | — | T005 |\n| AC-F01-04 | Chưa | — | T007 |\n",
    )
    mutate(files, "tasks", "## Phase 4: Hoàn thiện (Polish)", PHASE_LATER + "## Phase 5: Hoàn thiện (Polish)")
    mutate(
        files,
        "tasks",
        "- T005 · Vai C · ~3h\n",
        "- T005 · Vai C · ~3h\n\n### GĐ2+ (sau Chung kết)\n\n- T007 · Vai B · ~2h\n",
    )
    mutate(
        files,
        "tasks",
        "| AC-F01-03 | `backend/tests/test_props.py::test_random_chains` | T004 |",
        "| AC-F01-03 | `backend/tests/test_props.py::test_random_chains` | T004 |\n"
        "| AC-F01-04 | `backend/tests/test_model.py::test_state_space` | T007 |",
    )
    return files


def test_web_script_test_counts_in_matrix(tmp_path):
    """Kiểm thử script của web chạy bằng node --test (web/scripts/x.test.mjs) là một cột Kiểm thử hợp lệ."""
    files = mutate(
        valid_files(),
        "tasks",
        "| AC-F01-03 | `backend/tests/test_props.py::test_random_chains` | T004 |",
        '| AC-F01-03 | `web/scripts/check-design.test.mjs` (ca "src tree is clean") | T004 |',
    )
    report = check_specs.run(build(tmp_path, files))
    assert "T-MATRIX" not in codes(report), explain(report)


def test_web_script_without_test_suffix_is_not_a_test(tmp_path):
    files = mutate(
        valid_files(),
        "tasks",
        "| AC-F01-03 | `backend/tests/test_props.py::test_random_chains` | T004 |",
        "| AC-F01-03 | `web/scripts/check-design.mjs` | T004 |",
    )
    report = check_specs.run(build(tmp_path, files))
    assert "T-MATRIX" in codes(report), explain(report)


def test_later_stage_story_and_tasks_pass(tmp_path):
    report = check_specs.run(build(tmp_path, later_stage_files()))
    assert report.findings == [], explain(report)


def test_later_stage_tasks_need_their_schedule_block(tmp_path):
    files = mutate(later_stage_files(), "tasks", "### GĐ2+ (sau Chung kết)", "### Sau này")
    report = check_specs.run(build(tmp_path, files))
    assert "T-SCHEDULE" in codes(report), explain(report)


def test_task_cannot_be_earlier_than_its_later_story(tmp_path):
    files = mutate(later_stage_files(), "tasks", "T007 [US3] [GĐ2+]", "T007 [US3] [GĐ1]")
    report = check_specs.run(build(tmp_path, files))
    assert any(f.code == "T-STORY" and "[GĐ2+]" in f.message for f in report.findings), explain(report)


def test_stage_meta_must_list_later_stage(tmp_path):
    files = mutate(later_stage_files(), "spec", "**Giai đoạn**: GĐ0 + GĐ1 + GĐ2+", "**Giai đoạn**: GĐ0 + GĐ1")
    report = check_specs.run(build(tmp_path, files))
    assert "S-META" in codes(report), explain(report)


def test_summary_adds_later_stage_column_only_when_needed(tmp_path, capsys):
    root = build(tmp_path, later_stage_files())
    assert check_specs.main(["--root", str(root), "--summary"]) == 0
    out = capsys.readouterr().out
    assert "| Vai | GĐ0 | GĐ1 | GĐ2+ |" in out
    assert "| Vai B | 3h | 0h | 2h |" in out
