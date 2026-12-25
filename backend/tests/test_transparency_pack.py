"""F28 GĐ1: gói minh bạch (``tools/transparency_pack.py``), theo contracts/transparency-pack-cli.md và data-model.md.

Kiểm thử của Vai E (T004, T010–T012, T020, T030, T031, T050), Vai B viết thay trước khi viết mã (đỏ trước), mời Vai E rà.

- ``deps``: bảng phủ mọi gói của hai tệp khóa, đúng nhóm, ghi nền tảng; gói cấm ở nhóm tùy chọn làm mã thoát 1; nhãn
  mơ hồ và văn bản tự do thành "chưa xác định", không đoán; gói cần duyệt thiếu ngoại lệ đã duyệt làm mã thoát 2; hai lần
  chạy cho cùng byte; chạy được khi mạng bị chặn (lớp chặn mạng của conftest).
- ``check``: bảng lệch tệp khóa thoát 5 và chỉ lệnh sinh lại; DPIA phủ mọi trường hợp đồng và mọi mô-đun gọi mạng (7);
  mỗi bộ dữ liệu có datasheet đủ mục (8). Mã thoát là mã nhỏ nhất khác 0.
- ``versions``: bảng phiên bản lấy từ nhật ký, chỉ đọc các khóa được phép; chuỗi băm đứt thì thoát 4, không ghi tệp.

Mọi gói, giấy phép, nhật ký là dữ liệu tổng hợp (``tests/fixtures/f28``); số điện thoại dạng 0900000xxx.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sqlite3
import sys
from contextlib import closing
from datetime import timedelta
from pathlib import Path

import pytest

from cuunan.domain.enums import ActorKind
from cuunan.ledger import DecisionLedger
from tests.conftest import T0

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("transparency_pack", ROOT / "tools" / "transparency_pack.py")
assert _spec is not None
assert _spec.loader is not None
tp = importlib.util.module_from_spec(_spec)
sys.modules["transparency_pack"] = tp  # dataclass cần mô-đun đã đăng ký
_spec.loader.exec_module(tp)

FIX = Path(__file__).parent / "fixtures" / "f28"


def _deps(tmp_path: Path, *extra: str, mapping: Path | None = None, uv_lock: Path | None = None) -> int:
    return tp.main(
        [
            "deps",
            "--uv-lock",
            str(uv_lock or FIX / "uv.lock"),
            "--pnpm-lock",
            str(FIX / "pnpm-lock.yaml"),
            "--node-licenses",
            str(FIX / "node-licenses.json"),
            "--python-licenses",
            str(FIX / "python-licenses.json"),
            "--mapping",
            str(mapping or FIX / "giay-phep-anh-xa.json"),
            "--out",
            str(tmp_path),
            *extra,
        ]
    )


def _rows(out: Path) -> dict[str, dict]:
    table = json.loads((out / "phu-thuoc.json").read_text(encoding="utf-8"))
    return {r["ten"]: r for r in table["dong"]}


# ------------------------------------------------------------------ deps (T010, T011)
def test_dependency_table_covers_lockfiles(tmp_path, capsys):
    code = _deps(tmp_path)
    out = capsys.readouterr().out
    assert code == 1  # gói cấm ở nhóm tùy chọn (cloud) vẫn chặn
    assert "CẤM: goi-cloud-cam 0.9.0 (AGPL-3.0-only) nhóm tuy-chon" in out
    rows = _rows(tmp_path)
    assert set(rows) == {
        "goi-san-pham",
        "goi-chi-linux",
        "goi-gian-tiep",
        "goi-van-ban-tu-do",
        "goi-cloud-cam",
        "goi-phat-trien",
        "ban-do",
        "@nhom/bieu-tuong",
        "kiem-thu-web",
    }
    assert "cuunan" not in rows  # chính dự án không phải phụ thuộc
    groups = {name: r["nhom"] for name, r in rows.items()}
    assert groups == {
        "goi-san-pham": "san-pham",
        "goi-chi-linux": "san-pham",
        "goi-gian-tiep": "san-pham",
        "goi-van-ban-tu-do": "san-pham",
        "goi-cloud-cam": "tuy-chon",
        "goi-phat-trien": "phat-trien",
        "ban-do": "san-pham",
        "@nhom/bieu-tuong": "san-pham",
        "kiem-thu-web": "phat-trien",
    }
    assert rows["goi-chi-linux"]["nen_tang"] == "sys_platform == 'linux'"
    assert rows["goi-san-pham"]["nen_tang"] is None
    assert (rows["goi-san-pham"]["truc_tiep"], rows["goi-gian-tiep"]["truc_tiep"]) == (True, False)
    assert (rows["kiem-thu-web"]["truc_tiep"], rows["@nhom/bieu-tuong"]["truc_tiep"]) == (True, False)
    assert rows["goi-gian-tiep"]["spdx"] == "MIT"
    assert rows["goi-gian-tiep"]["nguon_spdx"] == "ánh xạ"
    assert rows["goi-san-pham"]["nguon_spdx"] == "siêu dữ liệu"
    # Gói chỉ Linux: luôn lấy từ ánh xạ theo gói, bỏ qua siêu dữ liệu đã cài, để bảng giống nhau trên Windows và CI
    assert (rows["goi-chi-linux"]["spdx"], rows["goi-chi-linux"]["nguon_spdx"]) == ("MIT", "ánh xạ")
    assert rows["ban-do"]["spdx"] == "BSD-3-Clause"
    table = json.loads((tmp_path / "phu-thuoc.json").read_text(encoding="utf-8"))
    assert table["tong"]["python"] == 6
    assert table["tong"]["node"] == 3
    assert table["tong"]["cam"] == 1
    assert len(table["nguon"]["uv_lock_sha256"]) == 64
    md = (tmp_path / "phu-thuoc.md").read_text(encoding="utf-8")
    assert "goi-cloud-cam" in md


def test_deps_offline_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    _deps(a)
    _deps(b)
    for name in ("phu-thuoc.json", "phu-thuoc.md"):
        assert (a / name).read_bytes() == (b / name).read_bytes()
    raw = (a / "phu-thuoc.json").read_text(encoding="utf-8")
    assert raw.endswith("\n")
    assert json.loads(raw)["dong"] == sorted(
        json.loads(raw)["dong"], key=lambda r: (r["he_sinh_thai"], r["ten"], r["phien_ban"])
    )


def test_crlf_checkout_is_not_drift(tmp_path, capsys):
    """Bản checkout Windows (core.autocrlf) đổi xuống dòng của tệp khóa: không được báo lệch."""
    lock = _lock_without_forbidden(tmp_path)
    _deps(tmp_path / "ra", uv_lock=lock)
    lock.write_bytes(lock.read_bytes().replace(b"\n", b"\r\n"))
    capsys.readouterr()
    tp.main(
        [
            "check",
            "--only",
            "deps",
            "--uv-lock",
            str(lock),
            "--pnpm-lock",
            str(FIX / "pnpm-lock.yaml"),
            "--node-licenses",
            str(FIX / "node-licenses.json"),
            "--python-licenses",
            str(FIX / "python-licenses.json"),
            "--mapping",
            str(FIX / "giay-phep-anh-xa.json"),
            "--out",
            str(tmp_path / "ra"),
        ]
    )
    assert "LỆCH" not in capsys.readouterr().out


def test_unknown_license_not_guessed(tmp_path):
    _deps(tmp_path)
    rows = _rows(tmp_path)
    free = rows["goi-van-ban-tu-do"]  # văn bản giấy phép tự do: không đoán là MIT
    assert (free["spdx"], free["nguon_spdx"], free["phan_loai"]) == (
        "chưa xác định",
        "không có",
        "chua-xac-dinh",
    )
    bsd = rows["goi-phat-trien"]  # "BSD License" không rõ 2 hay 3 điều khoản: phải ánh xạ theo gói
    assert (bsd["spdx"], bsd["phan_loai"]) == ("chưa xác định", "chua-xac-dinh")


def _mapping(tmp_path: Path, **extra) -> Path:
    data = json.loads((FIX / "giay-phep-anh-xa.json").read_text(encoding="utf-8"))
    for key, rows in extra.items():
        data[key] = data.get(key, []) + rows
    path = tmp_path / "anh-xa.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def _lock_without_forbidden(tmp_path: Path) -> Path:
    text = (FIX / "uv.lock").read_text(encoding="utf-8")
    text = text.replace(
        '[package.optional-dependencies]\ncloud = [\n    { name = "goi-cloud-cam" },\n]\n', ""
    )
    path = tmp_path / "uv.lock"
    path.write_bytes(text.encode("utf-8"))  # giữ LF như tệp khóa thật, kể cả trên Windows
    return path


def test_review_packages_need_reason(tmp_path, capsys):
    lock = _lock_without_forbidden(tmp_path)
    van_ban = {
        "goi": "goi-van-ban-tu-do",
        "phien_ban": "2.0.0",
        "spdx": "MPL-2.0",
        "ghi_chu": "đọc tệp LICENSE",
    }
    # Ánh xạ chưa ai duyệt thì bị bỏ qua: gói vẫn chưa xác định, và thiếu lý do làm mã thoát 2
    unsigned = _mapping(tmp_path, anh_xa=[{**van_ban, "vai_duyet": "Vai A"}])
    assert _deps(tmp_path / "o1", mapping=unsigned, uv_lock=lock) == 2
    out = capsys.readouterr().out
    assert "THIẾU LÝ DO: goi-van-ban-tu-do 2.0.0 (chưa xác định)" in out
    assert "bỏ qua" in out  # bước kiểm nói rõ dòng ánh xạ bị bỏ vì thiếu ngày duyệt

    signed = {**van_ban, "vai_duyet": "Vai A", "ngay_duyet": "16/12/2026"}
    mpl = _mapping(tmp_path, anh_xa=[signed])
    assert _deps(tmp_path / "o2", mapping=mpl, uv_lock=lock) == 2
    assert "THIẾU LÝ DO: goi-van-ban-tu-do 2.0.0 (MPL-2.0)" in capsys.readouterr().out

    reason = {
        "goi": "goi-van-ban-tu-do",
        "spdx": "MPL-2.0",
        "ly_do": "gián tiếp, dùng nguyên bản, không sửa mã",
    }
    half = _mapping(tmp_path, anh_xa=[signed], ngoai_le=[{**reason, "vai_duyet": "Vai A"}])
    assert (
        _deps(tmp_path / "o3", mapping=half, uv_lock=lock) == 2
    )  # ngoại lệ thiếu ngày duyệt không được dùng

    full = _mapping(
        tmp_path, anh_xa=[signed], ngoai_le=[{**reason, "vai_duyet": "Vai A", "ngay_duyet": "16/12/2026"}]
    )
    assert _deps(tmp_path / "o4", mapping=full, uv_lock=lock) == 0
    row = _rows(tmp_path / "o4")["goi-van-ban-tu-do"]
    assert (row["phan_loai"], row["ly_do"], row["vai_duyet"]) == ("can-duyet", reason["ly_do"], "Vai A")


def test_unreadable_inputs_exit_3(tmp_path, capsys):
    broken = tmp_path / "hong.json"
    broken.write_text("{không phải json", encoding="utf-8")
    assert _deps(tmp_path, mapping=broken) == 3
    assert "hong.json" in capsys.readouterr().out


# ------------------------------------------------------------------ check: bảng lệch tệp khóa (T012)
def test_table_drift_detected(tmp_path, capsys):
    lock = _lock_without_forbidden(tmp_path)
    _deps(tmp_path, uv_lock=lock)
    lock.write_text(
        lock.read_text(encoding="utf-8").replace('version = "3.1.4"', 'version = "3.2.0"'), encoding="utf-8"
    )
    capsys.readouterr()
    code = tp.main(
        [
            "check",
            "--only",
            "deps",
            "--uv-lock",
            str(lock),
            "--pnpm-lock",
            str(FIX / "pnpm-lock.yaml"),
            "--node-licenses",
            str(FIX / "node-licenses.json"),
            "--python-licenses",
            str(FIX / "python-licenses.json"),
            "--mapping",
            str(FIX / "giay-phep-anh-xa.json"),
            "--out",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out
    assert code == 2  # mã nhỏ nhất khác 0: bảng còn gói chưa xác định thiếu lý do (2) và bảng lệch (5)
    assert (
        "LỆCH: goi-gian-tiep 3.1.4 → 3.2.0; chạy: uv run --project backend python tools/transparency_pack.py deps"
        in out
    )
    assert "THIẾU LÝ DO" in out  # in mọi lỗi trước khi thoát


def test_check_writes_nothing(tmp_path):
    _deps(tmp_path)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    tp.main(["check", "--only", "deps", "--out", str(tmp_path), "--uv-lock", str(FIX / "uv.lock")])
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before


# ------------------------------------------------------------------ versions (T020)
def _ledger(path: Path) -> DecisionLedger:
    ledger = DecisionLedger(path)
    rows = [
        ("TRIAGE:XEP_MUC", ActorKind.MODEL, "mcda-v2", {"vi": "Hòa Thịnh"}),
        ("POLICY:CHAN", ActorKind.SYSTEM, None, {"policy_version": "policy-kiem-thu-1", "rule": "POL-003"}),
        ("INTAKE", ActorKind.SYSTEM, None, {"note": "gọi anh Ba 0900000123"}),
        ("EXTRACT", ActorKind.MODEL, "extract-v2", {}),
        ("POLICY:HOI", ActorKind.SYSTEM, None, {"policy_version": "policy-kiem-thu-1"}),
        ("TEST:GHIM", ActorKind.SYSTEM, None, {"lat": 12.889}),
    ]
    for k, (action, kind, model, payload) in enumerate(rows):
        ledger.append(
            actor_kind=kind,
            actor_id="kiem-thu",
            action=action,
            payload=payload,
            model_version=model,
            at=T0 + timedelta(minutes=k),
        )
    return ledger


def test_versions_from_ledger_no_payload(tmp_path):
    log = tmp_path / "nhat-ky.jsonl"
    _ledger(log)
    assert tp.main(["versions", "--ledger", str(log), "--out", str(tmp_path)]) == 0
    md = (tmp_path / "phien-ban.md").read_text(encoding="utf-8")
    assert "policy-kiem-thu-1" in md
    assert "mcda-v2" in md
    assert "extract-v2" in md
    assert "khai trong mã, chưa thấy trong nhật ký" in md  # POLICY_VERSION thật chưa có trong nhật ký mẫu
    assert "0900000123" not in md
    assert "Hòa Thịnh" not in md
    assert "12.889" not in md
    assert "6 bản ghi" in md


def test_versions_without_ledger_lists_code_versions(tmp_path):
    assert tp.main(["versions", "--out", str(tmp_path)]) == 0
    md = (tmp_path / "phien-ban.md").read_text(encoding="utf-8")
    assert "Chưa có nhật ký lưu bền" in md
    assert "khai trong mã, chưa thấy trong nhật ký" in md


def test_broken_ledger_stops(tmp_path, capsys):
    log = tmp_path / "nhat-ky.jsonl"
    _ledger(log)
    lines = log.read_text(encoding="utf-8").splitlines()
    lines[1] = lines[1].replace("POLICY:CHAN", "POLICY:CHO_PHEP")
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert tp.main(["versions", "--ledger", str(log), "--out", str(tmp_path / "ra")]) == 4
    assert "NHẬT KÝ ĐỨT CHUỖI tại seq 1" in capsys.readouterr().out
    assert not (tmp_path / "ra" / "phien-ban.md").exists()


def test_versions_reads_sqlite_store(tmp_path):
    """Quickstart bước 4: từ F02 T016 nhật ký lưu bền là ``ledger.sqlite3``; lệnh versions đọc được mà không ghi vào kho."""
    db = tmp_path / "ledger.sqlite3"
    _ledger(db).close()
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert tp.main(["versions", "--ledger", str(db), "--out", str(tmp_path / "ra")]) == 0
    md = (tmp_path / "ra" / "phien-ban.md").read_text(encoding="utf-8")
    assert "policy-kiem-thu-1" in md
    assert "6 bản ghi" in md
    assert "0900000123" not in md
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == before


def test_versions_reads_a_store_that_is_still_open(tmp_path):
    """Máy chủ còn giữ kho: bản ghi mới có thể còn trong tệp -wal; lệnh phải đọc cả phần đó."""
    db = tmp_path / "ledger.sqlite3"
    ledger = _ledger(db)
    try:
        assert (tmp_path / "ledger.sqlite3-wal").exists()
        assert tp.main(["versions", "--ledger", str(db), "--out", str(tmp_path / "ra")]) == 0
        assert "6 bản ghi" in (tmp_path / "ra" / "phien-ban.md").read_text(encoding="utf-8")
    finally:
        ledger.close()


def test_broken_sqlite_ledger_stops(tmp_path, capsys):
    db = tmp_path / "ledger.sqlite3"
    _ledger(db).close()
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("DROP TRIGGER decision_log_no_update")  # người giữ tệp làm được (giả định của F02)
        conn.execute(
            "UPDATE decision_log SET entry_json = replace(entry_json, 'POLICY:CHAN', 'POLICY:CHO_PHEP') WHERE seq = 1"
        )
        conn.commit()
    assert tp.main(["versions", "--ledger", str(db), "--out", str(tmp_path / "ra")]) == 4
    assert "NHẬT KÝ ĐỨT CHUỖI tại seq 1" in capsys.readouterr().out
    assert not (tmp_path / "ra" / "phien-ban.md").exists()


def test_missing_sqlite_ledger_is_unreadable(tmp_path):
    db = tmp_path / "khong-co.sqlite3"
    assert tp.main(["versions", "--ledger", str(db), "--out", str(tmp_path / "ra")]) == 3
    assert not db.exists()  # không tạo kho rỗng


# ------------------------------------------------------------------ DPIA (T030, T031)
def test_dpia_covers_every_contract_field():
    """DPIA của repo có đúng một dòng cho mỗi trường của mọi hợp đồng, và loại đúng cho trường nhạy cảm."""
    text = (ROOT / "docs" / "minh-bach" / "dpia.md").read_text(encoding="utf-8")
    assert tp.dpia_field_problems(text) == []


def test_dpia_field_check_reports_missing_and_misclassified():
    text = (ROOT / "docs" / "minh-bach" / "dpia.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    dropped = [ln for ln in lines if not ln.startswith("| `MessageIn.phone`")]
    assert "DPIA: thiếu MessageIn.phone" in tp.dpia_field_problems("\n".join(dropped))
    relabelled = [
        ln.replace("cá nhân nhạy cảm", "không phải cá nhân") if ln.startswith("| `LocationIn.lat`") else ln
        for ln in lines
    ]
    problems = tp.dpia_field_problems("\n".join(relabelled))
    assert any(p.startswith("DPIA: LocationIn.lat") for p in problems)


def test_dpia_outbound_channels_zero_real_pii(tmp_path):
    text = (ROOT / "docs" / "minh-bach" / "dpia.md").read_text(encoding="utf-8")
    assert tp.dpia_outbound_problems(text, ROOT / "backend" / "src" / "cuunan") == []
    # Một mô-đun mới gọi mạng mà DPIA chưa có dòng: lỗi
    src = tmp_path / "cuunan"
    shutil.copytree(ROOT / "backend" / "src" / "cuunan", src, ignore=shutil.ignore_patterns("__pycache__"))
    (src / "goi_ra_ngoai.py").write_text("import httpx\n", encoding="utf-8")
    assert "DPIA: thiếu kênh cuunan/goi_ra_ngoai.py" in tp.dpia_outbound_problems(text, src)
    # Cột cuối khác 0: lỗi
    nonzero = text.replace("| 0 |", "| 1 |", 1)
    assert any("khác 0" in p for p in tp.dpia_outbound_problems(nonzero, ROOT / "backend" / "src" / "cuunan"))


# ------------------------------------------------------------------ datasheet (T050, T051, T052)
def test_datasheet_for_every_dataset():
    assert tp.datasheet_problems(ROOT) == []


def test_reference_and_cases_datasheets_cover_required_notes():
    """F28 T050–T052: datasheet vùng ngập nêu tự sinh bằng chứng S1; bí danh có ví dụ không dấu tên cũ."""
    ref_md = (ROOT / "data" / "reference" / "datasheet.md").read_text(encoding="utf-8").lower()
    assert "tự sinh bằng chứng" in ref_md
    assert "hoa thinh" in ref_md
    assert "phu yen" in ref_md

    cases_md = (ROOT / "eval" / "cases" / "datasheet.md").read_text(encoding="utf-8").lower()
    assert "phat-trien" in cases_md
    assert "eval/frozen.md" in cases_md


def test_dpia_open_risks_and_ledger_listed():
    """F28 T032, T033 (phần DPIA): rủi ro mở trung thực, không tuyên bố 'đã che hết', có rủi ro nhật ký."""
    dpia = (ROOT / "docs" / "minh-bach" / "dpia.md").read_text(encoding="utf-8").lower()
    assert "đã che hết" not in dpia
    assert "nhật ký quyết định" in dpia
    assert "f02" in dpia


def test_missing_datasheet_is_reported(tmp_path):
    (tmp_path / "data" / "scenarios" / "S9-thu").mkdir(parents=True)
    (tmp_path / "data" / "reference").mkdir(parents=True)
    (tmp_path / "data" / "reference" / "doi.json").write_text("[]", encoding="utf-8")
    (tmp_path / "eval" / "cases").mkdir(parents=True)
    problems = tp.datasheet_problems(tmp_path)
    assert "DATASHEET: data/scenarios/S9-thu thiếu datasheet.md" in problems
    assert "DATASHEET: data/reference/doi.json thiếu datasheet.md" in problems
    (tmp_path / "data" / "reference" / "datasheet.md").write_text(
        "# Datasheet\n\n## doi.json\n\n### Mục đích\n\nx\n", encoding="utf-8"
    )
    problems = tp.datasheet_problems(tmp_path)
    assert "DATASHEET: data/reference/doi.json thiếu Giấy phép" in problems
    assert not any("Mục đích" in p and "doi.json" in p for p in problems)


@pytest.mark.parametrize("codes", [[0, 0], [7, 5, 8], [2, 0, 6]])
def test_exit_code_is_the_smallest_failure(codes):
    nonzero = [c for c in codes if c]
    assert tp.worst(codes) == (min(nonzero) if nonzero else 0)


# ------------------------------------------------------------------ thẻ mô hình (F28 T021, T022 — Vai C)
def _write_report(
    root: Path,
    run_id: str,
    *,
    mode: str = "ket-qua",
    dataset_role: str = "giu-rieng",
    file_hash: str = "a" * 64,
    value: float = 0.96,
) -> str:
    run_dir = root / "eval" / "results" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "mode": mode,
        "summary": {
            "dataset_role": dataset_role,
            "files": {"eval/cases/giu-rieng-01.yaml": file_hash},
        },
        "metrics": {"p1_recall": {"value": value}},
    }
    (run_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
    return f"eval/results/{run_id}/report.json#p1_recall"


def test_model_card_numbers_sourced(tmp_path, capsys):
    frozen = tmp_path / "eval" / "FROZEN.md"
    frozen.parent.mkdir(parents=True, exist_ok=True)
    good_hash = "a" * 64
    frozen.write_text(
        "| Tệp | sha256 | Ngày | Vai duyệt | Ghi chú |\n"
        "|---|---|---|---|---|\n"
        f"| eval/cases/giu-rieng-01.yaml | {good_hash} | 16/12/2026 | Vai A | mẫu |\n",
        encoding="utf-8",
    )

    src_dev = _write_report(tmp_path, "r-dev", dataset_role="phat-trien", file_hash=good_hash)
    src_exp = _write_report(tmp_path, "r-exp", mode="kham-pha", file_hash=good_hash)
    src_bad_hash = _write_report(tmp_path, "r-hash", file_hash="b" * 64)
    src_val = _write_report(tmp_path, "r-val", file_hash=good_hash, value=0.92)
    src_ok = _write_report(tmp_path, "r-ok", file_hash=good_hash, value=0.96)

    card_ok = (
        "# Thẻ mô hình\n\n"
        "## Bảng chỉ số\n\n"
        "| Thành phần | Chỉ số | Giá trị | Nguồn | Nhãn |\n"
        "|---|---|---|---|---|\n"
        "| Xếp mức | incident_p1_recall | ≥ 95% |  | [Mục tiêu] |\n"
        f"| Xếp mức | incident_p1_recall | 0.96 | `{src_ok}` | [Đã đo] |\n"
    )
    assert tp.model_card_problems(card_ok, root=tmp_path) == []

    card_bad = (
        "# Thẻ mô hình\n\n"
        "## Bảng chỉ số\n\n"
        "| Thành phần | Chỉ số | Giá trị | Nguồn | Nhãn |\n"
        "|---|---|---|---|---|\n"
        "| Xếp mức | p1_recall | 95% |  | chưa có nhãn mục tiêu |\n"
        f"| Xếp mức | p1_recall | 0.96 | `{src_dev}` | [Đã đo] |\n"
        f"| Xếp mức | p1_recall | 0.96 | `{src_exp}` | [Đã đo] |\n"
        f"| Xếp mức | p1_recall | 0.96 | `{src_bad_hash}` | [Đã đo] |\n"
        f"| Xếp mức | p1_recall | 0.99 | `{src_val}` | [Đã đo] |\n"
    )
    problems = tp.model_card_problems(card_bad, root=tmp_path)
    assert len(problems) == 5
    for p in problems:
        assert p.startswith("THẺ MÔ HÌNH dòng "), p

    # Kiểm lệnh check --only model-card thoát mã 6 khi thẻ có lỗi
    out_dir = tmp_path / "minh-bach"
    out_dir.mkdir()
    (out_dir / "the-mo-hinh.md").write_text(card_bad, encoding="utf-8")
    code = tp.main(
        [
            "check",
            "--only",
            "model-card",
            "--out",
            str(out_dir),
            "--uv-lock",
            str(FIX / "uv.lock"),
            "--pnpm-lock",
            str(FIX / "pnpm-lock.yaml"),
        ]
    )
    assert code == 6
    assert "THẺ MÔ HÌNH dòng" in capsys.readouterr().out


def test_model_card_sections():
    card_path = ROOT / "docs" / "minh-bach" / "the-mo-hinh.md"
    assert card_path.exists(), "chưa có docs/minh-bach/the-mo-hinh.md (F28 T025)"
    text = card_path.read_text(encoding="utf-8")
    assert tp.model_card_section_problems(text) == []
    assert tp.model_card_problems(text, root=ROOT) == []
    assert "chưa dùng" in text.lower()
    assert "chỉ ở online" in text.lower()
    assert "phien-ban.md" in text


def test_model_card_matches_final_config_rules_and_tests():
    text = (ROOT / "docs" / "minh-bach" / "the-mo-hinh.md").read_text(encoding="utf-8")
    assert tp.model_card_repo_problems(text) == []
    # Ba lỗi an toàn biết ngày 10/12/2026 (AC-F28-10): mỗi lỗi có một dòng, nêu trạng thái và kiểm thử giữ lại.
    for bug in ("tự hạ P1", "P1 kẹt sau khi leo thang", "hai P2 chiếm chỗ một P1"):
        [line] = [ln for ln in text.splitlines() if bug in ln]
        assert "Đã sửa" in line, bug
        assert tp._CARD_TEST_REF_RE.search(line), bug


def test_model_card_repo_problems_are_reported():
    text = (ROOT / "docs" / "minh-bach" / "the-mo-hinh.md").read_text(encoding="utf-8")
    cases = {
        ("`CUUNAN_LLM_PROVIDER=none`", "`CUUNAN_LLM_PROVIDER=ollama`"): "CUUNAN_LLM_PROVIDER=none",
        ("`CUUNAN_MODE=OFFLINE`", "`CUUNAN_MODE=ONLINE`"): "CUUNAN_MODE=OFFLINE",
        ("`CUUNAN_OLLAMA_MODEL=qwen3:1.7b`", "`CUUNAN_OLLAMA_MODEL=gemma4:e4b`"): "CUUNAN_OLLAMA_MODEL",
        ("Cấu hình Chung kết", "Cấu hình"): "Cấu hình Chung kết",
        ("POL-024", "POL-011"): "POL-024",
        ("::test_system_retriage_cannot_downgrade_p1`", "::test_khong_co`"): "::test_khong_co",
    }
    for (old, new), expected in cases.items():
        assert old in text, old
        problems = tp.model_card_repo_problems(text.replace(old, new))
        assert len(problems) == 1, (new, problems)
        assert expected in problems[0]


# ------------------------------------------------------------------ tự phân loại AI, chính sách lưu giữ (T040, T033)
SELF_CLASS = ROOT / "docs" / "minh-bach" / "tu-phan-loai-ai.md"
RETENTION = ROOT / "docs" / "minh-bach" / "chinh-sach-luu-giu.md"

_SELF_OK = """# Hồ sơ tự phân loại

