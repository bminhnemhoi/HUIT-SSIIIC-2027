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
import sys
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
def _ledger(path: Path) -> None:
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
