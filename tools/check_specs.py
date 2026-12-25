"""Kiểm cấu trúc các thư mục spec `specs/NNN-ten-ngan/` theo quy ước của dự án.

Quy ước ở `docs/FEATURES.md` mục 5; mẫu ở `.specify/templates/overrides/`. Mỗi phát hiện in một dòng dạng
`LỖI specs/011-triage-scoring/spec.md:42: [MÃ-LUẬT] mô tả` (hoặc `CẢNH BÁO …`), để mở thẳng được trong
trình soạn thảo.

Mỗi thư mục spec ở một trong hai giai đoạn:
  - nháp: mới có spec.md (có thể kèm checklists/ …). Không đòi plan.md, tasks.md; luật cấu trúc của mẫu chỉ
    là CẢNH BÁO. Riêng luật cứng của hiến pháp vẫn là LỖI: thuật ngữ bị cấm (X-BANNED), số điện thoại hay
    email có dáng thật (X-PII), ưu tiên story viết kiểu "Priority: P1" (S-PRIORITY).
  - đầy đủ: đã có plan.md hoặc tasks.md, hoặc chạy với --strict. Mọi luật là LỖI.
Kiểm bảng ánh xạ ở docs/FEATURES.md mục 5.5 (F-MAP) luôn chỉ là CẢNH BÁO.

Cách dùng (từ gốc repo, chỉ cần Python 3.12, không cài thêm gì):
  python tools/check_specs.py                          # mọi specs/NNN-*/ và bảng ánh xạ FEATURES mục 5.5
  python tools/check_specs.py specs/011-triage-scoring # chỉ một thư mục
  python tools/check_specs.py --strict                 # kiểm mọi thư mục như gói đầy đủ, kể cả bản nháp
  python tools/check_specs.py --summary                # in thêm số giờ việc còn mở theo vai và giai đoạn
  python tools/check_specs.py --no-evidence            # bỏ kiểm "đường dẫn bằng chứng có tồn tại không"

Mã thoát: 0 khi không có LỖI (CẢNH BÁO không làm hỏng); 1 khi có LỖI; 2 khi tham số sai. Chưa có spec nào
thì vẫn thoát 0.
"""

from __future__ import annotations

import argparse
import io
import re
import sys
import unicodedata
from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FEATURES_REL = "docs/FEATURES.md"

# ------------------------------------------------------------------ mức độ và giai đoạn
ERROR = "LỖI"
WARNING = "CẢNH BÁO"
STAGE_DRAFT = "nháp"
STAGE_FULL = "đầy đủ"
# Luật cứng của hiến pháp: là LỖI ở mọi giai đoạn, kể cả thư mục nháp.
HARD_RULES = frozenset({"X-BANNED", "X-PII", "S-PRIORITY"})
# Bảng 5.5 được sửa bằng pull request riêng: chỉ CẢNH BÁO, kể cả khi --strict.
WARNING_ONLY_RULES = frozenset({"F-MAP"})

# ------------------------------------------------------------------ từ vựng của quy ước
CONTRACTS = frozenset(
    {
        "RawMessage",
        "ExtractedRequest",
        "Location",
        "EvidenceItem",
        "VerifiedIncident",
        "TriageDecision",
        "Team",
        "DispatchPlan",
        "Assignment",
        "CitizenMessage",
        "ProposedAction",
        "PolicyVerdict",
        "DecisionLogEntry",
        "SitRep",
        "CAPAlert",
        "Incident",
    }
)
TECH_TERMS = (
    "LangGraph",
    "FastAPI",
    "PostgreSQL",
    "Postgres",
    "PostGIS",
    "pgvector",
    "MapLibre",
    "PMTiles",
    "VROOM",
    "OSRM",
    "Valhalla",
    "Next.js",
    "React",
    "Ollama",
    "Pydantic",
    "SQLite",
    "Redis",
    "Docker",
    "Goong",
    "Python",
    "TypeScript",
)
AC_STATUSES = ("Đạt", "Một phần", "Chưa")
GATE_VERDICTS = ("ĐẠT", "VI PHẠM", "KHÔNG ÁP DỤNG")
MAP_STATUSES = ("Chưa tạo", "Nháp", "Chờ duyệt", "Đã duyệt", "Đang làm", "Xong")
GATES = tuple(f"CC-{i:02d}" for i in range(1, 13))
MAX_TASK_HOURS = 4.0
KNOWN_DIRS = (
    "backend",
    "web",
    "data",
    "eval",
    "infra",
    "tools",
    "docs",
    "specs",
    ".github",
    ".specify",
    ".claude",
)
TEXT_SUFFIXES = frozenset({".md", ".yaml", ".yml", ".json", ".txt"})

SPEC_SECTIONS = (
    "Tóm tắt",
    "Clarifications",
    "Kịch bản người dùng và kiểm thử",
    "Yêu cầu",
    "Hợp đồng dữ liệu vào/ra",
    "Trạng thái nghiệp vụ chạm tới",
    "Bất biến liên quan",
    "Vai trò của LLM",
    "Hành động có hậu quả và người phê duyệt",
    "Hành vi theo chế độ vận hành",
    "Dữ liệu cá nhân",
    "Tiêu chí thành công",
    "Phụ thuộc",
    "Ngoài phạm vi",
    "Giả định",
    "Hiện trạng",
)
SPEC_SUBSECTIONS = ("Trường hợp biên", "Yêu cầu chức năng")
SPEC_META = ("Mã tính năng", "Mô-đun", "Giai đoạn", "Cỡ", "Vai phụ trách", "Nhánh spec")
PLAN_SECTIONS = (
    "Tóm tắt",
    "Bối cảnh kỹ thuật",
    "Kiểm tra hiến pháp",
    "Cấu trúc dự án",
    "Theo dõi độ phức tạp",
    "Phase 0",
    "Phase 1",
)
PLAN_CONTEXT_LABELS = (
    "Ngôn ngữ/Phiên bản",
    "Phụ thuộc chính",
    "Lưu trữ",
    "Kiểm thử",
    "Nền tảng đích",
    "Loại dự án",
    "Mục tiêu hiệu năng",
    "Ràng buộc",
    "Quy mô/Phạm vi",
)
SCHEDULE_BLOCKS = (("GĐ0", "Trước 16:00 11/12"), ("GĐ1", "GĐ1 (13/12 → 07/01)"))
# Khối của GĐ2+ chỉ bắt buộc khi tasks.md còn việc [GĐ2+] đang mở (spec GĐ0/GĐ1 cũ không cần thêm khối).
LATER_BLOCK = ("GĐ2+", "GĐ2+ (sau Chung kết)")
STAGE_RANK = {"GĐ0": 0, "GĐ1": 1, "GĐ2+": 2}
TASK_FORMAT = "- [ ] Txxx [P?] [USn?] [GĐ0|GĐ1|GĐ2+] [Vai X] [~Nh] mô tả — đường dẫn — DoD: …"

