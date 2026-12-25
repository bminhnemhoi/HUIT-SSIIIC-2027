"""Buổi đo người làm tay: sinh trang ghi phiếu, đọc phiếu, đặt cạnh máy trên cùng những tin đó (F24 T032, T033).

Cách tổ chức: ``eval/human-baseline/HUONG-DAN.md``. Chạy ở gốc repo bằng venv của backend, không gọi mạng:
  python eval/human_baseline.py page --scenario S2-yagi-bac-bo-2024-09 --out eval/human-baseline/ra/phieu-do.html
  python eval/human_baseline.py sample --input <messages.jsonl> --out <phiếu .csv>            # dự phòng: làm trong Excel
  python eval/human_baseline.py aggregate --sheets <thư mục phiếu> --gold <labels.jsonl> [--system <tung-tin.json>] --out <.json>
"""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import random
import re
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from statistics import median
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "backend" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cuunan.stdio import vietnamese_output  # noqa: E402

from eval.metrics import percentile  # noqa: E402
from eval.stats import cohen_kappa  # noqa: E402

TEMPLATE = ROOT / "eval" / "human-baseline" / "phieu-do.html"
GUIDE = ROOT / "eval" / "HUONG-DAN-GAN-NHAN.md"
GUIDE_PARTS = ("Chọn mức", "Trùng hay không")
PRACTICE = "S1-dong-dak-lak-2025-11"  # tập phát triển: làm thử không đụng tới tập đang đo
UNKNOWN_COMMUNE = "khong_ro"
VALID_PRIORITIES = frozenset({"P1", "P2", "P3"})
OPERATING_LABEL = "NHAN_VAN_HANH_CHUA_RA"  # cùng giá trị với cuunan.replay.labels.LABEL_STATUS
ALIAS = re.compile(r"NG-\d{2}")
SHEET_COLUMNS = ("item_id", "text", "priority", "is_duplicate", "seconds", "note")


@dataclass(frozen=True)
class ParticipantRow:
    item_id: str
    priority: str
    seconds: float | None
    is_duplicate: str = ""
    note: str = ""
    commune: str = ""  # mã xã, UNKNOWN_COMMUNE, hoặc rỗng khi phiếu không hỏi
    same_as: str = ""
    false_or_stale: bool = False


@dataclass(frozen=True)
class ParticipantSheet:
    participant_id: str
    rows: tuple[ParticipantRow, ...]
    asks_cases: bool = True  # phiếu Excel dự phòng không có cột ``same_as``: không đo được cặp trùng

    @property
    def n_completed(self) -> int:
        return len(self.rows)


def sample_requests(
    items: Sequence[Mapping[str, Any]], k: int = 100, *, seed: int = 2026
) -> list[dict[str, str]]:
    """Trộn danh sách yêu cầu theo hạt giống cố định và chỉ giữ ``item_id`` + ``text``.

    Tuyệt đối loại bỏ nhãn vàng và đề xuất AI trước khi xuất cho người tham gia.
    """
    rng = random.Random(seed)
    chosen = in_file_order(items)
    rng.shuffle(chosen)
    return chosen[: min(k, len(chosen))]


def in_file_order(items: Sequence[Mapping[str, Any]]) -> list[dict[str, str]]:
    """Chỉ ``item_id`` và ``text`` của từng yêu cầu, giữ thứ tự trong tệp."""
    normalised: list[dict[str, str]] = []
    for idx, item in enumerate(items, start=1):
        vars_block = item.get("vars") if isinstance(item.get("vars"), Mapping) else {}
        item_id = str(item.get("item_id") or item.get("msg_id") or item.get("id") or f"ITEM-{idx:03d}")
        text = str(item.get("text") or vars_block.get("text") or "").strip()
        normalised.append({"item_id": item_id, "text": text})
    return normalised