## Mức rủi ro tự xếp

Lập kế hoạch như hệ thống có rủi ro cao.

### Lý do

Có thể gây thiệt hại đến tính mạng.

## Căn cứ

| Văn bản | Điều khoản | Nội dung | Mức chắc chắn | Nguồn đã đọc |
|---|---|---|---|---|
| Luật 134/2025/QH15 | Điều 9 khoản 1 điểm a | định nghĩa rủi ro cao | gốc | https://example.org/134.docx |
| Nghị định 142/2026/NĐ-CP | Điều 8 khoản 1 | tiêu chí | thứ cấp | bài báo |
| Quyết định 33/2026/QĐ-TTg | chưa xác minh | danh mục | thứ cấp | bài báo |
| Luật 91/2025/QH15 | Điều 19 khoản 1 điểm a | không cần đồng ý | gốc | https://example.org/91.docx |
| Nghị định 356/2025/NĐ-CP | Điều 4 | nhạy cảm | thứ cấp | issue #13 |
| Nghị định 53/2022/NĐ-CP | chưa xác minh | lưu nhật ký | thứ cấp | research.md R8 |

## Biện pháp giám sát của con người

| Biện pháp | Căn cứ | Bằng chứng |
|---|---|---|
| Người chỉ huy duyệt mọi lệnh điều động | Điều 14 | AC-F18-01; `backend/tests/policy/test_pol_004_dispatch_approval.py::test_system_cannot_assign` |
| Chỉ người hạ P1 | Điều 4 | `backend/tests/policy/test_pol_001_p1_downgrade.py::test_system_cannot_downgrade_p1` |
| Nhật ký quyết định chuỗi băm | Điều 14 | `backend/tests/test_ledger.py::test_tampering_is_detected` |
| Nhãn tin tự động | Điều 11 | `backend/tests/test_product_name.py::test_every_citizen_message_ends_with_the_named_footer` |

