"""Kiểm thử bộ tính WER theo giọng và bảng khai tập ghi âm (F20 US4, AC-F20-02, AC-F20-17, AC-F20-18).

Đoạn đồ chơi chỉ là chữ và byte đặt ra trong kiểm thử, không có giọng người.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.asr.wer import (  # noqa: E402
    ClipScore,
    EvalError,
    by_accent,
    critical_misses,
    evaluate,
    load_clips,
    main,
    render,
    word_errors,
    words,
)
from eval.freeze import record_freeze  # noqa: E402

from cuunan.nlp.normalize import PHONE  # noqa: E402
from cuunan.nlp.spoken_numbers import digits_from_speech  # noqa: E402
from tests.asr_tools import said, send, tone, use_fake  # noqa: E402

# clip, giọng, bản chép, bản nhận dạng. Lỗi tính tay: B1 0/6, B2 1/4 (thay), T1 2/5 (thay một, xóa một), T2 1/3 (chèn),
# N1 0/4 (chỉ khác cách viết số và dấu câu), N2 4/4 (không ra chữ nào).
TOY = [
    ("B1", "bac", "Nhà có sáu người, xã Hòa", "nhà có sáu người xã hòa"),
    ("B2", "bac", "nước lên tới giường", "nước lên tới giương"),
    ("T1", "trung", "xã Hòa Thịnh, Tây Hòa", "xã hòa thình tây"),
    ("T2", "trung", "cứu với anh", "cứu với anh ơi"),
    ("N1", "nam", "nhà có 6 người", "Nhà có sáu người."),
    ("N2", "nam", "ghe bị lật rồi", ""),
]
CRITICAL = {
    "B1": {"people_count": "6", "location": ["hòa"]},
    "B2": {"hazard": ["nước lên tới giường"]},
    "T1": {"location": ["hòa thịnh", "tây hòa"]},
    "N1": {"people_count": "6"},
    "N2": {"hazard": ["bị lật"]},
}


@pytest.fixture
def toy(tmp_path):
    """Bảng khai đồ chơi có sáu đoạn, tệp âm thanh giả và sổ đóng băng khớp."""
    audio = tmp_path / "am-thanh"
    audio.mkdir()

    def build(change=lambda clips: None, *, split="kiem"):
        clips = []
        for clip_id, accent, reference, _ in TOY:
            data = f"am thanh gia {clip_id}".encode()
            (audio / f"{clip_id}.wav").write_bytes(data)
            clips.append(
                {
                    "clip_id": clip_id,
                    "speaker_code": f"{clip_id[0]}0{clip_id[1]}",
                    "accent": accent,
                    "split": split,
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "reference": reference,
                    "critical": CRITICAL.get(clip_id, {}),
                    "consent_ref": f"DY-2026-9{len(clips):02d}",
                    "ref_passes": 2,
                    "ref_diff": 1 if clip_id == "B1" else 0,
                }
            )
        change(clips)
        manifest = tmp_path / "manifest.yaml"
        manifest.write_text(yaml.safe_dump({"clips": clips}, allow_unicode=True), encoding="utf-8")
        ledger = tmp_path / "FROZEN.md"
        record_freeze([manifest], ledger, root=tmp_path)
        return manifest, {"audio_dir": audio, "frozen": ledger, "root": tmp_path}

    return build


HEARD = {"engine": "gia@1", "params": "p1", "clips": {c: heard for c, _, _, heard in TOY}}


def test_words_follow_one_rule_for_both_sides():
    assert words("Nhà 6 người, 81 tuổi!") == ["nhà", "sáu", "người", "tám", "mươi", "mốt", "tuổi"]
    assert words("15 người, 105 nhà, 2026") == words(
        "mười lăm người, một trăm lẻ năm nhà, hai nghìn không trăm hai mươi sáu"
    )
    assert words("sâu 1,5m") == words("sâu một phẩy năm m")
    assert words("0900000123") == words("không chín không không không không không một hai ba")
    assert words("Ho\u0300a") == ["hòa"], "chữ tổ hợp và dựng sẵn là một"
    assert words("hòa") != words("hoa"), "dấu thanh được giữ"


def test_word_errors_counts_substitution_deletion_insertion():
    want = ["a", "b", "c", "d"]
    assert [word_errors(want, h.split()) for h in ("a b c d", "a x c d", "a b d", "a b c d e", "")] == [
        0,
        1,
        1,
        1,
        4,
    ]


def test_wer_reported_per_accent_without_target(toy):
    manifest, where = toy()
    report = evaluate(manifest, HEARD, split="kiem", result=True, **where)
    got = {a.accent: (a.clips, a.wer, a.toneless_wer) for a in report.accents}
    # Tổng lỗi chia tổng số từ, không phải trung bình các đoạn
    assert got["bac"] == (2, 1 / 10, 0)
    assert got["trung"] == (2, 3 / 8, 2 / 8)
    assert got["nam"] == (2, 4 / 8, 4 / 8)
    assert report.not_heard == 1, "đoạn không ra chữ vẫn nằm trong phép tính"

    text = render(report, manifest_sha256="a" * 64, today=date(2026, 12, 24))
    assert "Tập của đội, 6 đoạn, chưa đại diện; không đặt mục tiêu." in text
    header = next(line for line in text.splitlines() if line.startswith("| Giọng"))
    assert "mục tiêu" not in header.lower()
    assert "đạt" not in header.lower()
    assert "| Trung | 2 | 37,5% | 25,0% |" in text
    assert "gia@1" in text
    assert "24/12/2026" in text


def test_missing_consent_excluded_and_counted(toy):
    def drop_consent(clips):
        del clips[5]["consent_ref"]

    manifest, where = toy(drop_consent)
    report = evaluate(manifest, HEARD, split="kiem", result=True, **where)
    assert (report.clips, report.without_consent, report.not_heard) == (5, 1, 0)
    assert "thiếu đồng ý: 1" in render(report, manifest_sha256="a" * 64, today=date(2026, 12, 24))

    manifest, where = toy(lambda clips: [c.pop("consent_ref") for c in clips])
    with pytest.raises(EvalError, match="đồng ý"):
        evaluate(manifest, HEARD, split="kiem", result=True, **where)


def test_hash_mismatch_refuses_result(toy):
    manifest, where = toy()
    (where["audio_dir"] / "T1.wav").write_bytes(b"tep khac")
    with pytest.raises(EvalError, match="T1"):
        evaluate(manifest, HEARD, split="kiem", result=True, **where)

    manifest, where = toy()
    manifest.write_text(
        manifest.read_text(encoding="utf-8") + "\n# sửa sau khi đóng băng\n", encoding="utf-8"
    )
    with pytest.raises(EvalError, match="băm"):
        evaluate(manifest, HEARD, split="kiem", result=True, **where)

    manifest, where = toy()
    with pytest.raises(EvalError, match="thư mục âm thanh"):
        evaluate(manifest, HEARD, split="kiem", result=True, **{**where, "audio_dir": None})


def test_result_needs_two_transcript_passes(toy):
    """T052: ra kết quả chỉ khi mọi đoạn đã thống nhất từ hai lượt chép; báo cáo ghi tỉ lệ khác nhau."""
    manifest, where = toy(lambda clips: clips[2].update(ref_passes=1))
    with pytest.raises(EvalError, match="T1"):
        evaluate(manifest, HEARD, split="kiem", result=True, **where)

    manifest, where = toy()
    report = evaluate(manifest, HEARD, split="kiem", result=True, **where)
    assert report.ref_diff == 1 / 26  # một từ khác trên 26 từ của sáu bản chép
    assert "khác nhau: 3,8% số từ" in render(report, manifest_sha256="a" * 64, today=date(2026, 12, 31))


def test_test_split_only_runs_for_results(toy):
    manifest, where = toy()
    with pytest.raises(EvalError, match="--result"):
        evaluate(manifest, HEARD, split="kiem", **where)
    # Phần chọn chạy tự do để chọn bộ nhận dạng, và báo cáo nói rõ đó không phải số công bố
    manifest, where = toy(split="chon")
    report = evaluate(manifest, HEARD, split="chon", **where)
    assert "không công bố" in render(report, manifest_sha256="a" * 64, today=date(2026, 12, 24))


def test_same_reader_in_both_splits_stops(toy):
    def share_reader(clips):
        clips[0].update(split="chon", speaker_code="B02")

    manifest, where = toy(share_reader)
    for split, result in (("chon", False), ("kiem", True)):
        with pytest.raises(EvalError, match="B02"):
            evaluate(manifest, HEARD, split=split, result=result, **where)


def test_critical_field_error_and_ci(toy):
    manifest, where = toy()
    first, again = (evaluate(manifest, HEARD, split="kiem", result=True, **where) for _ in range(2))
    assert first == again, "cùng hạt giống thì cùng khoảng tin cậy"
    accents = {a.accent: a for a in first.accents}
    # B2 mất dấu ở từ chỉ nguy hiểm, T1 sai tên xã và huyện, N2 không ra chữ
    assert {k: a.critical_error for k, a in accents.items()} == {"bac": 0.5, "trung": 0.5, "nam": 0.5}
    assert accents["trung"].worst[0].clip_id == "T1"
    assert accents["trung"].worst[0].missed == ("location",)
    for a in first.accents:
        assert a.ci95[0] <= a.wer <= a.ci95[1]
    many = [ClipScore(f"c{i}", "bac", 100 + i, i * i, 0, (), "", "") for i in range(12)]
    assert by_accent(many) == by_accent(reversed(many)) != by_accent(many, seed=1)
    # Hai đoạn 0/4 và 4/4: rút lại theo đoạn cho khoảng trọn từ 0 tới 1
    assert accents["nam"].ci95 == (0.0, 1.0)


@pytest.mark.parametrize(
    ("said", "missed"),
    [
        ("năm à không sáu người", []),
        ("nhà có 6 người", []),
        ("bà sáu mươi tuổi", ["people_count"]),
        ("cháu sáu tuổi", ["people_count"]),
        ("hai mươi sáu người", ["people_count"]),
    ],
)
def test_people_count_is_a_whole_number(said, missed):
    assert critical_misses({"people_count": "6"}, words(said)) == missed


def test_scripts_are_synthetic_and_complete():
    """T036: 30 kịch bản, trường quan trọng nằm nguyên trong lời đọc, số điện thoại chỉ 0900000xxx, chưa có đoạn ghi âm nào."""
    path = ROOT / "eval" / "asr" / "manifest.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    scripts = data["scripts"]
    assert [s["script_id"] for s in scripts] == [f"KB-{i:02d}" for i in range(1, 31)]
    assert {v: sum(s["voice"] == v for s in scripts) for v in ("bac", "trung", "nam")} == {
        "bac": 10,
        "trung": 10,
        "nam": 10,
    }
    phones: list[str] = []
    for s in scripts:
        said = words(s["text"])
        assert critical_misses(s["critical"], said) == [], s["script_id"]
        assert s["critical"]["people_count"], s["script_id"]
        assert s["critical"]["location"], s["script_id"]
        assert 60 <= len(said) <= 100, (s["script_id"], len(said))
        assert not re.search(r"\d", s["text"]), "lời đọc viết số bằng chữ"
        phones += [m.group() for m in PHONE.finditer(digits_from_speech(s["text"]))]
    assert len(phones) == 4
    assert all(re.fullmatch(r"0900000\d{3}", p) for p in phones), phones
    assert sum(not s["critical"]["hazard"] for s in scripts) == 3
    assert load_clips(path) == []


def _demo_plan() -> list[tuple[dict, dict]]:
    """Các cặp (dòng kế hoạch ghi âm, kịch bản) của T025."""
    data = yaml.safe_load((ROOT / "eval" / "asr" / "manifest.yaml").read_text(encoding="utf-8"))
    scripts = {s["script_id"]: s for s in data["scripts"]}
    return [(row, scripts[row["script_id"]]) for row in data["demo_scripts"]]


def _old_wards(text: str) -> set[str]:
    """Mã xã mới của những cặp (xã cũ, huyện cũ) cùng có trong lời đọc."""
    with (ROOT / "data" / "reference" / "admin_aliases.csv").open(encoding="utf-8", newline="") as f:
        return {
            r["ward_code"]
            for r in csv.DictReader(f)
            if r["old_ward"].lower() in text.lower() and r["old_district"].lower() in text.lower()
        }


def test_demo_plan_is_ten_central_scripts_in_rain_without_recordings():
    """T025: mười kịch bản giọng Trung, tên đơn vị cũ, trộn tiếng mưa; chỉ là kế hoạch, không mang mã băm hay đồng ý."""
    plan = _demo_plan()
    assert len({row["script_id"] for row, _ in plan}) == len(plan) == 10
    for row, script in plan:
        assert set(row) == {"script_id", "noise", "target_snr_db"}, row["script_id"]
        assert (row["noise"], script["voice"]) == ("mua", "trung"), row["script_id"]
        assert row["target_snr_db"] in (10, 15, 20), row["script_id"]
        assert len(_old_wards(script["text"])) == 1, row["script_id"]


def test_demo_scripts_survive_the_voice_path_when_heard_perfectly(center):
    """T025: nghe đúng từng chữ (bộ nhận dạng giả) thì ra đúng số người và xã; không nói gì về nhận dạng giọng thật."""
    plan = _demo_plan()
    audio = {row["script_id"]: tone(i) for i, (row, _) in enumerate(plan, 1)}
    use_fake(center, {audio[s["script_id"]]: said(s["text"]) for _, s in plan})
    for _, script in plan:
        msg_id = send(center, audio[script["script_id"]])
        [req] = [q for i in center.store.incidents.values() for q in i.requests if q.report_id == msg_id]
        assert req.people_count == int(script["critical"]["people_count"]), script["script_id"]
        assert {req.location.commune_code} == _old_wards(script["text"]), script["script_id"]


def test_a_placeholder_is_not_consent(toy):
    """Chữ điền tạm trong ``consent_ref`` không phải mã của một bản ký."""
    manifest, where = toy(lambda clips: clips[5].update(consent_ref="chờ ký"))
    report = evaluate(manifest, HEARD, split="kiem", result=True, **where)
    assert (report.clips, report.without_consent) == (5, 1)


def test_result_is_only_for_the_test_split_and_its_own_recognition(toy):
    manifest, where = toy(split="chon")
    with pytest.raises(EvalError, match="phần kiểm"):
        evaluate(manifest, HEARD, split="chon", result=True, **where)
    # Đưa nhầm tệp của phần kia thì mọi đoạn thành "không ra chữ": dừng, không in WER 100%
    with pytest.raises(EvalError, match="phần kiem"):
        evaluate(manifest, HEARD | {"split": "kiem"}, split="chon")


@pytest.mark.parametrize(
    ("body", "why"),
    [
        ("- clip_id: a\n  reference: Nguyễn: Văn: A\n", "dòng 3"),
        ("- abc\n", "không phải danh sách các cột"),
        ("- {clip_id: a, critical: }\n", "critical"),
        ("- {clip_id: a, critical: {so_nguoi: 6}}\n", "critical"),
        ("- {clip_id: a, critical: {location: [' ']}}\n", "critical"),
        ("- clip_id: a\n  accent: bac\n  clip_id: b\n", "lặp cột clip_id"),
    ],
)
def test_hand_editing_mistakes_stop_with_a_place_not_a_traceback(tmp_path, body, why):
    manifest = tmp_path / "m.yaml"
    manifest.write_text("clips:\n" + body, encoding="utf-8")
    with pytest.raises(EvalError, match=why) as stopped:
        load_clips(manifest)
    assert "Nguyễn" not in str(stopped.value), "không in lại chữ trong bảng khai"


def test_command_line_stops_calmly_without_recordings(tmp_path, capsys):
    hyp = tmp_path / "nhan-dang.json"
    hyp.write_text(json.dumps(HEARD), encoding="utf-8")
    assert main(["--split", "kiem", "--hyp", str(hyp), "--result"]) == 2
    out = capsys.readouterr()
    assert out.out == ""
    assert "DỪNG" in out.err
