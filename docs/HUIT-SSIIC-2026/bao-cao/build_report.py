#!/usr/bin/env python3
"""Dựng báo cáo Vòng Loại HUIT SSIIC 2026 (đội DT38) trên biểu mẫu Word của Ban Tổ chức.

Đầu vào (cùng thư mục với tệp này):
    mau/bieu-mau-btc.docx        bản sao biểu mẫu BTC (giữ khổ giấy, lề, kiểu chữ, bìa chính và bìa phụ)
    src/00-loi-cam-on.md ... src/07-tai-lieu-tham-khao.md   nội dung từng phần
    plan/abbreviations.md        bảng ký hiệu và chữ viết tắt
    hinh/*.png                   hình vẽ và ảnh màn hình

Cách chạy:
    python build_report.py                                  # token {{...}} để nguyên trên bìa và trong bài
    python build_report.py --config bia.local.json --out BaoCao_VongLoai_DT38_nop.docx
    python build_report.py --word --pdf BaoCao_VongLoai_DT38.pdf   # Windows có Word: cập nhật mục lục, xuất PDF

Chỉ cần Python 3.11+ và python-docx (kèm lxml). Tùy chọn --word cần Microsoft Word và pywin32.
Không cài thêm phụ thuộc nào vào dự án.
"""

from __future__ import annotations

import argparse
import copy
import io
import json
import re
import shutil
import sys
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import docx
from docx.image.image import Image as DocxImage
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
PLAN = HERE / "plan"
TEMPLATE_DEFAULT = HERE / "mau" / "bieu-mau-btc.docx"
OUT_DEFAULT = HERE / "BaoCao_VongLoai_DT38.docx"

# ---------------------------------------------------------------------------------------------------------------
# Cấu hình bìa và token. Giá trị mặc định giữ nguyên token để nhóm thấy chỗ còn phải điền.
# Ghi đè bằng --config <tệp.json>, ví dụ {"TEN_SAN_PHAM": "...", "TEN_DE_TAI": "...", "GVHD": "...",
# "SV1": "Mã sinh viên – Họ tên – Lớp", ..., "SV5": "", "LINK_REPO": "https://...", "MA_COMMIT": "abc1234"}.
# Một dòng SV để chuỗi rỗng thì bị bỏ khỏi bìa. LINK_REPO, MA_COMMIT là đường dẫn kho mã nộp BTC và mã commit
# của bản trình diễn, dùng ở mục 4.2.
# ---------------------------------------------------------------------------------------------------------------
TOKENS = ["TEN_SAN_PHAM", "TEN_DE_TAI", "GVHD", "SV1", "SV2", "SV3", "SV4", "SV5", "LINK_REPO", "MA_COMMIT"]


def tok(key: str) -> str:
    return "{{" + key + "}}"


CONFIG = {k: tok(k) for k in TOKENS}
CONFIG.update(
    {
        "MA_DE_TAI": "DT38",
        "NOI_THOI_GIAN": "TP. HỒ CHÍ MINH, tháng 12 năm 2026",
        # Dấu † trong danh mục tài liệu là ghi chú nội bộ (tiêu đề dựng lại, cần mở nguồn sửa cho đúng chữ);
        # mặc định không in ra báo cáo. Đặt true để in kèm.
        "GIU_DAU_DAGGER": False,
    }
)

SOURCES = [
    "01-mo-dau.md",
    "02-chuong-1.md",
    "03-chuong-2.md",
    "04-chuong-3.md",
    "05-chuong-4.md",
    "06-ket-luan.md",
    "07-tai-lieu-tham-khao.md",
]
ACK_FILE = "00-loi-cam-on.md"

# Ký hiệu, chữ viết tắt có trong bài nhưng chưa có trong plan/abbreviations.md; người dựng chèn đúng thứ tự chữ cái.
EXTRA_ABBR = [
    ("BSD", "Berkeley Software Distribution License", "Giấy phép BSD (bản 2 điều khoản và 3 điều khoản)"),
    ("JSONL", "JSON Lines", "Định dạng tệp mỗi dòng một bản ghi JSON"),
    ("M1–M6", "Objectives M1–M6", "Mã sáu mục tiêu cụ thể của đề tài (ký hiệu)"),
    ("MIT", "MIT License", "Giấy phép MIT"),
    ("PEP", "Python Enhancement Proposal", "Đề xuất cải tiến Python"),
    ("SSPL", "Server Side Public License", "Giấy phép công cộng phía máy chủ"),
]


def compact_png(path: Path) -> str | io.BytesIO:
    """Bản nhúng của một hình: PNG bảng 256 màu, không hòa sắc, giữ nguyên số điểm ảnh và dpi.

    Sơ đồ và ảnh chụp giao diện có ít màu nên nhìn không khác bản gốc, nhưng tệp Word nhỏ đi khoảng ba lần
    (dưới ngưỡng 2 MB của móc pre-commit). Tệp trong hinh/ giữ nguyên. Thiếu Pillow thì nhúng bản gốc.
    """
    try:
        from PIL import Image
    except ImportError:
        return str(path)
    with Image.open(path) as im:
        dpi = im.info.get("dpi")
        pal = im.convert("RGB").quantize(
            colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
        )
    buf = io.BytesIO()
    pal.save(buf, format="PNG", optimize=True, **({"dpi": dpi} if dpi else {}))
    if buf.tell() >= path.stat().st_size:
        return str(path)
    buf.seek(0)
    return buf


# ----- Kích thước (twip: 1 cm = 567 twip; nửa điểm: 13 pt = 26) ---------------------------------------------
TEXT_WIDTH = 11907 - 1985 - 1418  # A4 trừ lề trái 3,5 cm và lề phải 2,5 cm = 8504 twip (15 cm)
MAX_FIG_W_CM = 15.0  # không vượt bề rộng vùng chữ
MAX_FIG_H_CM = 19.0
MAX_SHOT_H_CM = 13.0
BODY_SZ = 26
TABLE_SZ = 24
CODE_SZ_BODY = 23
CODE_SZ_TABLE = 21
LINE_13 = 312  # giãn dòng 1,3
FIRST_LINE = 567  # thụt đầu dòng 1 cm

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


# ===============================================================================================================
# Tiện ích XML
# ===============================================================================================================
def el(tag: str, attrs: dict | None = None, children=()) -> OxmlElement:
    e = OxmlElement(tag if ":" in tag else "w:" + tag)
    for k, v in (attrs or {}).items():
        e.set(qn(k if ":" in k else "w:" + k), str(v))
    for c in children:
        e.append(c)
    return e


def make_run(
    text: str, *, bold=False, italic=False, code=False, size=None, color=None, style=None
) -> OxmlElement:
    r = el("r")
    rpr = el("rPr")
    if style:
        rpr.append(el("rStyle", {"val": style}))
    if code:
        rpr.append(el("rFonts", {"ascii": "Consolas", "hAnsi": "Consolas", "cs": "Consolas"}))
    if bold:
        rpr.append(el("b"))
        rpr.append(el("bCs"))
    if italic:
        rpr.append(el("i"))
        rpr.append(el("iCs"))
    if code:
        rpr.append(el("noProof"))
    if color:
        rpr.append(el("color", {"val": color}))
    if size:
        rpr.append(el("sz", {"val": size}))
        rpr.append(el("szCs", {"val": size}))
    if len(rpr):
        r.append(rpr)
    parts = text.split("\t")
    for i, part in enumerate(parts):
        if i:
            r.append(el("tab"))
        if part:
            t = el("t")
            t.text = part
            t.set(XML_SPACE, "preserve")
            r.append(t)
    return r