def export_participant_sheet(rows: Sequence[Mapping[str, str]], out_path: Path) -> None:
    """Xuất bảng tính CSV sạch cho người tham gia (chỉ gồm mã, văn bản và ô trống để điền)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:  # có BOM thì Excel mới đọc đúng tiếng Việt
        writer = csv.DictWriter(f, fieldnames=list(SHEET_COLUMNS))
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "item_id": row["item_id"],
                    "text": row["text"],
                    "priority": "",
                    "is_duplicate": "",
                    "seconds": "",
                    "note": "",
                }
            )


def _ward(raw: Any) -> str:
    """Mã xã năm chữ số; Excel bỏ số 0 ở đầu (``00004`` thành ``4``) nên bù lại."""
    text = str(raw or "").strip()
    return text.zfill(5) if text.isdigit() else text


def _parse_seconds(raw: Any) -> float | None:
    text = str(raw or "").strip().replace(",", ".")
    if not text:
        return None
    val = float(text)
    if val < 0:
        raise ValueError(f"thời gian âm không hợp lệ: {val}")
    return val


def load_participant_sheet(path: Path) -> ParticipantSheet:
    """Đọc phiếu của một người tham gia, bỏ các dòng chưa điền.

    Mã người lấy từ cột ``bi_danh``; phiếu Excel không có cột đó thì lấy tên tệp. Mã không đúng dạng thì từ chối: tệp đổi tên theo
    tên thật mà nhận thì tên thật đi thẳng vào tệp kết quả được commit."""
    aliases: set[str] = set()
    completed: list[ParticipantRow] = []
    text = path.read_text(encoding="utf-8-sig")
    head = text.partition("\n")[0]
    delimiter = max(",;\t", key=head.count)  # Excel có thể lưu lại bằng dấu chấm phẩy
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    for raw in reader:
        aliases.add(str(raw.get("bi_danh") or "").strip().upper())
        item_id = str(raw.get("item_id") or "").strip()
        prio = str(raw.get("priority") or "").strip().upper()
        if not item_id or not prio:
            continue
        if prio not in VALID_PRIORITIES:
            raise ValueError(f"{path.name}: tin {item_id} ghi mức {prio!r}, cần P1, P2 hoặc P3")
        completed.append(
            ParticipantRow(
                item_id=item_id,
                priority=prio,
                seconds=_parse_seconds(raw.get("seconds")),
                is_duplicate=str(raw.get("is_duplicate") or "").strip(),
                note=str(raw.get("note") or "").strip(),
                commune=_ward(raw.get("commune_code")),
                same_as=str(raw.get("same_as") or "").strip(),
                false_or_stale=bool(str(raw.get("false_or_stale") or "").strip()),
            )
        )
    named = aliases - {""} or {path.stem.upper()}
    if len(named) != 1 or not ALIAS.fullmatch(participant_id := next(iter(named))):
        raise ValueError(f"{path.name}: cần đúng một mã bí danh dạng NG-01 (ở cột bi_danh, hoặc là tên tệp)")
    return ParticipantSheet(
        participant_id, tuple(completed), asks_cases="same_as" in (reader.fieldnames or ())
    )


def one_sheet_each(sheets: Iterable[ParticipantSheet]) -> list[ParticipantSheet]:
    """Mỗi người một phiếu. Người tải phiếu lúc làm dở rồi tải lại khi xong thì giữ bản đủ; hai bản khác nhau thì dừng."""
    kept: dict[str, ParticipantSheet] = {}
    for sheet in sheets:
        short, full = sorted((kept.get(sheet.participant_id, sheet), sheet), key=lambda s: s.n_completed)
        if full.rows[: short.n_completed] != short.rows:
            raise ValueError(
                f"hai phiếu của {sheet.participant_id} trả lời khác nhau: bỏ bản sai rồi chạy lại"
            )
        kept[sheet.participant_id] = full
    return list(kept.values())


def _agreement_and_p1(
    preds: Sequence[tuple[str, str]], gold: Mapping[str, str]
) -> tuple[float | None, float | None, int]:
    scored = [(iid, p, gold[iid].upper()) for iid, p in preds if gold.get(iid)]
    if not scored:
        return None, None, 0
    hits = sum(1 for _, p, g in scored if p == g)
    p1_total = sum(1 for _, _, g in scored if g == "P1")
    p1_hits = sum(1 for _, p, g in scored if g == "P1" and p == "P1")
    agreement = round(hits / len(scored), 4)
    p1_recall = round(p1_hits / p1_total, 4) if p1_total else None
    return agreement, p1_recall, len(scored)


def aggregate_sheets(
    sheets: Sequence[ParticipantSheet],
    *,
    gold: Mapping[str, str] | None = None,
    system: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Tổng hợp nhiều phiếu người tham gia: cỡ mẫu thực ``n``, trung vị, p90 và so sánh với hệ thống."""
    all_seconds: list[float] = []
    all_preds: list[tuple[str, str]] = []
    per_participant: list[dict[str, Any]] = []

    for sheet in sheets:
        secs = sorted(r.seconds for r in sheet.rows if r.seconds is not None)
        preds = [(r.item_id, r.priority) for r in sheet.rows]
        all_seconds.extend(secs)
        all_preds.extend(preds)
        agree, p1_rec, scored_n = _agreement_and_p1(preds, gold) if gold else (None, None, 0)
        per_participant.append(
            {
                "participant_id": sheet.participant_id,
                "n": sheet.n_completed,
                "n_scored": scored_n,
                "seconds_median": round(percentile(secs, 0.5), 3) if secs else None,
                "seconds_p90": round(percentile(secs, 0.9), 3) if secs else None,
                "gold_agreement": agree,
                "p1_recall": p1_rec,
            }
        )

    total_agree, total_p1, total_scored = _agreement_and_p1(all_preds, gold) if gold else (None, None, 0)
    sorted_all = sorted(all_seconds)
    result: dict[str, Any] = {
        "participants": len(sheets),
        "total_completed": sum(s.n_completed for s in sheets),
        "total_scored": total_scored,
        "seconds_median": round(percentile(sorted_all, 0.5), 3) if sorted_all else None,
        "seconds_p90": round(percentile(sorted_all, 0.9), 3) if sorted_all else None,
        "gold_agreement": total_agree,
        "p1_recall": total_p1,
        "per_participant": per_participant,
    }
    if system is not None and gold is not None:
        item_ids = sorted({iid for iid, _ in all_preds if iid in system})
        sys_preds = [(iid, str(system[iid]).upper()) for iid in item_ids]
        sys_agree, sys_p1, sys_n = _agreement_and_p1(sys_preds, gold)
        result["system_comparison"] = {
            "n": sys_n,
            "gold_agreement": sys_agree,
            "p1_recall": sys_p1,
        }
    return result


