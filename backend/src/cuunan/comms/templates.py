"""Bộ mẫu tin gửi người dân (POL-002). LLM không soạn tin tự do cho người dân.

Câu chữ là dữ liệu có phiên bản và người duyệt, nạp từ ``data/reference/mau-tin-nguoi-dan.toml`` (F16 US7,
data-model.md mục 2.4). Mỗi mẫu có khe ``{...}`` cố định; ``render`` từ chối khe lạ hoặc thiếu. Mẫu thiếu người duyệt
vẫn điền được, nhưng cổng POL-002 trả "hỏi người" nên tin không đi khi chưa có người có thẩm quyền duyệt (AC-F16-23).
Mọi tin đều kết thúc bằng dòng ghi rõ là tin tự động (Luật AI 134/2025: minh bạch nội dung do máy tạo).
"""

from __future__ import annotations

import string
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cuunan.config import REPO_ROOT, get_settings
from cuunan.domain.enums import Channel, IncidentState
from cuunan.domain.models import CitizenMessage
from cuunan.geo.ascii_fold import ascii_fold

if TYPE_CHECKING:
    from cuunan.checkin.models import CheckInMessage

FOOTER = "(Tin tự động từ hệ thống hỗ trợ cứu nạn Kairos. Khẩn cấp gọi 112.)"  # tên Vai A chốt 22/12/2026
SMS_MAX = 160
# Dòng tin tự động ngắn cho SMS; cùng câu với dòng của tin điểm danh mà Vai A đã duyệt ngày 19/12/2026.
SMS_FOOTER = "Tin tu dong. Khan cap goi 112."
# Tin hỏi chọn mã liệt kê tối đa từng này mã, để bản SMS vừa 160 ký tự (AC-F16-18). Người báo vẫn trả lời được mọi mã
# đang mở của số mình; bộ định tuyến nhận cả mã không có trong danh sách.
MAX_CHOICE_CODES = 5
# Giá trị dài nhất của từng khe, để kiểm bản SMS sau khi điền (data-model.md mục 2.4).
_LONGEST = {"ticket": "W" * 6, "eta": "999", "codes": ", ".join(["W" * 6] * MAX_CHOICE_CODES)}


class TemplateError(ValueError):
    pass


def _fields(text: str) -> set[str]:
    return {f for _, f, _, _ in string.Formatter().parse(text) if f is not None}


def fold_sms(body_vi: str) -> str:
    """Bản SMS của một câu có dấu: bỏ dấu, một dòng, kết bằng ``SMS_FOOTER`` (cách làm Vai A duyệt ngày 19/12/2026)."""
    return " ".join(f"{ascii_fold(body_vi)} {SMS_FOOTER}".split())


