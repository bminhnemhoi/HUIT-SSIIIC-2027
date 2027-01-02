"""Cổng chính sách (tầng L3): mọi ``ProposedAction`` sắp ra ngoài đều phải qua ``PolicyEngine.check``.

Thứ tự ưu tiên khi nhiều luật cùng áp dụng: CHAN > HOI_NGUOI > CHO_PHEP. Hành động mà
không luật nào áp dụng thì mặc định CHO_PHEP (luật được viết theo kiểu liệt kê điều cấm).
Mọi verdict khác CHO_PHEP đều được ghi vào nhật ký quyết định, theo đồng hồ của hệ thống (giờ kịch bản
khi đang phát lại) để không lẫn giờ máy giữa các dòng khác. Ngoại lệ duy nhất là khi bên gọi xin ``record=False``:
chỉ dùng cho thao tác không gắn sự vụ, lặp theo phím gõ và bị chặn thì không có gì rời hệ thống (ô gợi ý
địa chỉ). Bên gọi khi đó tự đếm số lần bị chặn (metrics của GeoService).
"""

from __future__ import annotations

import hashlib
import inspect
import logging
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from types import ModuleType

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.ledger import DecisionLedger
from cuunan.policy import context as policy_context
from cuunan.policy import pii_patterns
from cuunan.policy.rules import (
    pol_001_p1_downgrade,
    pol_002_citizen_template,
    pol_003_cloud_pii,
    pol_004_dispatch_approval,
    pol_005_no_auto_reject_life,
    pol_006_report_release,
    pol_007_geo_service_pii,
    pol_008_confirmed_needs_callback,
    pol_009_no_eta_before_en_route,
    pol_010_route_only_verified,
    pol_011_demo_reset,
    pol_012_checkin_approval,
    pol_013_mode_change,
    pol_019_gui_doi_tac,
    pol_024_automation_resume,
)

Rule = Callable[[ProposedAction], PolicyVerdict | None]

RULES: tuple[Rule, ...] = (
    pol_001_p1_downgrade.evaluate,
    pol_002_citizen_template.evaluate,
    pol_003_cloud_pii.evaluate,
    pol_004_dispatch_approval.evaluate,
    pol_005_no_auto_reject_life.evaluate,
    pol_006_report_release.evaluate,
    pol_007_geo_service_pii.evaluate,
    pol_008_confirmed_needs_callback.evaluate,
    pol_009_no_eta_before_en_route.evaluate,
    pol_010_route_only_verified.evaluate,
    pol_011_demo_reset.evaluate,
    pol_012_checkin_approval.evaluate,
    pol_013_mode_change.evaluate,
    pol_019_gui_doi_tac.evaluate,
    pol_024_automation_resume.evaluate,
)
POLICY_VERSION = "policy-2027.01.02.1"  # FR-019 (spec F18): thêm, sửa hay đổi mã luật đều phải nâng
# Dấu vân tay mã nguồn bộ luật của từng phiên bản (F18 T040, AC-F18-18). Sửa luật mà không nâng phiên bản thì
# tests/policy/test_policy_version.py đỏ và in dấu mới; ghi dấu đó dưới phiên bản MỚI, không sửa dòng cũ.
POLICY_FINGERPRINTS: dict[str, str] = {
    "policy-2026.12.11.4": "df7915c44c01d866c0717586e0a7c032b5a1d5d8f241f76030e9c11019d2a4eb",
    "policy-2026.12.11.5": "8969cd8618fdf904dcd79a333ddebf75f9e16f75cbe96355339f2d3d4073c452",
    "policy-2026.12.11.6": "753b4e63cf37f514349bf154d9dcc729b9255442aad95e78aae3c5b639500215",
    "policy-2026.12.11.7": "518a5ce9aaff0b9d1578746a6aa6ce5aa166daeb64fe56ca3cd65e5a3373a3a7",
    "policy-2026.12.14.1": "1048af23b60fde8ceeea5f7185d2e8b076d4d396f351ff817788881de1dc15aa",
    "policy-2026.12.16.1": "48e403efcb01ba8041b8f3d77d75bc828f8f22341f313a2bb8d7d234f7f8cead",
    "policy-2026.12.16.2": "f17fc7d80fb7efa5e6ad11c6cd7f0e4ce7b2736668587c4e54bc6aadbbd8c88a",
    "policy-2026.12.17.1": "4e428787444f5fbbea321879a059db7a51b74b13393ac4324aca7eb9b8b0cd15",
    "policy-2026.12.18.1": "8c0fed3c4a12aa0ddb54913a3bf25e8edacb0daa7e656e1587c261b62b3d871b",
    "policy-2026.12.18.2": "a73f3a727bd79c64c6303ea403358831feaf3abeba521bc7a584a22d9e9ba0bf",
    "policy-2026.12.19.1": "b7a39c79c21eeaa294882179c90ccb61fa42c95ae29fb47a061e8895b1077d54",
    "policy-2026.12.22.1": "587b718730573cf7fe3a8210be0534c55fad0ed9e0da8b1340ec0bcfff4cfc10",
    "policy-2026.12.22.2": "034eabeb4f5d09358776f05641dc56abd41df04386bcc0268447aa7e6096072e",
    "policy-2026.12.24.1": "bcf11f0bcd599d820f1767e8b7f2f0d498904e230d8a44741762af11e85258ae",
    "policy-2026.12.24.2": "026d30a56b97a6c53b454a59cbee2c55a825b20b082317a3da59164cfa7eabfd",
    "policy-2026.12.24.3": "2165fc77282df5279bce53b0655116d556113f8609ecd71182f36bf06787ac7b",
    "policy-2026.12.24.4": "aed2639baedbcf5ef8402006f2f4a1ef7a87713e699e30b097861f3231fc2617",
    "policy-2027.01.02.1": "80cc27ebbd36aedbe73a6cbe3f792cf6e641f03bd8ffe72fde359ed25282a976",
}
_RANK = {Verdict.CHO_PHEP: 0, Verdict.HOI_NGUOI: 1, Verdict.CHAN: 2}