def make_ppr(
    style=None,
    *,
    keep_next=False,
    keep_lines=False,
    page_break=False,
    num=None,
    tabs=None,
    spacing=None,
    ind=None,
    jc=None,
) -> OxmlElement:
    """Tạo w:pPr đúng thứ tự phần tử theo lược đồ OOXML."""
    ppr = el("pPr")
    if style:
        ppr.append(el("pStyle", {"val": style}))
    if keep_next:
        ppr.append(el("keepNext"))
    if keep_lines:
        ppr.append(el("keepLines"))
    if page_break:
        ppr.append(el("pageBreakBefore"))
    if num:
        ppr.append(el("numPr", children=[el("ilvl", {"val": 0}), el("numId", {"val": num})]))
    if tabs:
        ppr.append(el("tabs", children=[el("tab", t) for t in tabs]))
    if spacing:
        ppr.append(el("spacing", spacing))
    if ind:
        ppr.append(el("ind", ind))
    if jc:
        ppr.append(el("jc", {"val": jc}))
    return ppr


def make_para(style, runs=(), **kw) -> OxmlElement:
    p = el("p")
    p.append(make_ppr(style, **kw))
    for r in runs:
        p.append(r)
    return p


def field_runs(instr: str, cached: str, *, dirty=False, **run_kw) -> list:
    begin = el("fldChar", {"fldCharType": "begin"})
    if dirty:
        begin.set(qn("w:dirty"), "true")
    r1 = el("r", children=[begin])
    it = el("instrText")
    it.text = f" {instr} "
    it.set(XML_SPACE, "preserve")
    r2 = el("r", children=[it])
    r3 = el("r", children=[el("fldChar", {"fldCharType": "separate"})])
    r4 = make_run(cached, **run_kw)
    r5 = el("r", children=[el("fldChar", {"fldCharType": "end"})])
    return [r1, r2, r3, r4, r5]


INLINE_RE = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*)")
ZWSP = "​"  # chỗ ngắt dòng vô hình
CODE_BREAK_MIN = 16  # mã dài từ chừng này ký tự thì cho ngắt sau "_", "/", "."


def code_breaks(code: str) -> str:
    """Cho Word ngắt dòng trong tên mã dài, tránh dòng canh đều bị giãn khoảng trắng."""
    if len(code) < CODE_BREAK_MIN:
        return code
    return re.sub(r"([_/.])(?=.)", lambda m: m.group(1) + ZWSP, code)


def smart_quotes(text: str) -> str:
    """Đổi ngoặc kép thẳng thành ngoặc kép cong như phần tài liệu tham khảo."""
    out = []
    for i, ch in enumerate(text):
        if ch == '"':
            prev = text[i - 1] if i else " "
            out.append("“" if (prev.isspace() or prev in "([{–—/") else "”")
        else:
            out.append(ch)
    return "".join(out)


def inline_runs(text: str, *, code_size=CODE_SZ_BODY, breaks=True, **base) -> list:
    """Markdown nội dòng dùng trong nguồn: **đậm** và `mã`. breaks=False: không chèn chỗ ngắt vô hình vào mã
    (dùng cho tiêu đề, chú thích để mục lục và danh mục hình, bảng giữ đúng chữ)."""
    runs = []
    for part in INLINE_RE.split(text):
        if not part:
            continue
        if len(part) >= 2 and part.startswith("`") and part.endswith("`"):
            kw = {k: v for k, v in base.items() if k != "size"}
            code = code_breaks(part[1:-1]) if breaks else part[1:-1]
            runs.append(make_run(code, code=True, size=code_size, **kw))
        elif len(part) >= 4 and part.startswith("**") and part.endswith("**"):
            runs.extend(inline_runs(part[2:-2], code_size=code_size, breaks=breaks, **{**base, "bold": True}))
        else:
            runs.append(make_run(smart_quotes(part), **base))
    return runs


def strip_md(text: str) -> str:
    return INLINE_RE.sub(lambda m: m.group(0).strip("`*"), text)


def text_width(text: str, size_hp: int = TABLE_SZ, *, bold=False, code=False) -> float:
    """Ước lượng bề rộng (twip) của một dòng chữ Times New Roman hoặc Consolas."""
    em = size_hp / 2 * 20
    total = 0.0
    for ch in text:
        if code:
            f = 0.55
        elif ch.isspace():
            f = 0.25
        elif ch.isdigit():
            f = 0.5
        elif ch in "mwMW":
            f = 0.8
        elif ch.isupper():
            f = 0.70
        elif ch in "ijlt.,;:!|'’()[]":
            f = 0.30
        elif ch.isalpha():
            f = 0.48
        else:
            f = 0.45
        total += f
    return total * em * (1.07 if bold else 1.0)


def wrap_lines(text: str, width: float, size_hp: int, *, bold=False, scale=1.0) -> int:
    """Số dòng ước lượng khi ngắt từ theo bề rộng `width` (twip); `scale` hiệu chỉnh bề rộng chữ ước lượng."""
    lines, cur = 1, 0.0
    space = text_width(" ", size_hp, bold=bold) * scale
    for word in text.split():
        w = text_width(word, size_hp, bold=bold) * scale
        if cur and cur + space + w > width:
            lines, cur = lines + 1, w
        else:
            cur += (space if cur else 0.0) + w
    return lines


# Bìa: biểu mẫu vừa khít một trang với tên đề tài một dòng (20 pt) và năm dòng sinh viên một dòng (14 pt, giãn 1,3).
GV_TEXT_LEFT = 2268  # vị trí chữ của dòng giảng viên hướng dẫn (tab trái 4 cm của biểu mẫu)
SV_TEXT_LEFT = 3119  # vị trí chữ của dòng sinh viên (tab trái 5,5 cm của biểu mẫu)
SV_HANG = 397  # số thứ tự treo bên trái vị trí chữ, dòng ngắt thẳng hàng với chữ
SPACER_PT = 24.0  # một đoạn trống của biểu mẫu: 13 pt x 1,15 x 1,08 + 8 pt sau đoạn
COVER_SCALE = 0.94  # text_width ước lượng rộng hơn Word khoảng 4–10% với Times New Roman (đo trên bìa)


def cover_plan(title: str, students: list[str], gvhd: str = "") -> dict:
    """Chọn cỡ chữ, giãn dòng và số đoạn trống bỏ đi để bìa nằm gọn trong một trang."""

    def title_h(sz):
        return wrap_lines(title, TEXT_WIDTH, sz, bold=True, scale=COVER_SCALE) * sz / 2 * 1.15 * 1.08

    def sv_h(sz, line):
        n = sum(wrap_lines(s, TEXT_WIDTH - SV_TEXT_LEFT, sz, scale=COVER_SCALE) for s in students)
        return n * sz / 2 * 1.15 * line / 240

    gv_extra = (wrap_lines(gvhd, TEXT_WIDTH - GV_TEXT_LEFT, 28, scale=COVER_SCALE) - 1) * 14 * 1.15 * 1.08
    budget = 1 * 20 * 1.15 * 1.08 + 5 * 14 * 1.15 * 1.3 - gv_extra
    plan: dict = {"title_sz": 40, "sv_sz": 28, "sv_line": 312, "drop": []}

    def over() -> float:
        return (
            title_h(plan["title_sz"])
            + sv_h(plan["sv_sz"], plan["sv_line"])
            - budget
            - SPACER_PT * len(plan["drop"])
        )

    steps = [
        ("sv_sz", 26),
        ("drop", "truoc_gvhd"),
        ("sv_line", 264),
        ("drop", "truoc_de_tai"),
        ("title_sz", 36),
        ("title_sz", 32),
        ("drop", "truoc_ngay"),
    ]
    for key, val in steps:
        if over() <= 0:
            break
        if key == "drop":
            plan["drop"].append(val)
        else:
            plan[key] = val
    plan["fits"] = over() <= 0
    return plan