# ------------------------------------------------------------------ biểu thức chính quy
DIR_RE = re.compile(r"^(\d{3})-([a-z0-9]+(?:-[a-z0-9]+)*)$")
SPEC_TITLE_RE = re.compile(r"^# (F\d{2}) — \S")
PLAN_TITLE_RE = re.compile(r"^# .*?\b(F\d{2})\b")
TASKS_TITLE_RE = re.compile(r"^# Tasks: (F\d{2}) — \S")
META_RE = re.compile(r"^\*\*(?P<key>[^*]+)\*\*\s*:\s*(?P<value>.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
STORY_HEAD_RE = re.compile(
    r"^### User Story (?P<num>\d+) — \S.*? \[(?P<gd>GĐ(?:[01]|2\+))\] \(Ưu tiên story: (?:Cao|Trung bình|Thấp)\)$"
)
AC_ID_RE = re.compile(r"\bAC-F\d{2}-\d{2}\b")
AC_LOOSE_RE = re.compile(r"\bAC-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")
AC_DEF_RE = re.compile(r"^(?:\d+\.|[-*])\s+\*\*(?P<id>AC-F\d{2}-\d{2})\*\*")
LIST_ITEM_RE = re.compile(r"^\s*(?:\d+\.|[-*+])\s+")
STORY_PRIORITY_RE = re.compile(r"Priority\s*:\s*P\d|Ưu tiên story\s*:\s*P\d", re.IGNORECASE)
# Bỏ qua `F02-T015`: đó là việc của tính năng khác, không phải T015 của spec đang kiểm.
TASK_ID_RE = re.compile(r"(?<!F\d{2}-)\bT\d{3}\b")
CHECKBOX_RE = re.compile(r"^\s*[-*+]\s+\[[ xX]\]")
TASK_RE = re.compile(
    r"^- \[(?P<mark>[ xX])\] (?P<id>T\d{3})"
    r"(?: \[P\])?"
    r"(?: \[US(?P<us>\d+)\])?"
    r" \[(?P<gd>GĐ(?:[01]|2\+))\] \[Vai (?P<vai>[A-E])\] \[~(?P<hours>\d+(?:[.,]\d+)?)h\] "
    r"(?P<rest>\S.*)$"
)
PHASE_RE = re.compile(r"^## Phase \d+:\s*(?P<title>.*)$")
PHASE_STORY_RE = re.compile(r"\bUser Story (\d+)\b")
FR_DEF_RE = re.compile(r"^[-*]\s+\*\*(FR-\d{3})\*\*")
SC_DEF_RE = re.compile(r"^[-*]\s+\*\*(SC-\d{3})\*\*")
ID_TOKENS_RE = re.compile(r"\b(?:AC-F\d{2}-\d{2}|FR-\d{3}|SC-\d{3}|CC-\d{2}|T\d{3})\b")
NUM_RE = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*")
TARGET_MARK_RE = re.compile(r"\[Mục tiêu\]|\[Đã đo")
THRESHOLD_REASON = "Lý do đổi ngưỡng:"
INVARIANT_RE = re.compile(r"\b(I|AG)(\d+)\b")
INVARIANT_RANGE_RE = re.compile(r"\b(I|AG)(\d)\s*[–-]\s*(?:I|AG)?(\d)\b")
FEATURE_ID_RE = re.compile(r"\bF\d{2}\b")
MODULE_RE = re.compile(r"\bM[1-7]\b")
STAGE_RE = re.compile(r"GĐ(?:[01]|2\+)")
ROLE_RE = re.compile(r"\bVai ([A-E])\b")
CAMEL_CODE_RE = re.compile(r"`([A-Z][A-Za-z0-9]+)`")
STATUS_HEAD_RE = re.compile(
    r"^## Hiện trạng \(đối chiếu mã ngày \d{1,2}/\d{1,2}/\d{4}, commit [0-9a-f]{7,40}\)$"
)
PLACEHOLDER_RE = re.compile(r"\[\[|\]\]|\bFxx\b|\bTxxx\b|\bNNN\b|\[DATE\]|\$ARGUMENTS|\[FEATURE NAME\]")
BANNED_RE = re.compile(
    r"\b(?:Aegis|Protocol\s+Zero|Spotlight\s+Protocol|Civilian-to-Command|Autonomous)\b", re.IGNORECASE
)
TECH_RE = re.compile(
    r"(?<![\w.])(?:" + "|".join(re.escape(t) for t in TECH_TERMS) + r")(?!\w)", re.IGNORECASE
)
PHONE_RE = re.compile(r"(?<![\w.,/])(\+84|0)(?:[ .\-]?\d){8,10}(?!\w)")
SYNTHETIC_PHONE_RE = re.compile(r"^0900000\d{3}$")
# Nhãn cuối bắt đầu bằng chữ, để `promptfoo@0.127.0` không bị coi là email.
EMAIL_RE = re.compile(r"[\w.+\-]+@((?:[\w\-]+\.)+[^\W\d_][\w\-]*)")
PATHLIKE_RE = re.compile(
    r"[\w.\-]+/[\w.\-/*]*|[\w\-*]+\.(?:py|ts|tsx|js|mjs|md|json|jsonl|yaml|yml|sql|toml|sh|geojson|csv|txt)\b"
)
REPO_PATH_RE = re.compile(
    r"(?<![\w./\-])(?P<path>(?:" + "|".join(re.escape(d) for d in KNOWN_DIRS) + r")/[\w./\-]*[\w\-])"
    r"(?:::(?P<name>[\w.\-\[\]:]+)|:(?P<lines>\d+(?:[-,]\d+)*))?"
)
TEST_REF_RE = re.compile(
    r"(?:backend/tests/|web/e2e/|eval/)[\w./\-]*[\w\-](?:::[\w.\-\[\]:]+|#[\w\-]+)?"
    r"|web/(?:scripts|src)/[\w./\-]*\.test\.(?:mjs|js|ts|tsx)\b"
    r"|(?<![\w/])test_\w+\.py(?:::[\w.\-\[\]:]+)?"
    r"|(?<![\w/])[\w\-]+\.spec\.tsx?"
)
BARE_TEST_RE = re.compile(r"\btest_\w+")


# ------------------------------------------------------------------ cấu trúc dữ liệu
@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    code: str
    message: str
    severity: str = ERROR

    def __str__(self) -> str:
        return f"{self.severity} {self.path}:{self.line}: [{self.code}] {self.message}"


@dataclass
class Doc:
    """Một tệp Markdown: dòng gốc và dòng đã che chú thích HTML, khối mã (giữ nguyên số dòng)."""

    rel: str
    raw: list[str]
    visible: list[str]
    text: list[str]
    headings: list[tuple[int, int, str]]

    @classmethod
    def load(cls, path: Path, root: Path) -> Doc:
        content = path.read_text(encoding="utf-8", errors="replace")
        raw = unicodedata.normalize("NFC", content).splitlines()
        visible = _strip_comments(raw)
        text = _mask_fences(visible)
        headings = []
        for i, line in enumerate(text):
            m = HEADING_RE.match(line)
            if m:
                headings.append((i, len(m.group(1)), m.group(2)))
        return cls(rel=_rel(path, root), raw=raw, visible=visible, text=text, headings=headings)

    def sections(self, level: int, prefix: str) -> list[tuple[int, int]]:
        """Các mục cấp `level` có tiêu đề bắt đầu bằng `prefix`: (dòng tiêu đề, dòng kết thúc, không gồm)."""
        out = []
        for k, (i, lv, title) in enumerate(self.headings):
            if lv == level and title.startswith(prefix):
                end = next((j for j, lv2, _ in self.headings[k + 1 :] if lv2 <= level), len(self.text))
                out.append((i, end))
        return out

    def section(self, level: int, prefix: str) -> tuple[int, int] | None:
        found = self.sections(level, prefix)
        return found[0] if found else None

    def body(self, sec: tuple[int, int]) -> str:
        return "\n".join(self.text[sec[0] + 1 : sec[1]])

    def is_empty(self, sec: tuple[int, int]) -> bool:
        """Mục trống: không còn gì ngoài chú thích HTML (khối mã có rào vẫn tính là nội dung)."""
        return not "\n".join(self.visible[sec[0] + 1 : sec[1]]).strip()

    def first_heading(self) -> tuple[int, str] | None:
        if self.headings and self.headings[0][1] == 1:
            return self.headings[0][0], self.text[self.headings[0][0]]
        return None


@dataclass
class FeatureInfo:
    fid: str
    modules: frozenset[str]
    gd0: str
    size: str
    short: str
    line: int
    invariants: frozenset[str] = frozenset()
    deps: frozenset[str] = frozenset()
    acs: dict[int, str] = field(default_factory=dict)


@dataclass
class MapRow:
    directory: str
    role: str
    status: str
    line: int


@dataclass
class Catalogue:
    features: dict[str, FeatureInfo] = field(default_factory=dict)
    mapping: dict[str, list[MapRow]] = field(default_factory=dict)
    contracts: set[str] = field(default_factory=lambda: set(CONTRACTS))


@dataclass
class Task:
    tid: str
    line: int
    done: bool
    stage: str


@dataclass
class TasksInfo:
    tasks: dict[str, Task] = field(default_factory=dict)
    matrix: dict[str, tuple[int, list[str]]] = field(default_factory=dict)
    title_fid: str | None = None


@dataclass
class SpecInfo:
    fid: str | None = None
    stories: dict[int, str] = field(default_factory=dict)
    acs: dict[str, int] = field(default_factory=dict)
    statuses: dict[str, str] = field(default_factory=dict)
    meta: dict[str, tuple[int, str]] = field(default_factory=dict)


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    open_hours: defaultdict[tuple[str, str], float] = field(default_factory=lambda: defaultdict(float))
    pending_violations: list[str] = field(default_factory=list)
    checked: int = 0
    stages: dict[str, str] = field(default_factory=dict)  # thư mục spec → giai đoạn
    stage: str = STAGE_FULL  # giai đoạn của thư mục đang kiểm

    def add(self, path: str, line: int, code: str, message: str) -> None:
        lenient = code in WARNING_ONLY_RULES or (self.stage == STAGE_DRAFT and code not in HARD_RULES)
        self.findings.append(Finding(path, line, code, message, WARNING if lenient else ERROR))

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == ERROR]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == WARNING]