def _rule_source(module: ModuleType) -> str:
    """Mã nguồn của mô-đun luật, xuống dòng chuẩn hóa về LF (bản checkout trên Windows có thể là CRLF)."""
    return inspect.getsource(module).replace("\r\n", "\n")


def ruleset_fingerprint(rules: tuple[Rule, ...] = RULES) -> str:
    """SHA-256 của mã luật và mã nguồn từng mô-đun luật, theo thứ tự đăng ký (đổi thứ tự cũng là đổi bộ luật).

    Gồm cả mã nguồn bộ nạp ngữ cảnh (``cuunan.policy.context``): bộ nạp quyết định luật đọc giá trị nào, nên sửa nó cũng
    là đổi bộ luật và phải nâng phiên bản. Gồm cả bộ nhận tên và số điện thoại (``cuunan.policy.pii_patterns``): POL-003 và
    POL-007 chặn hay cho qua đúng theo nó.
    """
    digest = hashlib.sha256()
    for rule in rules:
        module = sys.modules[rule.__module__]
        digest.update(f"{module.RULE_ID}\n{_rule_source(module)}\n".encode())
    digest.update(f"context\n{_rule_source(policy_context)}\n".encode())
    digest.update(f"pii_patterns\n{_rule_source(pii_patterns)}\n".encode())
    return digest.hexdigest()


log = logging.getLogger(__name__)
CRASH_REASON_VI = "Luật gặp lỗi khi xét hành động: chặn để an toàn, cần kiểm tra luật"
CONTEXT_REASON_VI = "Không nạp được ngữ cảnh từ kho: chặn để an toàn"
# Mã lý do của chính cổng (F18 T060), không thuộc luật nào: lần chặn khi luật lỗi mang mã luật đó nhưng lý do là của cổng.
CRASH_REASON_CODE = "POLICY_RULE_ERROR"
CONTEXT_REASON_CODE = "POLICY_CONTEXT_UNAVAILABLE"


def _rule_id(rule: Rule) -> str:
    """Mã của luật theo mô-đun chứa nó; hàm không thuộc mô-đun luật nào mang mã ``POL-000``."""
    return str(getattr(sys.modules.get(rule.__module__), "RULE_ID", "POL-000"))