@dataclass(frozen=True, slots=True)
class Judgement:
    """Điều một người hay máy nói về một tin. ``commune`` rỗng: không được hỏi; ``case`` là khóa của vụ."""

    level: str
    commune: str
    case: str


def cases_of(rows: Iterable[ParticipantRow]) -> dict[str, str]:
    """Nối các câu "cùng một vụ với tin …" thành cụm: A cùng B, B cùng C thì cả ba là một vụ."""
    root: dict[str, str] = {}
    for row in rows:  # phiếu ghi theo thứ tự làm nên tin được trỏ tới luôn có trước
        root[row.item_id] = root.get(row.same_as, row.item_id)
    return root


def compare(
    said: Mapping[str, Judgement], truth: Mapping[str, Judgement], *, asks_cases: bool = True
) -> dict[str, Any]:
    """Đối chiếu trên những tin có ở cả hai bên. Mỗi tỷ lệ kèm tử số và mẫu số; phiếu không hỏi vụ trùng thì để trống."""
    ids = [i for i in said if i in truth]

    def rate(hits: Sequence[bool]) -> dict[str, Any]:
        return {
            "value": round(sum(hits) / len(hits), 4) if hits else None,
            "hits": sum(hits),
            "n": len(hits),
        }

    p1, called = [i for i in ids if truth[i].level == "P1"], [i for i in ids if said[i].level == "P1"]
    placed = [i for i in ids if truth[i].commune and said[i].commune]
    pairs = {
        name: {p for p in combinations(ids, 2) if side[p[0]].case == side[p[1]].case}
        for name, side in (("said", said), ("truth", truth))
    }
    both = pairs["said"] & pairs["truth"]
    levels = ("P1", "P2", "P3")

    def share(total: int) -> dict[str, Any]:
        if not asks_cases:
            return {"value": None, "hits": 0, "n": 0}
        return {"value": round(len(both) / total, 4) if total else None, "hits": len(both), "n": total}

    return {
        "n": len(ids),
        "level_agreement": rate([said[i].level == truth[i].level for i in ids]),
        "level_kappa": cohen_kappa([said[i].level for i in ids], [truth[i].level for i in ids])
        if ids and all(said[i].level in levels for i in ids)
        else None,
        "p1_recall": rate([said[i].level == "P1" for i in p1]),
        "p1_precision": rate([truth[i].level == "P1" for i in called]),
        "commune_accuracy": rate([said[i].commune == truth[i].commune for i in placed]),
        "commune_unknown": sum(said[i].commune == UNKNOWN_COMMUNE for i in placed),
        "duplicate_precision": share(len(pairs["said"])),
        "duplicate_recall": share(len(pairs["truth"])),
        "cases_found": len({said[i].case for i in ids}) if asks_cases else None,
        "cases_true": len({truth[i].case for i in ids}),
    }