# ------------------------------------------------------------------ tiện ích
def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _strip_comments(lines: list[str]) -> list[str]:
    """Che chú thích HTML, giữ nguyên số dòng."""
    joined = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group().count("\n"), "\n".join(lines), flags=re.DOTALL)
    return joined.split("\n")


def _mask_fences(lines: list[str]) -> list[str]:
    """Che khối mã có rào, giữ nguyên số dòng."""
    out = list(lines)
    fence: str | None = None
    for i, line in enumerate(out):
        stripped = line.lstrip()
        if fence is None and stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            out[i] = ""
        elif fence is not None:
            if stripped.startswith(fence):
                fence = None
            out[i] = ""
    return out


def table_rows(doc: Doc, sec: tuple[int, int] | None) -> list[tuple[int, list[str]]]:
    if sec is None:
        return []
    rows = []
    for i in range(sec[0], sec[1]):
        line = doc.text[i].strip()
        if not line.startswith("|"):
            continue
        inner = line.removeprefix("|").removesuffix("|")
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", inner)]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        rows.append((i, cells))
    return rows


def column(header: list[str], prefix: str) -> int | None:
    return next((k for k, h in enumerate(header) if clean(h).startswith(prefix)), None)


def clean(cell: str) -> str:
    return cell.replace("*", "").replace("`", "").strip()


def is_blank(cell: str) -> bool:
    return clean(cell) in {"", "—", "-", "–", "…", "..."}


def item_text(lines: list[str], i: int) -> str:
    """Một mục danh sách cùng các dòng nối tiếp của nó, gộp thành một dòng."""
    parts = [lines[i].strip()]
    for nxt in lines[i + 1 :]:
        if not nxt.strip() or LIST_ITEM_RE.match(nxt) or nxt.lstrip().startswith(("#", "|")):
            break
        parts.append(nxt.strip())
    return " ".join(parts)


def numbers(text: str) -> set[str]:
    return set(NUM_RE.findall(ID_TOKENS_RE.sub(" ", text)))


def invariant_codes(text: str) -> set[str]:
    codes: set[str] = set()
    for m in INVARIANT_RANGE_RE.finditer(text):
        prefix, lo, hi = m.group(1), int(m.group(2)), int(m.group(3))
        codes.update(f"{prefix}{k}" for k in range(lo, hi + 1))
    codes.update(f"{p}{n}" for p, n in INVARIANT_RE.findall(text))
    return codes


def valid_invariant(code: str) -> bool:
    m = re.fullmatch(r"(I|AG)(\d+)", code)
    if m is None:
        return False
    return 1 <= int(m.group(2)) <= (7 if m.group(1) == "I" else 8)


# ------------------------------------------------------------------ docs/FEATURES.md
def load_catalogue(root: Path, report: Report) -> Catalogue:
    cat = Catalogue()
    path = root / FEATURES_REL
    if not path.is_file():
        report.add(FEATURES_REL, 1, "F-MAP", "không tìm thấy docs/FEATURES.md")
        return cat
    for rel in ("backend/src/cuunan/domain/models.py", "backend/src/cuunan/domain/enums.py"):
        source = root / rel
        if source.is_file():
            cat.contracts.update(
                re.findall(r"^class (\w+)", source.read_text(encoding="utf-8"), flags=re.MULTILINE)
            )
    doc = Doc.load(path, root)
    _load_phase_table(doc, cat, report)
    _load_feature_sections(doc, cat)
    _load_mapping(doc, cat, report)
    return cat


def _load_phase_table(doc: Doc, cat: Catalogue, report: Report) -> None:
    sec = doc.section(2, "2.")
    rows = table_rows(doc, sec)
    if sec is None or not rows:
        report.add(doc.rel, 1, "F-MAP", "thiếu bảng '## 2. Bảng giai đoạn'")
        return
    header = rows[0][1]
    found = {key: column(header, key) for key in ("Mô-đun", "GĐ0", "Cỡ", "Tên ngắn")}
    cols = {k: v for k, v in found.items() if v is not None}
    if len(cols) < len(found):
        report.add(doc.rel, sec[0] + 1, "F-MAP", "bảng mục 2 thiếu cột Mô-đun, GĐ0, Cỡ hoặc Tên ngắn spec")
        return
    for i, cells in rows[1:]:
        fid = clean(cells[0])
        if re.fullmatch(r"F\d{2}", fid) and len(cells) >= len(header):
            cat.features[fid] = FeatureInfo(
                fid=fid,
                modules=frozenset(MODULE_RE.findall(cells[cols["Mô-đun"]])),
                gd0=clean(cells[cols["GĐ0"]]),
                size=clean(cells[cols["Cỡ"]]),
                short=clean(cells[cols["Tên ngắn"]]),
                line=i + 1,
            )


def _load_feature_sections(doc: Doc, cat: Catalogue) -> None:
    for k, (i, level, title) in enumerate(doc.headings):
        m = re.match(r"^(F\d{2})\.", title)
        if level != 3 or not m or m.group(1) not in cat.features:
            continue
        info = cat.features[m.group(1)]
        end = next((j for j, lv, _ in doc.headings[k + 1 :] if lv <= 3), len(doc.text))
        for _, cells in table_rows(doc, (i, end)):
            if len(cells) >= 2 and clean(cells[0]) == "Bất biến":
                info.invariants = frozenset(invariant_codes(cells[1]))
            elif len(cells) >= 2 and clean(cells[0]) == "Phụ thuộc":
                info.deps = frozenset(FEATURE_ID_RE.findall(cells[1]))
        for j in range(i + 1, end):
            am = re.match(r"^(\d+)\.\s+\S", doc.text[j])
            if am:
                info.acs[int(am.group(1))] = item_text(doc.text, j)


def _load_mapping(doc: Doc, cat: Catalogue, report: Report) -> None:
    sec = doc.section(3, "5.5")
    rows = table_rows(doc, sec)
    if sec is None or not rows:
        report.add(doc.rel, 1, "F-MAP", "thiếu bảng '### 5.5 Bảng ánh xạ spec'")
        return
    header = rows[0][1]
    found = {key: column(header, key) for key in ("Thư mục spec", "Vai phụ trách", "Trạng thái spec")}
    cols = {k: v for k, v in found.items() if v is not None}
    if len(cols) < len(found):
        report.add(
            doc.rel,
            sec[0] + 1,
            "F-MAP",
            "bảng 5.5 phải có cột: ID | Thư mục spec | Vai phụ trách | Người phụ trách | Trạng thái spec",
        )
        return
    for i, cells in rows[1:]:
        fid = clean(cells[0])
        if not re.fullmatch(r"F\d{2}", fid):
            continue
        values = {k: clean(cells[v]) if v < len(cells) else "" for k, v in cols.items()}
        cat.mapping.setdefault(fid, []).append(
            MapRow(values["Thư mục spec"], values["Vai phụ trách"], values["Trạng thái spec"], i + 1)
        )


def expected_dir(info: FeatureInfo) -> str:
    return f"specs/{int(info.fid[1:]):03d}-{info.short}"


def check_mapping_table(cat: Catalogue, root: Path, report: Report) -> None:
    """Bảng 5.5 như một tổng thể; chỉ chạy khi kiểm toàn bộ specs/."""
    for fid, info in cat.features.items():
        rows = cat.mapping.get(fid, [])
        if not rows:
            report.add(FEATURES_REL, info.line, "F-MAP", f"bảng 5.5 thiếu dòng cho {fid}")
            continue
        for extra in rows[1:]:
            report.add(FEATURES_REL, extra.line, "F-MAP", f"bảng 5.5 có {fid} nhiều lần")
        row = rows[0]
        if row.status not in MAP_STATUSES:
            report.add(
                FEATURES_REL,
                row.line,
                "F-MAP",
                f"{fid}: trạng thái '{row.status}' không hợp lệ; dùng một trong: {', '.join(MAP_STATUSES)}",
            )
        if not ROLE_RE.search(row.role):
            report.add(
                FEATURES_REL, row.line, "F-MAP", f"{fid}: cột Vai phụ trách phải ghi 'Vai A' … 'Vai E'"
            )
        want = expected_dir(info)
        if is_blank(row.directory) or row.directory.rstrip("/") != want:
            report.add(FEATURES_REL, row.line, "F-MAP", f"{fid}: cột Thư mục spec phải là '{want}/'")
            continue
        exists = (root / want).is_dir()
        if exists and row.status == "Chưa tạo":
            report.add(
                FEATURES_REL, row.line, "F-MAP", f"{fid}: '{want}/' đã có nhưng trạng thái vẫn 'Chưa tạo'"
            )
        if not exists and row.status != "Chưa tạo":
            report.add(
                FEATURES_REL, row.line, "F-MAP", f"{fid}: trạng thái '{row.status}' nhưng chưa có '{want}/'"
            )