def cell_extent(cell: str, *, bold=False) -> tuple[float, float]:
    """(bề rộng từ dài nhất, bề rộng cả ô trên một dòng) của một ô bảng, tính cả phần mã."""
    longest, full = 0.0, 0.0
    for part in INLINE_RE.split(cell):
        if not part:
            continue
        code = part.startswith("`") and part.endswith("`") and len(part) >= 2
        is_bold = bold or (part.startswith("**") and part.endswith("**"))
        raw = part.strip("`*") if (code or (is_bold and not bold)) else part
        size = CODE_SZ_TABLE if code else TABLE_SZ
        full += text_width(raw, size, bold=is_bold, code=code)
        pieces = re.split(ZWSP if code else r"\s+|(?<=-)", code_breaks(raw) if code else raw)
        for w_ in pieces:
            if w_:
                longest = max(longest, text_width(w_, size, bold=is_bold, code=code))
    return longest, full


# ===============================================================================================================
# Kiểu (styles.xml): thêm các kiểu tiêu đề, nội dung, chú thích, mục lục, bảng theo dáng của biểu mẫu
# ===============================================================================================================
RFONTS_TNR = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" w:cs="Times New Roman"/>'
LANG_VI = '<w:lang w:val="vi-VN" w:eastAsia="en-US" w:bidi="ar-SA"/>'
DOT_TAB = f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{TEXT_WIDTH}"/></w:tabs>'


def _style(
    sid, name, ppr, rpr, *, kind="paragraph", based="Normal", nxt=None, ui=None, custom=False, extra=""
):
    attrs = f'w:type="{kind}" w:styleId="{sid}"' + (' w:customStyle="1"' if custom else "")
    parts = [f'<w:name w:val="{name}"/>']
    if based:
        parts.append(f'<w:basedOn w:val="{based}"/>')
    if nxt:
        parts.append(f'<w:next w:val="{nxt}"/>')
    if ui is not None:
        parts.append(f'<w:uiPriority w:val="{ui}"/>')
    parts.append(extra or "<w:qFormat/>")
    parts.append(f"<w:pPr>{ppr}</w:pPr>" if ppr else "")
    parts.append(f"<w:rPr>{rpr}</w:rPr>" if rpr else "")
    return f'<w:style xmlns:w="{W_NS}" {attrs}>{"".join(parts)}</w:style>'


STYLES = [
    # Tiêu đề cấp 1: như các tiêu đề LỜI CẢM ƠN, MỤC LỤC, MỞ ĐẦU, CHƯƠNG n trong biểu mẫu (đậm 18, giữa, sang trang)
    _style(
        "Heading1",
        "heading 1",
        "<w:keepNext/><w:keepLines/><w:pageBreakBefore/><w:widowControl/>"
        f'<w:spacing w:before="120" w:after="240" w:line="{LINE_13}" w:lineRule="auto"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/>',
        f'{RFONTS_TNR}<w:b/><w:bCs/><w:caps/><w:sz w:val="36"/><w:szCs w:val="36"/>{LANG_VI}',
        nxt="NoiDungBaoCao",
        ui=9,
    ),
    # Tiêu đề cấp 2: như "1. GIỚI THIỆU" của biểu mẫu (đậm 14, chữ in hoa)
    _style(
        "Heading2",
        "heading 2",
        "<w:keepNext/><w:keepLines/><w:widowControl/>"
        f'<w:spacing w:before="240" w:after="120" w:line="{LINE_13}" w:lineRule="auto"/><w:jc w:val="left"/><w:outlineLvl w:val="1"/>',
        f'{RFONTS_TNR}<w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/>{LANG_VI}',
        nxt="NoiDungBaoCao",
        ui=9,
    ),
    # Tiêu đề cấp 3: như "1.2.1. Hiện trạng tổ chức" (đậm 13)
    _style(
        "Heading3",
        "heading 3",
        "<w:keepNext/><w:keepLines/><w:widowControl/>"
        f'<w:spacing w:before="180" w:after="120" w:line="{LINE_13}" w:lineRule="auto"/><w:jc w:val="left"/><w:outlineLvl w:val="2"/>',
        f'{RFONTS_TNR}<w:b/><w:bCs/><w:sz w:val="26"/><w:szCs w:val="26"/>{LANG_VI}',
        nxt="NoiDungBaoCao",
        ui=9,
    ),
    # Đoạn nội dung: TNR 13, giãn dòng 1,3, canh đều, thụt đầu dòng 1 cm, cách sau 6 pt
    _style(
        "NoiDungBaoCao",
        "Nội dung báo cáo",
        f'<w:widowControl/><w:spacing w:before="0" w:after="120" w:line="{LINE_13}" w:lineRule="auto"/>'
        f'<w:ind w:firstLine="{FIRST_LINE}"/><w:jc w:val="both"/>',
        f'{RFONTS_TNR}<w:sz w:val="{BODY_SZ}"/><w:szCs w:val="{BODY_SZ}"/>{LANG_VI}',
        custom=True,
        nxt="NoiDungBaoCao",
    ),
    _style(
        "CongThuc",
        "Công thức",
        '<w:keepLines/><w:widowControl/><w:spacing w:before="60" w:after="120" w:line="276" w:lineRule="auto"/>'
        '<w:ind w:firstLine="0"/><w:jc w:val="center"/>',
        "",
        based="NoiDungBaoCao",
        custom=True,
        nxt="NoiDungBaoCao",
    ),
    _style(
        "HinhAnh",
        "Hình ảnh",
        '<w:keepNext/><w:keepLines/><w:spacing w:before="120" w:after="60" w:line="240" w:lineRule="auto"/>'
        '<w:ind w:firstLine="0"/><w:jc w:val="center"/>',
        "",
        based="NoiDungBaoCao",
        custom=True,
        nxt="Caption",
    ),
    # Chú thích hình (dưới hình) và bảng (trên bảng); trường SEQ Hình / SEQ Bảng nằm trong đoạn này
    _style(
        "Caption",
        "caption",
        f'<w:keepLines/><w:widowControl/><w:spacing w:before="60" w:after="240" w:line="{LINE_13}" w:lineRule="auto"/>'
        '<w:ind w:firstLine="0"/><w:jc w:val="center"/>',
        f'{RFONTS_TNR}<w:i/><w:iCs/><w:sz w:val="{BODY_SZ}"/><w:szCs w:val="{BODY_SZ}"/>{LANG_VI}',
        nxt="NoiDungBaoCao",
        ui=35,
    ),
    # Chữ trong bảng: TNR 12
    _style(
        "NoiDungBang",
        "Nội dung bảng",
        '<w:widowControl/><w:spacing w:before="20" w:after="20" w:line="252" w:lineRule="auto"/>'
        '<w:ind w:firstLine="0"/><w:jc w:val="left"/>',
        f'{RFONTS_TNR}<w:sz w:val="{TABLE_SZ}"/><w:szCs w:val="{TABLE_SZ}"/>{LANG_VI}',
        custom=True,
    ),
    _style(
        "TaiLieuThamKhao",
        "Tài liệu tham khảo",
        f'<w:widowControl/><w:tabs><w:tab w:val="left" w:pos="567"/></w:tabs>'
        f'<w:spacing w:before="0" w:after="120" w:line="{LINE_13}" w:lineRule="auto"/>'
        '<w:ind w:left="567" w:hanging="567"/><w:jc w:val="left"/>',
        f'{RFONTS_TNR}<w:sz w:val="{BODY_SZ}"/><w:szCs w:val="{BODY_SZ}"/>{LANG_VI}',
        custom=True,
    ),
    # Mục lục và danh mục hình, bảng (đường dẫn chấm tới số trang như biểu mẫu)
    _style(
        "TOC1",
        "toc 1",
        f'{DOT_TAB}<w:spacing w:before="60" w:after="60" w:line="{LINE_13}" w:lineRule="auto"/><w:ind w:left="0" w:right="567"/>',
        f'{RFONTS_TNR}<w:sz w:val="{BODY_SZ}"/><w:szCs w:val="{BODY_SZ}"/>{LANG_VI}',
        nxt="NoiDungBaoCao",
        ui=39,
        extra="<w:unhideWhenUsed/>",
    ),
    _style(
        "TOC2",
        "toc 2",
        f'{DOT_TAB}<w:spacing w:before="0" w:after="60" w:line="{LINE_13}" w:lineRule="auto"/><w:ind w:left="284" w:right="567"/>',
        f'{RFONTS_TNR}<w:sz w:val="{BODY_SZ}"/><w:szCs w:val="{BODY_SZ}"/>{LANG_VI}',
        nxt="NoiDungBaoCao",
        ui=39,
        extra="<w:unhideWhenUsed/>",
    ),
    _style(
        "TOC3",
        "toc 3",
        f'{DOT_TAB}<w:spacing w:before="0" w:after="60" w:line="{LINE_13}" w:lineRule="auto"/><w:ind w:left="567" w:right="567"/>',
        f'{RFONTS_TNR}<w:i/><w:iCs/><w:sz w:val="{BODY_SZ}"/><w:szCs w:val="{BODY_SZ}"/>{LANG_VI}',
        nxt="NoiDungBaoCao",
        ui=39,
        extra="<w:unhideWhenUsed/>",
    ),
    _style(
        "TableofFigures",
        "table of figures",
        f'{DOT_TAB}<w:spacing w:before="0" w:after="60" w:line="{LINE_13}" w:lineRule="auto"/><w:ind w:left="1134" w:right="567" w:hanging="1134"/>',
        f'{RFONTS_TNR}<w:sz w:val="{BODY_SZ}"/><w:szCs w:val="{BODY_SZ}"/>{LANG_VI}',
        nxt="NoiDungBaoCao",
        ui=99,
        extra="<w:unhideWhenUsed/>",
    ),
    _style(
        "TOCHeading",
        "TOC Heading",
        "",
        "",
        based="Heading1",
        nxt="NoiDungBaoCao",
        ui=39,
        extra="<w:unhideWhenUsed/><w:qFormat/>",
    ),
]


