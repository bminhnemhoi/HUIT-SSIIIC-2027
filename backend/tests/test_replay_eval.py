"""F04 US4 (GĐ1): bộ chấm so đầu ra với nhãn vàng (AC-F04-04, AC-F04-15, AC-F04-16).

Ca dựng tay có đáp án tính bằng tay ở chú thích. Kịch bản nhỏ chạy bằng bộ quy tắc, không LLM, không gọi mạng.
Số điện thoại trong tin là số tổng hợp 0900000xxx.
"""

from __future__ import annotations

import json

import pytest

from cuunan.replay import ReplayRunner, evaluate, load_scenario
from cuunan.replay.evaluate import (
    FIELDS,
    Arrival,
    Judged,
    downgraded_as_suspect,
    duplicate_handling,
    field_f1,
    pairwise_dedup,
    priority_metrics,
)
from cuunan.service import CommandCenter


def _write(data_dir, sid: str, msgs: list[tuple], labels: list[dict], meta: dict | None = None) -> None:
    folder = data_dir / "scenarios" / sid
    folder.mkdir(parents=True)
    rows = [
        {"msg_id": m, "t_offset_s": t, "channel": ch, "sender_kind": who, "text": text}
        for m, t, ch, who, text in msgs
    ]
    (folder / "messages.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8"
    )
    (folder / "labels.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in labels), encoding="utf-8"
    )
    (folder / "scenario.json").write_text(
        json.dumps({"base_time": "2025-11-19T18:00:00+07:00", **(meta or {})}), encoding="utf-8"
    )


def _gold(urgency: str, incident: str, **fields) -> dict:
    return {"urgency": urgency, "incident_id": incident, "is_false_or_stale": False, **fields}