# ------------------------------------------------------------------ kiểm chung cho mọi tệp
def check_hygiene(doc: Doc, report: Report, *, placeholders: bool) -> None:
    for i, line in enumerate(doc.raw):
        for m in BANNED_RE.finditer(line):
            report.add(doc.rel, i + 1, "X-BANNED", f"thuật ngữ bị cấm '{m.group()}' (hiến pháp nguyên tắc X)")
        for m in PHONE_RE.finditer(line):
            digits = re.sub(r"\D", "", m.group())
            if m.group(1) == "+84":
                digits = "0" + digits[2:]
            plausible = (len(digits) == 10 and digits[1] in "35789") or (
                len(digits) == 11 and digits[1] == "2"
            )
            if plausible and not SYNTHETIC_PHONE_RE.match(digits):
                report.add(
                    doc.rel,
                    i + 1,
                    "X-PII",
                    f"'{m.group()}' trông như số điện thoại thật; chỉ dùng 0900000xxx",
                )
        for m in EMAIL_RE.finditer(line):
            domain = m.group(1).lower()
            if domain not in {"example.com", "example.org", "example.net"} and not domain.endswith(
                (".example.com", ".example", ".test", ".invalid")
            ):
                report.add(
                    doc.rel, i + 1, "X-PII", f"'{m.group()}' trông như email thật; chỉ dùng @example.com"
                )
    if not placeholders:
        return
    for i, line in enumerate(doc.text):
        m = PLACEHOLDER_RE.search(line)
        if m:
            report.add(doc.rel, i + 1, "X-PLACEHOLDER", f"còn chỗ trống của mẫu '{m.group()}' chưa điền")
        if "NEEDS CLARIFICATION" in line:
            report.add(
                doc.rel,
                i + 1,
                "X-CLARIFY",
                "còn 'NEEDS CLARIFICATION': làm rõ (/speckit-clarify) hoặc ghi giả định",
            )


def check_repo_refs(doc: Doc, line_no: int, text: str, root: Path, report: Report) -> None:
    """Đường dẫn bằng chứng phải tồn tại; số dòng phải nằm trong tệp; tên kiểm thử phải có trong tệp."""
    for m in REPO_PATH_RE.finditer(text):
        target = root / m.group("path")
        if not target.exists():
            report.add(
                doc.rel, line_no, "S-EVIDENCE", f"bằng chứng trỏ tới '{m.group('path')}' không tồn tại"
            )
            continue
        if not target.is_file():
            continue
        content = target.read_text(encoding="utf-8", errors="replace")
        if m.group("lines"):
            count = len(content.splitlines())
            for n in re.split(r"[-,]", m.group("lines")):
                if not 1 <= int(n) <= count:
                    report.add(
                        doc.rel,
                        line_no,
                        "S-EVIDENCE",
                        f"'{m.group('path')}' chỉ có {count} dòng, không có dòng {n}",
                    )
        if m.group("name") and target.suffix == ".py":
            name = m.group("name").split("::")[-1].split("[")[0]
            if not re.search(rf"\bdef {re.escape(name)}\b", content):
                report.add(
                    doc.rel, line_no, "S-EVIDENCE", f"không thấy kiểm thử '{name}' trong '{m.group('path')}'"
                )


def has_existing_test(text: str, root: Path) -> bool:
    for m in TEST_REF_RE.finditer(text.replace("`", "")):
        ref = re.split(r"::|#", m.group())[0]
        if ref.startswith(KNOWN_DIRS) and (root / ref).exists():
            return True
    return False


# ------------------------------------------------------------------ spec.md
def parse_spec(doc: Doc, report: Report) -> SpecInfo:
    info = SpecInfo()
    first = doc.first_heading()
    m = SPEC_TITLE_RE.match(first[1]) if first else None
    if m:
        info.fid = m.group(1)
    else:
        report.add(
            doc.rel, first[0] + 1 if first else 1, "S-TITLE", "tiêu đề phải là '# Fxx — <tên tính năng>'"
        )
    stop = next((i for i, lv, _ in doc.headings if lv == 2), len(doc.text))
    for i in range(stop):
        mm = META_RE.match(doc.text[i].strip())
        if mm:
            info.meta[mm.group("key").strip()] = (i + 1, mm.group("value").strip())

    sec = doc.section(2, "Kịch bản người dùng và kiểm thử")
    if sec is None:
        return info
    for j, level, title in doc.headings:
        if level != 3 or not sec[0] < j < sec[1] or not title.lower().startswith("user story"):
            continue
        sm = STORY_HEAD_RE.match(doc.text[j])
        if not sm:
            report.add(
                doc.rel,
                j + 1,
                "S-STORY",
                "tiêu đề story phải là '### User Story N — <tên> [GĐ0|GĐ1|GĐ2+] (Ưu tiên story: Cao|Trung bình|Thấp)'",
            )
            continue
        num = int(sm.group("num"))
        if num in info.stories:
            report.add(doc.rel, j + 1, "S-STORY", f"User Story {num} bị lặp")
        info.stories[num] = sm.group("gd")
        _check_story_body(doc, j, num, report)
    if not info.stories:
        report.add(doc.rel, sec[0] + 1, "S-STORY", "spec chưa có User Story nào")
    elif sorted(info.stories) != list(range(1, len(info.stories) + 1)):
        report.add(doc.rel, sec[0] + 1, "S-STORY", "User Story phải đánh số liên tục từ 1")
    for i in range(sec[0], sec[1]):
        am = AC_DEF_RE.match(doc.text[i].strip())
        if not am:
            continue
        ac = am.group("id")
        if ac in info.acs:
            report.add(doc.rel, i + 1, "S-AC", f"{ac} được định nghĩa hai lần (dòng {info.acs[ac]})")
            continue
        info.acs[ac] = i + 1
        text = item_text(doc.text, i)
        missing = [w for w in ("Given", "When", "Then") if not re.search(rf"\b{w}\b", text)]
        if missing:
            report.add(
                doc.rel,
                i + 1,
                "S-AC",
                f"{ac} thiếu {', '.join(missing)} (viết **Given** … **When** … **Then** …)",
            )
        if info.fid and not ac.startswith(f"AC-{info.fid}-"):
            report.add(doc.rel, i + 1, "S-AC", f"{ac} phải mang mã của spec này: AC-{info.fid}-NN")
    return info


def _check_story_body(doc: Doc, head: int, num: int, report: Report) -> None:
    end = next((j for j, lv, _ in doc.headings if j > head and lv <= 3), len(doc.text))
    body = doc.text[head + 1 : end]
    role = next((ln for ln in body if ln.strip().startswith("**Vai trò người dùng**")), None)
    if role is None or not role.split(":", 1)[-1].strip():
        report.add(doc.rel, head + 1, "S-STORY", f"User Story {num} thiếu dòng '**Vai trò người dùng**: …'")
    if not any(AC_DEF_RE.match(ln.strip()) for ln in body):
        report.add(
            doc.rel,
            head + 1,
            "S-STORY",
            f"User Story {num} chưa có kịch bản '1. **AC-Fxx-NN** — **Given** …'",
        )