class MessageTemplate(BaseModel):
    """Một mẫu của bộ mẫu (data-model.md mục 2.4)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[A-Z][A-Z0-9_]*$")
    version: int = Field(ge=1)
    body_vi: str = Field(min_length=1, max_length=400)
    sms: str = Field(min_length=1)
    slots: tuple[str, ...]
    allowed_states: tuple[IncidentState, ...] = ()
    approved_by: str | None = Field(default=None, min_length=1)
    approved_on: date | None = None

    @model_validator(mode="after")
    def _semantic(self) -> MessageTemplate:
        declared = set(self.slots)
        if len(declared) != len(self.slots) or not declared <= set(_LONGEST):
            raise ValueError(f"mẫu {self.id}: khe lặp hoặc khe lạ {sorted(declared - set(_LONGEST))}")
        if _fields(self.body_vi) != declared or _fields(self.sms) != declared:
            raise ValueError(f"mẫu {self.id}: khe của câu và của bản SMS phải đúng bằng {sorted(declared)}")
        if not declared & {"ticket", "codes"}:
            raise ValueError(f"mẫu {self.id}: tin phải mang mã phiếu")
        if "eta" in declared and self.allowed_states != (IncidentState.EN_ROUTE,):
            raise ValueError(f"mẫu {self.id}: giờ đến ước lượng chỉ dùng khi đội đã lên đường (POL-009)")
        if (self.approved_by is None) != (self.approved_on is None):
            raise ValueError(f"mẫu {self.id}: người duyệt và ngày duyệt phải đi cùng nhau")
        if self.sms != fold_sms(self.body_vi):
            raise ValueError(
                f"mẫu {self.id}: bản SMS phải là đúng câu có dấu bỏ dấu, kết bằng {SMS_FOOTER!r}"
            )
        filled = self.sms.format(**{slot: _LONGEST[slot] for slot in self.slots})
        if len(filled) > SMS_MAX or not filled.isascii() or not filled.isprintable():
            raise ValueError(
                f"mẫu {self.id}: bản SMS điền khe dài nhất dài {len(filled)} ký tự, quá {SMS_MAX}"
            )
        return self

    @property
    def approved(self) -> bool:
        return self.approved_by is not None


def load_catalogue(path: Path) -> dict[str, MessageTemplate]:
    """Đọc bộ mẫu ``[[mau]]``; mẫu sai luật thì ``ValueError``, mã mẫu lặp thì ``TemplateError``."""
    rows = tomllib.loads(path.read_text(encoding="utf-8")).get("mau", [])
    catalogue: dict[str, MessageTemplate] = {}
    for row in rows:
        tpl = MessageTemplate.model_validate(row)
        if tpl.id in catalogue:
            raise TemplateError(f"mẫu {tpl.id} khai hai lần trong {path.name}")
        catalogue[tpl.id] = tpl
    return catalogue


def _catalogue_path() -> Path:
    """Theo ``data_dir`` như mọi tệp tham chiếu (ảnh Docker để dữ liệu ở ``/data``); thư mục đó không có bộ mẫu thì
    dùng bản trong repo."""
    name = Path("reference") / "mau-tin-nguoi-dan.toml"
    configured = get_settings().data_dir / name
    return configured if configured.is_file() else REPO_ROOT / "data" / name


CATALOGUE_PATH = _catalogue_path()
CATALOGUE: dict[str, MessageTemplate] = load_catalogue(CATALOGUE_PATH)
# Câu có dấu của các mẫu đã duyệt lúc nạp (cho ``/api/meta`` và mã cũ); cổng POL-002 đọc thẳng ``CATALOGUE``.
APPROVED_TEMPLATES: dict[str, str] = {tid: tpl.body_vi for tid, tpl in CATALOGUE.items() if tpl.approved}


# F16 (data-model.md mục 4): câu trả về trên trang tra cứu sau khi người báo bấm "Tôi đã an toàn" hoặc "Tôi vẫn còn nguy
# hiểm". Hiện ngay trên trang, không gửi qua kênh, nên không có dòng tin tự động. Vai A duyệt nguyên văn cả năm câu ngày 02/01/2027.
REPLY_ACK: dict[str, str] = {
    "DA_GHI_AN_TOAN": "Đã ghi nhận bạn an toàn. Cảm ơn bạn đã báo lại.",
    "DA_DUA_LAI_HANG_DOI": (
        "Đã ghi nhận bạn vẫn còn nguy hiểm. Yêu cầu đã được đưa lại vào hàng chờ cứu hộ. Khẩn cấp gọi 112."
    ),
    "SE_GOI_LAI": "Cảm ơn, cán bộ xã sẽ gọi lại để xác nhận.",
    "DANG_XU_LY": "Đã ghi nhận. Cán bộ xã đang xử lý yêu cầu của bạn. Khẩn cấp gọi 112.",
    "DA_AN_TOAN_TRUOC": "Đã ghi nhận bạn an toàn trước đó.",
}


def render(
    template_id: str, *, ticket: str, channel: Channel, contact_ref: str | None, **slots: object
) -> CitizenMessage:
    tpl = CATALOGUE.get(template_id)
    if tpl is None:
        raise TemplateError(f"mẫu {template_id} không có trong bộ mẫu")
    needed = set(tpl.slots) - {"ticket"}
    if set(slots) != needed:
        raise TemplateError(f"khe không khớp mẫu {template_id}: cần {sorted(needed)}, có {sorted(slots)}")
    body = tpl.body_vi.format(ticket=ticket, **slots) + "\n" + FOOTER
    return CitizenMessage(
        ticket_code=ticket, contact_ref=contact_ref, channel=channel, template_id=template_id, body_vi=body
    )


# ------------------------------------------------------------------ F16 US5: bản SMS (AC-F16-18, data-model.md mục 2.4)
def sms_text(msg: CitizenMessage) -> str:
    """Bản SMS của một tin đã điền khe: đúng câu đã duyệt, bỏ dấu, một dòng, thay dòng tin tự động bằng ``SMS_FOOTER``.

    Bộ nối SMS gửi bản này, không gửi câu có dấu. Bản quá ``SMS_MAX`` ký tự hay còn ký tự ngoài ASCII in được thì
    ``TemplateError`` (``tests/test_templates.py`` giữ mọi mẫu trong giới hạn với khe dài nhất).
    """
    text = fold_sms(msg.body_vi.removesuffix(FOOTER).strip())
    if len(text) > SMS_MAX or not text.isascii() or not text.isprintable():
        raise TemplateError(f"bản SMS của mẫu {msg.template_id} quá {SMS_MAX} ký tự hoặc còn ký tự lạ")
    return text


# ------------------------------------------------------------------ F32: tin điểm danh an toàn (data-model.md mục 5)
# Loại sự kiện đã duyệt cho khe ``su_kien`` (AC-F32-10): mã → chữ trong tin. Bản SMS bỏ dấu.
CHECKIN_EVENTS: dict[str, str] = {
    "mua_lu": "mưa lũ",
    "bao": "bão",
    "sat_lo": "sạt lở",
    "trieu_cuong": "triều cường",
    "ngap": "ngập",
}
CHECKIN_SMS_FOOTER = SMS_FOOTER


@dataclass(frozen=True, slots=True)
class CheckInTemplate:
    """Mẫu tin điểm danh hai dạng. ``approved_by`` rỗng thì POL-002 trả "hỏi người": đợt không gửi được (AC-F32-10)."""

    template_id: str
    version: str
    body_vi: str
    sms: str
    approved_by: str | None = None
    approved_at: str | None = None


# Câu chữ ở data-model.md mục 5. Vai A duyệt nguyên văn ngày 19/12/2026 cùng ngưỡng và từ khóa trả lời (research.md Q2,
# Q3). Đổi câu chữ thì nâng ``version`` và để trống người duyệt cho tới khi Vai A duyệt lại: POL-002 so cả phiên bản.
CHECKIN_TEMPLATES: dict[str, CheckInTemplate] = {
    "DIEM_DANH": CheckInTemplate(
        template_id="DIEM_DANH",
        version="2026.12.18.1",
        body_vi=(
            "{xa} đang điểm danh an toàn vì {su_kien}. Trả lời 1 nếu Ổn, 2 nếu Cần giúp, 3 nếu Đã sơ tán. "
            "Hạn trả lời: trong {han} phút."
        ),
        sms=(
            "{xa} diem danh an toan vi {su_kien}. Tra loi 1=On, 2=Can giup, 3=Da so tan. Han {han} phut. "
            + CHECKIN_SMS_FOOTER
        ),
        approved_by="vai_a",
        approved_at="2026-12-19",
    ),
}


def render_checkin(
    tpl: CheckInTemplate,
    *,
    round_id: str,
    contact_ref: str,
    channel: Channel,
    commune_name: str,
    event_kind: str,
    deadline_minutes: int,
) -> CheckInMessage:
    """Điền khe của mẫu điểm danh: tên xã, loại sự kiện đã duyệt, thời hạn. Loại sự kiện lạ thì ``TemplateError``."""
    from cuunan.checkin.models import CheckInMessage

    if event_kind not in CHECKIN_EVENTS:
        raise TemplateError(f"loại sự kiện {event_kind} không thuộc danh sách đã duyệt")
    event = CHECKIN_EVENTS[event_kind]
    body = tpl.body_vi.format(xa=commune_name, su_kien=event, han=deadline_minutes) + "\n" + FOOTER
    sms = tpl.sms.format(xa=ascii_fold(commune_name), su_kien=ascii_fold(event), han=deadline_minutes)
    return CheckInMessage(
        round_code=round_id,
        contact_ref=contact_ref,
        channel=channel,
        template_id=tpl.template_id,
        template_version=tpl.version,
        body_vi=body,
        sms=sms,
    )
