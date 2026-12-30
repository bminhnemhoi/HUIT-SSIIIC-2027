"""F17 T022 (US4, research R6): báo cáo nhanh dựng theo tệp mô tả mẫu (mục, thứ tự, câu chữ cố định, khóa số).

Mẫu của đội là tệp mặc định, đúng tám mục đang có. Đổi mẫu (khi xin được mẫu thật, T023) chỉ là đổi tệp: thứ tự mục và
câu chữ trong văn đi theo tệp, mục không có dữ liệu ghi "chưa có", và tệp trỏ tới khóa số không có thì bị từ chối ngay
lúc nạp chứ không in ra một câu sai.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from cuunan.reports import sitrep_numbers, sitrep_text
from tests.conftest import T0
from tests.report_data import twelve_p1_store


def _numbered(text: str) -> list[str]:
    return [line for line in text.splitlines() if re.match(r"^\d+\. ", line)]


def _write(tmp_path, data: dict):
    path = tmp_path / "sitrep_template.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def test_sections_follow_template():
    from cuunan.reports.template import default_template

    tpl = default_template()
    assert tpl.template_id == "mau-doi-8-muc"
    assert len(tpl.sections) == 8
    incs, teams = twelve_p1_store()
    text = sitrep_text(sitrep_numbers(incs, teams, T0), area="Đắk Lắk", template=tpl)
    lines = _numbered(text)
    assert len(lines) == len(tpl.sections)
    for k, (line, section) in enumerate(zip(lines, tpl.sections, strict=True), start=1):
        fixed = section.text.split("{", 1)[0]  # phần câu chữ cố định trước chỗ điền đầu tiên
        assert line.startswith(f"{k}. {fixed}"), (line, section.id)
    assert text.splitlines()[0] == tpl.title.format(area="Đắk Lắk")
    assert tpl.footer in text


def test_default_template_keeps_the_team_wording():
    """Mẫu mặc định cho đúng văn đã khóa ở GĐ0 (T001, T005): đổi sang đọc tệp không làm đổi một chữ."""
    from cuunan.reports.template import default_template

    incs, teams = twelve_p1_store()
    n = sitrep_numbers(incs, teams, T0)
    text = sitrep_text(n, area="Đắk Lắk", template=default_template())
    assert "3. P1 chưa có đội: 3 (chờ lâu nhất 70 phút), trong đó đã đề nghị cấp trên hỗ trợ: 0;" in text
    assert "7. Lực lượng: 4/6 đội đang làm nhiệm vụ." in text
    assert sitrep_text(n, area="Đắk Lắk") == text  # không truyền mẫu thì dùng mẫu mặc định


def test_custom_template_order_and_empty_lists(tmp_path):
    from cuunan.reports.template import load_template

    path = _write(
        tmp_path,
        {
            "template_id": "mau-thu",
            "title": "BÁO CÁO NHANH — {area}",
            "sections": [
                {"id": "luc_luong", "text": "Đội đang làm nhiệm vụ: {teams_busy}/{teams_total}."},
                {"id": "theo_xa", "text": "Địa bàn có sự vụ: {list:by_commune}."},
                {"id": "p1", "text": "P1 đang mở: {by_priority.P1}."},
            ],
            "footer": "Bản nháp, chờ chỉ huy duyệt.",
        },
    )
    tpl = load_template(path)
    lines = _numbered(sitrep_text(sitrep_numbers([], [], T0), area="Xã A", template=tpl))
    assert lines == ["1. Đội đang làm nhiệm vụ: 0/0.", "2. Địa bàn có sự vụ: chưa có.", "3. P1 đang mở: 0."]


def test_circular_59_template_keeps_the_five_required_parts():
    """Research R6: tệp mẫu theo điểm b khoản 2 Điều 8 Thông tư 59/2026/TT-BNNMT. Năm nội dung đúng thứ tự văn bản, và phần hệ
    thống không có số (thiệt hại, sơ tán, hàng cứu trợ) phải ghi "chưa có", không được im lặng hay ghi 0 như thể đã đếm."""
    from cuunan.reports.template import load_template

    tpl = load_template(Path(__file__).resolve().parents[2] / "data" / "reference" / "sitrep_template.json")
    incs, teams = twelve_p1_store()
    lines = _numbered(sitrep_text(sitrep_numbers(incs, teams, T0), area="Xã A", template=tpl))
    required = [
        "Diễn biến, phạm vi ảnh hưởng của thiên tai",
        "Số liệu thiệt hại",
        "Công tác ứng phó, sơ tán, cứu hộ, cứu nạn, khắc phục hậu quả",
        "Nhu cầu cứu trợ, hỗ trợ",
        "Thông tin khác phục vụ chỉ đạo, điều hành",
    ]
    assert [line.split(". ", 1)[1].split(":", 1)[0] for line in lines] == required
    assert "Số liệu thiệt hại: chưa có." in lines[1]
    assert not re.search(r"\d", lines[1].split(". ", 1)[1]), "Hệ thống không đếm thiệt hại"
    for line, said in (
        (2, "Sơ tán, khắc phục hậu quả: chưa có"),
        (2, "4/6 đội"),
        (3, "chưa xác minh"),
        (3, "Hàng cứu trợ: chưa có"),
    ):
        assert said in lines[line]


@pytest.mark.parametrize(
    "placeholder",
    ["{khong_co}", "{by_priority}", "{list:p1_unassigned}", "{list:khong_co}", "{at.P1}"],
)
def test_template_with_unknown_key_is_refused(tmp_path, placeholder):
    from cuunan.reports.template import TemplateError, load_template

    path = _write(
        tmp_path,
        {
            "template_id": "x",
            "title": "T",
            "sections": [{"id": "a", "text": f"Số: {placeholder}."}],
            "footer": "F",
        },
    )
    with pytest.raises(TemplateError):
        load_template(path)


def test_settings_point_to_a_template(settings, tmp_path, operator):
    """Khóa cấu hình ``sitrep_template`` (data-model mục 6): bản nháp dùng mẫu đó và ghi mã mẫu vào ``template_id``."""
    from cuunan.service import CommandCenter

    path = _write(
        tmp_path,
        {
            "template_id": "mau-xa-thu",
            "title": "BC — {area}",
            "sections": [{"id": "a", "text": "Tin: {reports_total}."}],
            "footer": "F",
        },
    )
    center = CommandCenter(settings.model_copy(update={"sitrep_template": path}), use_configured_client=False)
    report = center.create_report(operator)
    assert report.template_id == "mau-xa-thu"
    assert "1. Tin: 0." in report.text_vi