def check_spec(
    doc: Doc, info: SpecInfo, cat: Catalogue, tasks: TasksInfo, root: Path, report: Report, *, evidence: bool
) -> None:
    feat = cat.features.get(info.fid or "")
    if info.fid and feat is None and cat.features:
        report.add(doc.rel, 1, "S-TITLE", f"{info.fid} không có trong bảng mục 2 của docs/FEATURES.md")
    for key in SPEC_META:
        if key not in info.meta or is_blank(info.meta[key][1]):
            report.add(doc.rel, 1, "S-META", f"thiếu dòng siêu dữ liệu '**{key}**: …'")
    _check_meta_values(doc, info, feat, cat, report)

    for name in SPEC_SECTIONS:
        sec = doc.section(2, name)
        if sec is None:
            report.add(doc.rel, 1, "S-SECTION", f"thiếu mục '## {name}'")
        elif doc.is_empty(sec):
            report.add(doc.rel, sec[0] + 1, "S-SECTION", f"mục '## {name}' đang trống")
    for name in SPEC_SUBSECTIONS:
        if doc.section(3, name) is None:
            report.add(doc.rel, 1, "S-SECTION", f"thiếu mục '### {name}'")
    for regex, label in ((FR_DEF_RE, "FR-001"), (SC_DEF_RE, "SC-001")):
        seen: dict[str, int] = {}
        for i, line in enumerate(doc.text):
            dm = regex.match(line.strip())
            if not dm:
                continue
            if dm.group(1) in seen:
                report.add(doc.rel, i + 1, "S-SECTION", f"{dm.group(1)} được định nghĩa hai lần")
            seen[dm.group(1)] = i
            if label == "SC-001":
                text = item_text(doc.text, i)
                if numbers(text) and not TARGET_MARK_RE.search(text):
                    report.add(
                        doc.rel,
                        i + 1,
                        "S-TARGET",
                        "tiêu chí có con số nhưng thiếu [Mục tiêu] (hoặc [Đã đo: …])",
                    )
        if not seen:
            report.add(doc.rel, 1, "S-SECTION", f"chưa có dòng '- **{label}**: …'")

    for i, line in enumerate(doc.text):
        if STORY_PRIORITY_RE.search(line):
            report.add(
                doc.rel, i + 1, "S-PRIORITY", "ưu tiên story viết 'Ưu tiên story: Cao/Trung bình/Thấp'"
            )
        for loose in AC_LOOSE_RE.findall(line):
            if loose != "AC-ID" and not AC_ID_RE.fullmatch(loose) and "Fxx" not in loose:
                report.add(doc.rel, i + 1, "S-AC", f"mã '{loose}' sai dạng; dùng AC-Fxx-NN (hai chữ số)")
        for ac in AC_ID_RE.findall(line):
            if ac not in info.acs:
                report.add(doc.rel, i + 1, "S-AC", f"nhắc tới {ac} nhưng spec không định nghĩa")

    _check_acs_against_catalogue(doc, info, feat, report)
    _check_spec_sections(doc, feat, cat.contracts, report)
    _check_status_table(doc, info, tasks, root, report, evidence=evidence)

    status = doc.section(2, "Hiện trạng")
    skip = range(*status) if status else range(0)
    for i, line in enumerate(doc.text):
        if i not in skip:
            for m in TECH_RE.finditer(line):
                report.add(
                    doc.rel,
                    i + 1,
                    "S-TECH",
                    f"spec không được chứa tên công nghệ '{m.group()}' (để ở plan.md)",
                )


def _check_meta_values(
    doc: Doc, info: SpecInfo, feat: FeatureInfo | None, cat: Catalogue, report: Report
) -> None:
    meta = info.meta
    if "Mã tính năng" in meta and info.fid and clean(meta["Mã tính năng"][1]) != info.fid:
        report.add(
            doc.rel, meta["Mã tính năng"][0], "S-META", f"Mã tính năng phải là {info.fid} (khớp tiêu đề)"
        )
    if "Cỡ" in meta:
        size = clean(meta["Cỡ"][1])
        if size not in ("S", "M", "L"):
            report.add(doc.rel, meta["Cỡ"][0], "S-META", "Cỡ phải là S, M hoặc L")
        elif feat and size != feat.size:
            report.add(doc.rel, meta["Cỡ"][0], "S-META", f"Cỡ phải khớp docs/FEATURES.md mục 2 ({feat.size})")
    if "Mô-đun" in meta:
        mods = frozenset(MODULE_RE.findall(meta["Mô-đun"][1]))
        if not mods:
            report.add(doc.rel, meta["Mô-đun"][0], "S-META", "Mô-đun phải ghi M1 … M7")
        elif feat and feat.modules and mods != feat.modules:
            want = ", ".join(sorted(feat.modules))
            report.add(
                doc.rel, meta["Mô-đun"][0], "S-META", f"Mô-đun phải khớp docs/FEATURES.md mục 2 ({want})"
            )
    if "Giai đoạn" in meta:
        stages = set(STAGE_RE.findall(meta["Giai đoạn"][1]))
        story_stages = set(info.stories.values())
        if not stages:
            report.add(doc.rel, meta["Giai đoạn"][0], "S-META", "Giai đoạn phải ghi GĐ0, GĐ1 và/hoặc GĐ2+")
        elif story_stages and stages != story_stages:
            report.add(
                doc.rel,
                meta["Giai đoạn"][0],
                "S-META",
                f"Giai đoạn ({' + '.join(sorted(stages))}) không khớp nhãn các User Story ({' + '.join(sorted(story_stages))})",
            )
    if feat and feat.gd0.startswith("Không") and "GĐ0" in info.stories.values():
        report.add(
            doc.rel,
            1,
            "S-STORY",
            f"{feat.fid} không có phạm vi GĐ0 (docs/FEATURES.md mục 2) nhưng có story [GĐ0]",
        )
    if "Vai phụ trách" in meta:
        roles = ROLE_RE.findall(meta["Vai phụ trách"][1])
        rows = cat.mapping.get(info.fid or "", [])
        want = ROLE_RE.findall(rows[0].role) if rows else []
        if not roles:
            report.add(
                doc.rel, meta["Vai phụ trách"][0], "S-META", "Vai phụ trách phải ghi 'Vai A' … 'Vai E'"
            )
        elif want and roles[0] != want[0]:
            report.add(
                doc.rel,
                meta["Vai phụ trách"][0],
                "S-META",
                f"vai chính phải khớp docs/FEATURES.md mục 5.5 (Vai {want[0]})",
            )


def _check_acs_against_catalogue(doc: Doc, info: SpecInfo, feat: FeatureInfo | None, report: Report) -> None:
    if not feat or not info.fid:
        return
    for k, source in sorted(feat.acs.items()):
        ac = f"AC-{info.fid}-{k:02d}"
        if ac not in info.acs:
            report.add(
                doc.rel,
                1,
                "S-AC-SRC",
                f"thiếu {ac}: tiêu chí {k} của {info.fid} (docs/FEATURES.md mục 3) không được bỏ",
            )
            continue
        text = item_text(doc.text, info.acs[ac] - 1)
        if THRESHOLD_REASON in text:
            continue
        lost = sorted(numbers(source) - numbers(text))
        if lost:
            report.add(
                doc.rel,
                info.acs[ac],
                "S-AC-SRC",
                f"{ac} mất con số {', '.join(lost)} của tiêu chí gốc; giữ nguyên ngưỡng hoặc ghi '{THRESHOLD_REASON} …'",
            )
        if TARGET_MARK_RE.search(source) and not TARGET_MARK_RE.search(text):
            report.add(doc.rel, info.acs[ac], "S-AC-SRC", f"{ac} phải giữ nhãn [Mục tiêu] như tiêu chí gốc")


def _check_spec_sections(doc: Doc, feat: FeatureInfo | None, contracts: set[str], report: Report) -> None:
    sec = doc.section(2, "Bất biến liên quan")
    if sec is not None:
        found = invariant_codes(doc.body(sec))
        for code in sorted(c for c in found if not valid_invariant(c)):
            report.add(
                doc.rel, sec[0] + 1, "S-INVARIANT", f"mã bất biến '{code}' không tồn tại (I1–I7, AG1–AG8)"
            )
        if not found:
            report.add(doc.rel, sec[0] + 1, "S-INVARIANT", "chưa nêu mã bất biến nào (I1–I7, AG1–AG8)")
        for code in sorted(feat.invariants - found) if feat else []:
            report.add(doc.rel, sec[0] + 1, "S-INVARIANT", f"thiếu bất biến {code} (docs/FEATURES.md mục 3)")
    sec = doc.section(2, "Phụ thuộc")
    if sec is not None and feat:
        for dep in sorted(feat.deps - set(FEATURE_ID_RE.findall(doc.body(sec)))):
            report.add(doc.rel, sec[0] + 1, "S-DEP", f"thiếu phụ thuộc {dep} (docs/FEATURES.md mục 3)")
    sec = doc.section(2, "Hành vi theo chế độ vận hành")
    if sec is not None:
        for mode in ("ONLINE", "DEGRADED", "OFFLINE"):
            if mode not in doc.body(sec):
                report.add(doc.rel, sec[0] + 1, "S-MODES", f"chưa mô tả hành vi ở chế độ {mode}")
    sec = doc.section(2, "Hợp đồng dữ liệu vào/ra")
    if sec is not None:
        for i in range(sec[0] + 1, sec[1]):
            for name in CAMEL_CODE_RE.findall(doc.text[i]):
                if name not in contracts and "(mới)" not in doc.text[i]:
                    report.add(
                        doc.rel,
                        i + 1,
                        "S-CONTRACT",
                        f"'{name}' không phải hợp đồng dữ liệu đã có; nếu tính năng thêm hợp đồng, ghi '(mới)' cùng dòng",
                    )