def install_styles(document) -> None:
    styles = document.styles.element
    for xml in STYLES:
        new = parse_xml(xml)
        sid = new.get(qn("w:styleId"))
        for old in styles.findall(qn("w:style")):
            if old.get(qn("w:styleId")) == sid:
                styles.remove(old)
        styles.append(new)


# ===============================================================================================================
# Danh sách (numbering.xml)
# ===============================================================================================================
class Numbering:
    LEFT, HANG = 851, 284  # ký hiệu đầu dòng ở 1 cm (thẳng thụt đầu dòng), chữ ở 1,5 cm

    def __init__(self, document):
        self.root = document.part.numbering_part.element
        ids = [int(a.get(qn("w:abstractNumId"))) for a in self.root.findall(qn("w:abstractNum"))]
        self.next_abs = max([*ids, 0]) + 1
        nums = [int(n.get(qn("w:numId"))) for n in self.root.findall(qn("w:num"))]
        self.next_num = max([*nums, 0]) + 1
        self.bullet_abs = self._abstract("bullet", "–", "BC0D0001")
        self.decimal_abs = self._abstract("decimal", "%1.", "BC0D0002")
        self.bullet_num = self.new_num(self.bullet_abs)

    def _abstract(self, fmt, text, nsid):
        aid = self.next_abs
        self.next_abs += 1
        xml = (
            f'<w:abstractNum xmlns:w="{W_NS}" w:abstractNumId="{aid}"><w:nsid w:val="{nsid}"/>'
            '<w:multiLevelType w:val="singleLevel"/>'
            f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{text}"/>'
            f'<w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" w:pos="{self.LEFT}"/></w:tabs>'
            f'<w:ind w:left="{self.LEFT}" w:hanging="{self.HANG}"/></w:pPr>'
            '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:hint="default"/>'
            "</w:rPr></w:lvl></w:abstractNum>"
        )
        first_num = self.root.find(qn("w:num"))
        node = parse_xml(xml)
        if first_num is not None:
            first_num.addprevious(node)
        else:
            self.root.append(node)
        return aid

    def new_num(self, abs_id, start=None) -> int:
        nid = self.next_num
        self.next_num += 1
        override = (
            f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="{start}"/></w:lvlOverride>'
            if start is not None
            else ""
        )
        node = parse_xml(
            f'<w:num xmlns:w="{W_NS}" w:numId="{nid}"><w:abstractNumId w:val="{abs_id}"/>{override}</w:num>'
        )
        nums = self.root.findall(qn("w:num"))
        (nums[-1].addnext(node) if nums else self.root.append(node))
        return nid


# ===============================================================================================================
# Đọc markdown của người viết
# ===============================================================================================================
# Số chương trong chú thích: chữ số, hoặc MĐ (Mở đầu) và KL (Kết luận) cho phần không phải chương.
PART_PREFIX = {0: "MĐ", 5: "KL"}
PART_NUM = {v: k for k, v in PART_PREFIX.items()}
FIG_RE = re.compile(r"^!\[(Hình (\d+|MĐ|KL)\.(\d+): (.+))\]\(([^)]+)\)\s*$")
TCAP_RE = re.compile(r"^Bảng (\d+|MĐ|KL)\.(\d+): (.+)$")


def part_num(label: str) -> int:
    return PART_NUM[label] if label in PART_NUM else int(label)


HEAD_RE = re.compile(r"^(#{1,3}) (.+?)\s*$")
UL_RE = re.compile(r"^- (.*)$")
OL_RE = re.compile(r"^(\d+)\. (.*)$")
FORMULA_RE = re.compile(r"^[A-Z] = ")


def parse_markdown(text: str) -> list[tuple]:
    lines = text.replace("\r\n", "\n").split("\n")
    blocks: list[tuple] = []
    i, n = 0, len(lines)

    def special(s: str) -> bool:
        return bool(
            HEAD_RE.match(s)
            or s.startswith("![")
            or s.startswith("|")
            or TCAP_RE.match(s)
            or UL_RE.match(s)
            or OL_RE.match(s)
            or FORMULA_RE.match(s)
        )

    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if m := HEAD_RE.match(s):
            blocks.append(("h", len(m.group(1)), m.group(2)))
            i += 1
        elif m := FIG_RE.match(s):
            blocks.append(("fig", part_num(m.group(2)), int(m.group(3)), m.group(4), m.group(5)))
            i += 1
        elif s.startswith("!["):
            raise SystemExit(f"Dòng hình sai cú pháp: {s}")
        elif m := TCAP_RE.match(s):
            blocks.append(("tcap", part_num(m.group(1)), int(m.group(2)), m.group(3)))
            i += 1
        elif s.startswith("|"):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in row):
                    rows.append(row)
                i += 1
            blocks.append(("table", rows))
        elif UL_RE.match(s) or OL_RE.match(s):
            kind = "ul" if UL_RE.match(s) else "ol"
            items, start = [], None
            while i < n:
                s2 = lines[i].strip()
                if not s2:
                    # danh sách liền mạch nếu dòng khác trắng kế tiếp vẫn là mục cùng loại
                    j = i
                    while j < n and not lines[j].strip():
                        j += 1
                    nxt = lines[j].strip() if j < n else ""
                    same = (kind == "ul" and UL_RE.match(nxt)) or (
                        kind == "ol"
                        and OL_RE.match(nxt)
                        and int(OL_RE.match(nxt).group(1)) == start + len(items)
                    )
                    if same:
                        i = j
                        continue
                    break
                m2 = UL_RE.match(s2) if kind == "ul" else OL_RE.match(s2)
                if m2:
                    if kind == "ol":
                        start = start if start is not None else int(m2.group(1))
                        items.append(m2.group(2))
                    else:
                        items.append(m2.group(1))
                elif special(s2):
                    break
                else:  # dòng nối của mục trước
                    items[-1] += " " + s2
                i += 1
            blocks.append((kind, items, start))
        elif FORMULA_RE.match(s):
            blocks.append(("formula", s))
            i += 1
        else:
            buf = [s]
            i += 1
            while i < n and lines[i].strip() and not special(lines[i].strip()):
                buf.append(lines[i].strip())
                i += 1
            blocks.append(("p", " ".join(buf)))
    return blocks


