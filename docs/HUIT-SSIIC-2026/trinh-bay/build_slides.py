"""Build the qualifying-round slide deck (16:9) for team DT38, HUIT SSIIC 2026.

Usage (system Python with python-pptx 1.0.2 and Pillow):

    python build_slides.py                      # tracked deck, name tokens {{...}} left visible
    python build_slides.py --config ../bao-cao/bia.local.json --out <outside git>/SlideVongLoai_DT38_nop.pptx \
        --script-out <outside git>/KichBanNoi_DT38.md --pdf <outside git>/SlideVongLoai_DT38_nop.pdf

Writes SlideVongLoai_DT38.pptx next to this script by default. Figures come from ../bao-cao/hinh/.
Speaker notes are read from kich-ban-noi.md (sections "## Slide N"), so the spoken script
has a single source: edit the markdown, then rerun this script.

Measured numbers that may change after the code freeze live in DO below: edit them there only.
They are filled into the slides, the notes and the filled script. --config fills the name tokens
(same JSON keys as bao-cao/build_report.py); never commit the filled outputs. --pdf exports through
PowerPoint (pywin32) and closes PowerPoint afterwards unless it had other presentations open.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
FIG = HERE.parent / "bao-cao" / "hinh"
OUT = HERE / "SlideVongLoai_DT38.pptx"
SCRIPT_MD = HERE / "kich-ban-noi.md"

# Palette: one accent (deep blue) plus neutrals.
ACCENT = RGBColor(0x1D, 0x4E, 0x89)
ACCENT_HEX = "1D4E89"
ACCENT_TINT = RGBColor(0xE8, 0xEF, 0xF8)
INK = RGBColor(0x17, 0x1C, 0x24)
MUTED = RGBColor(0x55, 0x5E, 0x6B)
RULE = RGBColor(0xC9, 0xCF, 0xD8)
PANEL = RGBColor(0xF3, 0xF5, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Segoe UI"
SLIDE_W, SLIDE_H = 13.333, 7.5
MARGIN = 0.6
TOTAL = 10

# ----------------------------------------------------------------------------- measured numbers
# Số đo có thể đổi sau khi chốt mã 16:00 ngày 11/12/2026. Chỉ sửa ở đây rồi chạy lại script: slide 7, 9, ghi chú
# slide và bản kịch bản đã điền cùng đổi. Trong kich-ban-noi.md các số này viết dạng {{KHOA}}.
# Nguồn hiện tại: CI run 48609917766 trên feat/khung-du-an c4fa129 (sau khi gộp #61, #60), chạy lúc 00:55 ngày
# 11/12/2026 giờ Việt Nam. Job backend: pytest -q thu 1.129 ca = 1.125 đạt + 3 xfail + 1 bỏ qua (đếm từ dòng tiến
# độ), artifact replay-s1.json (cuunan-replay --provider none --json). Job web: pnpm test 148/148.
# Không ghi số Playwright đầu–cuối: CI không chạy, chỉ có lần chạy tay ngày 10/12 trên bản gộp cũ.
DO = {
    "COMMIT": "c4fa129",
    "NHANH": "feat/khung-du-an",
    "NGAY_DO": "11/12/2026",
    "KT_BACKEND_DAT": "1.125",
    "KT_BACKEND_XFAIL": "3",
    "KT_WEB_DAT": "148",
    # Ba nhóm số dưới đổi nếu gộp PR #56 (θ1): lấy lại từ replay-s1.json của commit chốt.
    "DUNG_MUC": "0,519",  # urgency_accuracy
    "DUNG_MUC_DEM": "40/77",
    "CHUYEN_NGUOI": "14,3%",  # abstained_rate
    "CHUYEN_NGUOI_DEM": "11/77",
    "NHAT_KY_DONG": "568",  # ledger_entries
}

# Token tên, cùng khóa với bao-cao/build_report.py. Mặc định để nguyên token; --config ghi đè.
TOKENS = ["TEN_SAN_PHAM", "TEN_DE_TAI", "GVHD", "SV1", "SV2", "SV3", "SV4", "SV5", "LINK_REPO"]
REPORT_ONLY = {"MA_COMMIT", "MA_DE_TAI", "NOI_THOI_GIAN", "GIU_DAU_DAGGER"}  # khóa của báo cáo, slide bỏ qua


def tok(key: str) -> str:
    return "{{" + key + "}}"


CFG: dict[str, str] = {k: tok(k) for k in TOKENS}


def given_name(full: str) -> str:
    """'Họ Tên Đệm Tên (Nhóm trưởng)' -> 'Tên'."""
    words = re.sub(r"\(.*?\)", "", full).split()
    return words[-1] if words else full


def fill(s: str) -> str:
    for k, v in DO.items():
        s = s.replace(tok(k), v)
    for k in TOKENS:
        s = s.replace(tok(k), CFG[k])
    for n in range(1, 6):
        sv = CFG[f"SV{n}"]
        if sv != tok(f"SV{n}") and sv:
            s = s.replace(tok(f"SV{n}_GOI"), given_name(sv))
    return s


# ----------------------------------------------------------------------------- helpers
def _runs(para, text, size, color, bold):
    """Add runs to a paragraph; **text** marks bold segments."""
    for i, part in enumerate(re.split(r"\*\*", text)):
        if not part:
            continue
        run = para.add_run()
        run.text = fill(part)
        f = run.font
        f.name = FONT
        f.size = Pt(size)
        f.bold = bold or (i % 2 == 1)
        f.color.rgb = color


def _bullet(para, indent=0.3, char="•"):
    pPr = para._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent))))
    pPr.set("indent", str(-int(Inches(indent))))
    clr = pPr.makeelement(qn("a:buClr"), {})
    srgb = clr.makeelement(qn("a:srgbClr"), {"val": ACCENT_HEX})
    clr.append(srgb)
    pPr.append(clr)
    pPr.append(pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"}))
    pPr.append(pPr.makeelement(qn("a:buChar"), {"char": char}))


def fill_tf(tf, paras, anchor=MSO_ANCHOR.TOP, margin=0.05):
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor
    for i, p in enumerate(paras):
        if isinstance(p, str):
            p = {"text": p}
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = p.get("align", PP_ALIGN.LEFT)
        para.line_spacing = p.get("line", 1.05)
        para.space_after = Pt(p.get("after", 0))
        para.space_before = Pt(p.get("before", 0))
        if p.get("bullet"):
            _bullet(para, p.get("indent", 0.3))
        _runs(para, p["text"], p.get("size", 18), p.get("color", INK), p.get("bold", False))


def text(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, margin=0.05):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    fill_tf(box.text_frame, paras, anchor, margin)
    return box


def box(
    slide,
    x,
    y,
    w,
    h,
    fill=None,
    line=None,
    paras=None,
    shape=MSO_SHAPE.RECTANGLE,
    anchor=MSO_ANCHOR.MIDDLE,
    margin=0.1,
    radius=0.08,
    line_w=1.25,
):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    if paras:
        fill_tf(shp.text_frame, paras, anchor, margin)
    return shp


def hline(slide, x1, y, x2, color=RULE, width=1.0):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y), Inches(x2), Inches(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    return ln


def arrow(slide, x, y, w, h, color=ACCENT, kind=MSO_SHAPE.RIGHT_ARROW):
    return box(slide, x, y, w, h, fill=color, shape=kind)


def picture(slide, path, x, y, w, h, align="center", border=True):
    """Fit an image inside (x, y, w, h) keeping its aspect ratio."""
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2 if align == "center" else (x if align == "left" else x + w - pw)
    py = y + (h - ph) / 2
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))
    if border:
        pic.line.color.rgb = RULE
        pic.line.width = Pt(0.75)
    return pic, (px, py, pw, ph)


def table(
    slide,
    x,
    y,
    widths,
    rows,
    row_h,
    size=18,
    header_size=16,
    highlight_last=False,
    aligns=None,
    first_bold=False,
    header_h=None,
    cell_margin=0.08,
    last_h=None,
):
    nr, nc = len(rows), len(widths)
    header_h = header_h or row_h
    last_h = last_h or row_h
    shp = slide.shapes.add_table(
        nr, nc, Inches(x), Inches(y), Inches(sum(widths)), Inches(header_h + row_h * (nr - 2) + last_h)
    )
    tbl = shp.table
    tbl.first_row = True
    tbl.horz_banding = False
    for j, w in enumerate(widths):
        tbl.columns[j].width = Inches(w)
    for i in range(nr):
        tbl.rows[i].height = Inches(header_h if i == 0 else (last_h if i == nr - 1 else row_h))
        for j in range(nc):
            cell = tbl.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(cell_margin)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            is_head = i == 0
            is_hi = highlight_last and i == nr - 1
            if is_head:
                cell.fill.fore_color.rgb = ACCENT
            elif is_hi:
                cell.fill.fore_color.rgb = ACCENT_TINT
            else:
                cell.fill.fore_color.rgb = PANEL if i % 2 == 0 else WHITE
            align = PP_ALIGN.LEFT
            if (aligns and not is_head) or (aligns and is_head and j > 0):
                align = aligns[j]
            fill_tf(
                cell.text_frame,
                [
                    {
                        "text": rows[i][j],
                        "size": header_size if is_head else size,
                        "bold": is_head or is_hi or (first_bold and j == 0),
                        "color": WHITE if is_head else (ACCENT if is_hi else INK),
                        "align": align,
                        "line": 1.0,
                    }
                ],
                anchor=MSO_ANCHOR.MIDDLE,
                margin=0.0,
            )
    return shp


def frame(slide, n, title, tag=None):
    """Title, accent rule, criterion tag and footer shared by content slides."""
    text(
        slide,
        MARGIN,
        0.38,
        9.9,
        0.75,
        [{"text": title, "size": 32, "bold": True}],
        anchor=MSO_ANCHOR.BOTTOM,
        margin=0.0,
    )
    box(slide, MARGIN, 1.17, 0.9, 0.06, fill=ACCENT)
    if tag:
        box(
            slide,
            SLIDE_W - MARGIN - 2.35,
            0.52,
            2.35,
            0.42,
            fill=PANEL,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.5,
            margin=0.05,
            paras=[{"text": tag, "size": 14, "color": MUTED, "align": PP_ALIGN.CENTER}],
        )
    footer(slide, n)


def footer(slide, n):
    hline(slide, MARGIN, 7.0, SLIDE_W - MARGIN)
    text(
        slide,
        MARGIN,
        7.04,
        6,
        0.36,
        [{"text": "DT38 · HUIT SSIIC 2026", "size": 12, "color": MUTED}],
        margin=0.0,
    )
    text(
        slide,
        SLIDE_W - MARGIN - 2,
        7.04,
        2,
        0.36,
        [{"text": f"{n} / {TOTAL}", "size": 12, "color": MUTED, "align": PP_ALIGN.RIGHT}],
        margin=0.0,
    )


def bullets(items, size=20, after=10):
    return [{"text": t, "size": size, "bullet": True, "after": after} for t in items]


# ----------------------------------------------------------------------------- notes
def load_notes(md_path: Path) -> dict[int, str]:
    raw = md_path.read_text(encoding="utf-8")
    notes = {}
    for sec in re.split(r"\n(?=## Slide \d+)", raw)[1:]:
        lines = sec.splitlines()
        m = re.match(r"## Slide (\d+) · (.+)", lines[0])
        n = int(m.group(1))
        out, buf = [f"Slide {n} · {m.group(2)}"], []
        for ln in [*lines[1:], ""]:
            ln = ln.rstrip()
            if (not ln or ln.startswith("> ")) and buf:
                out.append(" ".join(buf))
                buf.clear()
            if not ln:
                continue
            if ln.startswith("> "):
                out.append(ln[2:])
            else:
                buf.append(ln.strip())
        body = "\n".join(out)
        body = body.replace("**", "").replace("`", "")
        notes[n] = fill(body.strip())
    return notes


# ----------------------------------------------------------------------------- slides
def s1_title(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    box(s, 0, 0, 0.28, SLIDE_H, fill=ACCENT)
    text(
        s,
        1.0,
        0.75,
        11.5,
        0.5,
        [{"text": "HUIT SSIIC 2026 – Vòng Loại  ·  12/12/2026  ·  Hội trường C", "size": 18, "color": MUTED}],
        margin=0.0,
    )
    text(
        s,
        1.0,
        1.45,
        11.5,
        1.2,
        [{"text": "{{TEN_DE_TAI}}", "size": 44, "bold": True}],
        anchor=MSO_ANCHOR.BOTTOM,
        margin=0.0,
    )
    text(
        s,
        1.0,
        2.8,
        11.3,
        1.1,
        [
            {
                "text": "**{{TEN_SAN_PHAM}}** – trợ lý AI điều phối yêu cầu cứu nạn cho "
                "Ban Chỉ huy Phòng thủ dân sự cấp xã",
                "size": 26,
                "color": INK,
                "line": 1.1,
            }
        ],
        margin=0.0,
    )
    text(
        s,
        1.0,
        4.05,
        11.3,
        0.5,
        [
            {
                "text": "AI đề xuất, người chỉ huy quyết định  ·  Bổ sung, không thay thế tổng đài 112, 113",
                "size": 20,
                "color": ACCENT,
                "bold": True,
            }
        ],
        margin=0.0,
    )
    box(
        s,
        1.0,
        4.85,
        3.1,
        0.62,
        fill=ACCENT,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        radius=0.15,
        paras=[{"text": "Mã đội: DT38", "size": 24, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER}],
    )
    text(
        s,
        1.0,
        5.75,
        11.3,
        1.0,
        [
            {
                # Một dòng SV để chuỗi rỗng trong --config thì bỏ khỏi danh sách, như bìa báo cáo.
                "text": "Thành viên: " + " · ".join(tok(f"SV{n}") for n in range(1, 6) if CFG[f"SV{n}"]),
                "size": 18,
                "color": INK,
                "after": 4,
            },
            {"text": "Giảng viên hướng dẫn: {{GVHD}}", "size": 18, "color": INK},
        ],
        margin=0.0,
    )
    footer(s, 1)
    return s


def s2_problem(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, 2, "Bài toán: tắc ở khâu xử lý tin cầu cứu", "Tiêu chí 1.1")
    tiles = [
        (
            "484",
            "người chết, mất tích do thiên tai năm 2025; thiệt hại 104.733 tỷ đồng",
            "Tiền Phong, 01/04/2026",
        ),
        (
            "16 giờ",
            "trên mái nhà; hàng trăm lời cầu cứu dưới fanpage Công an tỉnh, 11/2025",
            "24h dẫn Pháp Luật TP.HCM, 20/11/2025 (lũ Đông Đắk Lắk)",
        ),
        ("75/301", "xã, phường mất mạng chuyên dùng; 552 trạm BTS gián đoạn", "VietTimes (cùng đợt lũ)"),
    ]
    y = 1.5
    for big, desc, src in tiles:
        box(s, MARGIN, y, 5.0, 1.72, fill=PANEL)
        box(s, MARGIN, y, 0.08, 1.72, fill=ACCENT)
        text(
            s,
            MARGIN + 0.25,
            y + 0.04,
            4.7,
            0.58,
            [{"text": big, "size": 30, "bold": True, "color": ACCENT}],
            margin=0.0,
        )
        text(s, MARGIN + 0.25, y + 0.6, 4.7, 0.8, [{"text": desc, "size": 18, "line": 0.95}], margin=0.0)
        text(s, MARGIN + 0.25, y + 1.4, 4.7, 0.28, [{"text": src, "size": 12, "color": MUTED}], margin=0.0)
        y += 1.82
    text(
        s,
        6.05,
        1.5,
        6.7,
        5.4,
        bullets(
            [
                "**Người dùng:** Ban Chỉ huy PTDS cấp xã; trưởng ban là Chủ tịch UBND xã (NĐ 200/2025/NĐ-CP)",
                "**Hôm nay:** đọc từng bình luận, gọi từng số; người thân ở xa báo hộ nên một hộ bị báo nhiều lần "
                "(VnExpress, 21/11/2025)",
                "**Tin thiếu, tin trùng:** bão Harvey 2017 (Zou và cs., arXiv): 1.667 tin có địa chỉ chỉ còn 824 "
                "dùng được",
                "**Vì sao bây giờ:** từ 01/07/2025 còn 3.321 đơn vị cấp xã; xã rộng hơn, người dân vẫn viết tên xã cũ",
                "**Cái thiếu** không phải kênh nhận tin, mà là lớp xử lý giữa lời cầu cứu và mệnh lệnh",
            ],
            size=20,
            after=14,
        ),
    )
    return s


def s3_gap(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, 3, "Hiện trạng và khoảng trống", "Tiêu chí 1.2 · 2.2")
    # Trước/sau định tính (lấy từ bản nháp PR #59): cột "Hôm nay" theo báo chí, không có số thời gian vì chưa đo.
    before_after = [
        ["Hôm nay", "Với {{TEN_SAN_PHAM}}"],
        ["Đọc từng bình luận, gọi từng số", "Một hàng đợi, P1 lên đầu, mức có lý do"],
        ["Một hộ bị báo nhiều lần", "Gộp thành một sự vụ, giữ mọi tin gốc"],
        ["Điều đội qua điện thoại", "Phương án có ETA, chỉ huy duyệt từng lệnh"],
        ["Không rõ ai đã nhận, ai đã quyết", "Nhật ký chuỗi băm, kiểm lại được"],
    ]
    table(
        s,
        MARGIN,
        1.45,
        [2.15, 2.4],
        before_after,
        0.6,
        size=15,
        header_size=16,
        header_h=0.4,
        cell_margin=0.07,
    )
    text(
        s,
        MARGIN,
        4.27,
        4.55,
        0.3,
        [{"text": "Cột trái theo báo chí; định tính, chưa đo thời gian", "size": 14, "color": MUTED}],
        margin=0.0,
    )
    box(
        s,
        MARGIN,
        4.6,
        4.55,
        1.25,
        fill=PANEL,
        margin=0.12,
        anchor=MSO_ANCHOR.MIDDLE,
        paras=[
            {"text": "**Mục tiêu khi thí điểm** [Mục tiêu]", "size": 16, "color": ACCENT, "after": 3},
            {"text": "P1 có người nhận: trung vị ≤ 10 phút, P90 ≤ 30 phút", "size": 16, "after": 3},
            {"text": "Xếp thiếu P1 ≤ 5% · 0 vi phạm chính sách", "size": 16},
        ],
    )
    rows = [
        [
            "Giải pháp (–: không công bố)",
            "Gộp trùng, kiểm chứng",
            "Xếp mức có lý do",
            "Người duyệt điều động",
            "Nhật ký, OFFLINE",
        ],
        ["Tổng đài 112, 113", "–", "–", "Có", "–"],
        ["Bản đồ cứu hộ Zalo", "–", "–", "Một phần", "–"],
        ["Nền tảng tình nguyện", "Một phần", "Một phần", "Một phần", "–"],
        ["PetaBencana, Spectee", "–", "–", "Không", "–"],
        ["Trợ lý AI 911 (Mỹ)", "–", "Không", "Có", "Một phần"],
        ["Của đội (GĐ0)", "Có / một phần", "Có", "Có", "Có"],
    ]
    c = PP_ALIGN.CENTER
    table(
        s,
        5.4,
        1.45,
        [2.5, 1.43, 1.13, 1.14, 1.13],
        rows,
        0.44,
        size=16,
        header_size=14,
        highlight_last=True,
        aligns=[PP_ALIGN.LEFT, c, c, c, c],
        header_h=0.72,
        cell_margin=0.05,
        last_h=0.62,
    )
    box(
        s,
        5.4,
        5.08,
        7.33,
        0.75,
        fill=PANEL,
        margin=0.12,
        paras=[
            {
                "text": "**Phạm vi GĐ0:** lũ, 1 tỉnh (Đắk Lắk); vào qua cổng web và trình phát lại. "
                "Zalo, SMS, tổng đài: mới thiết kế",
                "size": 18,
                "line": 1.0,
            }
        ],
    )
    box(
        s,
        MARGIN,
        5.93,
        SLIDE_W - 2 * MARGIN,
        0.98,
        fill=ACCENT_TINT,
        margin=0.15,
        paras=[
            {
                "text": "**Khoảng trống:** gộp trùng, kiểm chứng, theo dõi người nhận, bàn giao vào chuỗi chỉ huy",
                "size": 18,
                "after": 2,
            },
            {
                "text": "**Điểm mới:** từng thành phần không mới; mới ở cách ghép cho bàn trực xã: sàn P1 bằng luật + "
                "người duyệt · tên xã cũ → mới, cả tin không dấu · cổng chính sách + nhật ký chuỗi băm · "
                "chạy OFFLINE trên một máy",
                "size": 18,
                "line": 1.0,
            },
        ],
    )
    return s


def s4_solution(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, 4, "Giải pháp: AI đề xuất, người quyết định", "Tiêu chí 2.1")
    steps = [
        ("Nhận tin", "Tự động hóa", "Che số điện thoại; số thật vào kho riêng"),
        ("Trích xuất", "NLP tiếng Việt", "Quy tắc hiểu không dấu, teencode; LLM tùy chọn"),
        ("Đổi địa danh", "Phân tích vị trí", "Xã cũ → xã mới, cả tin không dấu"),
        ("Gộp trùng", "Phân tích trùng", "Có lý do; tránh gộp nhầm hai hộ"),
        ("Xếp mức", "Khuyến nghị", "1 luật tính mạng khớp là P1; điểm U 6 tiêu chí (trọng số minh họa)"),
        ("Đề xuất điều động", "Tối ưu hóa", "VROOM: P1 trước P2; ETA kèm cách tính"),
    ]
    n = len(steps)
    gap = 0.28
    w = (SLIDE_W - 2 * MARGIN - gap * (n - 1)) / n
    x = MARGIN
    for i, (name, tag, detail) in enumerate(steps, 1):
        box(
            s,
            x,
            1.45,
            w,
            0.85,
            fill=ACCENT,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.1,
            margin=0.06,
            paras=[
                {
                    "text": f"{i}  {name}",
                    "size": 18,
                    "bold": True,
                    "color": WHITE,
                    "align": PP_ALIGN.CENTER,
                    "line": 1.0,
                }
            ],
        )
        box(
            s,
            x + 0.08,
            2.4,
            w - 0.16,
            0.36,
            fill=ACCENT_TINT,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.5,
            margin=0.02,
            paras=[
                {
                    "text": tag,
                    "size": 14,
                    "bold": True,
                    "color": ACCENT,
                    "align": PP_ALIGN.CENTER,
                    "line": 1.0,
                }
            ],
        )
        text(
            s,
            x,
            2.84,
            w,
            1.35,
            [{"text": detail, "size": 16, "line": 1.0, "align": PP_ALIGN.CENTER}],
            margin=0.02,
        )
        if i < n:
            arrow(s, x + w + 0.04, 1.75, gap - 0.08, 0.26)
        x += w + gap
    # Human gates under steps 5 and 6.
    x5 = MARGIN + 4 * (w + gap)
    x6 = MARGIN + 5 * (w + gap)
    for xx in (x5, x6):
        arrow(s, xx + w / 2 - 0.13, 4.37, 0.26, 0.24, kind=MSO_SHAPE.DOWN_ARROW)
    for xx, gate in ((x5, "Cán bộ trực duyệt, sửa mức"), (x6, "Chỉ huy duyệt từng lệnh")):
        box(
            s,
            xx,
            4.65,
            w,
            1.22,
            line=ACCENT,
            fill=ACCENT_TINT,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            line_w=2,
            margin=0.05,
            paras=[
                {
                    "text": "Hỗ trợ quyết định",
                    "size": 14,
                    "color": MUTED,
                    "align": PP_ALIGN.CENTER,
                    "after": 3,
                },
                {
                    "text": gate,
                    "size": 16,
                    "bold": True,
                    "color": ACCENT,
                    "align": PP_ALIGN.CENTER,
                    "line": 1.0,
                },
            ],
        )
    text(
        s,
        MARGIN,
        4.3,
        x5 - MARGIN - 0.3,
        1.65,
        bullets(
            [
                "**AI không làm:** không xếp mức, không phân công. Áp START, LLM chỉ đúng 63,9% "
                "(Franc và cs., JMIR 2024)",
                "**Không chắc thì hỏi người:** tin bất định chuyển cho người duyệt",
                "Đường LLM có trong mã, chưa đo nên chưa bật (đo ở GĐ1)",
            ],
            size=18,
            after=6,
        ),
    )
    box(
        s,
        MARGIN,
        6.05,
        SLIDE_W - 2 * MARGIN,
        0.75,
        fill=PANEL,
        margin=0.15,
        paras=[
            {
                "text": "**Mọi hành động có hệ quả** qua cổng chính sách (7 luật); mọi quyết định vào "
                "nhật ký chuỗi băm SHA‑256",
                "size": 18,
                "align": PP_ALIGN.CENTER,
            }
        ],
    )
    return s


def s5_arch(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, 5, "Kiến trúc và an toàn", "Tiêu chí 3.1 · 3.2")
    # Architecture redrawn with native shapes (labels of figure h3-1 are too small at projection size).
    L, W = MARGIN, 6.0
    g = 0.12
    cw = (W - 2 * g) / 3
    inputs = [("Trình phát lại", False), ("Cổng người dân (web)", False), ("Zalo, SMS, tổng đài (GĐ1)", True)]
    for i, (lab, dashed) in enumerate(inputs):
        shp = box(
            s,
            L + i * (cw + g),
            1.45,
            cw,
            0.66,
            fill=WHITE,
            line=MUTED if dashed else ACCENT,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.15,
            margin=0.05,
            line_w=1.5,
            paras=[
                {
                    "text": lab,
                    "size": 16,
                    "color": MUTED if dashed else INK,
                    "align": PP_ALIGN.CENTER,
                    "line": 1.0,
                }
            ],
        )
        if dashed:
            shp.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    arrow(s, L + W / 2 - 0.14, 2.17, 0.28, 0.24, kind=MSO_SHAPE.DOWN_ARROW)
    # Backend container.
    box(s, L, 2.47, W, 2.95, fill=ACCENT_TINT, line=ACCENT, line_w=1.25)
    text(
        s,
        L + 0.15,
        2.52,
        W - 0.3,
        0.36,
        [{"text": "**Backend Python** · API FastAPI + SSE", "size": 16, "color": ACCENT}],
        margin=0.0,
    )
    box(
        s,
        L + 0.15,
        2.92,
        W - 0.3,
        0.62,
        fill=ACCENT,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        radius=0.12,
        margin=0.05,
        paras=[
            {
                "text": "Máy trạng thái 16 trạng thái + 3 đồ thị LangGraph",
                "size": 16,
                "bold": True,
                "color": WHITE,
                "align": PP_ALIGN.CENTER,
            }
        ],
    )
    chips = ["Trích xuất", "Địa danh", "Gộp", "Xếp mức", "VROOM"]
    cg = 0.08
    chw = (W - 0.3 - cg * (len(chips) - 1)) / len(chips)
    for i, ch in enumerate(chips):
        box(
            s,
            L + 0.15 + i * (chw + cg),
            3.64,
            chw,
            0.5,
            fill=WHITE,
            line=ACCENT,
            margin=0.02,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.15,
            paras=[{"text": ch, "size": 16, "align": PP_ALIGN.CENTER, "line": 1.0}],
        )
    hw = (W - 0.3 - 0.12) / 2
    for i, lab in enumerate(["Cổng chính sách · 7 luật", "Nhật ký chuỗi băm SHA‑256"]):
        box(
            s,
            L + 0.15 + i * (hw + 0.12),
            4.26,
            hw,
            0.98,
            fill=WHITE,
            line=ACCENT,
            line_w=2,
            margin=0.06,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.12,
            paras=[
                {
                    "text": lab,
                    "size": 16,
                    "bold": True,
                    "color": ACCENT,
                    "align": PP_ALIGN.CENTER,
                    "line": 1.0,
                }
            ],
        )
    arrow(s, L + W / 2 - 0.12, 5.45, 0.24, 0.33, kind=MSO_SHAPE.UP_DOWN_ARROW)
    outs = [
        ("Bàn trực xã: Next.js + MapLibre, nền PMTiles cục bộ", 2.6, False),
        ("Kho PII riêng", 1.45, False),
        ("Ollama cục bộ (tùy chọn)", 1.71, True),
    ]
    xx = L
    for lab, ww, dashed in outs:
        shp = box(
            s,
            xx,
            5.8,
            ww,
            1.05,
            fill=PANEL,
            line=MUTED if dashed else RULE,
            line_w=1.5,
            margin=0.06,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.12,
            paras=[
                {
                    "text": lab,
                    "size": 16,
                    "color": MUTED if dashed else INK,
                    "align": PP_ALIGN.CENTER,
                    "line": 1.0,
                }
            ],
        )
        if dashed:
            shp.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        xx += ww + g
    text(
        s,
        6.95,
        1.45,
        5.8,
        5.45,
        bullets(
            [
                "**Policy-as-code:** 7 luật, mỗi hành động có hệ quả ra Cho phép, Hỏi người hoặc Chặn",
                "**POL‑001:** chỉ người hạ được P1, có lý do; **POL‑004:** chỉ chỉ huy giao nhiệm vụ",
                "**Nhật ký chuỗi băm SHA‑256**, chỉ ghi thêm: sửa một dòng giữa chuỗi là chuỗi báo gãy",
                "**Che số điện thoại** ngay khi nhận; POL‑003 chặn gửi số chưa che lên LLM đám mây",
                "**OFFLINE:** 0 kết nối ra ngoài qua 698 yêu cầu API (chạy thử 10/12)",
                "**4 vai trò**, kiểm quyền ở backend; chưa có đăng nhập (GĐ1)",
            ],
            size=18,
            after=12,
        ),
    )
    return s


def s6_demo(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, 6, "Demo trực tiếp: 2 phút, OFFLINE", "Tiêu chí 5.1")
    steps = [
        ("0:00", "Diễn tập: phát 77 tin tổng hợp S1 ở 2000×"),
        ("0:10", "Bàn trực: P1 lên đầu, mở luật đã khớp"),
        ("0:45", "Cổng người dân: gõ tin giám khảo đọc"),
        ("1:15", "Điều động: máy đề xuất, chỉ huy phê duyệt"),
        ("1:45", "Báo cáo: kiểm tra chuỗi băm"),
    ]
    y = 1.5
    for t, d in steps:
        box(
            s,
            MARGIN,
            y,
            1.0,
            0.6,
            fill=ACCENT,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.15,
            margin=0.0,
            paras=[{"text": t, "size": 18, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER}],
        )
        text(
            s,
            MARGIN + 1.2,
            y,
            5.5,
            0.6,
            [{"text": d, "size": 18, "line": 1.0}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin=0.0,
        )
        y += 0.8
    box(
        s,
        MARGIN,
        5.6,
        6.55,
        1.2,
        fill=PANEL,
        margin=0.15,
        anchor=MSO_ANCHOR.MIDDLE,
        paras=[
            {"text": "Dữ liệu tổng hợp · chỉ bộ quy tắc, không gọi LLM", "size": 18, "after": 4},
            {"text": "**Dự phòng:** quá 30 giây thì chiếu video, từ giây 00:06", "size": 18},
        ],
    )
    shots = [
        ("h4-3-su-vu-ten-xa-cu-luat-tinh-mang.png", "Tên xã cũ đổi sang xã mới; luật tính mạng đã khớp"),
        ("h4-6-phuong-an-dieu-dong.png", "Phương án điều động chờ chỉ huy duyệt"),
    ]
    y = 1.45
    for fn, cap in shots:
        _, (px, py, pw, ph) = picture(s, FIG / fn, 7.45, y, 5.28, 2.62, align="right")
        if px - 7.45 >= 1.5:
            # Narrow shot: caption beside it, so the matched rules at the bottom of the shot stay visible.
            text(
                s,
                7.45,
                py,
                px - 7.45 - 0.15,
                ph,
                [{"text": cap, "size": 16, "color": INK, "align": PP_ALIGN.RIGHT, "line": 1.0}],
                anchor=MSO_ANCHOR.BOTTOM,
                margin=0.0,
            )
        else:
            box(
                s,
                px,
                py + ph - 0.4,
                pw,
                0.4,
                fill=INK,
                margin=0.08,
                anchor=MSO_ANCHOR.MIDDLE,
                paras=[{"text": cap, "size": 14, "color": WHITE}],
            )
        y += 2.75
    return s


def s7_results(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, 7, "Kết quả đo trên kịch bản S1", "Tiêu chí 3.2")
    box(
        s,
        MARGIN,
        1.42,
        SLIDE_W - 2 * MARGIN,
        0.72,
        fill=ACCENT_TINT,
        margin=0.15,
        paras=[
            {
                "text": "**Trong mẫu:** 77 tin tổng hợp · OFFLINE · chỉ bộ quy tắc · nhãn chưa rà độc lập · "
                "quy tắc chỉnh trên chính tập này. Không phải độ chính xác thực địa.",
                "size": 18,
                "line": 1.0,
            }
        ],
    )
    rows = [
        ["Chỉ số trên S1", "Kết quả", "Đếm", "Cách hiểu"],
        ["Sự vụ tạo / vàng", "59 / 52", "", "gộp còn thiếu"],
        ["Recall P1: tin / sự vụ", "1,0 / 1,0", "22/22 · 14/14", "S1: không sót P1"],
        ["Precision P1: tin / sự vụ", "0,55 / 0,667", "", "báo dư P1"],
        ["Đúng mức", "{{DUNG_MUC}}", "{{DUNG_MUC_DEM}} tin", "ca chờ người tính sai"],
        ["Chuyển người duyệt", "{{CHUYEN_NGUOI}}", "{{CHUYEN_NGUOI_DEM}} tin", "không tự quyết"],
        ["Gộp trùng P / R / F1", "0,958 / 0,59 / 0,73", "23/24 · 23/39 cặp", "ít gộp nhầm, sót cặp"],
        ["Xã đúng / giải được", "0,955 / 0,87", "", ""],
        ["Nhóm dễ tổn thương F1", "0,868", "", ""],
        ["Nhật ký chuỗi băm", "hợp lệ", "{{NHAT_KY_DONG}} dòng", ""],
    ]
    c = PP_ALIGN.CENTER
    table(
        s,
        MARGIN,
        2.27,
        [2.62, 1.9, 1.9, 2.23],
        rows,
        0.37,
        size=16,
        header_size=16,
        header_h=0.42,
        aligns=[PP_ALIGN.LEFT, c, c, PP_ALIGN.LEFT],
        cell_margin=0.06,
    )
    text(
        s,
        MARGIN,
        6.14,
        8.65,
        0.8,
        [
            {
                "text": "**Chưa so với làm tay:** đường chuẩn người làm tay đo ở GĐ1",
                "size": 16,
                "color": MUTED,
                "line": 1.0,
                "after": 3,
            },
            {
                "text": "Đo bằng CI trên commit {{COMMIT}} ({{NHANH}}), {{NGAY_DO}}: pytest, pnpm test, "
                "cuunan-replay --provider none",
                "size": 12,
                "color": MUTED,
                "line": 1.0,
            },
        ],
        margin=0.0,
    )
    stats = [
        (
            "{{KT_BACKEND_DAT}} · {{KT_WEB_DAT}}",
            "kiểm thử đạt: backend (thêm {{KT_BACKEND_XFAIL}} ca xfail chờ việc), web",
            1.15,
        ),
        ("0", "kết nối ra ngoài qua 698 yêu cầu API; trình duyệt: 0 (chạy thử 10/12)", 1.45),
        (
            "9",
            "lỗi an toàn tìm ra khi dò 139 tin tổng hợp (AI viết, gửi qua API), đã sửa cả 9. "
            "Kiểm hồi quy, không phải độ chính xác",
            1.85,
        ),
    ]
    y = 2.27
    x0, cw = 9.4, SLIDE_W - MARGIN - 9.4
    for big, desc, h in stats:
        box(s, x0, y, cw, h, fill=PANEL)
        box(s, x0, y, 0.08, h, fill=ACCENT)
        text(
            s,
            x0 + 0.25,
            y + 0.04,
            cw - 0.35,
            0.5,
            [{"text": big, "size": 26, "bold": True, "color": ACCENT}],
            margin=0.0,
        )
        text(
            s,
            x0 + 0.25,
            y + 0.52,
            cw - 0.35,
            h - 0.56,
            [{"text": desc, "size": 16, "line": 0.95}],
            margin=0.0,
        )
        y += h + 0.08
    return s


def s8_deploy(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, 8, "Triển khai thực tế ở cấp xã", "Tiêu chí 4.1")
    text(
        s,
        MARGIN,
        1.42,
        5.9,
        0.4,
        [{"text": "Ba chế độ chạy (thiết kế)", "size": 18, "bold": True, "color": ACCENT}],
        margin=0.0,
    )
    modes = [
        ("ONLINE", "mô hình nhỏ trên đám mây, ca khó lên mô hình lớn; che dữ liệu cá nhân trước khi gửi"),
        ("DEGRADED", "mạng yếu: chỉ văn bản ngắn lên đám mây, phần còn lại chạy cục bộ"),
        ("OFFLINE", "không dùng mạng: bộ quy tắc, mô hình cục bộ nếu có, bản đồ cục bộ. Bản demo chạy ở đây"),
    ]
    y = 1.9
    for name, desc in modes:
        on = name == "OFFLINE"
        box(
            s,
            MARGIN,
            y,
            1.55,
            0.98,
            fill=ACCENT if on else ACCENT_TINT,
            margin=0.04,
            paras=[
                {
                    "text": name,
                    "size": 18,
                    "bold": True,
                    "color": WHITE if on else ACCENT,
                    "align": PP_ALIGN.CENTER,
                }
            ],
        )
        box(
            s,
            MARGIN + 1.55,
            y,
            4.35,
            0.98,
            fill=PANEL,
            margin=0.12,
            paras=[{"text": desc, "size": 18, "line": 1.0}],
        )
        y += 1.08
    # Tiers.
    tiers = ["Nút biên xã", "Máy chủ tỉnh (trong nước)", "Cấp trên: CAP 1.2"]
    tw = [1.5, 2.2, 1.6]
    xx = MARGIN
    for i, (lab, ww) in enumerate(zip(tiers, tw, strict=True)):
        box(
            s,
            xx,
            5.25,
            ww,
            0.75,
            fill=WHITE,
            line=ACCENT,
            line_w=1.5,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.15,
            margin=0.04,
            paras=[
                {
                    "text": lab,
                    "size": 16,
                    "bold": True,
                    "color": ACCENT,
                    "align": PP_ALIGN.CENTER,
                    "line": 1.0,
                }
            ],
        )
        if i < len(tiers) - 1:
            kind = MSO_SHAPE.LEFT_RIGHT_ARROW if i == 0 else MSO_SHAPE.RIGHT_ARROW
            arrow(s, xx + ww + 0.04, 5.505, 0.27, 0.24, kind=kind)
        xx += ww + 0.35
    text(
        s,
        MARGIN,
        6.12,
        5.9,
        0.75,
        [
            {
                "text": "GĐ0 chỉ chạy OFFLINE; công tắc và chuyển chế độ tự động ở GĐ1. Đồng bộ xã–tỉnh là thiết kế.",
                "size": 16,
                "color": MUTED,
                "line": 1.0,
            }
        ],
        margin=0.0,
    )
    text(
        s,
        6.85,
        1.45,
        5.9,
        5.45,
        bullets(
            [
                "**Ai dùng:** cán bộ trực xã, chỉ huy, đội cứu hộ; người dân nhận mã theo dõi",
                "**Mỗi xã một nút biên (thiết kế):** máy mini hoặc laptop, UPS, router 4G; chạy tiếp khi mất mạng",
                "**Chi phí [Mục tiêu]:** khoảng 160 đ mỗi yêu cầu (cấu hình lai có LLM); 80–140 triệu đ một năm "
                "thí điểm một tỉnh, chưa gồm nhân sự, thiết bị nút biên, kiểm thử xâm nhập",
                "**Pháp lý:** Luật Trí tuệ nhân tạo 134/2025/QH15: AI không thay thẩm quyền quyết định. "
                "Luật 91/2025/QH15, NĐ 356/2025: lập DPIA trước thí điểm; dữ liệu lưu trong nước",
                "**Thí điểm [Mục tiêu]:** chạy bóng ở một phường hay ngập TP.HCM và một xã phía đông Đắk Lắk",
                "**Chưa có** đơn vị sử dụng; phỏng vấn cán bộ xã ở GĐ1",
            ],
            size=18,
            after=6,
        ),
    )
    return s


def s9_roadmap(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, 9, "Lộ trình: GĐ0 → Chung kết → thí điểm", "Tiêu chí 4.2")
    cols = [
        (
            "GĐ0 · Vòng Loại",
            "9–12/12/2026 · đã xong",
            True,
            [
                "S1 chạy đầu–cuối OFFLINE",
                "7 luật chính sách, nhật ký chuỗi băm",
                "{{KT_BACKEND_DAT}} + {{KT_WEB_DAT}} kiểm thử đạt",
            ],
        ),
        (
            "GĐ1 · Chung kết",
            "13/12/2026 – 08/01/2027",
            False,
            [
                "S2 giữ riêng, 300+ tin, 2 người gán nhãn",
                "Đăng nhập, phân quyền",
                "Đường chuẩn người làm tay, nháp DPIA",
                "Đo LLM cục bộ so với bộ quy tắc",
            ],
        ),
        (
            "GĐ2 · Chạy bóng",
            "Quý I–II/2027",
            False,
            [
                "Diễn tập với cán bộ thật",
                "Chạy song song 2 nơi, chỉ đề xuất",
                "Cổng: 0 vi phạm, có DPIA",
            ],
        ),
        (
            "GĐ3 · Thí điểm",
            "Mùa lũ 2027",
            False,
            [
                "Xã đầu cầu, người duyệt mọi lệnh",
                "Bắt đầu khi xếp thiếu P1 ≤ 5%",
                "Dừng nếu có sự cố nghiêm trọng",
            ],
        ),
    ]
    gap = 0.25
    w = (SLIDE_W - 2 * MARGIN - gap * 3) / 4
    hline(s, MARGIN + 0.2, 1.62, SLIDE_W - MARGIN - 0.2, color=ACCENT, width=2.5)
    x = MARGIN
    for name, when, done, items in cols:
        box(
            s,
            x + w / 2 - 0.13,
            1.49,
            0.26,
            0.26,
            fill=ACCENT if done else WHITE,
            line=ACCENT,
            shape=MSO_SHAPE.OVAL,
            line_w=2.5,
        )
        box(
            s,
            x,
            1.85,
            w,
            0.88,
            fill=ACCENT if done else ACCENT_TINT,
            margin=0.12,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            radius=0.08,
            paras=[
                {"text": name, "size": 19, "bold": True, "color": WHITE if done else ACCENT, "after": 2},
                {"text": when, "size": 16, "color": WHITE if done else INK},
            ],
        )
        text(s, x, 2.82, w, 2.4, bullets(items, size=16, after=5), margin=0.05)
        x += w + gap
    box(
        s,
        MARGIN,
        5.35,
        SLIDE_W - 2 * MARGIN,
        1.55,
        fill=PANEL,
        margin=0.15,
        paras=[
            {
                "text": "GĐ1–GĐ3 là [Mục tiêu]. Sau đó: kênh Zalo, SMS, tổng đài; liên thông 113 qua CAP 1.2.",
                "size": 18,
                "after": 3,
            },
            {
                "text": "Việc GĐ1 của 21 gói đã rà ước lượng 961,5 giờ, sức đội 520–780 giờ [Mục tiêu]: "
                "đã xếp sẵn thứ tự cắt.",
                "size": 18,
                "after": 3,
            },
            {
                # Đếm 11/12 trên các nhánh spec/*: 42 thư mục specs/NNN-* có đủ spec.md, plan.md, tasks.md
                # (F01–F28 và 14 tính năng mở rộng); chưa gộp vào nhánh tích hợp.
                "text": "Spec Kit: 28/28 tính năng lõi và 14 tính năng mở rộng đã có đặc tả, kế hoạch và "
                "danh sách việc (PR nháp, chờ gộp).",
                "size": 18,
            },
        ],
    )
    return s


def s10_end(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    frame(s, 10, "Kết luận")
    points = [
        ("Chạy đầu–cuối OFFLINE", "từ tin cầu cứu tới lệnh đã duyệt, trên một laptop"),
        ("Máy đề xuất, người quyết định", "sàn P1, cổng chính sách, nhật ký chuỗi băm"),
        ("Trung thực về số đo", "số S1 là trong mẫu; GĐ1 đo trên tập giữ riêng S2"),
    ]
    gap = 0.3
    w = (SLIDE_W - 2 * MARGIN - gap * 2) / 3
    x = MARGIN
    for i, (head, sub) in enumerate(points, 1):
        box(
            s,
            x,
            1.55,
            w,
            2.4,
            fill=PANEL,
            margin=0.2,
            anchor=MSO_ANCHOR.TOP,
            paras=[
                {"text": str(i), "size": 28, "bold": True, "color": ACCENT, "after": 4},
                {"text": head, "size": 22, "bold": True, "after": 6},
                {"text": sub, "size": 18, "color": MUTED},
            ],
        )
        x += w + gap
    text(
        s,
        MARGIN,
        4.35,
        SLIDE_W - 2 * MARGIN,
        0.9,
        [
            {
                "text": "Cảm ơn Hội đồng. Xin mời đặt câu hỏi.",
                "size": 36,
                "bold": True,
                "color": ACCENT,
                "align": PP_ALIGN.CENTER,
            }
        ],
        anchor=MSO_ANCHOR.MIDDLE,
    )
    text(
        s,
        MARGIN,
        5.4,
        SLIDE_W - 2 * MARGIN,
        1.2,
        [
            {"text": "Mã đội: DT38", "size": 20, "bold": True, "align": PP_ALIGN.CENTER, "after": 6},
            {"text": "Mã nguồn: {{LINK_REPO}}", "size": 18, "color": MUTED, "align": PP_ALIGN.CENTER},
        ],
    )
    return s


def export_pdf(pptx_path: Path, pdf_path: Path) -> None:
    """Export through PowerPoint; quit it afterwards unless the user had other presentations open."""
    import win32com.client  # pywin32, only needed for --pdf

    app = win32com.client.Dispatch("PowerPoint.Application")
    try:
        pres = app.Presentations.Open(str(pptx_path.resolve()), True, False, False)  # read-only, no window
        try:
            pres.SaveAs(str(pdf_path.resolve()), 32)  # ppSaveAsPDF
        finally:
            pres.Close()
    finally:
        if app.Presentations.Count == 0:
            app.Quit()


def write_script(path: Path) -> None:
    """Filled copy of the speaking script (outside git when names are filled)."""
    body = fill(SCRIPT_MD.read_text(encoding="utf-8"))
    head = (
        f"<!-- Bản đã điền từ trinh-bay/kich-ban-noi.md bằng build_slides.py; số đo từ commit {DO['COMMIT']}, "
        f"{DO['NGAY_DO']}. Không commit tệp này. -->\n\n"
    )
    path.write_text(head + body, encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Dựng slide Vòng Loại DT38.")
    ap.add_argument("--config", type=Path, help="tệp JSON điền token tên (cùng khóa với build_report.py)")
    ap.add_argument("--out", type=Path, default=OUT, help="tệp .pptx đầu ra")
    ap.add_argument("--script-out", type=Path, help="ghi thêm bản kịch bản nói đã điền (.md)")
    ap.add_argument("--pdf", type=Path, help="xuất thêm PDF qua PowerPoint (cần pywin32)")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.config:
        user = json.loads(args.config.read_text(encoding="utf-8"))
        unknown = set(user) - set(TOKENS) - REPORT_ONLY
        if unknown:
            raise SystemExit(f"Khóa không biết trong {args.config}: {sorted(unknown)}")
        CFG.update({k: v for k, v in user.items() if k in TOKENS})
    if args.config is None and args.out.resolve() != OUT.resolve():
        print("  Nhắc: không có --config nên token tên còn nguyên.")

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    builders = [
        s1_title,
        s2_problem,
        s3_gap,
        s4_solution,
        s5_arch,
        s6_demo,
        s7_results,
        s8_deploy,
        s9_roadmap,
        s10_end,
    ]
    notes = load_notes(SCRIPT_MD)
    for i, build in enumerate(builders, 1):
        slide = build(prs)
        slide.notes_slide.notes_text_frame.text = notes.get(i, "")
    prs.core_properties.title = "DT38 · HUIT SSIIC 2026 – Vòng Loại"
    prs.core_properties.author = "DT38"
    prs.save(args.out)
    print(f"Saved {args.out} ({len(prs.slides)} slides; số đo: commit {DO['COMMIT']}, {DO['NGAY_DO']})")
    left = [tok(k) for k in TOKENS if CFG[k] == tok(k)]
    if left:
        print("  Token còn để nguyên: " + ", ".join(left))
    if args.script_out:
        write_script(args.script_out)
        print(f"  Kịch bản đã điền: {args.script_out}")
    if args.pdf:
        export_pdf(args.out, args.pdf)
        print(f"  PDF: {args.pdf}")


if __name__ == "__main__":
    main()
