"""Kiểm thử việc chuẩn bị tập ghi âm: kế hoạch, kiểm bảng khai, hai lượt chép, chọn và chạy một lần (F20 T025, T037, T038, T040, T051, T052).

Mọi đoạn là nốt nhạc, mọi mã người và mã đồng ý là đồ giả trong thư mục tạm: không có giọng người và không có ai đã ký gì.
"""

from __future__ import annotations

import csv
import functools
import hashlib
import io
import json
import subprocess
import sys
import wave
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.asr import check_set, choose, recognise, transcripts, wer  # noqa: E402
from eval.freeze import record_freeze  # noqa: E402

from cuunan.extraction.asr import RawSegment, Recogniser  # noqa: E402
from cuunan.extraction.audio_decode import RATE, Decoder  # noqa: E402
from tests.asr_tools import FakeAsrEngine, said, tone  # noqa: E402

REAL = yaml.safe_load(check_set.MANIFEST.read_text(encoding="utf-8"))
PLAN = yaml.safe_load(check_set.PLAN.read_text(encoding="utf-8"))
SCRIPTS = {s["script_id"]: s for s in REAL["scripts"]}
SLOTS = {s["slot"]: s for s in PLAN["slots"]}
CODE = {slot: slot[0].upper() + f"{int(slot[-1]):02d}" for slot in SLOTS}


@pytest.fixture(scope="module")
def tones() -> list[bytes]:
    return [tone(i) for i in range(len(PLAN["clips"]))]


@pytest.fixture
def full(tmp_path, tones):
    """Tập đồ chơi đủ 60 đoạn theo đúng kế hoạch. Trả (bảng khai, thư mục âm thanh)."""
    audio = tmp_path / "am-thanh"
    audio.mkdir()

    def build(change=lambda clips: None, *, passes: int | None = 2):
        clips = []
        for i, (row, data) in enumerate(zip(PLAN["clips"], tones, strict=True)):
            slot = SLOTS[row["slot"]]
            clip = {
                "clip_id": f"{row['slot']}-{i:02d}",
                "speaker_code": CODE[row["slot"]],
                "accent": slot["accent"],
                "noise": row["noise"],
                "split": slot["split"],
                "sha256": hashlib.sha256(data).hexdigest(),
                "duration_s": 0.2,
                "script_id": row["script_id"],
                "consent_ref": f"DY-2026-9{list(SLOTS).index(row['slot']):02d}",
            }
            if row["noise"] != "sach":
                clip["snr_db"] = row["target_snr_db"]
            if row["slot"] == "trung-1":
                clip["demo_consent"] = True
            if passes:
                clip |= {
                    "reference": SCRIPTS[row["script_id"]]["text"],
                    "ref_passes": passes,
                    "ref_diff": 0,
                }
            (audio / f"{clip['clip_id']}.wav").write_bytes(data)
            clips.append(clip)
        change(clips)
        manifest = tmp_path / "manifest.yaml"
        head = "# DỮ LIỆU ĐỒ CHƠI\n" + yaml.safe_dump(
            {"scripts": REAL["scripts"], "demo_scripts": REAL["demo_scripts"]}, allow_unicode=True
        )
        body = yaml.safe_dump({"clips": clips}, allow_unicode=True, sort_keys=False)
        manifest.write_text(f"{head}\n{body}", encoding="utf-8", newline="\n")
        return manifest, audio

    return build


# ---------------------------------------------------------------- kế hoạch và kho mã thật
def test_plan_meets_every_target_and_never_names_a_person():
    clips = PLAN["clips"]
    assert check_set.MIN_TOTAL <= len(clips) <= check_set.MAX_TOTAL
    assert len({tuple(sorted(c.items(), key=str)) for c in clips}) == len(clips), "không đoạn nào lặp"
    for c in clips:
        assert set(c) <= {"slot", "script_id", "noise", "target_snr_db"}, (
            "kế hoạch không mang mã người hay mã đồng ý"
        )
        assert SCRIPTS[c["script_id"]]["voice"] == SLOTS[c["slot"]]["accent"]
        assert (c["noise"] == "sach") == ("target_snr_db" not in c)
    for accent in wer.ACCENTS:
        mine = [c for c in clips if SLOTS[c["slot"]]["accent"] == accent]
        assert len(mine) >= check_set.MIN_PER_ACCENT
        assert len({c["slot"] for c in mine}) >= check_set.MIN_READERS
    split = {s: {c["script_id"] for c in clips if SLOTS[c["slot"]]["split"] == s} for s in ("chon", "kiem")}
    assert not split["chon"] & split["kiem"], "lời của phần kiểm không được thấy lúc chọn"
    rain = [c for c in clips if c["slot"] == "trung-1" and c["noise"] == "mua"]
    demo = {r["script_id"]: r["target_snr_db"] for r in REAL["demo_scripts"]}
    assert {c["script_id"]: c["target_snr_db"] for c in rain}.items() <= demo.items()
    assert 3 <= len(rain) <= 5, "một buổi ghi dùng được cho cả T025"