def _check_status_table(
    doc: Doc, info: SpecInfo, tasks: TasksInfo, root: Path, report: Report, *, evidence: bool
) -> None:
    sec = doc.section(2, "Hiện trạng")
    if sec is None:
        return
    if not STATUS_HEAD_RE.match(doc.text[sec[0]]):
        report.add(
            doc.rel,
            sec[0] + 1,
            "S-STATUS",
            "tiêu đề phải là '## Hiện trạng (đối chiếu mã ngày dd/mm/yyyy, commit <sha>)'",
        )
    for i, cells in table_rows(doc, sec):
        ac = clean(cells[0])
        if not AC_ID_RE.fullmatch(ac):
            continue
        if ac in info.statuses:
            report.add(doc.rel, i + 1, "S-STATUS", f"{ac} xuất hiện hai lần trong bảng Hiện trạng")
            continue
        if len(cells) < 4:
            report.add(
                doc.rel,
                i + 1,
                "S-STATUS",
                "dòng phải có 4 cột: AC-ID | Trạng thái | Bằng chứng | Việc còn lại",
            )
            continue
        status, proof, todo = clean(cells[1]), cells[2].replace("`", ""), cells[3]
        info.statuses[ac] = status
        if status not in AC_STATUSES:
            report.add(
                doc.rel,
                i + 1,
                "S-STATUS",
                f"{ac}: trạng thái '{status}' không hợp lệ; dùng Đạt, Một phần, Chưa",
            )
            continue
        if status != "Chưa" and not REPO_PATH_RE.search(proof):
            report.add(
                doc.rel,
                i + 1,
                "S-STATUS",
                f"{ac} '{status}' cần bằng chứng là đường dẫn trong repo (backend/…:dòng)",
            )
        if status == "Đạt" and not (TEST_REF_RE.search(proof) or BARE_TEST_RE.search(proof)):
            report.add(doc.rel, i + 1, "S-STATUS", f"{ac} 'Đạt' phải nêu kiểm thử chứng minh (CC-11)")
        if status != "Đạt" and report.stage == STAGE_FULL:
            refs = TASK_ID_RE.findall(todo)
            if not refs:
                report.add(
                    doc.rel, i + 1, "S-STATUS", f"{ac} '{status}': cột Việc còn lại phải trỏ tới việc Txxx"
                )
            for tid in refs:
                if tid not in tasks.tasks:
                    report.add(doc.rel, i + 1, "S-STATUS", f"{ac}: {tid} không có trong tasks.md")
        if evidence:
            check_repo_refs(doc, i + 1, proof, root, report)
    for ac, line in info.acs.items():
        if ac not in info.statuses:
            report.add(doc.rel, line, "S-STATUS", f"{ac} chưa có dòng trong bảng Hiện trạng")


# ------------------------------------------------------------------ tasks.md
def parse_tasks(doc: Doc, stories: dict[int, str], report: Report) -> TasksInfo:
    info = TasksInfo()
    first = doc.first_heading()
    m = TASKS_TITLE_RE.match(first[1]) if first else None
    if m:
        info.title_fid = m.group(1)
    else:
        report.add(doc.rel, 1, "T-FORMAT", "tiêu đề phải là '# Tasks: Fxx — <tên tính năng>'")

    phase_of_line: dict[int, int] = {}
    story_phases: set[int] = set()
    for k, (i, level, _) in enumerate(doc.headings):
        pm = PHASE_RE.match(doc.text[i]) if level == 2 else None
        sm = PHASE_STORY_RE.search(pm.group("title")) if pm else None
        if not sm:
            continue
        story = int(sm.group(1))
        story_phases.add(story)
        end = next((j for j, lv, _ in doc.headings[k + 1 :] if lv <= 2), len(doc.text))
        phase_of_line.update(dict.fromkeys(range(i, end), story))
        subs = [(j, t) for j, lv, t in doc.headings if lv == 3 and i < j < end]
        test_at = next((j for j, t in subs if t.startswith("Kiểm thử")), None)
        impl_at = next((j for j, t in subs if t.startswith("Cài đặt")), None)
        if test_at is None:
            report.add(
                doc.rel,
                i + 1,
                "T-ORDER",
                f"phase của User Story {story} thiếu mục '### Kiểm thử (viết trước)'",
            )
        elif impl_at is not None and impl_at < test_at:
            report.add(doc.rel, impl_at + 1, "T-ORDER", "'### Cài đặt' phải đứng sau '### Kiểm thử' (CC-11)")
    for i, line in enumerate(doc.text):
        if STORY_PRIORITY_RE.search(line):
            report.add(
                doc.rel, i + 1, "S-PRIORITY", "ưu tiên story viết 'Ưu tiên story: Cao/Trung bình/Thấp'"
            )
        if CHECKBOX_RE.match(line):
            _parse_task_line(doc, i, stories, phase_of_line.get(i), info, report)
    for story in sorted(set(stories) - story_phases):
        report.add(
            doc.rel, 1, "T-STORY", f"thiếu '## Phase N: User Story {story} — …' cho User Story {story}"
        )
    if not any("docs/KHAI-BAO-SU-DUNG-AI.md" in doc.text[t.line - 1] for t in info.tasks.values()):
        report.add(doc.rel, 1, "T-AI-DECL", "thiếu việc cập nhật docs/KHAI-BAO-SU-DUNG-AI.md (CC-10)")
    _check_schedule(doc, info, report)
    _parse_matrix(doc, info, report)
    for i, line in enumerate(doc.text):
        if not CHECKBOX_RE.match(line):
            for tid in TASK_ID_RE.findall(line):
                if tid not in info.tasks:
                    report.add(doc.rel, i + 1, "T-REF", f"nhắc tới {tid} nhưng không có việc này")
    return info


def _parse_task_line(
    doc: Doc, i: int, stories: dict[int, str], in_phase: int | None, info: TasksInfo, report: Report
) -> None:
    m = TASK_RE.match(doc.text[i])
    if not m:
        report.add(
            doc.rel,
            i + 1,
            "T-FORMAT",
            f"dòng việc sai định dạng; đúng là '{TASK_FORMAT}'; việc xong: '- [x] … — bằng chứng: …'"
            " (dòng do /speckit-converge nối thêm cũng phải viết lại như vậy)",
        )
        return
    tid = m.group("id")
    if tid in info.tasks:
        report.add(doc.rel, i + 1, "T-ID", f"mã việc {tid} trùng với dòng {info.tasks[tid].line}")
        return
    hours = float(m.group("hours").replace(",", "."))
    if not 0 < hours <= MAX_TASK_HOURS:
        report.add(
            doc.rel, i + 1, "T-HOURS", f"{tid}: ~{m.group('hours')}h; mỗi việc phải > 0 và ≤ 4h (chia nhỏ ra)"
        )
    done = m.group("mark") in "xX"
    story = int(m.group("us")) if m.group("us") else None
    stage = m.group("gd")
    _check_task_tail(doc, i, tid, m.group("rest"), done, report)
    if in_phase is not None and story != in_phase:
        report.add(
            doc.rel,
            i + 1,
            "T-STORY",
            f"{tid} nằm trong phase User Story {in_phase} nên phải có [US{in_phase}]",
        )
    if story is not None and story not in stories:
        report.add(
            doc.rel, i + 1, "T-STORY", f"{tid} gắn [US{story}] nhưng spec.md không có User Story {story}"
        )
    elif story is not None and STAGE_RANK[stage] < STAGE_RANK[stories[story]]:
        report.add(
            doc.rel, i + 1, "T-STORY", f"{tid} là [{stage}] nhưng User Story {story} là [{stories[story]}]"
        )
    info.tasks[tid] = Task(tid, i + 1, done, stage)
    if not done:
        report.open_hours[(m.group("vai"), stage)] += hours


def _check_task_tail(doc: Doc, i: int, tid: str, rest: str, done: bool, report: Report) -> None:
    parts = [p.strip() for p in rest.split(" — ")]
    desc, segs = parts[0], parts[1:]
    dod = next((s for s in segs if s.startswith("DoD:")), None)
    proof = next((s for s in segs if s.lower().startswith("bằng chứng:")), None)
    others = [s for s in segs if s not in (dod, proof)]
    if not desc or not others or not PATHLIKE_RE.search(others[0].replace("`", "")):
        report.add(
            doc.rel,
            i + 1,
            "T-FORMAT",
            f"{tid}: sau mô tả phải có ' — <đường dẫn tệp>' (backend/tests/test_x.py)",
        )
    if done and (proof is None or not proof.split(":", 1)[1].strip()):
        report.add(
            doc.rel,
            i + 1,
            "T-FORMAT",
            f"{tid} đã xong nhưng thiếu ' — bằng chứng: <tệp, kiểm thử hoặc commit>'",
        )
    if not done and (dod is None or not dod.split(":", 1)[1].strip()):
        report.add(
            doc.rel, i + 1, "T-FORMAT", f"{tid} còn mở nhưng thiếu ' — DoD: <điều kiện xong kiểm được>'"
        )


