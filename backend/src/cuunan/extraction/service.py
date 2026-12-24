"""Dịch vụ trích xuất: tin thô (đã che PII) → ``ExtractedRequest`` đã kiểm.

Luồng: bộ đệm → LLM (nhỏ, rồi lớn nếu bất định, chỉ khi ONLINE) → hợp nhất với lưới an toàn
quy tắc → giải vị trí tất định → validator. Mọi lỗi LLM, kể cả lỗi máy khách không lường trước, rơi về bộ
quy tắc, KHÔNG làm mất tin.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any, Literal

import httpx
from pydantic import ValidationError

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import ActorKind, Hazard, ResultSource, SenderKind, Vulnerable, WaterTrend
from cuunan.domain.models import ExtractedRequest, Location, ProposedAction, RawMessage, ReportedLocation
from cuunan.extraction.grounding import address_grounded, ungrounded
from cuunan.extraction.llm import JsonCache, LlmClient, LlmError, LlmFault, LlmFields
from cuunan.extraction.rules import RuleFindings, analyse
from cuunan.extraction.second_reader import second_reader
from cuunan.geo.admin import AdminResolver
from cuunan.geo.locate import locate
from cuunan.geo.two_places import place_in_need
from cuunan.nlp.address import address_hint
from cuunan.nlp.normalize import NORMALISER_VERSION, mask_for_external
from cuunan.obs.usage import cache_lookup, mark, model_call
from cuunan.policy import PolicyEngine

log = logging.getLogger(__name__)
# Phiên bản bộ trích xuất quy tắc kèm phiên bản bộ chuẩn hóa nó chạy trên (luật đọc dạng chuẩn hóa): kết quả trích xuất
# trong bản ghi EXTRACT, ExtractedRequest và lần chạy đánh giá truy được về đúng bộ chuẩn hóa.
RULES_VERSION = f"rules-extractor-v1+{NORMALISER_VERSION}"


# "so_ho" (F32 R-05): trường còn trống được điền từ sổ hộ khi tin là câu trả lời điểm danh của một hộ
Origin = Literal["quy_tac", "mo_hinh", "ca_hai", "so_ho"]
MAX_COUNT = 500


@dataclass(frozen=True, slots=True)
class ExtractionOutcome:
    request: ExtractedRequest
    llm_error: str | None = None
    escalated: bool = False
    # Tên trường mà mô hình và quy tắc bất đồng (giá trị mô hình bị thay, hoặc hai bên khác nhau ở trường giữ
    # giá trị mô hình). Ghi vào bản ghi EXTRACT để người duyệt thấy; không chứa văn bản tin.
    disagreements: tuple[str, ...] = ()
    # F07 T044 (AC-F07-21): nguồn của từng trường, và các giá trị ``trường:giá trị`` chỉ do mô hình đọc ra mà tin không
    # có từ nào làm căn cứ. Giá trị vẫn nằm trong phiếu; bộ chấm không coi chúng là căn cứ đủ của P1.
    provenance: dict[str, Origin] = field(default_factory=dict)
    model_only: tuple[str, ...] = ()
    # F07 T046 (AC-F07-22): đoạn địa chỉ mô hình chép ra không có trong tin
    address_hint_dropped: bool = False
    # F07 T041 (AC-F07-18), F03 phương án C: số lần đã gọi mô hình, lý do tin này cần người xem (``None``: không cần; kết
    # quả quy tắc vẫn dùng được), và các lượt bị validator loại (số thứ tự lượt, lý do).
    attempts: int = 0
    review_reason: LlmFault | None = None
    rejected: tuple[tuple[int, LlmFault], ...] = ()
    # Chế độ vận hành đã dùng cho tin này (F19 T016): đọc một lần đầu tin, nên đổi chế độ giữa chừng không làm một tin
    # đi nửa đường này nửa đường kia, và nhật ký ghi đúng chế độ đã áp dụng.
    mode: str = ""
    # F19 T024 (AC-F19-16): đường trích xuất ở DEGRADED (``dam_may_nho``, ``cuc_bo``, ``quy_tac``); rỗng ở chế độ khác
    route: str = ""
    # F20 (AC-F20-11): độ chắc bị chặn bởi độ tin cậy của bản phiên âm
    capped_by_transcript: bool = False

    @property
    def needs_review(self) -> bool:
        return self.review_reason is not None


@dataclass(frozen=True, slots=True)
class _ModelRun:
    """Kết quả phần gọi mô hình của một tin."""

    fields: LlmFields | None = None
    source: ResultSource = ResultSource.RULES
    model: str = RULES_VERSION
    error: str | None = None
    escalated: bool = False
    attempts: int = 0
    fault: LlmFault | None = None
    rejected: tuple[tuple[int, LlmFault], ...] = ()
    route: str = ""


# F19 T024: đường trích xuất ở DEGRADED
ROUTE_CLOUD, ROUTE_LOCAL, ROUTE_RULES = "dam_may_nho", "cuc_bo", "quy_tac"


# Lượt sau có thể khác: chỉ thử lại hai loại này. Máy chủ tắt hay quá giờ thì không, để không nhân thời gian chờ (R-05).
_WORTH_RETRY: frozenset[LlmFault] = frozenset({"sai_cau_truc", "sai_nghia"})


def semantic_fault(fields: LlmFields) -> str | None:
    """Đầu ra đúng lược đồ nhưng tự mâu thuẫn (F03 AC-F03-08): lý do tiếng Việt, ``None`` nếu dùng được.

    Chỉ loại điều không thể cùng đúng. Người báo hộ có thể nói "mẹ đã an toàn, bố còn kẹt", nên chỉ xét khi chính người
    gặp nạn viết. Vị trí và mức không nằm trong ``LlmFields`` nên mô hình không khẳng định được.
    """
    if fields.reporter_is_victim and fields.says_already_safe and Hazard.MAC_KET in fields.hazards:
        return "chính người viết vừa đã an toàn vừa đang mắc kẹt"
    if fields.people_count is not None and not 0 <= fields.people_count <= MAX_COUNT:
        return "số người không hợp lý"
    return None


def _origin(final: Any, model: Any, rule: Any) -> Origin:
    """Giá trị cuối có mặt ở bên nào. Danh sách thì tính theo phần tử."""
    if isinstance(final, list):
        in_model, in_rule = bool(set(final) & set(model)), bool(set(final) & set(rule))
        if not final:
            in_model, in_rule = not model, not rule
    else:
        in_model, in_rule = final == model, final == rule
    if in_model and in_rule:
        return "ca_hai"
    return "mo_hinh" if in_model else "quy_tac"


_TRACED = (
    "reporter_is_victim",
    "people_count",
    "vulnerable",
    "hazards",
    "water_trend",
    "says_already_safe",
    "contact_lost",
    "is_reshare",
)


def _locate_text(msg: RawMessage) -> str:
    """Tin + ô địa chỉ (nếu có): tọa độ, Plus Code hay tên thôn gõ ở ô địa chỉ cũng được dùng."""
    return f"{msg.text}\n{msg.address_hint}" if msg.address_hint else msg.text


def _rule_confidence(f: RuleFindings, loc: Location) -> float:
    c = 0.4
    c += 0.15 if loc.lat is not None else 0.0
    c += 0.1 if f.people_count else 0.0
    c += 0.1 if f.hazards != [Hazard.KHAC] else 0.0
    c += 0.05 if f.reporter_is_victim is not None else 0.0
    return round(min(c, 0.8), 2)


def _merge_safety_net(fields: LlmFields, rules: RuleFindings) -> LlmFields:
    """Dấu hiệu tính mạng mà quy tắc bắt được thì không để LLM bỏ sót (hợp, không giao)."""
    vulnerable = list(dict.fromkeys([*fields.vulnerable, *rules.vulnerable]))
    if (
        Vulnerable.TRE_SO_SINH in vulnerable
        and Vulnerable.TRE_EM in vulnerable
        and Vulnerable.TRE_EM not in fields.vulnerable
    ):
        vulnerable.remove(Vulnerable.TRE_EM)
    life = {Hazard.MAC_KET, Hazard.CAP_CUU_Y_TE, Hazard.SAT_LO, Hazard.NUOC_DANG}
    hazards = list(dict.fromkeys([*fields.hazards, *(h for h in rules.hazards if h in life)])) or [
        Hazard.KHAC
    ]
    if len(hazards) > 1 and Hazard.KHAC in hazards:
        hazards.remove(Hazard.KHAC)
    return fields.model_copy(update={"vulnerable": vulnerable, "hazards": hazards})


# Từ nguy hiểm nhất tới ít nguy hiểm nhất. "Không rõ" đứng trên "đứng yên": không rõ không phải bằng chứng an toàn.
_TREND_DANGER = (WaterTrend.DANG_LEN, WaterTrend.KHONG_RO, WaterTrend.DUNG, WaterTrend.DANG_RUT)


def _valid_count(n: int | None) -> int | None:
    return n if n is not None and 1 <= n <= MAX_COUNT else None


def _merge_safe_direction(fields: LlmFields, rules: RuleFindings) -> tuple[dict[str, Any], tuple[str, ...]]:
    """Hợp nhất các trường có thể làm GIẢM mức theo chiều an toàn (F07 research R-01, AC-F07-11).

    Mô hình một mình không được bật cờ "đã an toàn"/"chia sẻ lại", không được làm nước "rút" hay "không rõ" khi quy
    tắc thấy nước đang lên, không được bỏ trống số người quy tắc đã đếm được. Chỉ quy tắc hoặc người mới hạ mức (AG4).
    Mô hình vẫn được THÊM nguy hiểm mà quy tắc bỏ sót.
    """
    disagree: list[str] = []

    def both(name: str, m: bool, q: bool) -> bool:
        if m != q:
            disagree.append(name)
        return m and q

    trend = min(fields.water_trend, rules.water_trend, key=_TREND_DANGER.index)
    if fields.water_trend != rules.water_trend and trend != fields.water_trend:
        disagree.append("water_trend")

    m_count, q_count = _valid_count(fields.people_count), _valid_count(rules.people_count)
    count = max(m_count or 0, q_count or 0) or None
    if q_count is not None and m_count != q_count:
        disagree.append("people_count")

    if rules.reporter_is_victim is not None and fields.reporter_is_victim != rules.reporter_is_victim:
        # Giữ giá trị mô hình (người gửi), nhưng ghi lại, kể cả khi mô hình bỏ trống: chốt "nạn nhân còn kẹt" bên dưới
        # đọc cả quy tắc, nên mô hình nói "không rõ ai viết" không còn lặng lẽ giữ cờ "đã an toàn".
        disagree.append("reporter_is_victim")

    merged = {
        "says_already_safe": both("says_already_safe", fields.says_already_safe, rules.says_already_safe),
        "is_reshare": both("is_reshare", fields.is_reshare, rules.is_reshare),
        "water_trend": trend,
        "people_count": count,
    }
    return merged, tuple(sorted(disagree))


def _llm_error_summary(exc: LlmError) -> str:
    """Lỗi LLM để ghi vào bản ghi EXTRACT: nguồn và loại lỗi, không chép thông điệp của thư viện.

    Thông điệp của pydantic (JSON cụt, sai kiểu) trích nguyên một đoạn đầu ra của mô hình, tức có thể có tên hay địa chỉ
    chép từ tin, mà nhật ký quyết định thì không xóa được (ADR-0008). Lỗi không có nguyên nhân là thông điệp tự viết.
    Lỗi HTTP giữ mã trạng thái (401 khóa sai, 429 hết hạn mức, 503 máy chủ bận): mã không chứa gì của tin.
    """
    cause = exc.__cause__
    if cause is None:
        return str(exc)
    source = str(exc).split(":", 1)[0]
    if isinstance(cause, httpx.HTTPStatusError):
        return f"{source}: HTTP {cause.response.status_code}"
    count = f" ({cause.error_count()} lỗi)" if isinstance(cause, ValidationError) else ""
    return f"{source}: {type(cause).__name__}{count}"


class ExtractionService:
    def __init__(
        self,
        settings: Settings,
        resolver: AdminResolver,
        client: LlmClient | None = None,
        cache: JsonCache | None = None,
        policy: PolicyEngine | None = None,
        mode: Callable[[], OperatingMode] | None = None,
        local_client: LlmClient | None = None,
    ) -> None:
        self._s = settings
        # Chế độ lúc chạy (F19 T011): mỗi tin đọc lại, nên đổi chế độ có hiệu lực ngay ở tin kế tiếp. Mặc định là cấu hình.
        self._mode = mode or (lambda: settings.mode)
        self._resolver = resolver
        self._client = client
        # F19 T024: mô hình cục bộ cho tin dài ở DEGRADED khi ``client`` là đám mây. Cục bộ hay không xét lúc dùng
        # (``cloud`` của Ollama có thể phải hỏi máy chủ một lần), không xét lúc dựng.
        self._local = local_client
        # ``is not None``, không dùng ``or``: JsonCache có __len__ nên bộ đệm rỗng là falsy và sẽ bị thay
        # bằng bộ đệm trong bộ nhớ, khiến lần làm nóng đầu tiên không bao giờ ghi ra tệp.
        self._cache = cache if cache is not None else JsonCache(None)
        self._policy = policy or PolicyEngine()

    @property
    def has_cloud_client(self) -> bool:
        return self._client is not None and bool(self._client.cloud)

    def extract(
        self, msg: RawMessage, *, rules_only: bool = False, local_only: bool = False
    ) -> ExtractionOutcome:
        """``msg.text`` PHẢI là văn bản đã che SĐT (cổng tiếp nhận làm việc này).

        ``rules_only``: chỉ dùng bộ quy tắc, không gọi LLM và không đọc bộ đệm của LLM (nút dừng tự động hóa, F13).
        ``local_only``: không mô hình nào ngoài máy này được thấy tin (F20 FR-017)."""
        outcome = self._extract(msg, rules_only=rules_only, local_only=local_only)
        if self._s.second_reader and second_reader().suspects(msg.text):
            # chỉ là một lời nghi: triage/scoring.py dùng nó để đưa tin P3 sang người trực, không dùng vào việc nào khác
            outcome = replace(
                outcome, request=outcome.request.model_copy(update={"second_reader_alarm": True})
            )
        mark(**{"cuunan.source": outcome.request.source.value})  # F25 T010: nhãn nguồn trên đoạn Trích xuất
        return outcome

    def _address_in(self, text: str) -> str | None:
        """Đoạn địa chỉ trong tin; tin nêu nhiều xã thì xã của người gặp nạn đứng trước đoạn đầu tiên."""
        return place_in_need(text, self._resolver) or address_hint(text)

    def _extract(self, msg: RawMessage, *, rules_only: bool, local_only: bool) -> ExtractionOutcome:
        rules = analyse(msg.text)
        mode = self._mode()
        run = _ModelRun() if rules_only else self._llm_fields(msg, mode, local_only=local_only)
        if rules_only and mode == OperatingMode.DEGRADED:
            run = replace(run, route=ROUTE_RULES)
        fields, source, model = run.fields, run.source, run.model
        disagreements: tuple[str, ...] = ()
        provenance: dict[str, Origin] = dict.fromkeys(_TRACED, "quy_tac")
        model_only: tuple[str, ...] = ()
        hint_dropped = False
        if fields is not None:
            said = fields
            fields = _merge_safety_net(fields, rules)
            safe_direction, disagreements = _merge_safe_direction(fields, rules)
            hint = fields.address_text
            # Ô địa chỉ người dân tự gõ (#16) cũng là căn cứ: mô hình chép địa chỉ từ ô đó thì không bị coi là bịa.
            if hint and not address_grounded(hint, _locate_text(msg)):
                hint, hint_dropped = None, True
            loc = locate(
                _locate_text(msg),
                self._resolver,
                hint=msg.address_hint or hint or self._address_in(msg.text),
                reported=self._reported(msg),
            )
            data = {
                "reporter_is_victim": fields.reporter_is_victim,
                "vulnerable": fields.vulnerable,
                "hazards": fields.hazards or [Hazard.KHAC],
                # cờ làm tăng mức: hợp với quy tắc (LLM bỏ sót "mất liên lạc" thì quy tắc vẫn giữ)
                "contact_lost": fields.contact_lost or rules.contact_lost,
                # cờ và trường làm giảm mức: theo chiều an toàn (says_already_safe, is_reshare, water_trend, people_count)
                **safe_direction,
                # "an toàn một phần" và tiếng kêu cứu chỉ do quy tắc đọc (mô hình không có trường này)
                "partly_safe": rules.partly_safe,
                "sheltering_upstairs": rules.sheltering_upstairs,
                "landslide_signs": rules.landslide_signs,
                "needs_care": rules.needs_care,
                "needs_moving": rules.needs_moving,
                "cut_off": rules.cut_off,
                "at_shelter": rules.at_shelter,
                "general_notice": rules.general_notice,
                "told_as_over": rules.told_as_over,
                "life_threat_stated": rules.life_threat_stated,
                "life_threat_unclear": rules.life_threat_unclear,
                "asks_for_help": rules.asks_for_help,
                "extraction_confidence": round(fields.confidence, 2),
            }
            provenance = {k: _origin(data[k], getattr(said, k), getattr(rules, k)) for k in _TRACED}
            model_only = ungrounded(
                data["vulnerable"],
                data["hazards"],
                data["water_trend"],
                data["contact_lost"],
                rules,
                msg.text,
                people_count=data["people_count"],
            )
        else:
            loc = locate(
                _locate_text(msg),
                self._resolver,
                hint=msg.address_hint or self._address_in(msg.text),
                reported=self._reported(msg),
            )
            source, model = ResultSource.RULES, RULES_VERSION
            data = {
                "reporter_is_victim": rules.reporter_is_victim,
                "people_count": rules.people_count,
                "vulnerable": rules.vulnerable,
                "hazards": rules.hazards,
                "water_trend": rules.water_trend,
                "says_already_safe": rules.says_already_safe,
                "contact_lost": rules.contact_lost,
                "is_reshare": rules.is_reshare,
                "partly_safe": rules.partly_safe,
                "sheltering_upstairs": rules.sheltering_upstairs,
                "landslide_signs": rules.landslide_signs,
                "needs_care": rules.needs_care,
                "needs_moving": rules.needs_moving,
                "cut_off": rules.cut_off,
                "at_shelter": rules.at_shelter,
                "general_notice": rules.general_notice,
                "told_as_over": rules.told_as_over,
                "life_threat_stated": rules.life_threat_stated,
                "life_threat_unclear": rules.life_threat_unclear,
                "asks_for_help": rules.asks_for_help,
                "extraction_confidence": _rule_confidence(rules, loc),
            }
        sender = rules.sender_kind
        if data["reporter_is_victim"] is True:
            sender = SenderKind.NAN_NHAN
        elif data["reporter_is_victim"] is False:
            sender = SenderKind.NGUOI_THAN
        # Nạn nhân vẫn đang kẹt: ưu tiên an toàn, bỏ cờ "đã an toàn". Một bên (mô hình HOẶC quy tắc) đọc người viết là
        # nạn nhân là đủ: mô hình trả "không rõ" hay "người thân viết" không được một mình đưa ca tính mạng ra khỏi P1.
        victim = data["reporter_is_victim"] or rules.reporter_is_victim
        if data["says_already_safe"] and victim and Hazard.MAC_KET in data["hazards"]:
            data["says_already_safe"] = False
        # Không cần chặn riêng cờ "đã an toàn" của LLM khi quy tắc thấy "an toàn một phần": _merge_safe_direction
        # lấy AND với quy tắc, nên mô hình một mình không bật được cờ này ("đã an toàn nhưng…" giữ partly_safe).
        try:
            req = ExtractedRequest(
                report_id=msg.msg_id,
                channel=msg.channel,
                received_at=msg.received_at,
                sender_kind=sender,
                contact_ref=msg.contact_ref,
                location=loc,
                source=source,
                model_version=model,
                **data,
            )
        except ValidationError as exc:
            # Đầu ra LLM vượt schema hợp lệ nhưng sai nghĩa → dùng quy tắc, ghi lỗi để soát lại
            log.warning("validator chặn đầu ra %s: %s", model, exc.errors()[:2])
            return ExtractionOutcome(
                self._rules_only(msg, rules),
                llm_error=f"validator: {exc.error_count()} lỗi",
                mode=mode.value,
                route=run.route,
            )
        return ExtractionOutcome(
            req,
            llm_error=run.error,
            escalated=run.escalated,
            disagreements=disagreements,
            provenance=provenance,
            model_only=model_only,
            address_hint_dropped=hint_dropped,
            attempts=run.attempts,
            review_reason=run.fault,
            rejected=run.rejected,
            mode=mode.value,
            route=run.route,
        )

    @staticmethod
    def _reported(msg: RawMessage) -> ReportedLocation | None:
        """Vị trí gửi kèm dùng để định vị. Vị trí điện thoại của người báo hộ là chỗ người báo đứng, có thể khác chỗ
        người cần cứu, nên bỏ; ghim người báo hộ tự chọn thì vẫn dùng."""
        reported = msg.reported_location
        if msg.sender_kind == SenderKind.NGUOI_THAN and reported is not None and reported.source == "device":
            return None
        return reported

    def _rules_only(self, msg: RawMessage, rules: RuleFindings) -> ExtractedRequest:
        loc = locate(
            _locate_text(msg),
            self._resolver,
            hint=msg.address_hint or self._address_in(msg.text),
            reported=self._reported(msg),
        )
        return ExtractedRequest(
            report_id=msg.msg_id,
            channel=msg.channel,
            received_at=msg.received_at,
            reporter_is_victim=rules.reporter_is_victim,
            sender_kind=rules.sender_kind,
            people_count=rules.people_count,
            vulnerable=rules.vulnerable,
            hazards=rules.hazards,
            water_trend=rules.water_trend,
            says_already_safe=rules.says_already_safe
            and not (rules.reporter_is_victim and Hazard.MAC_KET in rules.hazards),
            partly_safe=rules.partly_safe,
            sheltering_upstairs=rules.sheltering_upstairs,
            landslide_signs=rules.landslide_signs,
            needs_care=rules.needs_care,
            needs_moving=rules.needs_moving,
            cut_off=rules.cut_off,
            at_shelter=rules.at_shelter,
            general_notice=rules.general_notice,
            told_as_over=rules.told_as_over,
            life_threat_stated=rules.life_threat_stated,
            life_threat_unclear=rules.life_threat_unclear,
            asks_for_help=rules.asks_for_help,
            contact_lost=rules.contact_lost,
            is_reshare=rules.is_reshare,
            contact_ref=msg.contact_ref,
            location=loc,
            extraction_confidence=_rule_confidence(rules, loc),
            source=ResultSource.RULES,
            model_version=RULES_VERSION,
        )

    def _route(self, msg: RawMessage, mode: OperatingMode) -> tuple[LlmClient | None, str, str | None]:
        """F19 T024 (AC-F19-16, research.md R6): chọn máy khách cho một tin. Trả (máy khách, đường, lý do khi không gọi).

        Chỉ DEGRADED phân đường, và chỉ khi máy khách chính là đám mây: tin đã che (đúng văn bản sẽ gửi đi) không dài quá
        ``degraded_cloud_max_chars`` thì ra đám mây nhỏ; dài hơn thì mô hình cục bộ; không có mô hình thật sự cục bộ thì
        bộ quy tắc. Quy tắc tất định chọn đường, không phải mô hình (CC-04). Chế độ khác: máy khách chính, như trước."""
        client = self._client
        if mode != OperatingMode.DEGRADED:
            return client, "", None
        if client is None:
            return None, ROUTE_RULES, None
        if not client.cloud:
            return client, ROUTE_LOCAL, None
        limit = self._s.degraded_cloud_max_chars
        size = len(mask_for_external(msg.text))
        if size <= limit:
            return client, ROUTE_CLOUD, None
        local = self._local
        if local is not None and not local.cloud:
            return local, ROUTE_LOCAL, None
        why = f"degraded: tin dài {size} ký tự, quá ngưỡng {limit} cho đám mây; không có mô hình cục bộ: dùng bộ quy tắc"
        return None, ROUTE_RULES, why

    def _llm_fields(self, msg: RawMessage, mode: OperatingMode, *, local_only: bool) -> _ModelRun:
        client, route, why = self._route(msg, mode)
        if local_only and client is not None and client.cloud:
            route = ROUTE_RULES if route else ""
            local = self._local
            if local is None or local.cloud:
                return _ModelRun(error="tin thoại không đánh dấu tổng hợp: không gửi ra ngoài", route=route)
            client, route = local, ROUTE_LOCAL if route else ""
        if client is None:
            return _ModelRun(error=why, route=route)
        return replace(self._call(client, msg, mode), route=route)

    def _call(self, client: LlmClient, msg: RawMessage, mode: OperatingMode) -> _ModelRun:
        # Cục bộ hay không theo chính client (F07 T029: theo địa chỉ máy chủ, không theo tên nhà cung cấp): Ollama trên
        # máy này là cục bộ; mô hình :cloud, máy chủ khác, và mọi nhà cung cấp đám mây (luôn ``cloud=True``) thì không.
        # Che tên người trước POL-003 và trước khi tính khóa bộ đệm (F06 T020, AC-F06-13); văn bản lưu không đổi.
        is_cloud = client.cloud
        payload_text = mask_for_external(msg.text) if is_cloud else msg.text
        small = client.model_for(large=False)
        key = self._cache.key(client.provider, small, payload_text)
        hit = self._cache.get(key)
        if hit is not None:
            with cache_lookup():  # F25 T010: đoạn Tra bộ đệm chỉ có khi trúng
                return _ModelRun(hit[0], ResultSource.CACHED, hit[1])
        if is_cloud:
            if mode == OperatingMode.OFFLINE:
                offline = f"offline: không gọi LLM đám mây ({small})"
                return _ModelRun(error=offline)
            decision = self._policy.check(
                ProposedAction(
                    action="GOI_LLM_DAM_MAY",
                    actor_kind=ActorKind.SYSTEM,
                    actor_id="intake",
                    payload={"text": payload_text},
                )
            )
            if not decision.allowed:
                return _ModelRun(error="; ".join(decision.reasons_vi))
        run = self._ask(client, payload_text, small, mode)
        if run.fields is not None:
            self._cache.put(key, run.fields, run.model)
        return run

    def _ask(self, client: LlmClient, text: str, small: str, mode: OperatingMode) -> _ModelRun:
        """Gọi mô hình, thử lại tối đa ``extract_max_retries`` lần khi đầu ra sai cấu trúc hoặc sai nghĩa (F07 T041).

        Hết lượt thì kết quả rỗng kèm lý do; dịch vụ dùng bộ quy tắc và bàn trực đưa tin vào hàng "Cần người xem".

        Lời gọi đã đi thì chờ nốt. Hạ xuống OFFLINE giữa chừng thì không có thêm lời gọi đám mây nào cho tin này (thử lại
        hay chuyển lên mô hình lớn): OFFLINE nghĩa là văn bản thôi rời máy, kể từ lúc đổi (F19 AC-F19-08)."""
        calls, large_tried = 0, False
        rejected: list[tuple[int, LlmFault]] = []
        local = client.provider == "ollama" and not client.cloud  # chỉ Ollama trên máy này là cục bộ (F25)
        while True:
            fault: LlmFault | None = None
            error: str | None
            try:
                # Chỉ truyền ``attempt`` khi thử lại: lời gọi đầu giữ nguyên hình dạng
                calls += 1
                with model_call(
                    client.provider, small, local=local
                ):  # F25 T011: token và chi phí từng lần gọi
                    fields = client.extract(text) if calls == 1 else client.extract(text, attempt=calls - 1)
                model, escalated = small, False
                error = semantic_fault(fields)
                if error is None and self._should_escalate(fields, client, small, mode):
                    calls, large_tried = calls + 1, True
                    model, escalated = client.model_for(True), True
                    with model_call(client.provider, model, local=local, escalated=True):
                        fields = client.extract(text, large=True)
                    error = semantic_fault(fields)
                if error is None:
                    return _ModelRun(
                        fields, ResultSource.LIVE, model, None, escalated, calls, None, tuple(rejected)
                    )
                fault = "sai_nghia"
                error = f"{client.provider}: đầu ra sai nghĩa ({error})"
            except LlmError as exc:
                log.warning("LLM lỗi (lượt %d): %s", calls, exc)  # chi tiết chỉ ở log tiến trình
                calls += exc.attempts - 1
                fault, error = exc.fault, _llm_error_summary(exc)
            except Exception as exc:
                # Máy khách gặp lỗi nó không tự đổi thành LlmError (phản hồi có hình dạng lạ, lỗi thư viện): vẫn rơi về
                # bộ quy tắc, không để tin bị mất giữa đường. Bản ghi EXTRACT chỉ có loại lỗi; vết lỗi đầy đủ ở log
                # tiến trình.
                log.exception("máy khách LLM %s lỗi ngoài dự kiến", client.provider)
                if isinstance(exc, (ValueError, LookupError)):  # gồm ValidationError của pydantic, JSON cụt
                    fault = "sai_cau_truc"
                error = f"{client.provider}: {type(exc).__name__}"
            if fault is not None and fault in _WORTH_RETRY:
                rejected.append((calls, fault))
                again = (
                    calls <= self._s.extract_max_retries and not large_tried
                )  # mô hình lớn chỉ gọi một lần
                if again and not self._cut_off(client):
                    continue
            return _ModelRun(error=error, attempts=calls, fault=fault, rejected=tuple(rejected))

    def _should_escalate(self, fields: LlmFields, client: LlmClient, small: str, mode: OperatingMode) -> bool:
        low = fields.confidence < self._s.escalate_below_confidence
        if not low or mode != OperatingMode.ONLINE or self._cut_off(client):
            return False
        return client.model_for(large=True) != small

    def _cut_off(self, client: LlmClient) -> bool:
        return bool(client.cloud) and self._mode() == OperatingMode.OFFLINE