def heading_text(level: int, raw: str) -> str:
    """Theo mẫu mục lục của biểu mẫu: '1.1. MỤC TIÊU HỆ THỐNG' (cấp 2 in hoa), '1.2.1. Hiện trạng tổ chức'."""
    raw = raw.strip()
    if level == 1:
        return raw.upper()
    m = re.match(r"^(\d+(?:\.\d+)*)\.?\s+(.+)$", raw)
    if not m:
        return raw.upper() if level == 2 else raw
    num, rest = m.group(1), m.group(2)
    rest = rest.upper() if level == 2 else rest
    return f"{num}. {rest}"


# ===============================================================================================================
# Bảng
# ===============================================================================================================
def column_widths(rows: list[list[str]], total=TEXT_WIDTH) -> list[int]:
    """Chia bề rộng cột theo cách bảng tự co giãn của trình duyệt: mỗi cột ít nhất bằng từ dài nhất,
    phần còn lại chia theo lượng chữ cần thêm để ô không phải xuống dòng."""
    ncol = len(rows[0])
    pad = 2 * 85 + 70  # lề ô trái, phải và một khoảng an toàn
    mins, maxs = [], []
    for k in range(ncol):
        ext = [cell_extent(r[k] if k < len(r) else "", bold=(i == 0)) for i, r in enumerate(rows)]
        mins.append(max(e[0] for e in ext) + pad)
        maxs.append(max(max(e[1] for e in ext) + pad, mins[-1]))
    if sum(maxs) <= total:
        widths = [m * total / sum(maxs) for m in maxs]
    elif sum(mins) >= total:
        widths = [m * total / sum(mins) for m in mins]
    else:
        spare = total - sum(mins)
        extra = [mx - mn for mn, mx in zip(mins, maxs, strict=True)]
        widths = [mn + spare * e / sum(extra) for mn, e in zip(mins, extra, strict=True)]
    widths = [int(w_) for w_ in widths]
    widths[-1] += total - sum(widths)
    return widths


def make_table(rows: list[list[str]], widths: list[int] | None = None) -> OxmlElement:
    ncol = len(rows[0])
    rows = [r + [""] * (ncol - len(r)) if len(r) < ncol else r[:ncol] for r in rows]
    widths = widths or column_widths(rows)
    body = rows[1:]
    center = [all(len(strip_md(r[k])) <= 8 for r in body) and bool(body) for k in range(ncol)]
    border = {"val": "single", "sz": 4, "space": 0, "color": "000000"}
    tbl = el("tbl")
    tbl.append(
        el(
            "tblPr",
            children=[
                el("tblStyle", {"val": "TableGrid"}),
                el("tblW", {"w": sum(widths), "type": "dxa"}),
                el("jc", {"val": "center"}),
                el(
                    "tblBorders",
                    children=[
                        el(b, border) for b in ("top", "left", "bottom", "right", "insideH", "insideV")
                    ],
                ),
                el("tblLayout", {"type": "fixed"}),
                el(
                    "tblCellMar",
                    children=[el("left", {"w": 85, "type": "dxa"}), el("right", {"w": 85, "type": "dxa"})],
                ),
                el(
                    "tblLook",
                    {
                        "val": "04A0",
                        "firstRow": 1,
                        "lastRow": 0,
                        "firstColumn": 0,
                        "lastColumn": 0,
                        "noHBand": 0,
                        "noVBand": 1,
                    },
                ),
            ],
        )
    )
    tbl.append(el("tblGrid", children=[el("gridCol", {"w": w_}) for w_ in widths]))
    for ri, row in enumerate(rows):
        header = ri == 0
        tr = el("tr")
        trpr = el("trPr", children=[el("cantSplit")])
        if header:
            trpr.append(el("tblHeader"))
        tr.append(trpr)
        for k, cell in enumerate(row):
            tcpr = el("tcPr", children=[el("tcW", {"w": widths[k], "type": "dxa"})])
            if header:
                tcpr.append(el("shd", {"val": "clear", "color": "auto", "fill": "E7E6E6"}))
            tcpr.append(el("vAlign", {"val": "center" if header else "top"}))
            tc = el("tc", children=[tcpr])
            jc = "center" if (header or center[k]) else "left"
            tc.append(
                make_para("NoiDungBang", inline_runs(cell, code_size=CODE_SZ_TABLE, bold=header), jc=jc)
            )
            tr.append(tc)
        tbl.append(tr)
    return tbl