def _check_schedule(doc: Doc, info: TasksInfo, report: Report) -> None:
    sec = doc.section(2, "Lịch theo mốc")
    if sec is None:
        names = " và ".join(f"'### {p}'" for _, p in SCHEDULE_BLOCKS)
        report.add(doc.rel, 1, "T-SCHEDULE", f"thiếu '## Lịch theo mốc' với hai khối {names}")
        return
    listed: dict[str, set[str]] = {}
    needed = SCHEDULE_BLOCKS + (
        (LATER_BLOCK,) if any(t.stage == LATER_BLOCK[0] and not t.done for t in info.tasks.values()) else ()
    )
    for stage, prefix in needed:
        sub = next(((a, b) for a, b in doc.sections(3, prefix) if sec[0] < a < sec[1]), None)
        listed[stage] = set()
        if sub is None:
            report.add(doc.rel, sec[0] + 1, "T-SCHEDULE", f"thiếu khối '### {prefix}'")
            continue
        for j in range(sub[0] + 1, sub[1]):
            for tid in TASK_ID_RE.findall(doc.text[j]):
                listed[stage].add(tid)
                task = info.tasks.get(tid)
                if task is not None and task.stage != stage:
                    report.add(
                        doc.rel,
                        j + 1,
                        "T-SCHEDULE",
                        f"{tid} là [{task.stage}] nhưng nằm trong khối '{prefix}'",
                    )
    blocks = dict(needed)
    for task in info.tasks.values():
        if not task.done and task.tid not in listed[task.stage]:
            report.add(
                doc.rel,
                task.line,
                "T-SCHEDULE",
                f"{task.tid} còn mở nhưng chưa có trong khối '{blocks[task.stage]}'",
            )


def _parse_matrix(doc: Doc, info: TasksInfo, report: Report) -> None:
    sec = doc.section(2, "Ma trận kịch bản chấp nhận")
    if sec is None:
        report.add(doc.rel, 1, "T-MATRIX", "thiếu '## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)'")
        return
    for i, cells in table_rows(doc, sec):
        ac = clean(cells[0])
        if not AC_ID_RE.fullmatch(ac):
            continue
        if ac in info.matrix:
            report.add(doc.rel, i + 1, "T-MATRIX", f"{ac} xuất hiện hai lần trong ma trận")
            continue
        info.matrix[ac] = (i + 1, cells[1:])
        if len(cells) < 3 or not TEST_REF_RE.search(cells[1].replace("`", "")):
            report.add(
                doc.rel,
                i + 1,
                "T-MATRIX",
                f"{ac}: cần cột Kiểm thử (backend/tests/test_x.py::test_y, web/e2e/x.spec.ts, web/scripts/x.test.mjs hoặc"
                " eval/cases/x.yaml#ca) và cột Task",
            )


# ------------------------------------------------------------------ plan.md
def check_plan(doc: Doc, fid: str | None, report: Report) -> None:
    first = doc.first_heading()
    m = PLAN_TITLE_RE.match(first[1]) if first else None
    if not m:
        report.add(doc.rel, 1, "P-SECTION", "tiêu đề phải là '# Kế hoạch triển khai: Fxx — <tên tính năng>'")
    elif fid and m.group(1) != fid:
        report.add(doc.rel, 1, "P-SECTION", f"tiêu đề plan mang {m.group(1)} nhưng spec là {fid}")
    for name in PLAN_SECTIONS:
        sec = doc.section(2, name)
        if sec is None:
            report.add(doc.rel, 1, "P-SECTION", f"thiếu mục '## {name}'")
        elif doc.is_empty(sec):
            report.add(doc.rel, sec[0] + 1, "P-SECTION", f"mục '## {name}' đang trống")
    _check_plan_context(doc, report)
    struct = doc.section(2, "Cấu trúc dự án")
    if struct is not None and not REPO_PATH_RE.search("\n".join(doc.visible[struct[0] + 1 : struct[1]])):
        report.add(
            doc.rel, struct[0] + 1, "P-SECTION", "Cấu trúc dự án phải ghi đường dẫn thật (backend/…, web/…)"
        )
    _check_gates(doc, report)


def _check_plan_context(doc: Doc, report: Report) -> None:
    ctx = doc.section(2, "Bối cảnh kỹ thuật")
    if ctx is None:
        return
    for label in PLAN_CONTEXT_LABELS:
        at = next((i for i in range(*ctx) if doc.text[i].strip().startswith(f"**{label}")), None)
        if at is None:
            report.add(doc.rel, ctx[0] + 1, "P-SECTION", f"Bối cảnh kỹ thuật thiếu '**{label}**: …'")
            continue
        value = doc.text[at].split("**:", 1)[-1].strip() if "**:" in doc.text[at] else ""
        if not value:
            report.add(doc.rel, at + 1, "P-SECTION", f"'{label}' chưa có nội dung")
        elif label == "Mục tiêu hiệu năng" and numbers(value) and not TARGET_MARK_RE.search(value):
            report.add(
                doc.rel, at + 1, "S-TARGET", "mục tiêu hiệu năng có con số nhưng thiếu nhãn [Mục tiêu]"
            )
    if not any(
        lv == 3 and ctx[0] < j < ctx[1] and t.startswith("Phụ thuộc mới") for j, lv, t in doc.headings
    ):
        report.add(doc.rel, ctx[0] + 1, "P-SECTION", "thiếu '### Phụ thuộc mới và giấy phép (CC-09)'")


def _check_gates(doc: Doc, report: Report) -> None:
    sec = doc.section(2, "Kiểm tra hiến pháp")
    if sec is None:
        return
    seen: set[str] = set()
    violations: list[tuple[str, int]] = []
    for i, cells in table_rows(doc, sec):
        gate = clean(cells[0])
        if not re.fullmatch(r"CC-\d{2}", gate):
            continue
        if gate not in GATES or gate in seen:
            report.add(
                doc.rel,
                i + 1,
                "P-GATE",
                f"{gate} không hợp lệ hoặc bị lặp (CC-01 … CC-12, mỗi cổng một dòng)",
            )
            continue
        seen.add(gate)
        pos = next((k for k, c in enumerate(cells[1:], 1) if clean(c) in GATE_VERDICTS), None)
        if pos is None:
            report.add(doc.rel, i + 1, "P-GATE", f"{gate}: kết luận phải là {', '.join(GATE_VERDICTS)}")
            continue
        verdict, proof = clean(cells[pos]), cells[-1] if pos < len(cells) - 1 else ""
        if is_blank(proof):
            report.add(doc.rel, i + 1, "P-GATE", f"{gate}: thiếu bằng chứng hoặc lý do ở cột cuối")
        elif verdict == "ĐẠT" and not (
            PATHLIKE_RE.search(proof.replace("`", "")) or BARE_TEST_RE.search(proof)
        ):
            report.add(
                doc.rel, i + 1, "P-GATE", f"{gate} ĐẠT phải dẫn tệp hoặc kiểm thử (backend/tests/test_x.py …)"
            )
        if verdict == "VI PHẠM":
            violations.append((gate, i + 1))
    for gate in GATES:
        if gate not in seen:
            report.add(doc.rel, sec[0] + 1, "P-GATE", f"thiếu dòng {gate} trong bảng Constitution Check")
    rows = table_rows(doc, doc.section(2, "Theo dõi độ phức tạp"))
    for gate, line in violations:
        row = next((cells for _, cells in rows if gate in clean(cells[0])), None)
        if row is None or len(row) < 5 or any(is_blank(c) for c in row):
            report.add(
                doc.rel,
                line,
                "P-COMPLEXITY",
                f"{gate} VI PHẠM cần một dòng đủ 5 cột ở Complexity Tracking"
                " (Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt)",
            )
        elif "Vai A" not in row[-1]:
            report.add(
                doc.rel,
                line,
                "P-COMPLEXITY",
                f"{gate}: Người duyệt phải là 'Vai A — chờ duyệt' hoặc 'Vai A — đã duyệt dd/mm'",
            )
        elif "đã duyệt" not in row[-1]:
            report.pending_violations.append(f"{doc.rel}: {gate} VI PHẠM chờ Vai A duyệt")