# --- T021 (AC-F04-04): tám tin dựng tay, đáp án tính tay -------------------------------------------------------------
#
# vulnerable  TP 3 (m1×2, m5) FP 1 (m4) FN 1 (m3)          → P .75  R .75  F1 .75
# hazards     TP 8  FP 2 (m4 khac, m7 mac_ket) FN 1 (m4)    → P .8   R .889 F1 .842
# people      TP 4 (m1 m3 m7 m8) FP 2 (m5, m6) FN 2 (m4 m5) → F1 .667
# water       TP 4 (m1 m2 m7 m8) FP 1 (m5) FN 2 (m4 m5)     → P .8   R .667 F1 .727
# victim      TP 5  FP 1 (m5) FN 2 (m3 m5)                  → P .833 R .714 F1 .769
# ward        TP 6  FP 1 (m5) FN 2 (m4 m5)                  → P .857 R .75  F1 .8
# mức         nhãn P1: m1 m4 m5 m7; hệ thống P1: m1 m7 m8   → recall .5, precision .667, thiếu P1 .5
#             khớp đúng mức: m1 m2 m3 m6 m7 = 5/8; từ chối tự quyết: m4 = 1/8
# gộp trùng   vàng {m1,m7} {m2,m3}; hệ thống {m1,m7} {m4,m5} → TP 1 FP 1 FN 1
EIGHT = [
    Judged(
        "m1",
        _gold(
            "P1",
            "G1",
            vulnerable=["nguoi_gia", "nam_liet"],
            hazards=["nuoc_dang", "mac_ket"],
            people_count=5,
            water_trend="dang_len",
            reporter_is_victim=True,
            ward_code="22276",
        ),
        {
            "vulnerable": ["nguoi_gia", "nam_liet"],
            "hazards": ["nuoc_dang", "mac_ket"],
            "people_count": 5,
            "water_trend": "dang_len",
            "reporter_is_victim": True,
            "ward_code": "22276",
        },
        level="P1",
        incident_id="S1",
    ),
    Judged(
        "m2",
        _gold(
            "P3",
            "G2",
            vulnerable=[],
            hazards=["nuoc_dang"],
            people_count=None,
            water_trend="dang_len",
            reporter_is_victim=False,
            ward_code="22319",
        ),
        {
            "vulnerable": [],
            "hazards": ["nuoc_dang"],
            "people_count": None,
            "water_trend": "dang_len",
            "reporter_is_victim": False,
            "ward_code": "22319",
        },
        level="P3",
        incident_id="S2",
    ),
    Judged(
        "m3",
        _gold(
            "P2",
            "G2",
            vulnerable=["tre_em"],
            hazards=["nuoc_dang"],
            people_count=4,
            water_trend="khong_ro",
            reporter_is_victim=True,
            ward_code="22240",
        ),
        {
            "vulnerable": [],
            "hazards": ["nuoc_dang"],
            "people_count": 4,
            "water_trend": "khong_ro",
            "reporter_is_victim": None,
            "ward_code": "22240",
        },
        level="P2",
        incident_id="S3",
    ),
    Judged(
        "m4",
        _gold(
            "P1",
            "G4",
            vulnerable=[],
            hazards=["sat_lo"],
            people_count=3,
            water_trend="dang_len",
            reporter_is_victim=True,
            ward_code="22276",
        ),
        {
            "vulnerable": ["nguoi_gia"],
            "hazards": ["khac"],
            "people_count": None,
            "water_trend": "khong_ro",
            "reporter_is_victim": True,
            "ward_code": None,
        },
        level="CHO_NGUOI_DUYET",
        abstained=True,
        incident_id="S4",
    ),
    Judged(
        "m5",
        _gold(
            "P1",
            "G5",
            vulnerable=["thai_phu"],
            hazards=["nuoc_dang"],
            people_count=2,
            water_trend="dung",
            reporter_is_victim=False,
            ward_code="22285",
        ),
        {
            "vulnerable": ["thai_phu"],
            "hazards": ["nuoc_dang"],
            "people_count": 3,
            "water_trend": "dang_rut",
            "reporter_is_victim": True,
            "ward_code": "22276",
        },
        level="P2",
        incident_id="S4",
    ),
    Judged(
        "m6",
        _gold(
            "P3",
            "G6",
            vulnerable=[],
            hazards=["thieu_nhu_yeu_pham"],
            people_count=None,
            water_trend=None,
            reporter_is_victim=None,
            ward_code="22240",
        ),
        {
            "vulnerable": [],
            "hazards": ["thieu_nhu_yeu_pham"],
            "people_count": 2,
            "water_trend": "khong_ro",
            "reporter_is_victim": None,
            "ward_code": "22240",
        },
        level="P3",
        incident_id="S6",
    ),
    Judged(
        "m7",
        _gold(
            "P1",
            "G1",
            vulnerable=[],
            hazards=["nuoc_dang"],
            people_count=6,
            water_trend="dang_len",
            reporter_is_victim=True,
            ward_code="22276",
        ),
        {
            "vulnerable": [],
            "hazards": ["nuoc_dang", "mac_ket"],
            "people_count": 6,
            "water_trend": "dang_len",
            "reporter_is_victim": True,
            "ward_code": "22276",
        },
        level="P1",
        incident_id="S1",
    ),
    Judged(
        "m8",
        _gold(
            "P2",
            "G8",
            vulnerable=[],
            hazards=["cap_cuu_y_te"],
            people_count=1,
            water_trend="dang_rut",
            reporter_is_victim=False,
            ward_code="22319",
        ),
        {
            "vulnerable": [],
            "hazards": ["cap_cuu_y_te"],
            "people_count": 1,
            "water_trend": "dang_rut",
            "reporter_is_victim": False,
            "ward_code": "22319",
        },
        level="P1",
        incident_id="S8",
    ),
]


def test_field_f1_known_answers_on_eight_messages():
    assert set(FIELDS) == {
        "vulnerable",
        "hazards",
        "people_count",
        "water_trend",
        "reporter_is_victim",
        "ward_code",
    }
    assert field_f1(EIGHT) == {
        "vulnerable": 0.75,
        "hazards": 0.842,
        "people_count": 0.667,
        "water_trend": 0.727,
        "reporter_is_victim": 0.769,
        "ward_code": 0.8,
    }
    pm = priority_metrics(EIGHT)
    assert pm["p1_recall"] == 0.5
    assert pm["p1_precision"] == 0.667
    assert pm["p1_missed"] == ["m4", "m5"]
    assert pm["p1_undertriage_rate"] == 0.5
    assert pm["urgency_accuracy"] == 0.625
    assert pm["abstained_rate"] == 0.125
    assert pairwise_dedup(EIGHT) == {"precision": 0.5, "recall": 0.5, "f1": 0.5}