# ===============================================================================================================
# Người dựng
# ===============================================================================================================
class Builder:
    def __init__(self, template: Path, cfg: dict):
        self.cfg = cfg
        if not template.exists():
            raise SystemExit(f"Không thấy biểu mẫu: {template}")
        with tempfile.TemporaryDirectory(prefix="baocao_") as td:
            tmp = Path(td) / "bieu-mau.docx"
            shutil.copyfile(
                template, tmp
            )  # làm việc trên bản sao; python-docx nạp hết vào bộ nhớ rồi đóng tệp
            self.doc = docx.Document(str(tmp))
        self.body = self.doc.element.body
        self.final_sect = self.body.find(qn("w:sectPr"))
        self.numbering = Numbering(self.doc)
        self.fig_count = 0
        self.tab_count = 0
        self.captions: list[tuple[str, int, int, str]] = []
        self.seq_first: set[tuple[str, int]] = set()
        self.after_table = False
        self.warnings: list[str] = []
        install_styles(self.doc)

    # ----- thay token -------------------------------------------------------------------------------------------
    def fill(self, text: str) -> str:
        for k in TOKENS:
            text = text.replace(tok(k), str(self.cfg.get(k, tok(k))))
        return text

    def emit(self, e):
        self.final_sect.addprevious(e)
        return e

    # ----- bìa chính, bìa phụ -------------------------------------------------------------------------------------
    def restructure_template(self):
        children = list(self.body)
        paras_with_sect = [
            c for c in children if c.tag == qn("w:p") and c.find(".//" + qn("w:sectPr")) is not None
        ]
        if len(paras_with_sect) < 2:
            raise SystemExit("Biểu mẫu không có đủ hai ngắt phần (bìa, phần đầu) như bản gốc của BTC.")
        cover_end, front_sect_p = paras_with_sect[0], paras_with_sect[1]
        self.front_sectpr = copy.deepcopy(front_sect_p.find(".//" + qn("w:sectPr")))

        def text_of(p):
            return "".join(t.text or "" for t in p.iter(qn("w:t")))

        start = children.index(cover_end) + 1
        loi = next(i for i in range(start, len(children)) if text_of(children[i]).strip() == "LỜI CẢM ƠN")
        cover = children[: children.index(cover_end) + 1]
        subcover = children[start:loi]
        # bỏ toàn bộ nội dung mẫu từ "LỜI CẢM ƠN" tới hết (giữ sectPr cuối của thân bài)
        for c in children[loi:]:
            if c is not self.final_sect:
                self.body.remove(c)
        self._fill_cover(cover)
        self._fill_cover(subcover)
        # ngắt phần sau bìa phụ: bìa phụ không đánh số trang, phần đầu đánh i, ii...
        sect_b = copy.deepcopy(self.front_sectpr)
        for tag in ("footerReference", "headerReference", "pgNumType"):
            for x in sect_b.findall(qn("w:" + tag)):
                sect_b.remove(x)
        p = make_para(None, jc="center")
        p.find(qn("w:pPr")).append(sect_b)
        self.emit(p)

    def _fill_cover(self, paras):
        cfg = self.cfg

        def text_of(p):
            return "".join(t.text or "" for t in p.iter(qn("w:t")))

        def set_runs(p, runs):
            for r in p.findall(qn("w:r")):
                p.remove(r)
            for r in runs:
                p.append(r)

        title = self.fill(cfg["TEN_DE_TAI"]).upper()
        students = [v for v in (self.fill(cfg[f"SV{i}"]) for i in range(1, 6)) if v.strip()]
        gv_text = "GIẢNG VIÊN HƯỚNG DẪN: " + self.fill(cfg["GVHD"])
        plan = cover_plan(title, students, gv_text)  # số thứ tự treo ngoài vùng chữ nên không tính
        if not plan["fits"] and not any("Bìa" in w_ for w_ in self.warnings):
            self.warnings.append(
                "Bìa có thể tràn sang trang thứ hai: rút gọn tên đề tài hoặc các dòng sinh viên."
            )

        topic = next(p for p in paras if "GHI TÊN ĐỀ TÀI" in text_of(p))
        de_tai = next(p for p in paras if text_of(p).strip() == "ĐỀ TÀI:")
        set_runs(topic, [make_run(title, bold=True, size=plan["title_sz"])])
        ma = copy.deepcopy(topic)
        set_runs(ma, [make_run("Mã đề tài: ", size=28), make_run(cfg["MA_DE_TAI"], bold=True, size=28)])
        topic.addnext(ma)

        gv = next(p for p in paras if "GIẢNG VIÊN HƯỚNG DẪN" in text_of(p))
        gv_ppr = gv.find(qn("w:pPr"))
        for t in gv_ppr.findall(qn("w:tabs")):
            gv_ppr.remove(t)
        gv_ppr.insert(0 if gv_ppr.find(qn("w:pStyle")) is None else 1, el("ind", {"left": GV_TEXT_LEFT}))
        set_runs(gv, [make_run(gv_text, size=28)])

        sv_lines = [p for p in paras if re.match(r"^\s*\d+\.\s*<", text_of(p))]
        proto = sv_lines[0]
        anchor = proto.getprevious()
        dots = [p for p in paras if text_of(p).strip() in ("...", "…")]
        for p in sv_lines + dots:
            p.getparent().remove(p)
        for i, v in enumerate(students, 1):
            line = copy.deepcopy(proto)
            ppr = line.find(qn("w:pPr"))
            rpr = ppr.find(qn("w:rPr"))
            if rpr is not None:  # bỏ chữ nghiêng xám của chỗ giữ chỗ
                for tag in ("i", "iCs", "color"):
                    for x in rpr.findall(qn("w:" + tag)):
                        rpr.remove(x)
            # số thứ tự treo, dòng ngắt thẳng hàng với chữ (biểu mẫu dùng tab nên dòng ngắt chạy về lề)
            tabs = ppr.find(qn("w:tabs"))
            for t in list(tabs):
                tabs.remove(t)
            tabs.append(el("tab", {"val": "left", "pos": SV_TEXT_LEFT}))
            ppr.find(qn("w:ind")).attrib.clear()
            ppr.find(qn("w:ind")).set(qn("w:left"), str(SV_TEXT_LEFT))
            ppr.find(qn("w:ind")).set(qn("w:hanging"), str(SV_HANG))
            ppr.find(qn("w:spacing")).set(qn("w:line"), str(plan["sv_line"]))
            set_runs(line, [make_run(f"{i}.\t{v}", size=plan["sv_sz"])])
            anchor.addnext(line)
            anchor = line

        date = next(p for p in paras if text_of(p).startswith("TP. HỒ CHÍ MINH"))
        set_runs(date, [make_run(cfg["NOI_THOI_GIAN"], size=28)])

        def blank(p):
            return (
                p is not None
                and p.tag == qn("w:p")
                and not text_of(p).strip()
                and p.find(".//" + qn("w:drawing")) is None
                and p.find(".//" + qn("w:sectPr")) is None
            )

        # biểu mẫu để ba đoạn trống trước dòng địa danh, thời gian; giữ một
        prev = date.getprevious()
        blanks = []
        while blank(prev):
            blanks.append(prev)
            prev = prev.getprevious()
        for b in blanks[1:]:
            b.getparent().remove(b)
        # bỏ thêm đoạn trống khi tên đề tài hoặc dòng sinh viên dài (xem cover_plan)
        spacer = {
            "truoc_gvhd": gv.getprevious(),
            "truoc_de_tai": de_tai.getprevious(),
            "truoc_ngay": date.getprevious(),
        }
        for name in plan["drop"]:
            if blank(spacer[name]):
                spacer[name].getparent().remove(spacer[name])

    # ----- các khối nội dung --------------------------------------------------------------------------------------
    def heading(self, level: int, raw: str):
        text = heading_text(level, self.fill(raw))
        if not strip_md(text).strip():
            raise SystemExit(f"Tiêu đề rỗng: {raw!r}")
        self.emit(make_para(f"Heading{level}", inline_runs(text, breaks=False)))
        self.after_table = False

    def paragraph(self, text: str, **kw):
        style = kw.pop("style", "NoiDungBaoCao")
        run_kw = kw.pop("run_kw", {})
        if self.after_table and "spacing" not in kw:
            kw["spacing"] = {"before": 120}
        self.emit(make_para(style, inline_runs(self.fill(text), **run_kw), **kw))
        self.after_table = False

    def listing(self, kind: str, items: list[str], start):
        num = (
            self.numbering.bullet_num
            if kind == "ul"
            else self.numbering.new_num(self.numbering.decimal_abs, start or 1)
        )
        for k, item in enumerate(items):
            kw = {"num": num, "ind": {"left": Numbering.LEFT, "hanging": Numbering.HANG}}
            if k == 0 and self.after_table:
                kw["spacing"] = {"before": 120}
            self.emit(make_para("NoiDungBaoCao", inline_runs(self.fill(item)), **kw))
            self.after_table = False

    def seq_runs(self, label: str, chap: int, k: int) -> list:
        first = (label, chap) not in self.seq_first
        self.seq_first.add((label, chap))
        instr = f"SEQ {label} \\* ARABIC" + (" \\r 1" if first else "")
        if first and k != 1:
            self.warnings.append(
                f"{label} {chap}.{k} là {label.lower()} đầu tiên của chương nhưng không mang số 1"
            )
        shown = PART_PREFIX.get(chap, str(chap))
        return [make_run(f"{label} {shown}."), *field_runs(instr, str(k)), make_run(": ")]

    def figure(self, chap: int, k: int, caption: str, rel: str, chapter_no: int):
        path = (SRC / rel).resolve()
        if not path.exists():
            raise SystemExit(f"Thiếu tệp hình: {path}")
        if chap != chapter_no:
            self.warnings.append(f"Hình {chap}.{k} nằm trong chương {chapter_no}")
        caption = self.fill(caption)
        img = DocxImage.from_file(str(path))
        # Sơ đồ có ghi dpi (200 dpi): giữ cỡ tự nhiên nếu hẹp hơn vùng chữ. Ảnh chụp màn hình (không ghi dpi):
        # rộng hết vùng chữ để đọc được, nhưng không cao quá MAX_SHOT_H_CM để khỏi để trống nửa trang.
        # Ảnh chụp đã cắt (copy_shots.py) ghi dpi khác 72/96 để định sẵn bề rộng in: cũng giữ cỡ tự nhiên.
        is_diagram = bool(img.horz_dpi and img.horz_dpi not in (72, 96))
        w_cm = min(MAX_FIG_W_CM, img.px_width / img.horz_dpi * 2.54) if is_diagram else MAX_FIG_W_CM
        max_h = MAX_FIG_H_CM if is_diagram else MAX_SHOT_H_CM
        if w_cm * img.px_height / img.px_width > max_h:
            w_cm = max_h * img.px_width / img.px_height
        inline = self.doc.part.new_pic_inline(compact_png(path), Cm(w_cm), None)
        inline.docPr.set("descr", f"Hình {PART_PREFIX.get(chap, chap)}.{k}: {strip_md(caption)}")
        inline.docPr.set("name", path.name)
        run = el("r", children=[el("drawing", children=[inline])])
        self.emit(make_para("HinhAnh", [run]))
        self.emit(make_para("Caption", self.seq_runs("Hình", chap, k) + inline_runs(caption, breaks=False)))
        self.fig_count += 1
        self.captions.append(("Hình", chap, k, caption))
        self.after_table = False

    def table(self, chap: int, k: int, caption: str, rows: list[list[str]], chapter_no: int):
        if chap != chapter_no:
            self.warnings.append(f"Bảng {chap}.{k} nằm trong phần {chapter_no}")
        caption = self.fill(caption)
        self.emit(
            make_para(
                "Caption",
                self.seq_runs("Bảng", chap, k) + inline_runs(caption, breaks=False),
                keep_next=True,
                spacing={"before": 180, "after": 60},
            )
        )
        rows = [[self.fill(c) for c in r] for r in rows]
        self.emit(make_table(rows))
        self.tab_count += 1
        self.captions.append(("Bảng", chap, k, caption))
        self.after_table = True

    def reference(self, num: str, text: str):
        if not self.cfg.get("GIU_DAU_DAGGER"):
            text = text.replace("†", "")
        text = self.fill(text)
        p = make_para("TaiLieuThamKhao", [make_run(f"[{num}]\t")])
        pos = 0
        for m in re.finditer(r"https?://[^\s]+", text):
            url = m.group(0).rstrip(".,;)")
            end = m.start() + len(url)
            if m.start() > pos:
                p.append(make_run(text[pos : m.start()]))
            rid = self.doc.part.relate_to(url, RT.HYPERLINK, is_external=True)
            h = el("hyperlink", {"r:id": rid, "history": 1})
            h.append(make_run(url, style="Hyperlink"))
            p.append(h)
            pos = end
        if pos < len(text):
            p.append(make_run(text[pos:]))
        self.emit(p)

    # ----- phần đầu --------------------------------------------------------------------------------------------
    def front_matter(self):
        blocks = parse_markdown((SRC / ACK_FILE).read_text(encoding="utf-8"))
        for b in blocks:
            if b[0] == "h":
                self.heading(1, b[2])
            elif b[0] == "p":
                t = b[1].strip()
                if re.match(r"^TP\. Hồ Chí Minh, tháng", t):
                    self.paragraph(
                        t,
                        run_kw={"italic": True},
                        jc="center",
                        ind={"left": 4536, "firstLine": 0},
                        spacing={"before": 240, "after": 0},
                    )
                elif t == "Nhóm tác giả":
                    self.paragraph(t, run_kw={"bold": True}, jc="center", ind={"left": 4536, "firstLine": 0})
                else:
                    self.paragraph(t)
        placeholder = "Mở tệp bằng Microsoft Word, chọn Yes khi được hỏi cập nhật trường (hoặc Ctrl+A rồi F9) để tạo {}."
        self.heading(1, "MỤC LỤC")
        self.emit(
            make_para(
                "TOC1", field_runs('TOC \\o "1-3" \\h \\z \\u', placeholder.format("mục lục"), dirty=True)
            )
        )
        self.heading(1, "DANH MỤC CÁC KÝ HIỆU VÀ CHỮ VIẾT TẮT")
        self.emit(make_table(self.abbreviations()))
        self.heading(1, "DANH MỤC HÌNH")
        self.emit(
            make_para(
                "TableofFigures",
                field_runs('TOC \\h \\z \\c "Hình"', placeholder.format("danh mục hình"), dirty=True),
            )
        )
        self.heading(1, "DANH MỤC BẢNG")
        self.emit(
            make_para(
                "TableofFigures",
                field_runs('TOC \\h \\z \\c "Bảng"', placeholder.format("danh mục bảng"), dirty=True),
            )
        )
        # kết thúc phần đầu: số trang La Mã (i, ii, ...)
        p = make_para(None)
        p.find(qn("w:pPr")).append(self.front_sectpr)
        self.emit(p)
        self.after_table = False

    def abbreviations(self) -> list[list[str]]:
        text = (PLAN / "abbreviations.md").read_text(encoding="utf-8")
        tables = [b for b in parse_markdown(text) if b[0] == "table"]
        rows = tables[0][1]
        header, body = rows[0], rows[1:]
        for extra in EXTRA_ABBR:
            if any(r[0] == extra[0] for r in body):
                continue
            key = viet_key(extra[0])
            pos = next((i for i, r in enumerate(body) if viet_key(r[0]) > key), len(body))
            body.insert(pos, list(extra))
        # Chữ viết tắt có trong danh mục mà không xuất hiện trong thân bài thì cảnh báo để xóa khỏi danh mục.
        text = "\n".join((SRC / n).read_text(encoding="utf-8") for n in SOURCES if not n.startswith("07-"))
        for row in body:
            # dòng ký hiệu dạng dãy ("CN01–CN14", "MĐ, KL", "POL-001…POL-011"): kiểm phần tử đầu
            abbr = re.split(r"\s*[,–…]\s*", row[0].strip("`*"))[0]
            if abbr and not re.search(r"(?<![\w])" + re.escape(abbr) + r"(?![\w])", text):
                self.warnings.append(f"Chữ viết tắt {abbr} có trong danh mục nhưng không dùng trong bài")
        return [header, *body]

    # ----- thân bài --------------------------------------------------------------------------------------------
    def main_matter(self):
        for name in SOURCES:
            text = (SRC / name).read_text(encoding="utf-8")
            blocks = parse_markdown(text)
            chapter_no = chapter_number(blocks)
            is_ref = name.startswith("07-")
            pending_cap = None
            for b in blocks:
                kind = b[0]
                if pending_cap and kind != "table":
                    raise SystemExit(
                        f"{name}: chú thích Bảng {pending_cap[1]}.{pending_cap[2]} không đứng ngay trên bảng"
                    )
                if kind == "h":
                    self.heading(b[1], b[2])
                elif kind == "p":
                    if is_ref and (m := re.match(r"^\[(\d+)\]\s+(.*)$", b[1])):
                        self.reference(m.group(1), m.group(2))
                    else:
                        self.paragraph(b[1])
                elif kind in ("ul", "ol"):
                    self.listing(kind, b[1], b[2])
                elif kind == "formula":
                    self.paragraph(b[1], style="CongThuc")
                elif kind == "fig":
                    self.figure(b[1], b[2], b[3], b[4], chapter_no)
                elif kind == "tcap":
                    pending_cap = b
                elif kind == "table":
                    if not pending_cap:
                        raise SystemExit(
                            f"{name}: bảng không có dòng chú thích 'Bảng n.k: ...' ngay phía trên"
                        )
                    self.table(pending_cap[1], pending_cap[2], pending_cap[3], b[1], chapter_no)
                    pending_cap = None

    # ----- hoàn tất --------------------------------------------------------------------------------------------
    def finish(self, out: Path):
        props = self.doc.core_properties
        props.title = "Báo cáo Vòng Loại HUIT SSIIC 2026 – Đề tài DT38"
        de_tai = self.fill(self.cfg["TEN_DE_TAI"])
        props.subject = "" if "{{" in de_tai else de_tai
        props.author = "Nhóm DT38"
        props.last_modified_by = "Nhóm DT38"
        props.keywords = "HUIT SSIIC 2026; Vòng Loại; DT38"
        props.comments = ""
        props.category = "Báo cáo cuộc thi"
        props.revision = 1
        now = datetime.now(UTC).replace(microsecond=0, tzinfo=None)
        props.created = now
        props.modified = now
        # bỏ các liên kết của phần mẫu đã xóa
        used = set(re.findall(r'r:(?:id|embed)="([^"]+)"', self.doc.element.xml))
        for rid, rel in list(self.doc.part.rels.items()):
            if rel.reltype == RT.HYPERLINK and rid not in used:
                self.doc.part.drop_rel(rid)
        out.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(str(out))


