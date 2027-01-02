"""Build the Final-round slide deck (16:9) for team DT38, HUIT SSIIC 2026.

Usage (system Python with python-pptx 1.0.2 and Pillow, same as build_slides.py):

    python build_slides_chung_ket.py                         # tracked deck, name tokens {{...}} left visible
    python build_slides_chung_ket.py --anh <folder>          # refresh anh/ from chup-slide.mjs output first
    python build_slides_chung_ket.py --config ../bao-cao/bia.local.json --out <outside git>/SlideChungKet_DT38_nop.pptx \
        --script-out <outside git>/KichBanNoi_ChungKet.md --pdf <outside git>/SlideChungKet_DT38_nop.pdf

Ten slides for the talk, then four appendix slides for the questions. Speaker notes come from
kich-ban-noi-chung-ket.md (sections "## Slide N"), so the spoken script has one source.

Measured numbers that may change after the code freeze live in DO below: edit them there only.
Colours are the product's own light and dark tokens (web/src/app/tokens.css). Indigo marks what a person
decides, red marks P1; nothing else uses those two colours.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import build_slides as vong_loai
from build_slides import CFG, REPORT_ONLY, TOKENS, export_pdf, fill, load_notes, tok
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ANH = HERE / "anh"
OUT = HERE / "SlideChungKet_DT38.pptx"
SCRIPT_MD = HERE / "kich-ban-noi-chung-ket.md"

# ----------------------------------------------------------------------------- measured numbers
# Số đo sẽ lấy lại trên commit chốt ngày 05/01/2027. Chỉ sửa ở đây rồi chạy lại: slide, ghi chú và kịch bản cùng đổi.
# Nguồn hiện tại: báo cáo Chung kết (bao-cao/src/05-chuong-4.md), S1 đo ngày 02/01/2027, CI 53179865256 ở 92343919.
DO = {
    "COMMIT": "92343919",
    "NGAY_DO": "02/01/2027",
    "KT_BACKEND": "9.545",
    "KT_WEB": "1.000",
    "KT_TRINH_DUYET": "208",
    "S1_P1_THUA": "10",
    "S1_DUNG_MUC": "52/77",
    "S1_CHUYEN_NGUOI": "14/77",
    "S1_NHAT_KY": "630",
    # Lần đo một lần ngày 02/01/2027 ở a3017d8c (eval/results/2027-01-02-do-mot-lan.md). Không đo lại, không đổi số này.
    "GIU_RIENG": "19/22 sự vụ ở S2 và 11/19 ở S4",
}
vong_loai.DO.clear()
vong_loai.DO.update(DO)
CFG["TEN_SAN_PHAM"] = "Kairos"


def rgb(hex6: str) -> RGBColor:
    return RGBColor.from_string(hex6)


PAPER, SHEET, RULE, INK, SOFT = (rgb(h) for h in ("FBF8F1", "FFFDF8", "E2DBCD", "1F1C17", "4A453D"))
PANEL, BEFORE = rgb("F1ECDF"), rgb("A79F90")
HUMAN, P1, SAFE = rgb("3F3A8F"), rgb("A3262B"), rgb("00705A")
NIGHT, NIGHT_SHEET, NIGHT_RULE, NIGHT_INK, NIGHT_SOFT, NIGHT_HUMAN = (
    rgb(h) for h in ("1A1814", "2A2621", "3A352E", "EDE7DA", "C4BCAD", "A9A4F0")
)

HEAD, BODY = "Segoe UI Semibold", "Segoe UI"
W, H, M = 13.333, 7.5, 0.7
TALK = 10  # slide nói; sau đó là phụ lục


# ----------------------------------------------------------------------------- helpers
def _para(tf, p, first):
    if isinstance(p, str):
        p = {"t": p}
    para = tf.paragraphs[0] if first else tf.add_paragraph()
    para.alignment = p.get("align", PP_ALIGN.LEFT)
    para.line_spacing = p.get("line", 1.08)
    para.space_before, para.space_after = Pt(p.get("before", 0)), Pt(p.get("after", 0))
    for i, part in enumerate(re.split(r"\*\*", p["t"])):
        if part:
            run = para.add_run()
            run.text = fill(part)
            heavy = p.get("b", False) or i % 2 == 1
            run.font.name = HEAD if heavy else BODY
            run.font.size = Pt(p.get("s", 18))
            run.font.italic = p.get("i", False)
            run.font.color.rgb = p.get("c", INK)


def put(tf, paras, anchor=MSO_ANCHOR.TOP, pad=(0.0, 0.0)):
    tf.word_wrap, tf.auto_size, tf.vertical_anchor = True, MSO_AUTO_SIZE.NONE, anchor
    tf.margin_left = tf.margin_right = Inches(pad[0])
    tf.margin_top = tf.margin_bottom = Inches(pad[1])
    for i, p in enumerate(paras if isinstance(paras, list) else [paras]):
        _para(tf, p, i == 0)


def text(s, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP):
    shp = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    put(shp.text_frame, paras, anchor)
    return shp


def card(
    s,
    x,
    y,
    w,
    h,
    fill_=SHEET,
    line=RULE,
    paras=None,
    anchor=MSO_ANCHOR.TOP,
    pad=(0.2, 0.15),
    r=0.09,
    dash=False,
):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.shadow.inherit = False
    shp.adjustments[0] = min(0.5, r / min(w, h))
    if fill_ is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb, shp.line.width = line, Pt(1)
        if dash:
            shp.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if paras:
        put(shp.text_frame, paras, anchor, pad)
    return shp


def line(s, x1, y1, x2, y2, color=RULE, w=1.0, head=False):
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb, ln.line.width = color, Pt(w)
    ln._element.remove(ln._element.find(qn("p:style")))  # kiểu mặc định kèm bóng mờ
    if head:
        ln_el = ln.line._get_or_add_ln()
        ln_el.append(ln_el.makeelement(qn("a:tailEnd"), {"type": "triangle"}))
    return ln


def image(s, name, x, y, w=None, h=None, alt="", border=RULE):
    """Ảnh vừa khung (w, h), giữ tỷ lệ, neo góc trên trái."""
    path = ANH / name
    with Image.open(path) as im:
        iw, ih = im.size
    k = min(v for v in ((w / iw) if w else None, (h / ih) if h else None) if v)
    pic = s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(iw * k), Inches(ih * k))
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    if border is not None:
        pic.line.color.rgb, pic.line.width = border, Pt(1)
    return iw * k, ih * k


def _bottom_border(cell, color, w):
    """Chỉ kẻ cạnh dưới của ô; python-pptx chưa có hàm cho việc này."""
    pr = cell._tc.get_or_add_tcPr()
    for side in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        ln = pr.makeelement(qn(side), {"w": str(int(Pt(w))) if side == "a:lnB" else "0"})
        if side == "a:lnB":
            fill_el = ln.makeelement(qn("a:solidFill"), {})
            fill_el.append(fill_el.makeelement(qn("a:srgbClr"), {"val": str(color)}))
            ln.append(fill_el)
        else:
            ln.append(ln.makeelement(qn("a:noFill"), {}))
        pr.append(ln)
    pr.append(pr.makeelement(qn("a:noFill"), {}))


def table(s, x, y, widths, rows, row_h, size=16, head_size=13, strong=()):
    """Bảng thật của PowerPoint, chỉ có đường kẻ ngang; hàng đầu là nhãn cột."""
    shp = s.shapes.add_table(
        len(rows),
        len(widths),
        Inches(x),
        Inches(y),
        Inches(sum(widths)),
        Inches(0.42 + row_h * (len(rows) - 1)),
    )
    tbl = shp.table
    tbl.horz_banding = False
    shp._element.find(
        ".//" + qn("a:tableStyleId")
    ).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # không kiểu, không lưới
    for j, w in enumerate(widths):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(0.42 if i == 0 else row_h)
        for j, value in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_left, cell.margin_right, cell.margin_top, cell.margin_bottom = 0, Inches(0.2), 0, 0
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            style = (
                {"t": value, "s": head_size, "c": SOFT}
                if i == 0
                else {"t": value, "s": size, "b": j in strong}
            )
            _para(cell.text_frame, style, True)
            _bottom_border(cell, SOFT if i == 0 else RULE, 1.25 if i == 0 else 0.75)


def slide(prs, title, n, dark=False):
    """Khung chung: nền, tiêu đề là ô tiêu đề thật của PowerPoint, chân trang."""
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = NIGHT if dark else PAPER
    t = s.shapes.title
    t.left, t.top, t.width, t.height = (Inches(v) for v in (M, 0.45, W - 2 * M, 0.8))
    put(
        t.text_frame,
        {"t": title, "s": 34, "b": True, "c": NIGHT_INK if dark else INK, "line": 1.0},
        MSO_ANCHOR.MIDDLE,
    )
    if n == 1:
        return s
    soft = NIGHT_SOFT if dark else SOFT
    where = f"{n} / {TALK}" if n <= TALK else f"Phụ lục {n - TALK}"
    text(s, M, 7.02, 6, 0.3, {"t": "Kairos · DT38 · HUIT SSIIC 2026", "s": 12, "c": soft})
    text(s, W - M - 2, 7.02, 2, 0.3, {"t": where, "s": 12, "c": soft, "align": PP_ALIGN.RIGHT})
    return s


def source(s, t, dark=False, y=6.62, w=None):
    text(
        s, M, y, w or W - 2 * M, 0.34, {"t": t, "s": 12, "c": NIGHT_SOFT if dark else SOFT}, MSO_ANCHOR.MIDDLE
    )


# ----------------------------------------------------------------------------- images
def _save(im: Image.Image, name: str, width: int) -> None:
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.convert("RGB").quantize(256, dither=Image.Dither.NONE).save(ANH / name, optimize=True)


def prepare(raw: Path) -> None:
    """Cắt ảnh của chup-slide.mjs (khung nhìn 1440×810, hai điểm ảnh mỗi px) thành các ảnh dùng trên slide."""
    ANH.mkdir(exist_ok=True)

    def crop(name, x1, y1, x2, y2):
        im = Image.open(raw / f"{name}.png")
        return im.crop((round(x1 * 2), round(y1 * 2), round(x2 * 2), round(y2 * 2)))

    _save(crop("ban-truc-toi", 760, 0, 1440, 810), "bia.png", 1360)
    _save(Image.open(raw / "phuong-an-toi.png"), "demo.png", 1920)
    recall = Image.open(raw / "thu-hoi.png").convert("RGB")
    padded = Image.new(
        "RGB", (recall.width + 56, recall.height + 20), recall.getpixel((recall.width // 2, 4))
    )
    padded.paste(recall.crop((0, 0, recall.width, recall.height - 4)), (28, 10))
    _save(padded, "thu-hoi.png", 900)
    _save(
        Image.open(raw / "ban-113.png").crop((14, 128, 634, 612)), "ban-113.png", 900
    )  # phần "Bên nhận đọc được"
    ticket = Image.open(raw / "phieu-giam-khao.png")
    _save(
        ticket.crop((0, round(ticket.height * 0.4385), ticket.width, round(ticket.height * 0.946))),
        "ly-do.png",
        798,
    )


def brand_mark(dark: bool) -> str:
    """Dấu Kairos (web/src/components/brand-mark.tsx) vẽ lại thành PNG nền trong."""
    name, k = f"dau-{'toi' if dark else 'sang'}.png", 32
    im = Image.new("RGBA", (32 * k, 32 * k))
    d = ImageDraw.Draw(im)
    ink, dot = (
        ((0xED, 0xE7, 0xDA, 255), (0xA9, 0xA4, 0xF0, 255))
        if dark
        else ((0x1F, 0x1C, 0x17, 255), (0x3F, 0x3A, 0x8F, 255))
    )
    d.pieslice((4 * k, 4 * k, 28 * k, 28 * k), 0, 270, fill=ink)
    d.ellipse((8 * k, 8 * k, 24 * k, 24 * k), fill=(0, 0, 0, 0))
    d.ellipse((20 * k, 4 * k, 28 * k, 12 * k), fill=dot)
    im.resize((512, 512), Image.LANCZOS).save(ANH / name, optimize=True)
    return name


# ----------------------------------------------------------------------------- the talk
def s1_cover(prs):
    s = slide(prs, "Kairos", 1, dark=True)
    image(
        s,
        "bia.png",
        W - 6.3,
        0,
        h=H,
        alt="Bàn trực Kairos, nền tối: bản đồ xã Hòa Thịnh và phiếu một sự vụ P1",
        border=None,
    )
    image(s, brand_mark(True), M, 0.95, h=0.85, alt="Dấu Kairos", border=None)
    t = s.shapes.title
    t.left, t.top, t.width, t.height = (Inches(v) for v in (M + 1.05, 0.8, 5, 1.15))
    t.text_frame.paragraphs[0].runs[0].font.size = Pt(60)
    text(
        s,
        M,
        2.35,
        5.75,
        1.9,
        {
            "t": "Bàn trực xã trong lũ: đọc tin kêu cứu, xếp mức, đề xuất đội. Người chỉ huy duyệt từng lệnh.",
            "s": 24,
            "c": NIGHT_INK,
            "line": 1.15,
        },
    )
    text(s, M, 4.45, 5.75, 0.75, {"t": "{{TEN_DE_TAI}}", "s": 16, "c": NIGHT_HUMAN})
    team = [{"t": tok(f"SV{k}"), "s": 13, "c": NIGHT_SOFT} for k in range(1, 6) if CFG[f"SV{k}"]]
    text(s, M, 5.2, 5.75, 1.3, team)
    text(s, M, 6.55, 5.75, 0.3, {"t": "Giảng viên hướng dẫn: {{GVHD}}", "s": 13, "c": NIGHT_SOFT})
    return s


def s2_problem(prs):
    s = slide(prs, "Năm tin trong 22 giờ, cùng một nhà", 2)
    rows = [
        (
            "21:35",
            "Cuu voi. 2 me con dang ngoi tren mai nha, nuoc ngap het nha roi. Hoa Thinh gan cho. Dt con 5% pin",
            "Người trong nhà",
            None,
        ),
        (
            "00:15",
            "Chị e với bé 4 tuổi ngồi trên mái nhà từ 9h tối tới giờ, nhà gần chợ Hòa Thịnh, Tây Hòa.",
            "Người thân",
            None,
        ),
        (
            "13:20",
            "Em gái tôi và cháu 4 tuổi đã ngồi trên mái nhà 16 tiếng. Cháu bị lạnh, run, môi tím tái.",
            "Người thân, tin nặng hơn",
            None,
        ),
        (
            "14:55",
            "Chị em với bé được ca nô bộ đội đưa vô trường học rồi. Mọi người đừng share bài cũ nữa nha.",
            "Đã được cứu",
            SAFE,
        ),
        (
            "19:40",
            "CẦN CỨU GẤP!!! 2 mẹ con ngồi trên mái nhà gần chợ Hòa Thịnh, điện thoại sắp hết pin.",
            "Tin cũ, chia sẻ lại",
            P1,
        ),
    ]
    y = 1.5
    for when, body, who, color in rows:
        text(s, M, y + 0.1, 0.95, 0.4, {"t": when, "s": 18, "b": True, "c": color or INK})
        card(
            s,
            M + 1.0,
            y,
            6.9,
            0.84,
            paras=[{"t": body, "s": 14, "line": 1.05}],
            anchor=MSO_ANCHOR.MIDDLE,
            pad=(0.18, 0.05),
        )
        text(
            s,
            M + 8.02,
            y,
            0.95,
            0.84,
            {"t": who, "s": 12, "c": color or SOFT, "b": color is not None, "line": 1.0},
            MSO_ANCHOR.MIDDLE,
        )
        y += 0.98
    x, w = 10.05, W - M - 10.05
    for yy, big, small in (
        (1.45, "75/301", "xã, phường vùng lũ mất mạng truyền số liệu chuyên dùng"),
        (3.1, "1,2 triệu", "khách hàng mất điện trong cùng đợt lũ tháng 11/2025"),
        (4.75, "3.321", "xã sau sắp xếp, trong khi người dân vẫn viết tên xã cũ"),
    ):
        text(s, x, yy, w, 0.65, {"t": big, "s": 36, "b": True}, MSO_ANCHOR.MIDDLE)
        text(s, x, yy + 0.66, w, 0.8, {"t": small, "s": 14, "c": SOFT})
    source(
        s,
        "Năm tin là dữ liệu tổng hợp của kịch bản S1, có rút gọn. Số liệu: VietTimes; VnEconomy (tài liệu [5], [8] của báo cáo).",
    )
    return s


def s3_solution(prs):
    s = slide(prs, "Máy đọc và đề xuất, người chỉ huy quyết định", 3)
    w, gap, y, h = 2.2, 0.235, 1.95, 3.1
    cols = [
        (
            "Tin đến",
            [
                {
                    "t": "“nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi”",
                    "s": 16,
                    "line": 1.15,
                }
            ],
        ),
        (
            "Hiểu",
            [
                {"t": "4 người", "s": 16, "after": 8},
                {"t": "Có trẻ sơ sinh", "s": 16, "after": 8},
                {"t": "Mắc kẹt, nước chưa rút", "s": 16, "after": 8},
                {"t": "Xã Hòa Mỹ, tên cũ Hòa Mỹ Đông", "s": 16},
            ],
        ),
        (
            "Xếp mức",
            [
                {"t": "P1", "s": 36, "b": True, "c": P1, "line": 1.0, "after": 6},
                {"t": "Hai luật tính mạng cùng kích hoạt, lý do hiện trên phiếu", "s": 16},
            ],
        ),
        (
            "Đề xuất đội",
            [
                {"t": "So phương tiện, sức chở, giờ tới nơi", "s": 16, "after": 8},
                {"t": "Thiếu đội thì báo thiếu", "s": 16},
            ],
        ),
        (
            "Duyệt",
            [
                {"t": "Duyệt, đổi đội hoặc từ chối từng lệnh", "s": 16, "after": 8, "c": SHEET},
                {"t": "Chưa duyệt thì chưa đội nào có lệnh", "s": 16, "c": SHEET},
            ],
        ),
    ]
    text(s, M, 1.45, 4 * w + 3 * gap, 0.35, {"t": "Máy làm", "s": 14, "c": SOFT})
    text(s, M + 4 * (w + gap), 1.45, w, 0.35, {"t": "Người chỉ huy làm", "s": 14, "c": HUMAN, "b": True})
    for i, (name, body) in enumerate(cols):
        x, human = M + i * (w + gap), i == 4
        head = {"t": name, "s": 20, "b": True, "after": 10, "c": SHEET if human else INK}
        card(
            s, x, y, w, h, HUMAN if human else SHEET, None if human else RULE, [head, *body], pad=(0.18, 0.2)
        )
        if i:
            line(s, x - gap + 0.02, y + h / 2, x - 0.02, y + h / 2, INK, 1.5, head=True)
    for i, (a, b) in enumerate(
        (
            (
                "Không chắc thì hỏi người",
                "Tin mơ hồ, thiếu vị trí được chuyển cho người trực, máy không đoán.",
            ),
            ("Chỉ con người hạ được P1", "Máy, mô hình hay vai trò khác đều bị luật chính sách chặn."),
            ("Sửa nhật ký là bị lộ", "Mỗi bước của máy và người nằm trong một chuỗi băm kiểm được."),
        )
    ):
        x = M + i * 4.03
        text(s, x, 5.4, 3.75, 0.4, {"t": a, "s": 18, "b": True})
        text(s, x, 5.8, 3.75, 0.8, {"t": b, "s": 15, "c": SOFT})
    return s


def s4_architecture(prs):
    s = slide(prs, "Chạy trọn trên một laptop, không cần mạng", 4)
    # Kênh vào
    for i, (t, dash) in enumerate(
        (
            ("Cổng web cho người dân", False),
            ("Bàn trực nhập hộ cuộc gọi", False),
            ("Phát lại kịch bản", False),
            ("Zalo, Telegram, SMS: mới chạy với máy chủ giả lập", True),
        )
    ):
        card(
            s,
            M,
            1.6 + i * 1.02,
            2.35,
            0.86,
            None if dash else SHEET,
            SOFT if dash else RULE,
            [{"t": t, "s": 14, "c": SOFT if dash else INK}],
            MSO_ANCHOR.MIDDLE,
            (0.15, 0.05),
            dash=dash,
        )
    line(s, M + 2.42, 3.1, M + 2.83, 3.1, INK, 1.5, head=True)
    # Máy trực
    x0, x1 = M + 2.9, W - M
    card(s, x0, 1.6, x1 - x0, 3.92, PANEL, None)
    text(s, x0 + 0.25, 1.7, 5, 0.35, {"t": "Một máy trực ở xã", "s": 14, "b": True})
    steps = [
        ("Tách số điện thoại", "cất kho riêng, chỉ để lại mã"),
        ("Trích xuất, tìm xã", "bộ quy tắc, Pydantic, bảng xã cũ và mới"),
        ("Gộp tin cùng nhà", "điểm gộp có lý do"),
        ("Xếp mức", "luật tính mạng, điểm, bộ soát thống kê"),
        ("Lập phương án", "bộ giải VROOM"),
    ]
    gap = 0.26
    w = (x1 - x0 - 0.5 - 4 * gap) / 5
    for i, (a, b) in enumerate(steps):
        x = x0 + 0.25 + i * (w + gap)
        card(
            s,
            x,
            2.15,
            w,
            1.45,
            SHEET,
            RULE,
            [
                {"t": a, "s": 14, "b": True, "after": 3, "line": 1.0},
                {"t": b, "s": 12, "c": SOFT, "line": 1.0},
            ],
            MSO_ANCHOR.MIDDLE,
            (0.12, 0.05),
        )
        if i:
            line(s, x - gap + 0.02, 2.87, x - 0.02, 2.87, INK, 1.25, head=True)
    card(
        s,
        x0 + 0.25,
        3.78,
        5 * w + 4 * gap,
        0.55,
        HUMAN,
        None,
        [
            {
                "t": "Hai điểm dừng chờ người: xem lại sự vụ, duyệt phương án (LangGraph)",
                "s": 14,
                "b": True,
                "c": SHEET,
                "align": PP_ALIGN.CENTER,
            }
        ],
        MSO_ANCHOR.MIDDLE,
        (0.1, 0.02),
    )
    half = (5 * w + 4 * gap - 0.3) / 3
    for i, (a, b) in enumerate(
        (
            ("15 luật chính sách", "kiểm ở máy chủ"),
            ("Nhật ký chuỗi băm", "sửa một dòng là bị phát hiện"),
            ("SQLite trên đĩa", "tắt ngang, mở lại làm tiếp"),
        )
    ):
        card(
            s,
            x0 + 0.25 + i * (half + 0.15),
            4.48,
            half,
            0.86,
            SHEET,
            RULE,
            [{"t": a, "s": 14, "b": True, "line": 1.0}, {"t": b, "s": 12, "c": SOFT, "line": 1.0}],
            MSO_ANCHOR.MIDDLE,
            (0.15, 0.03),
        )
    for i, (a, b) in enumerate(
        (
            ("Giao diện", "Next.js, React, MapLibre với nền bản đồ PMTiles nằm sẵn trên máy"),
            ("Máy chủ", "Python 3.12, FastAPI, LangGraph, Pydantic, luồng sự kiện SSE"),
            ("Mô hình ngôn ngữ", "Tùy chọn, không bật khi trình diễn và không bao giờ đặt mức ưu tiên"),
        )
    ):
        x = M + i * 4.03
        text(s, x, 5.75, 3.75, 0.35, {"t": a, "s": 16, "b": True})
        text(s, x, 6.1, 3.75, 0.7, {"t": b, "s": 14, "c": SOFT})
    return s


def s5_demo(prs):
    s = slide(prs, "Demo trực tiếp", 5, dark=True)
    items = [
        ("Một tin thầy cô đọc", "Không dấu, tên xã cũ vẫn ra đúng xã, đúng mức, có lý do."),
        ("Bốn tin, một sự vụ", "Nhiều người báo cùng một nhà, bàn trực thấy một phiếu."),
        ("Chỉ huy bấm thì đội mới đi", "Cán bộ trực bấm duyệt sẽ bị chặn."),
        ("Chữ Offline ở góc phải", "Không yêu cầu nào ra khỏi máy này."),
    ]
    for i, (a, b) in enumerate(items):
        y = 1.65 + i * 1.22
        text(s, M, y, 4.0, 0.4, {"t": a, "s": 20, "b": True, "c": NIGHT_INK})
        text(s, M, y + 0.42, 4.0, 0.7, {"t": b, "s": 15, "c": NIGHT_SOFT})
    image(
        s,
        "demo.png",
        5.05,
        1.65,
        w=W - M - 5.05,
        alt="Màn Điều động: 18 lệnh chờ người chỉ huy duyệt",
        border=NIGHT_RULE,
    )
    source(
        s,
        "Mọi tin, hộ và đội trong demo là dữ liệu tổng hợp, dựng theo diễn biến lũ phía đông Đắk Lắk tháng 11/2025.",
        dark=True,
    )
    return s


def s6_features(prs):
    s = slide(prs, "Phần làm thêm sau Vòng Loại", 6)
    w = 3.7
    xs = [M, M + 4.12, M + 8.24]
    heads = (
        (
            "Thu hồi lệnh, nhắc đội im lặng",
            "Đội chưa bấm Nhận sau 10 phút thì bàn trực được nhắc gọi. Chỉ huy thu hồi, sự vụ về lại hàng chờ, giữ nguyên P1.",
        ),
        (
            "Thẻ gửi 113, bản mô phỏng",
            "Đúng bảy trường, không số điện thoại, có người duyệt mới gửi. Chưa nối với tổng đài nào.",
        ),
        (
            "Báo cáo sau buổi diễn tập",
            "Máy tự chỉ ra chỗ mình sai: cặp gộp nhầm, tin trùng bỏ sót, P1 xếp thấp.",
        ),
    )
    for x, (a, b) in zip(xs, heads, strict=True):
        text(s, x, 1.5, w, 0.4, {"t": a, "s": 18, "b": True})
        text(s, x, 1.92, w, 1.15, {"t": b, "s": 14, "c": SOFT})
    image(s, "thu-hoi.png", xs[0], 3.2, w=w, h=3.05, alt="Khung thu hồi lệnh với lý do bắt buộc")
    image(s, "ban-113.png", xs[1], 3.2, w=w, h=3.05, alt="Bảy trường mà bàn 113 mô phỏng đọc được")
    for i, (a, b) in enumerate(
        (
            ("0 trên 16", "sự vụ P1 bị xếp thấp"),
            ("1 cặp", "tin của hai hộ bị gộp nhầm"),
            ("16 cặp", "tin cùng hộ bị bỏ sót, 4 cặp đã có cờ"),
        )
    ):
        y = 3.2 + i * 0.98
        text(s, xs[2], y, 1.45, 0.8, {"t": a, "s": 20, "b": True}, MSO_ANCHOR.MIDDLE)
        text(s, xs[2] + 1.45, y, w - 1.45, 0.8, {"t": b, "s": 14, "c": SOFT}, MSO_ANCHOR.MIDDLE)
        line(s, xs[2], y + 0.9, xs[2] + w, y + 0.9)
    source(
        s,
        "Còn có: đợt điểm danh an toàn (im lặng không tính là an toàn), tổng quan theo xã, tải báo cáo gửi cấp trên và bản tin CAP.",
    )
    return s


def s7_result(prs):
    s = slide(prs, "Bỏ sót ca cấp cứu giảm từ 37% xuống 8%", 7)
    data = CategoryChartData()
    data.categories = ["Quy tắc trước đó", "Thêm quy tắc cho lời kể", "Thêm bộ soát thống kê"]
    data.add_series("Ca cấp cứu bị bỏ sót (%)", (36.7, 19.2, 8.3))
    gf = s.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(M), Inches(1.95), Inches(6.9), Inches(4.45), data
    )
    gf._element.nvGraphicFramePr.cNvPr.set(
        "descr", "Biểu đồ cột: 36,7%, 19,2%, 8,3% ca cấp cứu bị bỏ sót trên 120 tin"
    )
    ch = gf.chart
    ch.has_legend, ch.has_title = False, False
    ch.font.name, ch.font.size, ch.font.color.rgb = BODY, Pt(14), SOFT
    va, ca = ch.value_axis, ch.category_axis
    va.visible, va.has_major_gridlines, va.minimum_scale, va.maximum_scale = False, False, 0, 46
    ca.format.line.color.rgb = SOFT
    ca.has_major_gridlines = False
    plot = ch.plots[0]
    plot.gap_width = 70
    for i, label in enumerate((("36,7%", "44 trên 120"), ("19,2%", "23 trên 120"), ("8,3%", "10 trên 120"))):
        pt = plot.series[0].points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = INK if i == 2 else BEFORE
        dl = pt.data_label
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
        for k, (part, size, color) in enumerate(((label[0], 22, INK), (label[1], 13, SOFT))):
            para = dl.text_frame.paragraphs[0] if k == 0 else dl.text_frame.add_paragraph()
            run = para.add_run()
            run.text = part
            run.font.name, run.font.size, run.font.color.rgb = HEAD if k == 0 else BODY, Pt(size), color
    text(
        s,
        M,
        1.45,
        6.9,
        0.4,
        {"t": "Tin cấp cứu bị xếp xuống P2 hoặc P3, trên 120 tin viết mới, chấm một lần", "s": 14, "c": SOFT},
    )
    x, w = 8.25, W - M - 8.25
    blocks = (
        (
            "Mười ca vẫn lọt",
            "Tám ca nằm ở P2 nên vẫn có trong hàng đợi. Khoảng tin cậy 95% của tỷ lệ bỏ sót: 4,6–14,7%.",
        ),
        (
            "Cái giá: người trực đọc nhiều hơn",
            "Tin vô hại phải nhờ người đọc tăng từ 17 lên 27 trên 80. Tin vô hại bị xếp nhầm P1 giảm từ 25 xuống 17.",
        ),
        (
            "Tin do AI viết, nhãn chưa ai rà",
            "Người hoảng loạn thật viết khác. Trên tin thật, tỷ lệ bỏ sót nhiều khả năng cao hơn.",
        ),
    )
    for i, (a, b) in enumerate(blocks):
        y = 1.5 + i * 1.68
        text(s, x, y, w, 0.4, {"t": a, "s": 18, "b": True})
        text(s, x, y + 0.42, w, 1.15, {"t": b, "s": 15, "c": SOFT})
    source(
        s,
        "240 tin tổng hợp do hai mô hình AI viết, không xem bộ quy tắc: 120 cấp cứu, 80 vô hại, 40 mơ hồ. Đo ngày 25/12/2026.",
    )
    return s


def s8_numbers(prs):
    s = slide(prs, "Các phép đo khác, trước và sau", 8)
    rows = [
        ["", "Trước khi sửa", "Bản Chung kết", "Đo thế nào"],
        [
            "Gộp nhầm hai nhà khác nhau",
            "14/16 cặp",
            "0/16 cặp",
            "Cặp tin viết mới, chạy một lần; gộp đúng giảm từ 11 xuống 8 trên 14",
        ],
        [
            "Tin xếp thừa lên P1",
            "18 tin",
            "{{S1_P1_THUA}} tin",
            "Kịch bản S1, 77 tin, số trong mẫu; 22/22 tin P1 đều được nhận ra",
        ],
        [
            "P1 chờ đội tới, trung bình",
            "30,3 phút",
            "27,5 phút",
            "60 tình huống tổng hợp; giảm 2,8 phút, khoảng tin cậy 0,7–5,5",
        ],
        [
            "Chạy 72 giờ không mạng",
            "chưa thử",
            "879/879 tin",
            "Giờ mô phỏng; tắt ngang giữa chừng, 0 tin mất, 0 kết nối ra ngoài",
        ],
        [
            "Kiểm thử máy chủ",
            "1.125 ca",
            "{{KT_BACKEND}} ca",
            "Thêm {{KT_WEB}} ca web và {{KT_TRINH_DUYET}} ca trình duyệt, đều đạt trên CI",
        ],
    ]
    table(s, M, 1.42, [3.35, 1.85, 2.1, 4.63], rows, 0.69, size=16, strong=(0, 2))
    card(
        s,
        M,
        5.58,
        W - 2 * M,
        0.92,
        PANEL,
        None,
        [
            {
                "t": "**Tập giữ riêng, không đạt: xếp P1 ngay {{GIU_RIENG}}, mục tiêu 95%.** Chuyển người trực 2 và 7, xếp thấp 1 và 1. "
                "Năm tin P1 thật mang cờ nghi, không được xếp P1: chạm điều kiện dừng an toàn. Cả năm tới tay người trực. "
                "Đo một lần; nhãn do AI gán, chưa có người thứ hai rà.",
                "s": 14,
            }
        ],
        MSO_ANCHOR.MIDDLE,
        (0.25, 0.05),
    )
    source(
        s,
        "Mọi số trên dữ liệu tổng hợp. S1 và kiểm thử: {{NGAY_DO}}, commit {{COMMIT}}. Cột trước của S1 và kiểm thử là bản Vòng Loại. Tập giữ riêng: commit a3017d8c.",
    )
    return s


def s9_next(prs):
    s = slide(prs, "Ba bước tới một xã thật", 9)
    w, gap, y, h = 3.72, 0.385, 1.5, 2.6
    stages = (
        (
            "Quý I–II/2027",
            "Diễn tập trên bàn",
            "Cùng cán bộ và đội trưởng thật. Phát lại tin lưu trữ của các đợt lũ trước.",
        ),
        (
            "Từ tháng 5/2027",
            "Chạy bóng",
            "Một phường hay ngập ở TP. Hồ Chí Minh. Máy chỉ đề xuất, không ai làm theo; đo số ca bỏ sót.",
        ),
        (
            "Tháng 9–12/2027",
            "Thí điểm",
            "Dùng thật tại một xã phía đông Đắk Lắk trong mùa lũ. Từng lệnh vẫn có người duyệt.",
        ),
    )
    for i, (when, what, body) in enumerate(stages):
        x = M + i * (w + gap)
        card(
            s,
            x,
            y,
            w,
            h,
            SHEET,
            RULE,
            [
                {"t": when, "s": 14, "c": SOFT, "after": 4},
                {"t": what, "s": 22, "b": True, "after": 8},
                {"t": body, "s": 16},
            ],
            pad=(0.25, 0.22),
        )
        if i:
            line(s, x - gap + 0.03, y + h / 2, x - 0.03, y + h / 2, INK, 1.75, head=True)
    card(
        s,
        M,
        4.42,
        W - 2 * M,
        0.66,
        HUMAN,
        None,
        [
            {
                "t": "Chỉ đi tiếp khi xếp thiếu P1 không quá 5%, không vi phạm chính sách, hồ sơ dữ liệu cá nhân đã duyệt",
                "s": 16,
                "b": True,
                "c": SHEET,
                "align": PP_ALIGN.CENTER,
            }
        ],
        MSO_ANCHOR.MIDDLE,
        (0.25, 0.05),
    )
    for i, (a, b) in enumerate(
        (
            ("Hôm nay chưa có", "Tin thật, cán bộ xã dùng thử, kết nối thật với Zalo, SMS, 112 hay 113."),
            (
                "Ai dùng, ai trả",
                "Ban Chỉ huy Phòng thủ dân sự xã dùng. Nhóm giả định tỉnh trả, chưa ai xác nhận.",
            ),
            (
                "Chi phí một tỉnh, một năm",
                "80–140 triệu đồng cho hạ tầng và AI, chưa gồm nhân sự. Ước tính của nhóm.",
            ),
        )
    ):
        x = M + i * (w + gap)
        text(s, x, 5.45, w, 0.35, {"t": a, "s": 16, "b": True})
        text(s, x, 5.8, w, 0.85, {"t": b, "s": 14, "c": SOFT})
    source(s, "Mốc thời gian, ngưỡng và chi phí là mục tiêu của nhóm, chưa có đơn vị nào cam kết.", y=6.66)
    return s


def s10_end(prs):
    s = slide(prs, "Ai cần cứu trước, đội nào đang đi, vì sao quyết như vậy", 10, dark=True)
    t = s.shapes.title
    t.top, t.width, t.height = Inches(1.75), Inches(9.6), Inches(1.9)
    t.text_frame.paragraphs[0].runs[0].font.size = Pt(44)
    image(s, "dau-toi.png", M, 0.75, h=0.7, alt="Dấu Kairos", border=None)
    text(
        s,
        M,
        3.95,
        9.0,
        1.1,
        [
            {
                "t": "Kairos giúp bàn trực xã trả lời ba câu đó, kể cả khi mất mạng.",
                "s": 22,
                "c": NIGHT_SOFT,
                "after": 4,
            },
            {"t": "Bổ sung cho 112 và 113, không thay thế.", "s": 22, "c": NIGHT_SOFT},
        ],
    )
    text(
        s,
        M,
        5.45,
        9.0,
        0.4,
        {"t": "Cảm ơn thầy cô. Nhóm xin nghe câu hỏi.", "s": 20, "b": True, "c": NIGHT_INK},
    )
    text(s, M, 5.95, 9.0, 0.35, {"t": "Mã nguồn: {{LINK_REPO}}", "s": 14, "c": NIGHT_HUMAN})
    return s


# ----------------------------------------------------------------------------- appendix, for questions
def p1_s1(prs):
    s = slide(prs, "Kết quả đầy đủ trên kịch bản S1", 11)
    rows = [
        ["Chỉ số", "Vòng Loại", "Chung kết", "Tử số trên mẫu số", "Khoảng tin cậy 95%"],
        ["Nhận ra P1, theo tin", "1,0", "1,0", "22/22", "0,85–1,00"],
        ["Đúng khi gọi là P1, theo tin", "0,55", "0,688", "22/32", "0,51–0,82"],
        ["Đúng mức ưu tiên", "0,519", "0,675", "{{S1_DUNG_MUC}}", "0,57–0,77"],
        ["Chuyển cho người duyệt", "0,143", "0,182", "{{S1_CHUYEN_NGUOI}}", "0,11–0,28"],
        ["Gộp đúng, theo cặp tin", "0,958", "0,958", "23/24", "0,80–0,99"],
        ["Tìm ra tin trùng, theo cặp tin", "0,59", "0,59", "23/39", "0,43–0,73"],
        ["Đúng xã mới", "0,955", "0,955", "64/67", "0,88–0,98"],
    ]
    table(s, M, 1.45, [4.0, 1.75, 1.75, 2.35, 2.08], rows, 0.58, size=16, strong=(2,))
    source(
        s,
        "77 tin tổng hợp, Offline, {{NGAY_DO}}; bật hay tắt bộ soát thống kê đều như nhau. Số trong mẫu, nhãn chưa có người rà độc lập.",
    )
    return s


def p2_scoring(prs):
    s = slide(prs, "Một mức ưu tiên được tính ra sao", 12)
    iw, _ = image(
        s,
        "ly-do.png",
        M,
        1.45,
        h=5.05,
        alt="Thẻ Lý do của phiếu: hai luật tính mạng, điểm 79 trên 100 theo sáu tiêu chí",
    )
    x = M + iw + 0.6
    w = W - M - x
    for i, (a, b) in enumerate(
        (
            (
                "1. Luật tính mạng đi trước",
                "Mắc kẹt khi nước chưa rút, trẻ sơ sinh trong vùng nước, cần cấp cứu: trúng một luật là P1, không cần điểm.",
            ),
            (
                "2. Điểm sáu tiêu chí",
                "Nguy hiểm tính mạng, nhóm dễ tổn thương, thời gian chờ, nguy cơ xấu đi, số người, mức cô lập. Từ 40 điểm là P2; từ 65 mà không trúng luật nào thì chờ người xem. Trọng số do nhóm đặt, chưa hiệu chỉnh cùng cán bộ.",
            ),
            (
                "3. Bộ soát thống kê",
                "Mô hình hồi quy 118 KB, chạy trên máy. Chỉ có một quyền: thấy tin đang xếp P3 giống tin kể người gặp nguy thì chuyển người đọc.",
            ),
            (
                "4. Không chắc thì chuyển người",
                "Thiếu vị trí, tin mâu thuẫn hay kêu cứu mà không rõ chuyện gì thì người trực quyết.",
            ),
        )
    ):
        y = (1.45, 2.7, 4.2, 5.45)[i]
        text(s, x, y, w, 0.38, {"t": a, "s": 18, "b": True})
        text(s, x, y + 0.4, w, 0.85, {"t": b, "s": 14, "c": SOFT})
    return s


def p3_safety(prs):
    s = slide(prs, "Ai được làm gì, và bị chặn ở đâu", 13)
    rows = [
        ["Việc", "Ai được làm", "Luật chặn phần còn lại"],
        ["Giao nhiệm vụ cho đội", "Người chỉ huy, với phương án đã duyệt", "POL-004, trả lỗi 403"],
        ["Hạ mức P1", "Cán bộ trực hoặc chỉ huy, phải ghi lý do", "POL-001"],
        ["Ghi là đã xác minh", "Khi có cuộc gọi lại thành công", "POL-008"],
        ["Gửi tin cho người dân", "Mẫu câu đã duyệt, có dòng báo tin tự động", "POL-002, POL-009"],
        ["Gọi mô hình trên đám mây", "Tắt khi Offline; khi bật thì che số, tên trước", "POL-003"],
        ["Gửi thẻ sang 113", "Chỉ bàn mô phỏng, bảy trường, có người duyệt", "POL-019"],
    ]
    table(s, M, 1.45, [3.5, 5.25, 3.18], rows, 0.66, size=16, strong=(0,))
    source(
        s,
        "Sáu trong 15 luật. Số điện thoại tách sang kho riêng ngay khi nhận tin. Đánh giá tác động dữ liệu cá nhân và phân loại rủi ro AI mới có bản nháp.",
    )
    return s


def p4_limits(prs):
    s = slide(prs, "Giới hạn nhóm đã biết", 14)
    rows = [
        ["Chỗ yếu", "Hệ quả", "Người trực làm gì"],
        [
            "Chưa đọc tốt tin lạ",
            "Tập giữ riêng: 11 trong 41 sự vụ P1 không được xếp P1 ngay, 2 trong số đó bị xếp thấp",
            "Đọc mọi tin, trước hết là tin chờ duyệt",
        ],
        [
            "Vị trí thường chỉ biết tới xã",
            "Ảnh vệ tinh chưa giúp tăng độ tin cậy cho sự vụ nào của S1",
            "Gọi lại, hỏi thôn, ghim vị trí",
        ],
        [
            "Tin “đã được cứu” tách riêng",
            "Máy không tự đóng sự vụ cũ, cũng chưa nối hai phiếu lại",
            "Gọi xác nhận rồi gộp tay",
        ],
        ["Tìm ra 23 trên 39 cặp tin trùng", "Một nhà có thể hiện thành hai phiếu", "Xem cờ nghi trùng"],
        [
            "Giờ tới nơi là ước tính",
            "Chưa tránh vùng ngập, ca nô tính theo đường chim bay",
            "Đổi đội nếu biết đường",
        ],
        [
            "Kho lớn lên thì chậm dần",
            "Giờ 72 chậm hơn giờ 1 khoảng 11 lần, vẫn dưới nửa giây một tin",
            "Chưa phải làm gì",
        ],
    ]
    table(s, M, 1.45, [3.75, 5.1, 3.08], rows, 0.71, size=16, strong=(0,))
    source(s, "Chi tiết ở mục 3 phần Kết luận của báo cáo và docs/HUIT-SSIIC-2026/10-hoi-dap-van-dap.md.")
    return s


BUILDERS = [
    s1_cover,
    s2_problem,
    s3_solution,
    s4_architecture,
    s5_demo,
    s6_features,
    s7_result,
    s8_numbers,
    s9_next,
    s10_end,
    p1_s1,
    p2_scoring,
    p3_safety,
    p4_limits,
]


# ----------------------------------------------------------------------------- main
def theme(prs) -> None:
    """Ghi phông và màu của sản phẩm vào chủ đề, để ai sửa slide trong PowerPoint cũng ra đúng bộ màu."""
    part = prs.slide_master.part.part_related_by(RT.THEME)
    xml = part.blob.decode("utf-8")
    colors = {
        "dk1": INK,
        "lt1": PAPER,
        "dk2": SOFT,
        "lt2": SHEET,
        "accent1": HUMAN,
        "accent2": P1,
        "accent3": BEFORE,
        "accent4": SAFE,
        "accent5": NIGHT_HUMAN,
        "accent6": NIGHT,
        "hlink": HUMAN,
        "folHlink": SOFT,
    }
    for name, c in colors.items():
        xml = re.sub(rf"(<a:{name}>).*?(</a:{name}>)", rf'\g<1><a:srgbClr val="{c}"/>\g<2>', xml, flags=re.S)
    for tag, face in (("majorFont", HEAD), ("minorFont", BODY)):
        xml = re.sub(rf'(<a:{tag}>\s*<a:latin typeface=")[^"]*', rf"\g<1>{face}", xml, flags=re.S)
    part._blob = xml.encode("utf-8")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Dựng slide Chung kết DT38.")
    ap.add_argument("--config", type=Path, help="tệp JSON điền token tên (cùng khóa với build_report.py)")
    ap.add_argument("--anh", type=Path, help="thư mục ảnh của chup-slide.mjs; cắt lại anh/ trước khi dựng")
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
    if args.anh:
        prepare(args.anh)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    theme(prs)
    notes = load_notes(SCRIPT_MD)
    for i, build in enumerate(BUILDERS, 1):
        build(prs).notes_slide.notes_text_frame.text = notes.get(i, "")
    missing = [i for i in range(1, len(BUILDERS) + 1) if not notes.get(i)]
    if missing:
        raise SystemExit(f"Kịch bản thiếu lời cho slide {missing}")
    prs.core_properties.title = "Kairos · DT38 · HUIT SSIIC 2026, Chung kết"
    prs.core_properties.author = "DT38"
    prs.save(args.out)
    print(f"Đã lưu {args.out} ({len(prs.slides)} slide; số đo: commit {DO['COMMIT']}, {DO['NGAY_DO']})")
    left = [tok(k) for k in TOKENS if CFG[k] == tok(k)]
    if left:
        print("  Token còn để nguyên: " + ", ".join(left))
    if args.script_out:
        args.script_out.write_text(fill(SCRIPT_MD.read_text(encoding="utf-8")), encoding="utf-8")
        print(f"  Kịch bản đã điền, đừng commit: {args.script_out}")
    if args.pdf:
        export_pdf(args.out, args.pdf)
        print(f"  PDF: {args.pdf}")


if __name__ == "__main__":
    main()