def test_duplicate_handling_counts_flags_the_pairwise_score_hides():
    """Bốn tin trùng: một gộp, một gắn cờ, hai trôi mất; một cờ nối hai hộ khác nhau là cờ sai."""

    def row(mid: str, gold: str, system: str) -> Judged:
        return Judged(mid, _gold("P2", gold), {}, level="P2", incident_id=system)

    rows = [
        row("a", "G1", "S1"),
        row("b", "G1", "S1"),  # gộp đúng
        row("c", "G1", "S2"),  # để riêng, có cờ tới S1
        row("d", "G2", "S3"),
        row("e", "G2", "S4"),  # để riêng, không cờ
        row("f", "G2", "S5"),  # để riêng, cờ chỉ tới hộ khác
    ]
    flagged = {frozenset(("S1", "S2")), frozenset(("S5", "S1"))}
    assert duplicate_handling(rows, flagged) == {
        "duplicates": 4,
        "merged": 1,
        "flagged": 1,
        "missed": 2,
        "surfaced_rate": 0.5,
        "flags": 2,
        "false_flags": 1,
    }
    assert duplicate_handling([row("a", "G1", "S1")], set())["surfaced_rate"] is None


def test_field_f1_skips_fields_the_gold_label_does_not_carry():
    """Nhãn thiếu hẳn một trường thì trường đó không được chấm (không coi là "không có"); không có gì để chấm: None."""
    only_urgency = [
        Judged("x", {"urgency": "P2", "incident_id": "G"}, {"hazards": ["nuoc_dang"]}, level="P2")
    ]
    assert field_f1(only_urgency) == dict.fromkeys(FIELDS)
    assert priority_metrics([])["p1_recall"] is None


def _small(settings, sid: str = "T1") -> None:
    _write(
        settings.data_dir,
        sid,
        [
            (
                "T1-1",
                0,
                "zalo",
                "nan_nhan",
                "Cứu với nước lên tới mái, thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt",
            ),
            ("T1-2", 2400, "web", "nan_nhan", "khu pho 3 phuong 9 tp tuy hoa het do an 2 ngay roi"),
        ],
        [
            _gold(
                "P1",
                "I1",
                vulnerable=["nguoi_gia", "nam_liet"],
                hazards=["nuoc_dang", "mac_ket"],
                people_count=None,
                water_trend="dang_len",
                reporter_is_victim=True,
                ward_code="22276",
                admin_new="Xã Hòa Thịnh, Tỉnh Đắk Lắk",
            )
            | {"msg_id": "T1-1"},
            _gold(
                "P3",
                "I2",
                vulnerable=[],
                hazards=["thieu_nhu_yeu_pham"],
                people_count=None,
                water_trend=None,
                reporter_is_victim=True,
                ward_code=None,
                admin_new="Phường Tuy Hòa, Tỉnh Đắk Lắk",
            )
            | {"msg_id": "T1-2"},
        ],
    )


def test_report_has_per_field_f1_and_p1_undertriage(settings):
    _small(settings)
    center = CommandCenter(settings, use_configured_client=False)
    scenario = load_scenario(settings.data_dir, "T1")
    runner = ReplayRunner(center)
    assert not runner.run_sync(scenario).errors
    report = evaluate(center, scenario, arrivals=runner.arrivals)
    assert set(report["field_f1"]) == set(FIELDS)
    assert all(v is None or 0.0 <= v <= 1.0 for v in report["field_f1"].values())
    assert report["p1_undertriage_rate"] == pytest.approx(1 - report["p1_recall"])
    for key in ("p1_recall", "p1_precision", "urgency_accuracy", "abstained_rate", "p1_undertriage_rate"):
        assert key in report["final_state"]
    # Khóa cũ giữ nguyên tên (CI và slide đang đọc)
    for key in (
        "messages",
        "p1_recall",
        "p1_missed",
        "incident_p1_recall",
        "dedup_pairwise",
        "vulnerable_micro",
        "location_commune_accuracy",
        "stale_flag_recall",
        "ledger_valid",
    ):
        assert key in report
    # Bảng chỉ số chỉ chứa mã tin kịch bản và số, không chứa văn bản tin
    dumped = json.dumps(report, ensure_ascii=False)
    assert all(m.text not in dumped for m in scenario.messages)