def test_real_set_is_valid_and_honestly_empty(capsys):
    """Chưa có người đọc nào: bảng khai hợp lệ, mọi việc cần người đều báo thiếu."""
    assert check_set.problems(check_set.MANIFEST) == []
    if REAL["clips"]:
        return
    assert not any(s.done for s in check_set.progress(check_set.MANIFEST))
    assert check_set.main([]) == 0
    assert "T025" in capsys.readouterr().out
    assert check_set.main(["--complete"]) == 1


@pytest.mark.parametrize("name", ["sach.wav", "goc.m4a", "luot-1.csv", "goc.MP3"])
def test_git_ignores_recordings_and_sheets_left_in_the_repo(name):
    ran = subprocess.run(["git", "check-ignore", "-q", f"eval/asr/{name}"], cwd=ROOT, check=False)
    assert ran.returncode == 0


def test_no_recording_is_tracked_by_git():
    listed = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout.splitlines()
    audio = (".wav", ".mp3", ".m4a", ".ogg", ".opus", ".flac", ".aac", ".amr")
    assert [p for p in listed if p.lower().endswith(audio)] == []


# ---------------------------------------------------------------- kiểm bảng khai
def test_a_full_set_is_ready(full):
    manifest, audio = full()
    assert check_set.not_ready(manifest, audio) == []
    assert check_set.missing_from_plan(manifest).total() == 0


def _set(**values):
    return lambda clips: clips[1].update(values)


@pytest.mark.parametrize(
    ("change", "why"),
    [
        (_set(speaker_code="Nguyễn Văn A"), "speaker_code"),
        (_set(speaker_code="T01"), "speaker_code"),
        (_set(consent_ref="chờ ký"), "consent_ref"),
        (_set(sha256="abc"), "sha256"),
        (_set(duration_s=0), "duration_s"),
        (_set(noise="sach"), "snr_db"),
        (_set(snr_db=None), "snr_db"),
        (_set(script_id="KB-99"), "script_id"),
        (_set(reference="lời khác hẳn"), "trường quan trọng"),
        (_set(ref_passes=None), "ref_passes"),
        (lambda clips: clips[0].update(sha256=clips[1]["sha256"]), "trùng tệp"),
        (lambda clips: clips[-1].update(consent_ref=clips[0]["consent_ref"]), "consent_ref dùng cho nhiều"),
        (lambda clips: clips[-1].update(split="chon"), "phần chọn và phần kiểm"),
        (_set(clip_id="nguyen-van-a-01"), "clip_id"),
        (_set(ten="Nguyễn Văn A"), "cột lạ: ten"),
        (_set(ref_diff=None), "ref_diff"),
        (_set(snr_db=float("nan")), "snr_db"),
        (_set(demo_consent="có"), "demo_consent"),
        (lambda clips: [c.update(speaker_code="Nguyễn Văn A") for c in clips[:9]], "phần chọn và phần kiểm"),
        (lambda clips: [c.update(consent_ref="Nguyễn Văn A") for c in clips[7:9]], "dùng cho nhiều"),
        (lambda clips: clips[8].update(script_id="KB-11"), "KB-11: kịch bản có ở cả phần chọn và phần kiểm"),
    ],
)
def test_bad_rows_are_named(full, change, why):
    manifest, _ = full(change)
    found = "\n".join(check_set.problems(manifest))
    assert why in found
    assert "Nguyễn" not in found, "không in lại giá trị có thể là tên thật"


def test_a_real_looking_phone_is_refused_without_repeating_it(full):
    spoken = SCRIPTS["KB-11"]["text"] + " Số tôi là không chín một hai, ba bốn năm, sáu bảy tám."
    manifest, _ = full(_set(reference=spoken))
    [found] = check_set.problems(manifest)
    assert "số điện thoại" in found
    assert "0912" not in found