## Việc chưa xác minh

- Phụ lục của Quyết định 33/2026/QĐ-TTg: chưa xác minh.
"""


def test_self_classification_sections():
    """AC-F28-15, FR-013, T041: hồ sơ của repo đủ mục, đủ sáu văn bản căn cứ, biện pháp dẫn tới AC hoặc kiểm thử có thật."""
    assert SELF_CLASS.exists(), "chưa có docs/minh-bach/tu-phan-loai-ai.md (F28 T042)"
    text = SELF_CLASS.read_text(encoding="utf-8")
    assert tp.self_classification_problems(text, ROOT) == []
    assert "chưa xác minh" in text.lower()


def test_self_classification_check_accepts_a_complete_draft():
    assert tp.self_classification_problems(_SELF_OK, ROOT) == []


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        (
            "Lập kế hoạch như hệ thống có rủi ro cao.",
            "Chưa chọn.",
            "TỰ PHÂN LOẠI: mục 'Mức rủi ro' không nêu mức",
        ),
        ("### Lý do", "### Ghi chú", "TỰ PHÂN LOẠI: thiếu mục 'Lý do'"),
        (
            "| Nghị định 53/2022/NĐ-CP |",
            "| Nghị định 99/2099/NĐ-CP |",
            "TỰ PHÂN LOẠI: căn cứ thiếu 53/2022/NĐ-CP",
        ),
        ("| định nghĩa rủi ro cao | gốc |", "| định nghĩa rủi ro cao | chắc |", "mức chắc chắn 'chắc'"),
        (
            "| Điều 9 khoản 1 điểm a |",
            "| khoản 1 |",
            "TỰ PHÂN LOẠI: căn cứ Luật 134/2025/QH15 không nêu Điều",
        ),
        ("| https://example.org/91.docx |", "| bản tóm tắt |", "ghi 'gốc' mà không nêu nơi đọc bản gốc"),
        (
            "test_system_cannot_assign",
            "test_khong_co_that",
            "test_pol_004_dispatch_approval.py::test_khong_co_that",
        ),
        ("AC-F18-01;", "AC-F18-99;", "không có AC-F18-99"),
        (
            "| Nhật ký quyết định chuỗi băm |",
            "| Nhật ký quyết định |",
            "TỰ PHÂN LOẠI: thiếu biện pháp 'chuỗi băm'",
        ),
        ("- Phụ lục của Quyết định 33/2026/QĐ-TTg: chưa xác minh.\n", "", "mục 'Chưa xác minh' trống"),
    ],
)
def test_self_classification_check_catches_gaps(old, new, expected):
    assert old in _SELF_OK
    problems = tp.self_classification_problems(_SELF_OK.replace(old, new), ROOT)
    assert any(expected in p for p in problems), problems


_RETENTION_OK = """# Chính sách lưu giữ