def test_incident_recall_looks_at_the_first_p1_message_when_it_arrives(settings):
    """Như eval/PROTOCOL.md 3.1: sự vụ P1 được bắt khi tin P1 ĐẦU TIÊN của nó được xếp P1 ngay lúc đến. Tin nhẹ hơn đến
    trước và nằm ở sự vụ khác thì không tính là sót; mức chỉ được nâng sau đó thì không tính là bắt được."""
    _write(
        settings.data_dir,
        "SPLIT",
        [
            ("B-1", 0, "web", "nan_nhan", "khu pho 3 phuong 9 tp tuy hoa het do an 2 ngay roi"),
            (
                "B-2",
                2400,
                "zalo",
                "nguoi_than",
                "Cứu với nước lên tới mái, thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt",
            ),
        ],
        [_gold("P3", "H1") | {"msg_id": "B-1"}, _gold("P1", "H1") | {"msg_id": "B-2"}],
    )
    center = CommandCenter(settings, use_configured_client=False)
    scenario = load_scenario(settings.data_dir, "SPLIT")
    runner = ReplayRunner(center)
    assert not runner.run_sync(scenario).errors
    assert len(center.store.incidents) == 2

    report = evaluate(center, scenario, arrivals=runner.arrivals)
    assert (report["incident_p1_recall"], report["incident_p1_missed"]) == (1.0, [])
    late = evaluate(center, scenario, arrivals={**runner.arrivals, "B-2": Arrival("P2")})
    assert (late["incident_p1_recall"], late["incident_p1_missed"]) == (0.0, ["H1"])


# --- T022 (AC-F04-15): mức tại thời điểm tin đến ----------------------------------------------------------------------
UPGRADE = [
    (
        "A-1",
        0,
        "zalo",
        "nan_nhan",
        "Nha em o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen, nuoc ngap 60 cm va dang len, nha co lau, "
        "6 nguoi co 2 tre nho. Sdt 0900000123",
    ),
    (
        "A-2",
        1800,
        "zalo",
        "nan_nhan",
        "Cap nhat nha em thon My Xuan Hoa Thinh, nuoc van dang len, ca nha 6 nguoi da len lau. Sdt 0900000123",
    ),
    (
        "A-3",
        3600,
        "zalo",
        "nan_nhan",
        "Cuu voi nuoc len toi mai roi, nha em thon My Xuan Hoa Thinh co ba 85 tuoi nam liet ket tren mai. "
        "Sdt 0900000123",
    ),
]


def test_scoring_uses_priority_at_arrival(settings):
    """Một hộ: P2 ở tin đầu, vẫn P2 ở tin thứ hai, lên P1 sau tin thứ ba. Nhãn vàng là mức lúc tin đến."""
    _write(
        settings.data_dir,
        "UP",
        UPGRADE,
        [
            _gold("P2", "H1") | {"msg_id": "A-1"},
            _gold("P2", "H1") | {"msg_id": "A-2"},
            _gold("P1", "H1") | {"msg_id": "A-3"},
        ],
    )
    # Ca này kiểm cách chấm theo mức lúc tin đến, không kiểm ngưỡng θ1 của F11: với θ1 mặc định, tin A-2 (U 65,2, không
    # luật tính mạng) sang người duyệt. Tắt θ1 để mức của A-2 chỉ do điểm U và θ2 quyết.
    settings = settings.model_copy(update={"triage_theta1": 100.0})
    center = CommandCenter(settings, use_configured_client=False)
    scenario = load_scenario(settings.data_dir, "UP")
    runner = ReplayRunner(center)
    assert not runner.run_sync(scenario).errors
    assert runner.arrivals["A-1"].level == "P2"
    assert runner.arrivals["A-3"].level == "P1"
    assert len(center.store.incidents) == 1  # ba tin cùng một sự vụ, cuối cùng ở P1

    report = evaluate(center, scenario, arrivals=runner.arrivals)
    assert report["scoring"] == "at_arrival"
    assert report["urgency_accuracy"] == 1.0
    assert report["p1_precision"] == 1.0
    # Số theo trạng thái cuối, để so: A-1, A-2 bị coi là P1 dù lúc đến là P2
    assert report["final_state"]["urgency_accuracy"] == 0.333
    assert report["final_state"]["p1_precision"] == 0.333

    # Không có ảnh chụp (gọi như trước GĐ1) thì chấm theo trạng thái cuối và ghi rõ
    assert evaluate(center, scenario)["scoring"] == "final_state"