def test_describe_prints_what_a_clean_clip_row_needs(full, capsys):
    manifest, audio = full()
    clip = wer.load_clips(manifest)[0]
    assert check_set.main(["--describe", str(audio / f"{clip['clip_id']}.wav")]) == 0
    assert yaml.safe_load(capsys.readouterr().out) == {"sha256": clip["sha256"], "duration_s": 0.2}
    assert check_set.main(["--describe", str(manifest)]) == 2


def test_demo_needs_its_own_consent(full):
    """Đồng ý đo nhận dạng không phải là đồng ý phát trong buổi trình diễn (DONG-Y.md mục 2)."""
    manifest, audio = full(lambda clips: [c.pop("demo_consent", None) for c in clips])
    assert [w for w in check_set.not_ready(manifest, audio) if "T025" in w]


def _wav(path: Path, channels: int, samples: bytes, rate: int = 16_000) -> Path:
    with wave.open(str(path), "wb") as f:
        f.setnchannels(channels)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(samples)
    return path


def test_recordings_in_the_wrong_format_or_silent_are_refused(tmp_path, full, capsys):
    stereo = _wav(tmp_path / "hai-kenh.wav", 2, b"\x10\x00" * 3200)
    muted = _wav(tmp_path / "tat-mic.wav", 1, bytes(3200))
    for path, why in ((stereo, "một kênh"), (muted, "im lặng")):
        assert check_set.main(["--describe", str(path)]) == 2
        assert why in capsys.readouterr().err
    manifest, audio = full()
    clip = wer.load_clips(manifest)[0]
    data = stereo.read_bytes()
    (audio / f"{clip['clip_id']}.wav").write_bytes(data)
    changed, _ = full(_first_sha(data))
    (audio / f"{clip['clip_id']}.wav").write_bytes(data)
    [found] = check_set.problems(changed, audio)
    assert "một kênh" in found


def _first_sha(data: bytes):
    return lambda clips: clips[0].update(sha256=hashlib.sha256(data).hexdigest())


def test_audio_without_a_row_is_pointed_out(full, capsys):
    """Sau khi rút đồng ý, dòng đã bỏ mà tệp còn nằm lại thì phải thấy."""
    manifest, audio = full(lambda clips: clips.pop())
    assert check_set.main(["--manifest", str(manifest), "--audio-dir", str(audio)]) == 0
    assert "nam-3-59.wav" in capsys.readouterr().out


def test_complete_needs_the_audio_and_says_why(full, monkeypatch, capsys):
    monkeypatch.delenv(wer.AUDIO_DIR_ENV, raising=False)
    manifest, audio = full()
    args = ["--manifest", str(manifest), "--complete"]
    assert check_set.main(args) == 1
    assert "thư mục âm thanh" in capsys.readouterr().err
    assert check_set.main([*args, "--audio-dir", str(audio)]) == 0


def test_audio_is_compared_with_the_row(full):
    manifest, audio = full(_set(duration_s=30))
    [found] = check_set.problems(manifest, audio)
    assert "thời lượng" in found
    assert check_set.problems(manifest, ROOT / "eval") == ["thư mục âm thanh nằm trong kho mã"]


# ---------------------------------------------------------------- hai lượt chép
def _fill(path: Path, texts: dict[str, str]) -> None:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["ban_chep"] = texts[r["clip_id"]]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        out = csv.DictWriter(f, transcripts.SHEET)
        out.writeheader()
        out.writerows(rows)


@pytest.fixture
def sheets(full, tmp_path):
    manifest, _ = full(passes=None)
    said_ = {c["clip_id"]: SCRIPTS[c["script_id"]]["text"] for c in wer.load_clips(manifest)}
    one, two = tmp_path / "luot-1.csv", tmp_path / "luot-2.csv"
    for by, path in (("C1", one), ("C2", two)):
        assert transcripts.blank_sheet(manifest, by, path) == 60
    return manifest, said_, one, two


def test_blank_sheet_gives_no_hint_of_the_script(sheets):
    _, _, one, _ = sheets
    text = one.read_text(encoding="utf-8-sig")
    assert "KB-" not in text
    assert all(r["ban_chep"] == "" for r in csv.DictReader(text.splitlines()))