def wait_for_p1(rows: Sequence[ParticipantRow], truth: Mapping[str, Judgement]) -> dict[str, Any]:
    """Nếu mọi tin dồn tới cùng lúc và chỉ một người đọc lần lượt, tin P1 phải chờ bao lâu mới được đọc xong."""
    clock, waits = 0.0, []
    for row in rows:
        clock += row.seconds or 0.0
        if row.item_id in truth and truth[row.item_id].level == "P1":
            waits.append(clock / 60)
    return {
        "n": len(waits),
        "median_min": round(median(waits), 1) if waits else None,
        "last_min": round(max(waits), 1) if waits else None,
        "all_min": round(clock / 60, 1),
    }


def session_report(
    sheets: Sequence[ParticipantSheet],
    truth: Mapping[str, Judgement],
    system: Mapping[str, Judgement] | None = None,
) -> dict[str, Any]:
    """Bảng của buổi đo: từng người, và máy trên đúng những tin mà người đó đã làm."""
    people = []
    for sheet in sheets:
        cases = cases_of(sheet.rows)
        said = {r.item_id: Judgement(r.priority, r.commune, cases[r.item_id]) for r in sheet.rows}
        secs = sorted(r.seconds for r in sheet.rows if r.seconds is not None)
        people.append(
            {
                "participant_id": sheet.participant_id,
                "seconds_median": round(percentile(secs, 0.5), 1) if secs else None,
                "seconds_p90": round(percentile(secs, 0.9), 1) if secs else None,
                "p1_wait": wait_for_p1(sheet.rows, truth),
                "person": compare(said, truth, asks_cases=sheet.asks_cases),
                "system": compare({i: system[i] for i in said if i in system}, truth) if system else None,
            }
        )
    return {"participants": len(people), "people": people}


def truth_of(labels: Iterable[Mapping[str, Any]]) -> dict[str, Judgement]:
    return {
        str(g["msg_id"]): Judgement(
            str(g["urgency"]), _ward(g.get("ward_code")), str(g.get("incident_id") or g["msg_id"])
        )
        for g in labels
        if g.get("urgency")
    }


def system_of(rows: Iterable[Mapping[str, Any]]) -> dict[str, Judgement]:
    """Từng tin của một lượt máy (``cuunan-replay --rows``). Không đọc được xã thì tính là "không rõ xã"."""
    return {
        str(r["msg_id"]): Judgement(
            str(r.get("level") or ""),
            _ward(r.get("commune")) or UNKNOWN_COMMUNE,
            str(r.get("system_cluster") or r["msg_id"]),
        )
        for r in rows
    }


