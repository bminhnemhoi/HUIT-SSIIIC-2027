"""Kiểm thử đơn vị thuần cho F09 US7 (T034, T036): hai cách làm cơ sở gộp trùng và tỉ lệ giảm hàng đợi."""

from __future__ import annotations

from cuunan.replay.evaluate import Judged, dedup_baselines, queue_reduction_ratio


def test_queue_reduction_ratio_values_and_empty():
    assert queue_reduction_ratio(10, 5) == 2.0
    assert queue_reduction_ratio(77, 59) == 1.305
    assert queue_reduction_ratio(0, 0) is None


def test_dedup_baselines_no_merge_and_phone_only():
    # I1 gồm M1 (số A) và M2 (số B — báo hộ khác số); I2 gồm M3 (cùng số A — tình nguyện viên báo hộ khác) và M4 (không số)
    items = [
        Judged(msg_id="M1", gold={"incident_id": "I1"}, incident_id="sys-1"),
        Judged(msg_id="M2", gold={"incident_id": "I1"}, incident_id="sys-1"),
        Judged(msg_id="M3", gold={"incident_id": "I2"}, incident_id="sys-2"),
        Judged(msg_id="M4", gold={"incident_id": "I2"}, incident_id="sys-2"),
    ]
    contacts = {"M1": "ref-A", "M2": "ref-B", "M3": "ref-A", "M4": None}

    out = dedup_baselines(items, contacts)
    assert set(out) == {"no_merge", "phone_only"}

    no_merge = out["no_merge"]
    assert no_merge["label_vi"] == "không gộp"
    assert no_merge["incidents"] == 4
    assert no_merge["queue_reduction_ratio"] == 1.0
    assert no_merge["pairwise"] == {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    phone_only = out["phone_only"]
    assert phone_only["label_vi"] == "chỉ gộp khi trùng số"
    # M1+M3 gộp chung thành 1 sự vụ, M2 riêng, M4 riêng → 3 sự vụ
    assert phone_only["incidents"] == 3
    assert phone_only["queue_reduction_ratio"] == round(4 / 3, 3)
    # Cặp gộp dự đoán: (M1, M3) sai (FP=1); cặp vàng (M1, M2) và (M3, M4) đều bị sót (FN=2), TP=0
    assert phone_only["pairwise"] == {"precision": 0.0, "recall": 0.0, "f1": 0.0}


def test_dedup_baselines_phone_only_catches_same_phone_same_household():
    items = [
        Judged(msg_id="M1", gold={"incident_id": "I1"}, incident_id="sys-1"),
        Judged(msg_id="M2", gold={"incident_id": "I1"}, incident_id="sys-1"),
        Judged(msg_id="M3", gold={"incident_id": "I2"}, incident_id="sys-2"),
    ]
    contacts = {"M1": "ref-A", "M2": "ref-A", "M3": ""}

    out = dedup_baselines(items, contacts)
    assert out["phone_only"]["incidents"] == 2
    assert out["phone_only"]["queue_reduction_ratio"] == 1.5
    assert out["phone_only"]["pairwise"] == {"precision": 1.0, "recall": 1.0, "f1": 1.0}


def test_dedup_baselines_empty_input():
    out = dedup_baselines([], {})
    assert out["no_merge"]["incidents"] == 0
    assert out["no_merge"]["queue_reduction_ratio"] is None
    assert out["phone_only"]["incidents"] == 0
    assert out["phone_only"]["queue_reduction_ratio"] is None