def test_two_passes_are_compared_then_settled(sheets, tmp_path):
    manifest, texts, one, two = sheets
    first_id = next(iter(texts))
    # Lượt hai khác dấu câu ở mọi đoạn (không tính) và khác một từ ở đoạn đầu
    other = {c: t.replace(".", ",") for c, t in texts.items()}
    other[first_id] = other[first_id].replace("Tôi nhờ", "Tôi nhớ")
    _fill(one, texts)
    _fill(two, other)
    pairs = transcripts.compare(manifest, one, two)
    assert [(p.clip_id, p.diff) for p in pairs if p.diff] == [(first_id, 1)]
    assert transcripts.difference_rate(pairs) == 1 / sum(len(wer.words(t)) for t in texts.values())

    agreed = tmp_path / "thong-nhat.csv"
    transcripts.write_agreed(pairs, agreed)
    before = manifest.read_text(encoding="utf-8")
    with pytest.raises(transcripts.SheetError, match=first_id):
        transcripts.settle(manifest, agreed)
    assert manifest.read_text(encoding="utf-8") == before, "chưa thống nhất xong thì không ghi gì"

    with agreed.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    rows[0]["thong_nhat"] = rows[0]["luot_1"]
    rows[0]["so_tu_khac"] = "0"  # sửa tay con số cho đẹp
    with agreed.open("w", encoding="utf-8-sig", newline="") as f:
        out = csv.DictWriter(f, transcripts.AGREED)
        out.writeheader()
        out.writerows(rows)
    assert transcripts.settle(manifest, agreed) == 60
    clips = {c["clip_id"]: c for c in wer.load_clips(manifest)}
    assert clips[first_id]["reference"] == texts[first_id]
    assert (clips[first_id]["ref_passes"], clips[first_id]["ref_diff"]) == (2, 1), "tính lại từ hai lượt"
    assert manifest.read_text(encoding="utf-8").startswith(before.partition("\nclips:")[0])
    assert check_set.not_ready(manifest) == []


def test_copied_or_incomplete_passes_are_refused(sheets):
    manifest, texts, one, two = sheets
    _fill(one, texts)
    with pytest.raises(transcripts.SheetError, match="chưa chép"):
        transcripts.compare(manifest, one, two)
    _fill(two, texts)
    with pytest.raises(transcripts.SheetError, match="bản sao"):
        transcripts.compare(manifest, one, two)
    with pytest.raises(transcripts.SheetError, match="hai người"):
        transcripts.compare(manifest, one, one)


def test_sheets_never_overwrite_or_enter_the_repo(sheets):
    manifest, _, one, _ = sheets
    with pytest.raises(FileExistsError):
        transcripts.blank_sheet(manifest, "C1", one)
    with pytest.raises(transcripts.SheetError, match="ngoài kho mã"):
        transcripts.blank_sheet(manifest, "C1", ROOT / "eval" / "asr" / "luot-1.csv")
    with pytest.raises(transcripts.SheetError, match="ẩn danh"):
        transcripts.blank_sheet(manifest, "Hoa", one.with_name("x.csv"))


def test_sheets_saved_by_excel_are_read_or_refused_calmly(sheets, tmp_path, capsys):
    """Excel tiếng Việt lưu CSV bằng dấu chấm phẩy; "CSV" thường làm mất dấu tiếng Việt."""
    manifest, texts, one, two = sheets
    _fill(one, texts)
    _fill(two, {c: t.replace(".", ",") for c, t in texts.items()})
    rows = list(csv.reader(two.read_text(encoding="utf-8-sig").splitlines()))
    with two.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=";").writerows([*rows, ["", "", ""]])
    assert len(transcripts.compare(manifest, one, two)) == 60

    def refused(data: bytes) -> str:
        two.write_bytes(data)
        out = tmp_path / "ra.csv"
        args = ["compare", "--first", str(one), "--second", str(two), "--out", str(out)]
        assert transcripts.main(["--manifest", str(manifest), *args]) == 2
        assert not out.exists()
        return capsys.readouterr().err

    head = "clip_id,nguoi_chep,ban_chep\n"
    assert "CSV UTF-8" in refused((head + "bac-1-00,C2,cứu với\n").encode("utf-16"))
    assert "CSV UTF-8" in refused(head.encode() + "bac-1-00,C2,à".encode("cp1252"))
    assert "bac-1-00" in refused((head + "bac-1-00,C2,alo, cứu với\n").encode())


def test_a_sheet_from_another_set_names_the_clips(sheets):
    manifest, texts, one, two = sheets
    _fill(one, texts)
    _fill(two, texts)
    lines = two.read_text(encoding="utf-8-sig").splitlines(keepends=True)
    two.write_text("".join(lines[:-1]), encoding="utf-8-sig")
    with pytest.raises(transcripts.SheetError, match="nam-3-59"):
        transcripts.compare(manifest, one, two)