def _run(rule: Rule, action: ProposedAction) -> PolicyVerdict | None:
    """Đóng khi lỗi (F18 T034, AC-F18-11): luật ném lỗi là ``CHAN`` mang mã của chính luật đó, không bao giờ là cho qua."""
    try:
        return rule(action)
    except Exception:
        log.exception("luật %s lỗi khi xét %s", _rule_id(rule), action.action)
        return PolicyVerdict(
            rule_id=_rule_id(rule),
            verdict=Verdict.CHAN,
            reason_vi=CRASH_REASON_VI,
            reason_code=CRASH_REASON_CODE,
        )


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    verdict: Verdict
    verdicts: tuple[PolicyVerdict, ...]

    @property
    def allowed(self) -> bool:
        return self.verdict == Verdict.CHO_PHEP

    @property
    def trace(self) -> dict[str, object]:
        """Dấu vết ghi lên chính bản ghi của hành động được phép (AC-F18-15): mã luật đã áp dụng và phiên bản bộ luật.

        Kết quả ``CHO_PHEP`` không có bản ghi ``POLICY:*`` riêng; dấu vết này thay cho nó.
        """
        return {"policy": self.rule_ids, "policy_version": POLICY_VERSION}

    @property
    def rule_ids(self) -> list[str]:
        """Mã các luật đã áp dụng cho hành động, theo thứ tự đăng ký."""
        return [v.rule_id for v in self.verdicts]

    @property
    def reasons_vi(self) -> list[str]:
        return [f"{v.rule_id}: {v.reason_vi}" for v in self.verdicts if v.verdict == self.verdict]

    @property
    def reason_codes(self) -> list[str | None]:
        """Mã lý do (F18 T060) của đúng các kết luận trong ``reasons_vi``, cùng thứ tự, để giao diện dịch lý do."""
        return [v.reason_code for v in self.verdicts if v.verdict == self.verdict]


class PolicyViolationError(PermissionError):
    def __init__(self, decision: PolicyDecision, pending_action_id: str | None = None) -> None:
        super().__init__("; ".join(decision.reasons_vi))
        self.decision = decision
        # Mục của hàng "Chờ người có thẩm quyền" khi cổng hỏi người và hành động đã vào hàng chờ (F18 T044).
        self.pending_action_id = pending_action_id


class PolicyEngine:
    def __init__(
        self,
        ledger: DecisionLedger | None = None,
        rules: tuple[Rule, ...] = RULES,
        clock: Callable[[], datetime] | None = None,
        context: Callable[[ProposedAction], ProposedAction] | None = None,
    ) -> None:
        self._ledger = ledger
        self._rules = rules
        self._clock = clock  # None: nhật ký tự lấy giờ máy
        # Bộ nạp ngữ cảnh (F18 T036): đặt lại khóa lấy từ kho trước khi chạy luật. None: tin payload (kiểm thử luật).
        self._context = context

    def _with_context(self, action: ProposedAction) -> tuple[ProposedAction, list[str], PolicyVerdict | None]:
        """Hành động sau khi nạp ngữ cảnh, các khóa bên gọi khai khác kho, và lần chặn nếu bộ nạp lỗi (đóng khi lỗi)."""
        if self._context is None:
            return action, [], None
        try:
            loaded = self._context(action)
        except Exception:
            log.exception("bộ nạp ngữ cảnh lỗi khi xét %s", action.action)
            return (
                action,
                [],
                PolicyVerdict(
                    rule_id="POL-000",
                    verdict=Verdict.CHAN,
                    reason_vi=CONTEXT_REASON_VI,
                    reason_code=CONTEXT_REASON_CODE,
                ),
            )
        overridden = sorted(
            k for k, v in loaded.payload.items() if k in action.payload and action.payload[k] != v
        )
        return loaded, overridden, None

    def check(self, action: ProposedAction, *, record: bool = True) -> PolicyDecision:
        action, overridden, failed = self._with_context(action)
        verdicts = tuple(v for rule in self._rules if (v := _run(rule, action)) is not None)
        if failed is not None:
            verdicts = (*verdicts, failed)
        final = max((v.verdict for v in verdicts), key=_RANK.__getitem__, default=Verdict.CHO_PHEP)
        decision = PolicyDecision(final, verdicts)
        if final != Verdict.CHO_PHEP and record and self._ledger is not None:
            self._ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="policy-guardian",
                action=f"POLICY:{final}",
                incident_id=action.incident_id,
                payload={
                    "policy_version": POLICY_VERSION,
                    "requested": action.action,
                    "by": f"{action.actor_kind}:{action.actor_id}",
                    "rules": [v.model_dump(mode="json") for v in verdicts if v.verdict != Verdict.CHO_PHEP],
                    # khóa bên gọi đã gửi mà giá trị khác kho, tức lời tự khai bộ nạp đã thay (khóa bộ nạp chỉ thêm vào
                    # thì không tính)
                    "overridden": overridden,
                },
                at=self._clock() if self._clock is not None else None,
            )
        return decision

    def enforce(self, action: ProposedAction) -> PolicyDecision:
        """Như ``check`` nhưng ném ``PolicyViolationError`` nếu không phải CHO_PHEP."""
        decision = self.check(action)
        if not decision.allowed:
            raise PolicyViolationError(decision)
        return decision
