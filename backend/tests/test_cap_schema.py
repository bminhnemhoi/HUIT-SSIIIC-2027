"""F17 T007 (AC-F17-02, research R4): mọi bản CAP sinh từ kịch bản S1 hợp lệ với lược đồ CAP 1.2 chính thức của OASIS.

Lược đồ ``tests/data/cap/CAP-v1.2.xsd`` là bản chép nguyên của OASIS, kèm thông báo bản quyền ở ``NOTICE.txt`` cùng thư
mục (T011). Kiểm bằng ``xmlschema`` trong chế độ ``sandbox``: chỉ đọc tệp trong thư mục lược đồ, không tải gì từ mạng.

Các bản được kiểm là mọi dạng bản CAP hệ thống phát ra sau một lượt phát lại S1 chỉ bằng quy tắc:
- bản ``Alert`` đầu đợt và bản ``Update`` mang ``references`` của bản trước, đều qua lập nháp, chỉ huy duyệt, tải ra ngoài;
- bản dựng thẳng bằng ``build_cap`` với từng giá trị ``status`` mà hàm nhận;
- bản của kho trống (không có ``area``).
Ca đối chứng: lược đồ từ chối một bản thiếu ``sender`` và một bản có ``sent`` không mang múi giờ, để chắc phép kiểm thật
sự chạy.
"""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import xmlschema

from cuunan.config import LlmProvider, OperatingMode, Settings, get_settings
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.replay import ReplayRunner, list_scenarios, load_scenario
from cuunan.reports import CAP_NS
from cuunan.reports.cap import build_cap
from cuunan.service import CommandCenter
from tests.report_data import signed_cap

XSD = Path(__file__).parent / "data" / "cap" / "CAP-v1.2.xsd"
S1 = "S1-dong-dak-lak-2025-11"
Q = f"{{{CAP_NS}}}"
COMMANDER = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)

pytestmark = pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")


@pytest.fixture(scope="module")
def schema() -> xmlschema.XMLSchema:
    return xmlschema.XMLSchema(str(XSD), base_url=str(XSD.parent), allow="sandbox")


def _center(tmp: Path) -> CommandCenter:
    s = Settings(
        mode=OperatingMode.OFFLINE,
        llm_provider=LlmProvider.NONE,
        data_dir=get_settings().data_dir,
        state_dir=tmp / ".state",
        llm_cache_path=tmp / "cache" / "llm.json",
    )
    return CommandCenter(s, use_configured_client=False)


@pytest.fixture(scope="module")
def s1_center(tmp_path_factory: pytest.TempPathFactory) -> CommandCenter:
    center = _center(tmp_path_factory.mktemp("s1-cap"))
    ReplayRunner(center).run_sync(load_scenario(center.settings.data_dir, S1))
    return center


def _errors(schema: xmlschema.XMLSchema, xml: str) -> list[str]:
    return [str(e.reason) for e in schema.iter_errors(xml)]


def test_every_s1_cap_valid_against_oasis_xsd(schema, s1_center, tmp_path):
    first = signed_cap(s1_center, COMMANDER)
    second = signed_cap(s1_center, COMMANDER)
    incidents = list(s1_center.store.incidents.values())
    direct = [
        build_cap(
            incidents,
            sender="bdh-cuu-nan@xa.example.com",
            identifier=f"kiem-luoc-do-{status.lower()}",
            now=s1_center.now(),
            area_name="xã Hòa Đồng",
            status=status,
        )
        for status in ("Actual", "Exercise", "System", "Test", "Draft")
    ]
    empty = signed_cap(_center(tmp_path), COMMANDER)
    caps = {"Alert S1": first, "Update S1": second, "kho trống": empty} | {
        f"build_cap {xml[xml.index('<status>') + 8 : xml.index('</status>')]}": xml for xml in direct
    }
    assert {k: _errors(schema, xml) for k, xml in caps.items()} == {k: [] for k in caps}
    # Các bản S1 phải thật sự có vùng, để phép kiểm chạm tới polygon và circle.
    alert = ET.fromstring(first)
    assert alert.findtext(f"{Q}msgType") == "Alert"
    assert ET.fromstring(second).findtext(f"{Q}msgType") == "Update"
    assert len(alert.findall(f"{Q}info/{Q}area")) > 0
    assert ET.fromstring(empty).findall(f"{Q}info/{Q}area") == []


def test_schema_rejects_broken_cap(schema, s1_center):
    good = build_cap(
        list(s1_center.store.incidents.values()),
        sender="bdh-cuu-nan@xa.example.com",
        identifier="doi-chung",
        now=s1_center.now(),
        area_name="xã Hòa Đồng",
    )
    assert _errors(schema, good) == []
    no_sender = re.sub(r"\s*<sender>[^<]*</sender>", "", good, count=1)
    naive_sent = re.sub(r"(<sent>[^<]*?)[+-]\d\d:\d\d(</sent>)", r"\1\2", good, count=1)
    assert no_sender != good
    assert naive_sent != good
    assert _errors(schema, no_sender)
    assert _errors(schema, naive_sent)


def test_schema_copy_is_unmodified():
    """Thông báo OASIS cấm sửa lược đồ: tệp phải đúng từng byte với băm ghi trong NOTICE.txt (cũng giữ bởi .gitattributes)."""
    notice = (XSD.parent / "NOTICE.txt").read_text(encoding="utf-8")
    recorded = re.search(r"SHA-256: ([0-9a-f]{64})", notice)
    assert recorded is not None
    assert hashlib.sha256(XSD.read_bytes()).hexdigest() == recorded.group(1)
    assert "Copyright OASIS Open 2010 All Rights Reserved" in XSD.read_text(encoding="utf-8")