def test_no_sheet_for_a_clip_without_a_signed_form(full, tmp_path):
    manifest, _ = full(lambda clips: clips[0].update(consent_ref="chờ ký"), passes=None)
    out = tmp_path / "luot-1.csv"
    assert transcripts.blank_sheet(manifest, "C1", out) == 59
    assert "bac-1-00" not in out.read_text(encoding="utf-8-sig")


def test_settling_never_drops_a_note_in_the_manifest(sheets, tmp_path):
    manifest, texts, one, two = sheets
    _fill(one, texts)
    _fill(two, {c: t.replace(".", ",") for c, t in texts.items()})
    agreed = tmp_path / "thong-nhat.csv"
    transcripts.write_agreed(transcripts.compare(manifest, one, two), agreed)
    text = manifest.read_text(encoding="utf-8")
    manifest.write_text(
        text.replace("  accent: bac\n", "  accent: bac  # ghi lại lần hai\n", 1), encoding="utf-8"
    )
    with pytest.raises(transcripts.SheetError, match="chú thích"):
        transcripts.settle(manifest, agreed)


# ---------------------------------------------------------------- chọn trên phần chọn
def _segments(*parts: tuple[str, float]) -> list[dict]:
    return [{"text": t, "confidence": c, "unclear": not t} for t, c in parts]


SPOKEN = "nhà có sáu người ở xã hòa thịnh nước lên tới giường"
FIELDS = {"people_count": "6", "location": ["hòa thịnh"], "hazard": ["nước lên tới giường"]}


def test_a_wrong_field_is_caught_only_when_the_product_would_flag_it():
    """Độ tin cậy thấp chưa đủ: bàn trực chỉ có cờ khi còn đọc ra một giá trị để đọc lại."""
    clip = {"clip_id": "c", "reference": SPOKEN, "critical": FIELDS}

    def flags(*parts: tuple[str, float]) -> dict[str, tuple[bool, float | None]]:
        return {u.field: (u.wrong, u.flag_at) for u in choose.units(clip, _segments(*parts))}

    # Nghe ra số khác, độ tin cậy 0,42: có cờ từ ngưỡng 0,45
    got = flags(("nhà có bảy người", 0.42), ("ở xã hòa thịnh", 0.97), ("nước lên tới giường", 0.97))
    assert got["people_count"] == (True, 0.45)
    assert got["location"] == (False, None)
    # Ca của Claude 3: sai cả ba trường, độ tin cậy 0,2, không còn giá trị nào để gắn cờ
    got = flags(("nhà cá sấu ngồi ở xa hoa thinh nuoc len toi giuong", 0.2))
    assert {f: w for f, (w, _) in got.items()} == dict.fromkeys(FIELDS, True)
    rows = choose.units(clip, _segments(("alo a lô gì đó không rõ lắm", 0.2)))
    assert all(u.wrong and u.flag_at is None for u in rows)
    assert {r.caught for r in choose.threshold_table(rows)} == {0.0}


def test_a_clip_with_nothing_heard_does_not_steer_the_threshold():
    """Sản phẩm đưa cả tin sang người nghe, ngưỡng nào cũng vậy."""
    clip = {"clip_id": "c", "reference": SPOKEN, "critical": FIELDS}
    assert choose.units(clip, _segments(("", 0.0))) == []


def _units(wrong: list[float], right: list[float]) -> list[choose.Unit]:
    def first(confidence: float) -> float | None:
        return next((t for t in choose.THRESHOLDS if confidence < t), None)

    return [choose.Unit("c", "hazard", w, first(c)) for w, cs in ((True, wrong), (False, right)) for c in cs]


def test_threshold_rule_is_fixed_and_falls_back_when_data_is_thin():
    # 9 trong 10 cụm sai dưới 0,5: ngưỡng thấp nhất bắt đủ 90% là 0,5
    rows = _units([0.45] * 9 + [0.97], [0.9] * 30)
    assert choose.choose_threshold(rows)[0] == 0.5
    assert choose.choose_threshold(_units([0.45] * 9, [0.9] * 30))[0] == choose.DEFAULT_THRESHOLD
    # Quá tự tin mà sai: lấy ngưỡng bắt nhiều nhất, thấp nhất trong các ngưỡng bằng nhau
    assert choose.choose_threshold(_units([0.97] * 5 + [0.52] * 5, []))[0] == 0.55