# ------------------------------------------------------------------ một thư mục spec
def iter_text_files(directory: Path) -> Iterator[Path]:
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
            yield path


def spec_stage(directory: Path, *, strict: bool) -> str:
    """Nháp: chưa có plan.md và tasks.md. Đầy đủ: đã có một trong hai, hoặc khi chạy --strict."""
    if strict or any((directory / name).is_file() for name in ("plan.md", "tasks.md")):
        return STAGE_FULL
    return STAGE_DRAFT


def check_spec_dir(
    directory: Path, root: Path, cat: Catalogue, report: Report, *, evidence: bool, strict: bool = False
) -> None:
    rel_dir = _rel(directory, root)
    report.checked += 1
    report.stage = report.stages[rel_dir] = spec_stage(directory, strict=strict)
    try:
        _check_spec_dir(directory, rel_dir, root, cat, report, evidence=evidence)
    finally:
        report.stage = STAGE_FULL


def _check_spec_dir(
    directory: Path, rel_dir: str, root: Path, cat: Catalogue, report: Report, *, evidence: bool
) -> None:
    dm = DIR_RE.match(directory.name)
    if not dm:
        report.add(
            f"{rel_dir}/", 1, "D-NAME", "tên thư mục phải là NNN-ten-ngan (3 chữ số, kebab-case tiếng Anh)"
        )
    docs: dict[str, Doc] = {}
    for name in ("spec.md", "plan.md", "tasks.md"):
        if (directory / name).is_file():
            docs[name] = Doc.load(directory / name, root)
        elif name == "spec.md" or report.stage == STAGE_FULL:
            report.add(f"{rel_dir}/{name}", 1, "D-FILES", f"thiếu tệp bắt buộc {name}")
    for path in iter_text_files(directory):
        top = path.parent == directory and path.name in docs
        check_hygiene(docs[path.name] if top else Doc.load(path, root), report, placeholders=top)

    spec_doc, plan_doc, tasks_doc = docs.get("spec.md"), docs.get("plan.md"), docs.get("tasks.md")
    spec = parse_spec(spec_doc, report) if spec_doc else SpecInfo()
    tasks = parse_tasks(tasks_doc, spec.stories, report) if tasks_doc else TasksInfo()
    if spec_doc:
        check_spec(spec_doc, spec, cat, tasks, root, report, evidence=evidence)
    if plan_doc:
        check_plan(plan_doc, spec.fid, report)
    if spec_doc and tasks_doc:
        _cross_check(spec, tasks, tasks_doc, root, report, evidence=evidence)
    for doc in (d for d in (plan_doc, tasks_doc) if d and spec_doc):
        for i, line in enumerate(doc.text):
            for ac in AC_ID_RE.findall(line):
                if ac not in spec.acs:
                    report.add(doc.rel, i + 1, "T-REF", f"{ac} không được định nghĩa trong spec.md")
    if dm and spec.fid:
        _check_dir_name(rel_dir, dm, spec.fid, cat, report)


def _cross_check(
    spec: SpecInfo, tasks: TasksInfo, doc: Doc, root: Path, report: Report, *, evidence: bool
) -> None:
    if spec.fid and tasks.title_fid and tasks.title_fid != spec.fid:
        report.add(doc.rel, 1, "T-FORMAT", f"tiêu đề tasks mang {tasks.title_fid} nhưng spec là {spec.fid}")
    for ac, line in spec.acs.items():
        row = tasks.matrix.get(ac)
        if row is None:
            report.add(
                doc.rel, 1, "T-MATRIX", f"{ac} (spec.md:{line}) chưa có dòng trong ma trận AC → kiểm thử"
            )
            continue
        for tid in TASK_ID_RE.findall(" ".join(row[1][1:])):
            if tid not in tasks.tasks:
                report.add(doc.rel, row[0], "T-REF", f"ma trận trỏ tới {tid} nhưng không có việc này")
        if evidence and spec.statuses.get(ac) == "Đạt" and not has_existing_test(row[1][0], root):
            report.add(
                doc.rel, row[0], "T-MATRIX", f"{ac} 'Đạt' nhưng không kiểm thử nào ở ma trận có trong repo"
            )


def _check_dir_name(rel_dir: str, dm: re.Match[str], fid: str, cat: Catalogue, report: Report) -> None:
    feat = cat.features.get(fid)
    if feat is None:
        return
    if int(dm.group(1)) != int(fid[1:]):
        report.add(f"{rel_dir}/", 1, "D-NAME", f"số thư mục phải bằng số của {fid}: {int(fid[1:]):03d}")
    if dm.group(2) != feat.short:
        report.add(f"{rel_dir}/", 1, "D-NAME", f"tên ngắn phải là '{feat.short}' (docs/FEATURES.md mục 2)")
    rows = cat.mapping.get(fid, [])
    if cat.mapping and not any(r.directory.rstrip("/") == rel_dir for r in rows):
        report.add(
            FEATURES_REL, rows[0].line if rows else 1, "F-MAP", f"bảng 5.5 chưa ghi '{rel_dir}/' cho {fid}"
        )


# ------------------------------------------------------------------ chạy
def discover(root: Path) -> list[Path]:
    specs = root / "specs"
    return sorted(p for p in specs.iterdir() if p.is_dir()) if specs.is_dir() else []


def run(
    root: Path, targets: Sequence[Path] | None = None, *, evidence: bool = True, strict: bool = False
) -> Report:
    """Kiểm `targets` (None = mọi thư mục trong specs/ và cả bảng 5.5); `strict` coi mọi thư mục là đầy đủ."""
    report = Report()
    cat = load_catalogue(root, report)
    for directory in discover(root) if targets is None else targets:
        check_spec_dir(directory, root, cat, report, evidence=evidence, strict=strict)
    if targets is None and cat.features:
        check_mapping_table(cat, root, report)
    report.findings = sorted(set(report.findings))
    return report


def print_summary(report: Report) -> None:
    print("\nGiờ việc còn mở (ước lượng) theo vai và giai đoạn:")
    stages = ["GĐ0", "GĐ1"] + (["GĐ2+"] if any(s == "GĐ2+" for _, s in report.open_hours) else [])
    print("| Vai | " + " | ".join(stages) + " |")
    print("|---" * (len(stages) + 1) + "|")
    for role in "ABCDE":
        cells = " | ".join(f"{report.open_hours[(role, s)]:g}h" for s in stages)
        print(f"| Vai {role} | {cells} |")
    for line in report.pending_violations:
        print(f"Chờ duyệt: {line}")


def main(argv: Sequence[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Kiểm cấu trúc specs/NNN-ten-ngan/ (docs/FEATURES.md mục 5)."
    )
    parser.add_argument(
        "dirs", nargs="*", type=Path, help="thư mục spec cần kiểm; bỏ trống = mọi specs/NNN-*"
    )
    parser.add_argument(
        "--root", type=Path, default=REPO_ROOT, help="gốc repo (mặc định: thư mục cha của tools/)"
    )
    parser.add_argument(
        "--no-evidence", action="store_true", help="không kiểm đường dẫn bằng chứng có tồn tại"
    )
    parser.add_argument(
        "--summary", action="store_true", help="in thêm số giờ việc còn mở theo vai và giai đoạn"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="kiểm mọi thư mục như gói đầy đủ (spec + plan + tasks): luật cấu trúc là LỖI cả với bản nháp",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    targets: list[Path] | None = None
    if args.dirs:
        targets = []
        for d in args.dirs:
            path = (d if d.is_absolute() else Path.cwd() / d).resolve()
            if not path.is_dir():
                parser.error(f"không thấy thư mục spec: {d}")
            if path.parent != (root / "specs").resolve():
                parser.error(f"{d} không nằm ngay trong {(root / 'specs').as_posix()}/")
            targets.append(path)
    report = run(root, targets, evidence=not args.no_evidence, strict=args.strict)
    errors, warnings = report.errors, report.warnings
    for finding in errors + warnings:
        print(finding)
    if args.summary:
        print_summary(report)
    drafts = sum(stage == STAGE_DRAFT for stage in report.stages.values())
    if drafts:
        print(
            f"Thư mục nháp (chưa có plan.md, tasks.md): chỉ {', '.join(sorted(HARD_RULES))} là LỖI;"
            " thêm --strict để kiểm như gói đầy đủ."
        )
    print(
        f"check_specs: đã kiểm {report.checked} thư mục spec"
        f" ({report.checked - drafts} {STAGE_FULL}, {drafts} {STAGE_DRAFT}),"
        f" {len(errors)} lỗi, {len(warnings)} cảnh báo."
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