| Loại dữ liệu | Thời hạn | Cách xóa hoặc ẩn danh | Chỗ thực thi | Trạng thái |
|---|---|---|---|---|
| Tin gốc | 30 ngày sau khi đóng sự vụ [Mục tiêu] | xóa | `infra/db/schema.sql` | chưa thực thi (F02) |
| Kho dữ liệu cá nhân | 30 ngày sau khi đóng sự vụ [Mục tiêu] | xóa số thật | `pii.contact.purge_after` | chưa thực thi (F03) |
| Sự vụ | 12 tháng [Mục tiêu] | ẩn danh | lược đồ thí điểm | chưa thực thi (F02) |
| Nhật ký quyết định | 12 tháng [Mục tiêu] | cắt kỳ | `DecisionLedger.rotate` | đã thực thi |
| Bộ đệm kết quả mô hình | đến khi làm mới [Mục tiêu] | xóa tệp | `data/cache/` | đã thực thi |
| Bản ghi phát lại | 12 tháng [Mục tiêu] | xóa | `backend/.state/` | chưa thực thi (F24) |
| Dữ liệu đánh giá | giữ cùng repo [Mục tiêu] | không có dữ liệu cá nhân | `eval/` | đã thực thi |
| Tài khoản người dùng | đến khi khóa tài khoản [Mục tiêu] | xóa | F26 | chưa thực thi (F26) |
"""


def test_retention_policy_covers_data_classes():
    """AC-F28-16, FR-014: chính sách lưu giữ của repo có đủ tám loại, mỗi dòng có thời hạn, cách xóa, chỗ thực thi, trạng thái."""
    assert RETENTION.exists(), "chưa có docs/minh-bach/chinh-sach-luu-giu.md (F28 T043)"
    assert tp.retention_problems(RETENTION.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("| Bản ghi phát lại |", "| Bản ghi khác |", "LƯU GIỮ: thiếu loại 'bản ghi phát lại'"),
        ("| 12 tháng [Mục tiêu] | cắt kỳ |", "| 12 tháng | cắt kỳ |", "'nhật ký quyết định': thời hạn"),
        (
            "| chưa thực thi (F26) |",
            "| chưa thực thi |",
            "'tài khoản người dùng': chưa thực thi mà không nêu",
        ),
        ("| xóa số thật |", "|  |", "'kho dữ liệu cá nhân': thiếu cách xóa"),
        (
            "| `DecisionLedger.rotate` | đã thực thi |",
            "| `DecisionLedger.rotate` | có lẽ |",
            "trạng thái 'có lẽ'",
        ),
    ],
)
def test_retention_check_catches_gaps(old, new, expected):
    assert tp.retention_problems(_RETENTION_OK) == []
    assert old in _RETENTION_OK
    problems = tp.retention_problems(_RETENTION_OK.replace(old, new))
    assert any(expected in p for p in problems), problems


def test_retention_and_ledger_risks_listed():
    """F28 T033 (phần chính sách lưu giữ): dòng nhật ký quyết định có thời hạn ở cả hai tài liệu; DPIA giữ rủi ro chữ tự do."""
    rows = tp.retention_rows(RETENTION.read_text(encoding="utf-8"))
    ledger = rows.get("nhật ký quyết định")
    assert ledger is not None
    assert ledger["Thời hạn"].strip()
    dpia = (ROOT / "docs" / "minh-bach" / "dpia.md").read_text(encoding="utf-8")
    in_ledger = [r for r in tp._dict_rows(dpia) if "nhật ký quyết định" in r.get("Nơi lưu", "")]
    assert in_ledger
    assert all(r.get("Thời hạn lưu", "").strip(" —-") for r in in_ledger)
    risks = "\n".join(r for r in dpia.splitlines() if r.startswith("| R")).lower()
    for phrase in ("gọi lại", "duyệt phương án", "đổi mức", "ghim vị trí", "f02", "t043"):
        assert phrase in risks, phrase


# ------------------------------------------------------------------- F28 T050 (phần ghi công), T032, T053

ATTRIBUTION = ROOT / "docs" / "minh-bach" / "ghi-cong.md"

_ATTRIB_OK = """# Ghi công