def _recogniser(manifest: Path, audio: Path, hear=lambda text: said(text)) -> Recogniser:
    script = {
        (audio / f"{c['clip_id']}.wav").read_bytes(): hear(c["reference"]) for c in wer.load_clips(manifest)
    }
    return Recogniser(FakeAsrEngine(script))


def test_choice_puts_critical_errors_before_wer(full):
    manifest, audio = full()
    good = recognise.run(_recogniser(manifest, audio), "chon", audio, manifest=manifest)
    assert len(good["clips"]) == 24
    assert set(good["took_s"]) == set(good["clips"])

    def deaf_to_places(text: str) -> list[RawSegment]:
        return said(
            text.replace("xã", "").replace("Hòa", "Hoa").replace("Xuân", "Xuan").replace("Sơn", "Son")
        )

    bad = recognise.run(_recogniser(manifest, audio, deaf_to_places), "chon", audio, manifest=manifest)
    bad["engine"] = "kem@1"
    picked = choose.choice([choose.judge(manifest, h) for h in (bad, good)])
    assert picked["engine"] == "fake@1"
    assert [c["engine"] for c in picked["compared"]] == ["fake@1", "kem@1"]
    assert picked["reread_below"] == choose.DEFAULT_THRESHOLD
    assert "không công bố" in picked["note"]

    a = choose.Candidate("a", "p", 0.1, 0.5, 9, 0.6, "", ())
    b = choose.Candidate("b", "p", 0.2, 0.1, 1, 0.6, "", ())
    assert choose.choice([b, a])["engine"] == "a"


def test_choice_refuses_the_test_split_and_partial_runs(full):
    manifest, audio = full()
    heard = recognise.run(_recogniser(manifest, audio), "chon", audio, manifest=manifest)
    with pytest.raises(wer.EvalError, match="phần chon"):
        choose.judge(manifest, heard | {"split": "kiem"})
    with pytest.raises(wer.EvalError, match="bảng khai khác"):
        choose.judge(manifest, heard | {"manifest_sha256": "0" * 64})
    heard["clips"].popitem()
    with pytest.raises(wer.EvalError, match="không phủ đúng"):
        choose.judge(manifest, heard)


# ---------------------------------------------------------------- phần kiểm: một lần
@pytest.fixture
def frozen(full, tmp_path):
    manifest, audio = full()
    protocol, choice = tmp_path / "GIAO-THUC.md", tmp_path / "lua-chon.json"
    protocol.write_text("giao thức\n", encoding="utf-8")
    ledger = tmp_path / "FROZEN.md"
    record_freeze([manifest, protocol], ledger, root=tmp_path)
    inputs = recognise.frozen_inputs((manifest, protocol), frozen=ledger, root=tmp_path)
    choice.write_text(json.dumps({"engine": "fake@1", "params": "p1", "sha256": inputs}), encoding="utf-8")
    record_freeze([choice], ledger, root=tmp_path)
    where = {
        "manifest": manifest,
        "mark": tmp_path / "kiem-da-chay.json",
        "protocol": protocol,
        "choice": choice,
        "frozen": ledger,
        "root": tmp_path,
    }
    return manifest, audio, where


def test_test_split_runs_once_and_feeds_the_report(frozen):
    manifest, audio, where = frozen
    heard = recognise.run(_recogniser(manifest, audio), "kiem", audio, **where)
    assert len(heard["clips"]) == 36
    mark = json.loads(where["mark"].read_text(encoding="utf-8"))
    assert mark["engine"] == "fake@1"
    assert set(mark["sha256"]) == {"manifest.yaml", "GIAO-THUC.md", "lua-chon.json"}
    report = wer.evaluate(
        manifest,
        heard,
        split="kiem",
        result=True,
        audio_dir=audio,
        frozen=where["frozen"],
        root=where["root"],
    )
    assert [(a.accent, a.clips, a.wer) for a in report.accents] == [
        ("bac", 12, 0),
        ("trung", 12, 0),
        ("nam", 12, 0),
    ]
    with pytest.raises(wer.EvalError, match="đã chạy một lần"):
        recognise.run(_recogniser(manifest, audio), "kiem", audio, **where)


def test_choice_made_on_other_rules_is_refused_even_when_refrozen(frozen):
    """Sửa giao thức sau khi thấy số của phần chọn rồi đóng băng lại: lựa chọn cũ hết giá trị."""
    manifest, audio, where = frozen
    where["protocol"].write_text("luật mới\n", encoding="utf-8")
    record_freeze([where["protocol"]], where["frozen"], root=where["root"])
    with pytest.raises(wer.EvalError, match=r"choose\.py"):
        recognise.run(_recogniser(manifest, audio), "kiem", audio, **where)
    assert not where["mark"].exists()