def chapter_number(blocks) -> int:
    for b in blocks:
        if b[0] == "h" and b[1] == 1:
            t = b[2].upper()
            if t.startswith("MỞ ĐẦU"):
                return 0
            if m := re.match(r"CHƯƠNG (\d+)", t):
                return int(m.group(1))
            if t.startswith("KẾT LUẬN"):
                return 5
            return -1
    return -1


VN_ORDER = "aàáảãạăằắẳẵặâầấẩẫậbcdđeèéẻẽẹêềếểễệfghiìíỉĩịjklmnoòóỏõọôồốổỗộơờớởỡợpqrstuùúủũụưừứửữựvwxyỳýỷỹỵz"


def viet_key(s: str):
    s = s.lower()
    return [
        VN_ORDER.index(c) if c in VN_ORDER else 1000 + ord(c) if not c.isdigit() else -100 + ord(c) for c in s
    ]


# ===============================================================================================================
# Bước sau khi lưu: cập nhật trường bằng Word (tùy chọn) và bật updateFields
# ===============================================================================================================
def word_update(path: Path, pdf: Path | None) -> int:
    """Mở tệp bằng Word (ẩn), cập nhật mục lục, danh mục hình, bảng và số trang, lưu; xuất PDF nếu được yêu cầu."""
    import pythoncom  # pywin32, chỉ cần khi dùng --word
    import win32com.client

    pythoncom.CoInitialize()
    word = win32com.client.DispatchEx("Word.Application")
    pages = -1
    try:
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(str(path.resolve()), False, False, False)
        try:
            for _ in range(2):
                doc.Fields.Update()
                for i in range(1, doc.TablesOfContents.Count + 1):
                    doc.TablesOfContents(i).Update()
                for i in range(1, doc.TablesOfFigures.Count + 1):
                    doc.TablesOfFigures(i).Update()
                doc.Repaginate()
            pages = doc.ComputeStatistics(2)  # wdStatisticPages
            # bìa và bìa phụ phải đúng một trang mỗi bìa (Information(3): số trang thực của cuối vùng)
            ends = [doc.Sections(k).Range.Information(3) for k in (1, 2)]
            if ends != [1, 2]:
                print(
                    f"  CẢNH BÁO: bìa chính, bìa phụ kết thúc ở trang {ends} (cần [1, 2]); rút gọn nội dung bìa."
                )
            doc.Save()
            if pdf:
                # OutputFileName, ExportFormat=PDF, OpenAfterExport, OptimizeFor=Print, Range=All, From, To,
                # Item=Content, IncludeDocProps, KeepIRM, CreateBookmarks=Headings, DocStructureTags,
                # BitmapMissingFonts, UseISO19005_1
                doc.ExportAsFixedFormat(
                    str(pdf.resolve()), 17, False, 0, 0, 1, 1, 0, True, True, 1, True, True, False
                )
        finally:
            doc.Close(0)
    finally:
        word.Quit()
        pythoncom.CoUninitialize()
    return pages