| Nguồn | Giấy phép | Câu ghi công | Nơi hiển thị | Chuỗi trong mã | Trạng thái |
|---|---|---|---|---|---|
| Nền bản đồ | ODbL 1.0 | © OpenStreetMap contributors | `web/src/components/map/basemap.ts` | `OpenStreetMap contributors` | đang dùng |
| Ranh tỉnh | CC BY-IGO 3.0 | Ranh tỉnh: OCHA | `web/src/components/map/incident-map.tsx` | `CC BY-IGO 3.0` | đang dùng |
| Lớp ngập vệ tinh | CC BY 4.0 | © Copernicus | chưa có | | chưa dùng; F10 thay ở GĐ1 |

## Rủi ro chủ quyền

Nền chi tiết không chạm Hoàng Sa, Trường Sa: `web/src/lib/config.ts`.
"""


def test_attribution_sources_listed():
    """AC-F28-18, T053: mỗi nguồn có giấy phép, câu ghi công, nơi hiển thị có thật chứa câu đó; có rủi ro chủ quyền."""
    assert ATTRIBUTION.exists(), "chưa có docs/minh-bach/ghi-cong.md (F28 T053)"
    assert tp.attribution_problems(ATTRIBUTION.read_text(encoding="utf-8"), ROOT) == []


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("| ODbL 1.0 |", "| MIT |", "giấy phép ODbL"),
        ("`web/src/components/map/basemap.ts`", "`web/src/khong-co.ts`", "nơi hiển thị phải là tệp có thật"),
        ("`OpenStreetMap contributors` |", "`Nguồn: bản đồ của đội` |", "không tệp nào ở nơi hiển thị chứa"),
        ("| © OpenStreetMap contributors |", "|  |", "thiếu câu ghi công"),
        ("chưa dùng; F10 thay ở GĐ1", "chưa dùng", "không nêu tính năng"),
        ("chưa dùng; F10 thay ở GĐ1", "thiếu ghi công", "thiếu ghi công mà không nêu tính năng"),
        ("| đang dùng |\n| Ranh tỉnh", "| có thể |\n| Ranh tỉnh", "trạng thái 'có thể'"),
        ("Hoàng Sa, ", "", "không nêu Hoàng Sa"),
        ("`web/src/lib/config.ts`", "cấu hình bản đồ", "phải trỏ tới tệp có thật"),
        ("## Rủi ro chủ quyền", "## Ghi chú", "thiếu mục rủi ro chủ quyền"),
    ],
)
def test_attribution_check_catches_gaps(old, new, expected):
    assert tp.attribution_problems(_ATTRIB_OK, ROOT) == []
    assert old in _ATTRIB_OK
    problems = tp.attribution_problems(_ATTRIB_OK.replace(old, new), ROOT)
    assert any(expected in p for p in problems), problems


def test_every_source_on_screen_has_an_attribution_row():
    """AC-F28-18: nguồn mà giao diện dùng thì trang ghi công có dòng, không ghi "chưa dùng", và câu ghi công nằm ở màn có thật."""
    assert tp.attribution_coverage_problems(ATTRIBUTION.read_text(encoding="utf-8"), ROOT) == []


def test_source_on_screen_without_row_is_reported(tmp_path):
    src = tmp_path / "web" / "src" / "components" / "a"
    src.mkdir(parents=True)
    (src / "canh.tsx").write_text('const credit = "Copernicus EMS, GLO-30";\n', encoding="utf-8")
    (src / "man.tsx").write_text('import { Canh } from "./canh";\n', encoding="utf-8")
    head = "| Nguồn | Giấy phép | Câu ghi công | Nơi hiển thị | Chuỗi trong mã | Trạng thái |\n|---|---|---|---|---|---|\n"
    ems = "| Lớp ngập EMSR848 | chưa đọc | Copernicus EMS | `web/src/components/a/canh.tsx` | `Copernicus EMS` | {} |\n"
    dem = "| Độ cao GLO-30 | x | GLO-30 | `web/src/components/a/{}.tsx` | `GLO-30` | đang dùng |\n"

    def found(*rows: str) -> list[str]:
        return tp.attribution_coverage_problems(head + "".join(rows), tmp_path)

    assert found(ems.format("đang dùng"), dem.format("canh")) == []
    assert any("GLO-30" in p and "không có dòng" in p for p in found(ems.format("đang dùng")))
    assert any(
        "EMSR848" in p and "chưa dùng" in p for p in found(ems.format("chưa dùng; F10"), dem.format("canh"))
    )
    # Không màn nào nhập man.tsx: câu ghi công ở đó không ai thấy.
    assert any("không được màn nào nhập" in p for p in found(ems.format("đang dùng"), dem.format("man")))


def test_geo3d_notice_names_every_file():
    """Tệp của hai màn 3D đi kèm nguồn, giấy phép; ``build_toan_canh_3d.py`` dẫn tới NOTICE có thật."""
    assert tp.geo3d_notice_problems(ROOT) == []


def test_geo3d_notice_gaps_are_reported(tmp_path):
    tools = tmp_path / "data" / "tools"
    folder = tmp_path / "web" / "public" / "geo3d" / "dong-hoa"
    tools.mkdir(parents=True)
    folder.mkdir(parents=True)
    (tools / "build.py").write_text('"""Nguồn: web/public/geo3d/NOTICE.md."""\n', encoding="utf-8")
    (folder / "water.png").write_bytes(b"")
    assert any("không có trong repo" in p for p in tp.geo3d_notice_problems(tmp_path))
    notice = tmp_path / "web" / "public" / "geo3d" / "NOTICE.md"
    notice.write_text("# Nguồn\n\n## `dong-hoa/`\n\n- `ground.png`: GLO-30\n", encoding="utf-8")
    assert tp.geo3d_notice_problems(tmp_path) == [
        "GHI CÔNG 3D: NOTICE.md không nêu nguồn của dong-hoa/water.png"
    ]
    notice.write_text("# Nguồn\n\n## `dong-hoa/`\n\n- `water.png`: EMSR848\n", encoding="utf-8")
    assert tp.geo3d_notice_problems(tmp_path) == []


_DPIA_RISK_OK = f"""# DPIA