def render_markdown(report: Mapping[str, Any]) -> str:
    def share(e: Mapping[str, Any]) -> str:
        return "—" if e["value"] is None else f"{e['value'] * 100:.0f}% ({e['hits']}/{e['n']})"

    lines = [
        "| Ai làm | Số tin | Giây mỗi tin (trung vị; p90) | Đúng mức | Bắt được P1 | P1 báo đúng | Đúng xã | Cặp trùng tìm ra | Cặp trùng nói đúng |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for p in report["people"]:
        for who, e in ((p["participant_id"], p["person"]), ("Máy, cùng những tin đó", p["system"])):
            if e is None:
                continue
            time = f"{p['seconds_median']}; {p['seconds_p90']}" if e is p["person"] else "—"
            cells = [
                share(e[k])
                for k in (
                    "level_agreement",
                    "p1_recall",
                    "p1_precision",
                    "commune_accuracy",
                    "duplicate_recall",
                    "duplicate_precision",
                )
            ]
            lines.append(f"| {who} | {e['n']} | {time} | {' | '.join(cells)} |")
    lines += ["", "Nếu cả loạt tin dồn tới cùng lúc và một người đọc lần lượt:", ""]
    for p in report["people"]:
        w = p["p1_wait"]
        lines.append(
            f"- {p['participant_id']}: đọc hết sau {w['all_min']} phút; tin P1 chờ trung vị {w['median_min']} phút, "
            f"tin P1 cuối cùng chờ {w['last_min']} phút (n = {w['n']})."
        )
    return "\n".join(lines) + "\n"


def guide_html(markdown: str, parts: Sequence[str] = GUIDE_PARTS) -> str:
    """Đưa các mục cách chấm của ``HUONG-DAN-GAN-NHAN.md`` vào trang, để người đo và người gán nhãn đọc cùng một lời."""
    out: list[str] = []
    depth = 0
    for part in parts:
        body = re.search(rf"^## {re.escape(part)}\n(.*?)(?=^## |\Z)", markdown, re.M | re.S)
        if body is None:
            raise ValueError(f"{GUIDE.name} không còn mục {part!r}")
        out.append(f"<h2>{html.escape(part)}</h2>")
        for line in [*body[1].splitlines(), ""]:
            item = re.match(r"( *)- (.*)", line)
            level = len(item[1]) // 2 + 1 if item else 0
            out += ["<ul>"] * (level - depth) + ["</ul>"] * (depth - level)
            depth = level
            text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(item[2] if item else line.strip()))
            text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
            if text:
                out.append(f"<li>{text}</li>" if item else f"<p>{text}</p>")
    return "\n".join(out)


def build_page(scenario_id: str, *, k: int = 100, seed: int = 2026, practice: int = 5) -> str:
    """Trang ghi phiếu với ``k`` tin rút theo hạt giống, xếp theo giờ đến. Không có nhãn, không có kết quả của máy.

    Xếp theo giờ đến chứ không trộn: tin sau của một hộ chỉ có nghĩa khi đã đọc tin trước, và máy cũng đọc theo thứ tự
    đó. Trộn sẽ làm người kém đi một cách không công bằng (research.md, R16).
    """
    from cuunan.config import get_settings
    from cuunan.geo.admin import communes_around
    from cuunan.replay.scenario import load_scenario

    from eval.label_sheet import blank_sheet

    def items(name: str, count: int) -> tuple[Any, list[dict[str, str]]]:
        scenario = load_scenario(get_settings().data_dir, name)
        rows = [
            {"id": r["msg_id"], **{c: r[c] for c in ("gio", "kenh", "nguoi_gui", "tin")}}
            for r in blank_sheet(scenario)
        ]
        kept = {r["item_id"] for r in sample_requests(rows, k=count, seed=seed)}
        return scenario, [r for r in rows if r["id"] in kept]

    scenario, chosen = items(scenario_id, k)
    trial, practice_items = items(PRACTICE, practice)
    data = {
        "set": scenario_id,
        "seed": seed,
        "items": chosen,
        "practice": practice_items,
        # cả xã của tin làm thử: thiếu thì người làm thử chỉ còn cách bấm "không rõ xã", và quen tay ở phần tính giờ
        "communes": communes_around(c["ward_code"] for s in (scenario, trial) for c in s.meta["communes"]),
        "guide_html": guide_html(GUIDE.read_text(encoding="utf-8").replace("`ghi_chu`", "ô Ghi chú")),
    }
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    template = TEMPLATE.read_text(encoding="utf-8")
    assert template.count("__DU_LIEU__") == 1
    return template.replace("__DU_LIEU__", payload)