def fix_package(path: Path, update_fields: bool) -> None:
    """Sửa gói .docx sau khi lưu: người sửa cuối luôn là "Nhóm DT38" (Word ghi tên tài khoản máy khi lưu);
    nếu update_fields thì đặt <w:updateFields w:val="true"/> để Word hỏi cập nhật mục lục, danh mục khi mở tệp
    (chỉ cần khi chưa cập nhật bằng Word)."""
    tmp = path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename.endswith("/"):
                continue
            data = zin.read(item.filename)
            if item.filename == "docProps/core.xml":
                xml = data.decode("utf-8")
                xml = re.sub(
                    r"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>|<cp:lastModifiedBy/>",
                    "<cp:lastModifiedBy>Nhóm DT38</cp:lastModifiedBy>",
                    xml,
                    flags=re.S,
                )
                data = xml.encode("utf-8")
            if item.filename == "word/settings.xml" and update_fields:
                xml = data.decode("utf-8")
                if "<w:updateFields" not in xml:
                    for anchor in (
                        "<w:hdrShapeDefaults",
                        "<w:footnotePr",
                        "<w:endnotePr",
                        "<w:compat",
                        "<w:rsids",
                    ):
                        if anchor in xml:
                            xml = xml.replace(anchor, '<w:updateFields w:val="true"/>' + anchor, 1)
                            break
                    else:
                        xml = xml.replace("</w:settings>", '<w:updateFields w:val="true"/></w:settings>')
                data = xml.encode("utf-8")
            zout.writestr(item, data)
    tmp.replace(path)


# ===============================================================================================================
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Dựng báo cáo Vòng Loại DT38 trên biểu mẫu BTC.")
    ap.add_argument(
        "--config", type=Path, help="tệp JSON điền bìa và token (TEN_SAN_PHAM, TEN_DE_TAI, GVHD, SV1..SV5)"
    )
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT, help="tệp .docx đầu ra")
    ap.add_argument("--template", type=Path, default=TEMPLATE_DEFAULT, help="biểu mẫu .docx của BTC")
    ap.add_argument(
        "--word", action="store_true", help="dùng Microsoft Word cập nhật mục lục, danh mục, số trang"
    )
    ap.add_argument("--pdf", type=Path, help="xuất thêm PDF qua Word (kéo theo --word)")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cfg = dict(CONFIG)
    if args.config:
        user = json.loads(args.config.read_text(encoding="utf-8"))
        unknown = set(user) - set(cfg)
        if unknown:
            raise SystemExit(f"Khóa không biết trong {args.config}: {sorted(unknown)}")
        cfg.update(user)

    b = Builder(args.template, cfg)
    b.restructure_template()
    b.front_matter()
    b.main_matter()
    b.finish(args.out)

    pages = None
    if args.word or args.pdf:
        try:
            pages = word_update(args.out, args.pdf)
        except Exception as exc:  # thiếu Word hoặc pywin32: vẫn giữ bản .docx đã dựng
            print(
                f"  CẢNH BÁO: không cập nhật được bằng Word ({exc}); mục lục sẽ được tạo khi mở tệp trong Word."
            )
    # Đã cập nhật bằng Word thì không bật updateFields (tránh hộp thoại hỏi cập nhật khi giám khảo mở tệp).
    fix_package(args.out, update_fields=pages is None)

    left = [t for t in TOKENS if cfg[t] == tok(t)]
    print(f"Đã dựng: {args.out}")
    print(f"  Hình: {b.fig_count}  Bảng có chú thích: {b.tab_count}")
    if pages is not None:
        print(f"  Số trang (Word): {pages}")
        if args.pdf:
            print(f"  PDF: {args.pdf}")
    if left:
        print("  Token còn để nguyên: " + ", ".join(tok(t) for t in left))
    if cfg["TEN_SAN_PHAM"] != CONFIG["TEN_SAN_PHAM"]:
        print(
            "  Nhắc: Hình 2.1 và 2.2 vẽ sẵn token {{TEN_SAN_PHAM}}; dựng lại bằng "
            "hinh/src/build.py với biến môi trường TEN_SAN_PHAM (xem README.md)."
        )
    for w_ in b.warnings:
        print("  CẢNH BÁO: " + w_)
    return 1 if b.warnings else 0


if __name__ == "__main__":
    sys.exit(main())