## Rủi ro mở

| Mã | Mô tả | Tính năng sửa | Kiểm thử đóng rủi ro | Trạng thái (mở/đóng) |
|---|---|---|---|---|
| R1 | Số máy bàn và họ tên có thể lọt qua bộ che, ví dụ "{tp.DPIA_AC13_SAMPLE} 0257 3823 456" | F06 | `backend/tests/test_ledger.py::test_tampering_is_detected` | mở |
| R2 | Ghi chú tự do vào nhật ký | F02 | `backend/tests/test_ledger.py::test_tampering_is_detected` | đóng |
"""


def test_dpia_open_risks_not_closed_without_test():
    """AC-F28-13, T032: rủi ro đóng phải dẫn kiểm thử có thật; không 'đã che hết' khi rủi ro che còn mở; trích tin mẫu."""
    text = (ROOT / "docs" / "minh-bach" / "dpia.md").read_text(encoding="utf-8")
    assert tp.dpia_risk_problems(text, ROOT) == []


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        (
            "`backend/tests/test_ledger.py::test_tampering_is_detected` | đóng",
            "chưa có | đóng",
            "R2: ghi đóng mà không dẫn",
        ),
        (
            "test_ledger.py::test_tampering_is_detected` | đóng",
            "test_ledger.py::test_khong_co` | đóng",
            "không có trong repo",
        ),
        ("| mở |", "| có lẽ |", "R1: trạng thái 'có lẽ'"),
        ("## Rủi ro mở\n", "## Rủi ro mở\n\nBộ che đã che hết số và tên.\n", "đã che hết"),
        ("nuoc ngap toi mai roi", "nuoc ngap", "tin mẫu không dấu của AC-F28-13"),
    ],
)
def test_dpia_risk_check_catches_gaps(old, new, expected):
    assert tp.dpia_risk_problems(_DPIA_RISK_OK, ROOT) == []
    assert old in _DPIA_RISK_OK
    problems = tp.dpia_risk_problems(_DPIA_RISK_OK.replace(old, new), ROOT)
    assert any(expected in p for p in problems), problems


# ---------------------------------------------------------------------------------------- cơ sở pháp lý của DPIA
def test_dpia_legal_basis_cites_articles_from_read_sources():
    """F28 T034, DoD: mọi ô cơ sở pháp lý của DPIA nêu Điều, và Điều đó có ở mục Căn cứ của hồ sơ tự phân loại kèm mức
    chắc chắn."""
    dpia = (ROOT / "docs" / "minh-bach" / "dpia.md").read_text(encoding="utf-8")
    sources = (ROOT / "docs" / "minh-bach" / "tu-phan-loai-ai.md").read_text(encoding="utf-8")
    assert tp.dpia_legal_basis_problems(dpia, sources) == []


_SOURCES_OK = """## Căn cứ

