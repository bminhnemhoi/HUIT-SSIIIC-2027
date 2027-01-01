"""Bộ số chung của sa bàn (F40 T020): màn hình tính lại con số ở trình duyệt, máy chủ là nguồn đúng, hai bên không được lệch.

``web/e2e/fixtures/sandbox.json`` do máy chủ sinh trên thung lũng nhân tạo. Kiểm thử này đòi tệp đó đúng bằng câu trả lời hiện
tại của máy chủ; ``web/test/sandbox.test.mjs`` đòi phép tính ở trình duyệt ra đúng các con số trong tệp. Đổi quy tắc tính thì sinh
lại tệp: ``SANDBOX_FIXTURE=ghi uv run pytest tests/test_sandbox_web_fixture.py``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.geo.coords import FloodLayer, FloodZone
from cuunan.geo.grid import cell_of
from tests.sandbox_helpers import CELL, NORTH, ROWS, STREAM, WEST, at, write_package
from tests.test_household_review import hh

FIXTURE = Path(__file__).resolve().parents[2] / "web" / "e2e" / "fixtures" / "sandbox.json"
SOUTH = NORTH - ROWS * CELL


def _homes():
    """Hai mươi tám hộ ở HAND 10–420 cm, một hộ ngoài khu vực."""
    homes = []
    for k in range(28):
        flags = ["nam_liet"] if k % 7 == 0 else ["nguoi_gia"] if k % 7 == 3 else []
        homes.append(
            hh(
                f"HO-{k + 1:03d}",
                at=at(10 + k * 15 // 2 * 2, 12.87 + (k % 9) * 0.006),
                thon=f"Thôn {k % 4 + 1}",
                single_storey=k % 2 == 0,
                vulnerable=flags,
                cannot_self_move=k % 7 == 0,
                location_resolution="thon" if k % 5 == 4 else "nha",
            )
        )
    return [*homes, hh("HO-XA", at=(13.3, 109.5))]


def _snapshot(center, actor, clock) -> dict:
    ring = [
        (WEST + (STREAM + d) * CELL, y) for d, y in ((-60, SOUTH), (61, SOUTH), (61, NORTH), (-60, NORTH))
    ]
    center.flood = FloodLayer([FloodZone("Z", "synthetic", None, (((*ring, ring[0]),),))], "lop-thu:1")
    center.silence._cells = {cell_of(*at(cm)): 60 for cm in range(0, 430, 40)}
    center.households.load(_homes())
    for hid in ("HO-002", "HO-011", "HO-016", "HO-021"):
        center.households.record_status(
            hid, HouseholdState.DA_SO_TAN, StatusSource.CAN_BO, actor.actor_id, clock()
        )
    sb = center.sandbox
    return {
        "meta": sb.meta(actor),
        "households": sb.households(actor),
        "curves": sb.curves(actor),
        "stages": {str(d): sb.stage(d, actor).model_dump(mode="json") for d in range(-100, 301, 50)},
        # Bỏ mã băm của bản xem trước: máy chủ giả tự đặt, và chuỗi 64 ký tự làm bước quét bí mật báo nhầm
        "previews": {
            str(d): sb.preview(d, actor).model_dump(mode="json", exclude={"preview_token"})
            for d in range(-100, 301, 10)
        },
    }


def test_web_fixture_is_what_the_server_answers(settings, center, commander, clock, tmp_path):
    settings.sandbox_dir = write_package(tmp_path / "sa-ban")
    got = _snapshot(center, commander, clock)
    text = json.dumps(got, ensure_ascii=False, indent=1) + "\n"
    if os.environ.get("SANDBOX_FIXTURE") == "ghi":
        FIXTURE.write_text(text, encoding="utf-8", newline="\n")
    assert json.loads(FIXTURE.read_text(encoding="utf-8")) == json.loads(text)