def _load_items(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        return list(data) if isinstance(data, list) else list(data.get("rows") or data.get("messages", []))
    loaded = yaml.safe_load(text)
    return list(loaded) if isinstance(loaded, list) else []


def _load_label_map(path: Path) -> dict[str, str]:
    items = _load_items(path)
    if any(row.get("status") == OPERATING_LABEL for row in items):
        raise ValueError(f"{path.name}: nhãn vận hành chưa rà, không dùng làm nhãn vàng")
    out: dict[str, str] = {}
    for row in items:
        key = str(row.get("item_id") or row.get("msg_id") or row.get("id") or "")
        val = str(
            row.get("urgency") or row.get("priority") or row.get("gold") or row.get("level") or ""
        ).strip()
        if key and val:
            out[key] = val.upper()
    return out


def main(argv: Sequence[str] | None = None) -> int:
    vietnamese_output()  # trước khi đọc tham số: --help cũng in tiếng Việt
    parser = argparse.ArgumentParser(description="Công cụ buổi đo baseline người (F24 T033)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_page = sub.add_parser(
        "page", help="Sinh trang ghi phiếu có đồng hồ, mở bằng trình duyệt, không cần mạng"
    )
    p_page.add_argument("--scenario", required=True, help="Mã kịch bản, ví dụ S2-yagi-bac-bo-2024-09")
    p_page.add_argument("--k", type=int, default=100, help="Số tin (mặc định 100)")
    p_page.add_argument("--seed", type=int, default=2026, help="Hạt giống rút tin")
    p_page.add_argument("--out", type=Path, required=True, help="Tệp HTML đầu ra")

    p_sample = sub.add_parser("sample", help="Dự phòng: xuất bảng tính trống để điền trong Excel")
    p_sample.add_argument("--input", type=Path, required=True, help="Tệp JSONL/JSON/YAML tập giữ riêng")
    p_sample.add_argument("--k", type=int, default=100, help="Số yêu cầu cần lấy (mặc định 100)")
    p_sample.add_argument("--seed", type=int, default=2026, help="Hạt giống trộn tái lập")
    p_sample.add_argument("--out", type=Path, required=True, help="Đường dẫn tệp CSV đầu ra")

    p_agg = sub.add_parser("aggregate", help="Tổng hợp phiếu người tham gia (mã bí danh)")
    p_agg.add_argument("--sheets", type=Path, required=True, help="Thư mục chứa các phiếu CSV")
    p_agg.add_argument("--gold", type=Path, default=None, help="Tệp nhãn vàng JSONL/JSON/YAML")
    p_agg.add_argument("--system", type=Path, default=None, help="Tệp dự đoán hệ thống để đặt cạnh")
    p_agg.add_argument("--out", type=Path, default=None, help="Ghi kết quả JSON ra tệp (tùy chọn)")

    args = parser.parse_args(argv)
    if args.cmd == "page":
        page = build_page(args.scenario, k=args.k, seed=args.seed)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(page, encoding="utf-8", newline="\n")
        print(
            f"Đã ghi {args.out} (rút {args.k} tin, hạt giống {args.seed}). Tệp có tin của tập đang đo: không commit."
        )
        return 0
    if args.cmd == "sample":
        items = _load_items(args.input)
        kept = {r["item_id"] for r in sample_requests(items, k=args.k, seed=args.seed)}
        # theo thứ tự trong tệp (giờ đến) như trang ghi phiếu, nếu không thì phút chờ của tin P1 không so được
        sampled = [r for r in in_file_order(items) if r["item_id"] in kept]
        export_participant_sheet(sampled, args.out)
        print(f"Đã xuất {len(sampled)} yêu cầu (seed={args.seed}) ra {args.out}")
        return 0

    sheet_files = sorted(args.sheets.glob("*.csv")) if args.sheets.is_dir() else [args.sheets]
    sheets = one_sheet_each(load_participant_sheet(p) for p in sheet_files)
    gold = _load_label_map(args.gold) if args.gold else None
    system = _load_label_map(args.system) if args.system else None
    report = aggregate_sheets(sheets, gold=gold, system=system)
    labels = _load_items(args.gold) if args.gold else []
    if labels and all(
        "ward_code" in g and "msg_id" in g for g in labels
    ):  # nhãn kịch bản: so thêm xã và cụm trùng
        rows = _load_items(args.system) if args.system else []
        machine = system_of(rows) if rows and "system_cluster" in rows[0] else None
        report["session"] = session_report(sheets, truth_of(labels), machine)
        print(render_markdown(report["session"]))
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