| Văn bản | Điều khoản | Nội dung | Mức chắc chắn | Nguồn |
|---|---|---|---|---|
| Luật 91/2025/QH15 (Luật Bảo vệ dữ liệu cá nhân) | Điều 19 khoản 1 điểm a, c | x | gốc | x |
| Luật 134/2025/QH15 | Điều 14 khoản 1 điểm c | x | gốc | x |
| Nghị định 356/2025/NĐ-CP | Điều 4 khoản 1 | x | thứ cấp | x |
"""

_BASIS = "bảo vệ tính mạng (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a)"
_BASIS_TWO = (
    "phục vụ (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); nhật ký (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c)"
)
_DPIA_BASIS_OK = f"""| Hợp đồng.trường | Loại | Mục đích | Cơ sở pháp lý | Nơi lưu | Thời hạn lưu | Ai được xem | Ra khỏi hệ thống |
|---|---|---|---|---|---|---|---|
| `A.phone` | cá nhân | cứu nạn | {_BASIS} | kho | 30 ngày | trực | không |
| `A.actor` | cá nhân | truy vết | {_BASIS_TWO} | nhật ký | 12 tháng | chỉ huy | không |
| `A.count` | không phải cá nhân |  |  |  |  |  |  |
"""


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        (
            _BASIS,
            "bảo vệ tính mạng (Luật 91/2025/QH15) [chưa xác minh điều khoản]",
            "`A.phone`: Luật 91/2025/QH15 chưa nêu Điều",
        ),
        (_BASIS, "bảo vệ tính mạng", "`A.phone`: không nêu văn bản"),
        (
            _BASIS,
            "x (Luật 91/2025/QH15 Điều 22 khoản 1)",
            "Điều 22 của Luật 91/2025/QH15 không có ở mục Căn cứ",
        ),
        (_BASIS, "x (Luật 99/2025/QH15 Điều 19)", "Luật 99/2025/QH15 không có ở mục Căn cứ"),
        (
            _BASIS,
            "x (Nghị định 356/2025/NĐ-CP Điều 4 khoản 1)",
            "Nghị định 356/2025/NĐ-CP Điều 4 mới đọc thứ cấp",
        ),
        (
            "(Luật 134/2025/QH15 Điều 14 khoản 1 điểm c)",
            "(Luật 134/2025/QH15)",
            "`A.actor`: Luật 134/2025/QH15 chưa nêu Điều",
        ),
        ("| `A.count` | không phải cá nhân |  |", "| `A.count` | không phải cá nhân | x |", None),
    ],
)
def test_dpia_legal_basis_check_catches_gaps(old, new, expected):
    assert tp.dpia_legal_basis_problems(_DPIA_BASIS_OK, _SOURCES_OK) == []
    assert old in _DPIA_BASIS_OK
    problems = tp.dpia_legal_basis_problems(_DPIA_BASIS_OK.replace(old, new), _SOURCES_OK)
    if expected is None:
        assert problems == []
    else:
        assert any(expected in p for p in problems), problems


def test_secondary_basis_passes_when_marked():
    """Văn bản mới đọc thứ cấp vẫn dùng được nếu ô ghi rõ 'thứ cấp' cho người đọc DPIA."""
    text = _DPIA_BASIS_OK.replace(_BASIS, "x (Nghị định 356/2025/NĐ-CP Điều 4 khoản 1, thứ cấp)")
    assert tp.dpia_legal_basis_problems(text, _SOURCES_OK) == []


def test_check_dpia_reports_unverified_basis(tmp_path, capsys):
    """Lệnh check --only dpia chạy cả kiểm cơ sở pháp lý: ô chưa nêu Điều làm lệnh thoát mã 7."""
    out = tmp_path / "minh-bach"
    shutil.copytree(ROOT / "docs" / "minh-bach", out)
    dpia = out / "dpia.md"
    text = dpia.read_text(encoding="utf-8")
    assert _BASIS_ROW_REAL in text
    dpia.write_text(
        text.replace(_BASIS_ROW_REAL, "bảo vệ tính mạng (Luật 91/2025/QH15)", 1), encoding="utf-8"
    )
    assert tp.main(["check", "--only", "dpia", "--out", str(out)]) == tp.DPIA
    assert "chưa nêu Điều" in capsys.readouterr().out


_BASIS_ROW_REAL = (
    "bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách "
    "(Luật 91/2025/QH15 Điều 19 khoản 1 điểm a)"
)


def test_check_dpia_reports_risk_closed_without_test(tmp_path, capsys):
    """Lệnh check --only dpia chạy cả kiểm rủi ro (T032): rủi ro ghi đóng mà không dẫn kiểm thử làm lệnh thoát mã 7."""
    out = tmp_path / "minh-bach"
    shutil.copytree(ROOT / "docs" / "minh-bach", out)
    dpia = out / "dpia.md"
    text = dpia.read_text(encoding="utf-8")
    rows = [line for line in text.splitlines() if line.startswith("| R2 |")]
    assert len(rows) == 1
    assert rows[0].rstrip().endswith("| mở |")
    cells = rows[0].split("|")
    cells[4], cells[5] = " chưa có ", " đóng "
    dpia.write_text(text.replace(rows[0], "|".join(cells)), encoding="utf-8")
    assert tp.main(["check", "--only", "dpia", "--out", str(out)]) == tp.DPIA
    assert "R2: ghi đóng mà không dẫn" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------ quy trình sự cố
INCIDENT = ROOT / "docs" / "minh-bach" / "quy-trinh-su-co.md"


def test_incident_procedure_steps_are_actionable():
    """F28 T072: mỗi bước nêu ai làm, kênh, mốc thời gian; kiểm thử được dẫn có thật; đủ hai căn cứ báo sự cố."""
    assert tp.incident_problems(INCIDENT.read_text(encoding="utf-8"), ROOT) == []


_INCIDENT_OK = """Căn cứ: Luật 134/2025/QH15 Điều 12; Luật 91/2025/QH15 Điều 23.