def test_result_only_from_the_one_sealed_run(frozen, tmp_path):
    manifest, audio, where = frozen
    mark, hyp = where["mark"], tmp_path / "kiem.json"
    with pytest.raises(wer.EvalError, match="chưa chạy"):
        wer.check_final_run(manifest, hyp, mark)
    heard = recognise.run(_recogniser(manifest, audio), "kiem", audio, **where)
    hyp.write_text(json.dumps(heard, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(wer.EvalError, match="chưa xong"):
        wer.check_final_run(manifest, hyp, mark)
    recognise.seal(mark, hyp)
    wer.check_final_run(manifest, hyp, mark)
    before = hyp.read_text(encoding="utf-8")
    hyp.write_text(before.replace("sáu", "bảy"), encoding="utf-8")
    with pytest.raises(wer.EvalError, match="bản nhận dạng"):
        wer.check_final_run(manifest, hyp, mark)
    hyp.write_text(before, encoding="utf-8")
    # Sửa bản chép sau khi thấy số rồi đóng băng lại: vẫn không ra kết quả mới
    manifest.write_text(manifest.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    record_freeze([manifest], where["frozen"], root=where["root"])
    with pytest.raises(wer.EvalError, match="bảng khai"):
        wer.check_final_run(manifest, hyp, mark)


def _broken(kind: str) -> tuple[bytes, float]:
    """Tệp đúng mã băm mà bộ nhận dạng không nghe được, và thời lượng người thu sẽ khai."""
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(48_000)
        f.writeframes(b"\x10\x00" * 48_000 * (110 if kind == "qua-lon" else 2))
    data = out.getvalue()
    return (data[: len(data) // 2 // 2 * 2], 1.0) if kind == "bi-cat" else (data, 110.0)


@pytest.mark.parametrize(("kind", "why"), [("bi-cat", "bị cắt"), ("qua-lon", "10 MB")])
def test_a_file_nobody_can_hear_stops_before_the_only_run_is_spent(full, tmp_path, kind, why, capsys):
    """WAV bị cắt và WAV 48 kHz dài 110 giây từng ra chữ rỗng, bị chấm là sai hết và mất lượt chạy phần kiểm."""
    data, seconds = _broken(kind)
    bad = "bac-2-08"
    manifest, audio = full(
        lambda clips: clips[8].update(sha256=hashlib.sha256(data).hexdigest(), duration_s=seconds)
    )
    recogniser = _recogniser(manifest, audio)
    (audio / f"{bad}.wav").write_bytes(data)
    mark = tmp_path / "kiem-da-chay.json"
    with pytest.raises(wer.EvalError, match=why) as stopped:
        recognise.run(recogniser, "kiem", audio, manifest=manifest, mark=mark)
    assert bad in str(stopped.value)
    assert not mark.exists()
    assert check_set.main(["--describe", str(audio / f"{bad}.wav")]) == 2
    assert why in capsys.readouterr().err


@pytest.mark.parametrize("cut", [0, 1, 2, 16_000])
@pytest.mark.parametrize(
    ("rate", "seconds"), [(16_000, 0), (16_000, 2), (16_000, 120.5), (48_000, 2), (48_000, 100)]
)
def test_every_file_the_set_accepts_is_one_the_product_can_decode(tmp_path, rate, seconds, cut):
    """Kiểm tệp của bảng khai không được dễ hơn bộ giải mã của sản phẩm: dễ hơn là mất lượt chạy phần kiểm."""
    path = _wav(tmp_path / "a.wav", 1, b"\x10\x00" * int(rate * seconds), rate)
    path.write_bytes(path.read_bytes()[: -cut or None])
    try:
        said = check_set.playable_seconds(path)
    except check_set.MixError:
        return
    samples = Decoder()(path.read_bytes(), check_set.MAX_SECONDS)
    assert len(samples) / RATE == pytest.approx(said, abs=0.01)


def test_a_file_the_engine_could_not_read_is_never_scored(full):
    manifest, audio = full()
    clip = next(c for c in wer.load_clips(manifest) if c["split"] == "chon")
    recogniser = _recogniser(manifest, audio)
    script = recogniser._engine.script
    heard = (audio / f"{clip['clip_id']}.wav").read_bytes()
    # Nghe được mà không ra lời: vẫn có mặt, tính là sai hết
    script[heard] = []
    assert recognise.run(recogniser, "chon", audio, manifest=manifest)["clips"][clip["clip_id"]] == ""
    script[heard] = ValueError("không giải mã được")
    fresh = Recogniser(recogniser._engine)
    with pytest.raises(wer.EvalError, match=clip["clip_id"]):
        recognise.run(fresh, "chon", audio, manifest=manifest)


def test_an_engine_that_cannot_read_silence_is_not_ready(full):
    manifest, audio = full()
    recogniser = _recogniser(manifest, audio)
    recogniser._engine.script[recognise._silence()] = ValueError("hỏng bộ giải mã")
    with pytest.raises(wer.EvalError, match="giải mã"):
        recognise.run(recogniser, "chon", audio, manifest=manifest)


def test_the_whole_final_run_from_the_command_line(frozen, tmp_path, monkeypatch, capsys):
    """Đường lệnh thật của lượt chạy duy nhất: nghe, để dấu, khóa mã băm, ra báo cáo; không ghi đè báo cáo."""
    manifest, audio, where = frozen
    mark = where["mark"]
    monkeypatch.setattr(recognise, "MARK", mark)
    monkeypatch.setattr(recognise, "run", functools.partial(recognise.run, **where))
    monkeypatch.setattr(recognise, "open_recogniser", lambda *_, **__: _recogniser(manifest, audio))
    monkeypatch.setattr(wer, "check_final_run", functools.partial(wer.check_final_run, mark=mark))
    hyp, out = tmp_path / "kiem.json", tmp_path / "KET-QUA.md"
    listen = ["--split", "kiem", "--model-dir", str(tmp_path), "--audio-dir", str(audio), "--out", str(hyp)]
    score = ["--manifest", str(manifest), "--split", "kiem", "--hyp", str(hyp), "--result"]
    score += ["--audio-dir", str(audio), "--frozen", str(where["frozen"]), "--out", str(out)]
    assert wer.main(score) == 2, "chưa nghe thì chưa có kết quả"
    assert recognise.main(listen) == 0
    assert wer.main(score) == 0
    report = out.read_text(encoding="utf-8")
    assert json.loads(mark.read_text(encoding="utf-8"))["sha256"]["manifest.yaml"][:16] in report
    capsys.readouterr()
    assert wer.main(score) == 2
    assert "không ghi đè" in capsys.readouterr().err
    assert out.read_text(encoding="utf-8") == report


@pytest.mark.parametrize("name", ["manifest", "protocol", "choice"])
def test_test_split_refuses_anything_changed_after_freezing(frozen, name):
    manifest, audio, where = frozen
    recogniser = _recogniser(manifest, audio)
    where[name].write_text(where[name].read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(wer.EvalError, match="đóng băng"):
        recognise.run(recogniser, "kiem", audio, **where)
    assert not where["mark"].exists(), "từ chối thì chưa mất lượt chạy"


def test_test_split_refuses_another_model_or_an_unfinished_set(frozen, full):
    manifest, audio, where = frozen
    other = _recogniser(manifest, audio)
    other._engine.model_version = "khac@2"
    with pytest.raises(wer.EvalError, match="khác lựa chọn"):
        recognise.run(other, "kiem", audio, **where)
    full(passes=1)
    with pytest.raises(wer.EvalError, match="T052"):
        recognise.run(_recogniser(manifest, audio), "kiem", audio, **where)
    assert not where["mark"].exists()


def test_a_broken_engine_stops_instead_of_scoring_zero(full):
    manifest, audio = full()
    with pytest.raises(wer.EvalError, match="chưa sẵn sàng"):
        recognise.run(Recogniser(None, problem="chưa cài gói"), "chon", audio, manifest=manifest)


@pytest.mark.parametrize("split", ["chon", "kiem"])
def test_command_lines_stop_calmly_without_recordings(split, tmp_path, capsys):
    args = ["--split", split, "--model-dir", str(tmp_path), "--audio-dir", str(tmp_path)]
    assert recognise.main([*args, "--out", str(tmp_path / "x.json")]) == 2
    assert transcripts.main(["sheet", "--by", "C1", "--out", str(tmp_path / "s.csv")]) == 2
    assert choose.main(["--hyp", str(tmp_path / "khong-co.json"), "--out", str(tmp_path / "c.json")]) == 2
    assert capsys.readouterr().err.count("DỪNG") == 3
    assert list(tmp_path.iterdir()) == []
    assert not recognise.MARK.exists()