# --- T023 (AC-F04-16): ca thật bị hạ mức vì nghi giả; tin thiếu nhãn, tin không được tiêm -----------------------------
def test_downgraded_as_suspect_rule():
    """Thấp hơn nhãn: nhãn P1 mà hệ thống không xếp P1 (kể cả chuyển người duyệt); nhãn P2 mà hệ thống xếp P3."""
    rows = [
        Judged("d1", _gold("P1", "a"), level="CHO_NGUOI_DUYET", abstained=True, suspect=True),  # đếm
        Judged("d2", _gold("P1", "b"), level="P2", suspect=False),  # thiếu P1 nhưng không vì nghi giả
        Judged(
            "d3", _gold("P3", "c") | {"is_false_or_stale": True}, level="P3", suspect=True
        ),  # tin sai thật
        Judged("d4", _gold("P2", "d"), level="P3", suspect=True),  # đếm
        Judged("d5", _gold("P2", "e"), level="CHO_NGUOI_DUYET", abstained=True, suspect=True),  # người quyết
        Judged("d6", _gold("P1", "f"), level="P1", suspect=True),  # giữ P1
        Judged("d7", _gold("P1", "g") | {"is_false_or_stale": True}, level="P3", suspect=True),  # tin cũ
    ]
    assert downgraded_as_suspect(rows) == {"count": 2, "msg_ids": ["d1", "d4"]}


def test_report_counts_true_cases_downgraded_as_suspected_false(settings):
    _write(
        settings.data_dir,
        "SU",
        [
            (
                "R-1",
                0,
                "zalo",
                "tinh_nguyen",
                "Share giup moi nguoi: nha ba Tu thon Phu Thu xa Hoa Thinh huyen Tay Hoa Phu Yen nuoc len toi mai, "
                "ba 85 tuoi nam liet ket tren mai",
            ),
            (
                "R-2",
                600,
                "web",
                "nguoi_than",
                "Nha bac Nam o khu pho 3 phuong 9 Tuy Hoa da an toan roi, moi nguoi dung chia se nua, nuoc da rut",
            ),
            ("R-3", 1200, "sms", "nan_nhan", "thon Phu Lac xa Hoa Phong huyen Tay Hoa het do an 2 ngay roi"),
            ("R-4", 1800, "web", "nan_nhan", "thon Phu Thu xa Hoa Thinh nuoc dang len, nha co lau"),
        ],
        [
            # R-1: tin chia sẻ lại nhưng là ca thật P1; hệ thống chuyển người duyệt vì nghi tin cũ
            _gold("P1", "J1") | {"msg_id": "R-1"},
            # R-2: người thân báo "đã an toàn" nhưng thực ra hộ còn kẹt (nhãn P2, tin thật)
            _gold("P2", "J2") | {"msg_id": "R-2"},
            # R-3 không có nhãn; R-4 có nhãn nhưng không được tiêm (limit=3); R-9 có nhãn nhưng không có trong tin
            _gold("P2", "J4") | {"msg_id": "R-4"},
            _gold("P3", "J9") | {"msg_id": "R-9"},
        ],
    )
    center = CommandCenter(settings, use_configured_client=False)
    scenario = load_scenario(settings.data_dir, "SU")
    runner = ReplayRunner(center)
    assert not runner.run_sync(scenario, limit=3).errors
    report = evaluate(center, scenario, arrivals=runner.arrivals)
    assert report["true_downgraded_as_suspect"] == {"count": 2, "msg_ids": ["R-1", "R-2"]}
    assert report["unlabeled_msg_ids"] == ["R-3"]
    assert report["not_injected_msg_ids"] == ["R-4", "R-9"]
    # Bản theo trạng thái cuối có cùng khóa để so; số của nó tùy diễn biến sau tin, không khóa ở đây
    assert set(report["final_state"]["true_downgraded_as_suspect"]) == {"count", "msg_ids"}