| Bước | Ai làm | Kênh hoặc chức năng | Mốc thời gian | Kiểm thử |
|---|---|---|---|---|
| Dừng tự động hóa | cán bộ trực | nút dừng | ngay | `backend/tests/test_human_review.py::test_kill_switch_stop_rules` |
| Báo cơ quan chuyên trách | Ban Chỉ huy | văn bản | chậm nhất 72 giờ | không dựa vào chức năng |
"""


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("| cán bộ trực |", "|  |", "Dừng tự động hóa: thiếu ai làm"),
        ("| nút dừng |", "|  |", "Dừng tự động hóa: thiếu kênh"),
        ("| chậm nhất 72 giờ |", "|  |", "Báo cơ quan chuyên trách: thiếu mốc thời gian"),
        ("test_kill_switch_stop_rules", "test_khong_co", "không có trong repo"),
        ("| không dựa vào chức năng |", "|  |", "Báo cơ quan chuyên trách: thiếu kiểm thử"),
        ("Luật 91/2025/QH15 Điều 23", "Luật 91/2025/QH15", "thiếu căn cứ Luật 91/2025/QH15 Điều 23"),
        ("Luật 134/2025/QH15 Điều 12", "Luật AI", "thiếu căn cứ Luật 134/2025/QH15 Điều 12"),
        ("| Bước |", "| Việc |", "thiếu bảng các bước"),
    ],
)
def test_incident_check_catches_gaps(old, new, expected):
    assert tp.incident_problems(_INCIDENT_OK, ROOT) == []
    assert old in _INCIDENT_OK
    problems = tp.incident_problems(_INCIDENT_OK.replace(old, new), ROOT)
    assert any(expected in p for p in problems), problems


def test_check_dpia_reports_incident_step_without_deadline(tmp_path, capsys):
    """Lệnh check --only dpia kiểm cả quy trình sự cố (T072): bước thiếu mốc thời gian làm lệnh thoát mã 7."""
    out = tmp_path / "minh-bach"
    shutil.copytree(ROOT / "docs" / "minh-bach", out)
    assert tp.main(["check", "--only", "dpia", "--out", str(out)]) == 0
    capsys.readouterr()
    procedure = out / "quy-trinh-su-co.md"
    text = procedure.read_text(encoding="utf-8")
    rows = [line for line in text.splitlines() if line.startswith("| Dừng tự động hóa |")]
    assert len(rows) == 1
    cells = rows[0].split("|")
    cells[4] = "  "
    procedure.write_text(text.replace(rows[0], "|".join(cells)), encoding="utf-8")
    assert tp.main(["check", "--only", "dpia", "--out", str(out)]) == tp.DPIA
    assert "Dừng tự động hóa: thiếu mốc thời gian" in capsys.readouterr().out
    procedure.unlink()
    assert tp.main(["check", "--only", "dpia", "--out", str(out)]) == tp.DPIA
    assert "SỰ CỐ: chưa có" in capsys.readouterr().out
