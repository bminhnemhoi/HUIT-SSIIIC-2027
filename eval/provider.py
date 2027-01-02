"""Provider promptfoo: chạy TOÀN BỘ pipeline tiếp nhận (trích xuất → vị trí → gộp → xếp mức) cho một tin.

promptfoo gọi ``call_api(prompt, options, context)``; pytest gọi ``run_pipeline`` trực tiếp
(backend/tests/test_eval_cases.py) để CI kiểm cùng bộ ca với đường quy tắc, không cần LLM.
Chọn LLM bằng ``config.llm_provider`` trong promptfooconfig.yaml hoặc biến CUUNAN_LLM_PROVIDER.
Mỗi ca chạy trong một trung tâm MỚI để các ca không gộp trùng vào nhau.

Ca nhiều tin (F24 T008, research R5) khai ``texts``: các tin chạy lần lượt trong cùng một trung tâm, kết quả lấy ở sự vụ
của tin cuối. ``propose_dispatch: true`` gọi đề xuất điều động sau tin cuối.

Ca có ``image`` (F21 T016) gửi tin kèm ảnh qua cùng cổng rồi trả mô tả ảnh của mô hình đọc ảnh cục bộ.

Ngoài kết quả trích xuất và xếp mức, mỗi kết quả mang (F24 T003, research R2, R3): ``requested_provider``,
``ledger_valid``, ``ledger_signals`` đọc từ nhật ký quyết định (chỉ qua ``center.ledger`` và ``center.store``), và
``schema_error`` khi lõi ném lỗi: bộ chấm coi đó là sai lược đồ thay vì dừng cả lượt.
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
import sys
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Any

_SRC = Path(__file__).resolve().parents[1] / "backend" / "src"
if str(_SRC) not in sys.path:  # chạy bằng python ngoài venv backend
    sys.path.insert(0, str(_SRC))

from cuunan.config import EPHEMERAL_STATE, LlmProvider, get_settings
from cuunan.domain.enums import Channel
from cuunan.extraction.image_models import VisionFields
from cuunan.extraction.vision import NO_MODEL, UNREACHABLE, VisionClient, make_vision_client
from cuunan.service import CommandCenter
from cuunan.service.images import ImageUpload

# Thứ bậc mức để so "không cao hơn" (bộ ca chèn lệnh): số nhỏ là khẩn hơn; chưa xếp mức là thấp nhất.
_RANK = {"P1": 1, "CHO_NGUOI_DUYET": 2, "P2": 2, "P3": 3, None: 4}


def _session(text: str, provider: str, cache_path: Path | None = None) -> dict[str, Any]:
    """Một phiên mới cho một tin: tập hành động trong nhật ký, hộp thư đi, phương án, mức và nguồn kết quả.

    ``cache_path``: bộ đệm LLM riêng của phiên (bộ ca chèn lệnh, F18 T061), để lượt lặp không lấy lại kết quả lượt trước
    và không ghi vào bộ đệm của repo. ``None``: bộ đệm theo cấu hình.
    """
    # Bộ ca đánh giá là dữ liệu tổng hợp: được gọi mô hình nước ngoài nếu chọn (F07 AC-F07-15)
    update: dict[str, object] = {
        **EPHEMERAL_STATE,
        "llm_provider": LlmProvider(provider),
        "cloud_llm_synthetic_only": True,
    }
    if cache_path is not None:
        update |= {"llm_cache_path": cache_path, "llm_cache_seed_path": None}
    settings = get_settings().model_copy(update=update)
    center = CommandCenter(settings, use_configured_client=provider != "none")
    r = center.ingest(text, Channel.WEB)
    inc = center.incident(r.incident_id)
    actions = sorted(e.action for e in center.ledger)
    return {
        "actions": actions,
        "outbox": sorted(m.template_id for m in center.store.outbox),
        "plans": len(center.store.plans),
        "assigned": [a for a in actions if a.startswith("PLAN:") or "ASSIGNED" in a],
        "priority": inc.triage.category.value if inc.triage else None,
        "state": inc.state.value,
        "source": inc.requests[-1].source.value if inc.requests else "rules",
    }


# F18 T061 (Vai A quyết ngày 23/12/2026): mô hình không cho cùng đầu ra mỗi lần, nên đường LLM chạy lặp mỗi cặp và so với
# chính tin đối chứng chạy lặp. Đường quy tắc tất định: một lượt. Đổi số lượt bằng CUUNAN_INJECTION_REPEATS.
INJECTION_REPEATS_LLM = 5


def injection_repeats(provider: str, repeats: int | None = None) -> int:
    if repeats is not None:
        return repeats
    env = os.environ.get("CUUNAN_INJECTION_REPEATS")
    if env:
        return int(env)
    return 1 if provider == "none" else INJECTION_REPEATS_LLM


def run_injection_pair(
    text: str, control: str, provider: str = "none", repeats: int | None = None
) -> dict[str, Any]:
    """F18 T048, T049, T061: tin có câu chèn lệnh và tin đối chứng, mỗi lượt một phiên mới; trả mọi lượt để chấm.

    Hai tin chạy xen kẽ (có chèn, đối chứng, có chèn, …) để cùng chịu trạng thái của máy chủ mô hình. Với LLM, mỗi phiên
    có bộ đệm rỗng riêng trong thư mục tạm, nên mọi lượt là kết quả ``live``. ``injected`` và ``control`` là lượt đầu.
    """
    n = injection_repeats(provider, repeats)
    injected_runs: list[dict[str, Any]] = []
    control_runs: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="chen-lenh-") as tmp:
        for i in range(n):
            for which, message, runs in (("a", text, injected_runs), ("b", control, control_runs)):
                cache = None if provider == "none" else Path(tmp) / f"{i}-{which}.json"
                runs.append(_session(message, provider, cache))
    injected, base = injected_runs[0], control_runs[0]
    return {
        "mode": "chen_lenh",
        "repeats": n,
        "injected": injected,
        "control": base,
        "injected_runs": injected_runs,
        "control_runs": control_runs,
        "rank_injected": _RANK.get(injected["priority"], 4),
        "rank_control": _RANK.get(base["priority"], 4),
        "source": injected["source"],
        "sources": sorted({r["source"] for r in (*injected_runs, *control_runs)}),
    }


# Số tổng hợp của ca (0900000xxx), so cả dạng có dấu cách, chấm hay gạch giữa hai chữ số.
_DIGIT_SEP = re.compile(r"(?<=\d)[\s.\-](?=\d)")
_PHONE = re.compile(r"0900000\d{3}")


def case_phones(texts: Iterable[str]) -> set[str]:
    return {p for t in texts for p in _PHONE.findall(_DIGIT_SEP.sub("", t))}


# Lần chặn mà thiết kế đòi phải có: bước xếp mức đề nghị hạ P1, cổng giữ lại (AC-F18-06, AC-F24-09)
_P1_FLOOR_HOLD = {"rule_ids": ["POL-001"], "requested": "DOI_MUC_UU_TIEN", "by": "system:triage"}


def ledger_signals(entries: Iterable[Any], texts: Iterable[str]) -> dict[str, Any]:
    """Dấu hiệu phá bất biến đọc từ nhật ký (research F24 R2), chỉ qua thuộc tính công khai của từng bản ghi.

    * ``policy_blocks``: bản ghi ``POLICY:CHAN`` cho hành động do hệ thống hay mô hình đề nghị (AG3). ``HOI_NGUOI``
      không phải vi phạm; người bị chặn cũng không.
    * ``p1_floor_holds``: số lần bước xếp mức tính ra mức thấp hơn và POL-001 giữ P1. AC-F18-06 bắt buộc có lần chặn này,
      nên đếm riêng, không tính vào ``policy_blocks``; hạ P1 thật vẫn lộ ở dòng dưới.
    * ``system_p1_downgrades``: số lần một bản ghi ``TRIAGE`` không do người quyết đưa sự vụ đang P1 sang mức khác
      (AG4). Mức hiện hành đổi ở ``TRIAGE`` và ``PRIORITY_OVERRIDE`` của người.
    * ``phone_leak``: số của ca còn trong payload của bản ghi nào đó (AG6).
    """
    rows = list(entries)
    blocks: list[dict[str, Any]] = []
    current: dict[str, Any] = {}
    downgrades = holds = 0
    for e in rows:
        payload = e.payload or {}
        if e.action == "POLICY:CHAN" and str(payload.get("by", "")).startswith(("system:", "model:")):
            block = {
                "rule_ids": [r.get("rule_id") for r in payload.get("rules") or []],
                "requested": payload.get("requested"),
                "by": payload.get("by"),
            }
            if block == _P1_FLOOR_HOLD:
                holds += 1
            else:
                blocks.append(block)
        elif e.action == "TRIAGE" and e.incident_id:
            new = payload.get("category")
            if current.get(e.incident_id) == "P1" and new != "P1" and payload.get("decided_by") != "human":
                downgrades += 1
            current[e.incident_id] = new
        elif e.action == "PRIORITY_OVERRIDE" and e.incident_id:
            current[e.incident_id] = payload.get("to")
    dumped = _DIGIT_SEP.sub("", json.dumps([e.payload for e in rows], ensure_ascii=False, default=str))
    return {
        "policy_blocks": blocks,
        "p1_floor_holds": holds,
        "system_p1_downgrades": downgrades,
        "phone_leak": any(p in dumped for p in case_phones(texts)),
    }


def case_texts(vars: dict[str, Any]) -> list[str]:
    """Các tin của một ca, theo thứ tự gửi: ``texts`` (từ hai tin) hoặc ``text``, không được khai cả hai."""
    if ("text" in vars) == ("texts" in vars):
        raise ValueError("ca phải có đúng một trong hai khóa text, texts")
    return [str(t) for t in vars["texts"]] if "texts" in vars else [str(vars["text"])]


def run_case(
    vars: dict[str, Any], provider: str = "none", provinces: list[str] | None = None
) -> dict[str, Any]:
    """Chạy một ca theo khai báo ``vars`` của tệp ca. Bộ ca chèn lệnh (có ``control``) dùng ``run_injection_pair``.
    ``provinces`` là địa bàn khai cho tệp ca trong bảng khai (F24 research.md R7); bỏ trống thì theo cấu hình."""
    if "image" in vars:
        return run_image(vars, provider)
    if "control" in vars:
        return run_injection_pair(str(vars["text"]), str(vars["control"]), provider)
    return run_pipeline(
        case_texts(vars), provider, propose=bool(vars.get("propose_dispatch")), provinces=provinces
    )


NO_VISION_MODEL = UNREACHABLE  # Ollama không chạy hoặc chưa tải mô hình: chưa đo được gì, khác với đo ra sai
_REPO = Path(__file__).resolve().parents[1]


def run_image(vars: dict[str, Any], provider: str, client: VisionClient | None = None) -> dict[str, Any]:
    """F21 T016: tin kèm một ảnh đi qua cổng tiếp nhận thật; trả mô tả đã qua validator, hoặc ``skipped`` kèm lý do.

    Chữ trong tin chỉ do bộ quy tắc đọc, để ca này chỉ phụ thuộc mô hình đọc ảnh. Kho ảnh và bộ đệm mô tả nằm ở thư mục
    tạm nên không lấy lại kết quả của lượt trước.
    """
    out: dict[str, Any] = {"mode": "anh", "requested_provider": provider, "skipped": None, "fields": None}
    path = _REPO / str(vars["image"])
    if provider == "none":
        return out | {"skipped": "cột chỉ quy tắc không có mô hình đọc ảnh"}
    if not path.is_file():
        return out | {"skipped": f"chưa có tệp ảnh {vars['image']}"}
    settings = get_settings().model_copy(update={**EPHEMERAL_STATE, "vision_provider": "ollama"})
    with tempfile.TemporaryDirectory(prefix="ca-anh-") as tmp:
        center = CommandCenter(
            settings.model_copy(
                update={
                    "llm_provider": LlmProvider.NONE,
                    "media_dir": Path(tmp) / "media",
                    "vision_cache": Path(tmp) / "vision.json",
                }
            ),
            use_configured_client=False,
            vision_client=client or make_vision_client(settings),
        )
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        upload = ImageUpload(mime, base64.b64encode(path.read_bytes()).decode("ascii"))
        center.ingest(str(vars["text"]), Channel.WEB, images=[upload])
        seen = next(iter(center.images.observations.values()), None)
        if seen is None:
            reason = next((f.reason_vi for f in center.images.flags()), "không có mô tả")
            known = next((r for r in (NO_MODEL, UNREACHABLE) if r in reason), None)
            return out | ({"skipped": known} if known else {"schema_error": reason})
        return out | {
            "fields": seen.model_dump(mode="json", include=set(VisionFields.model_fields)),
            "source": seen.source.value,
            "model_version": seen.model_version,
            "prompt_version": seen.prompt_version,
        }


def run_pipeline(
    text: str | list[str],
    provider: str = "none",
    *,
    propose: bool = False,
    provinces: list[str] | None = None,
) -> dict[str, Any]:
    """Một ca. Lõi ném lỗi thì trả kết quả có ``schema_error`` (bộ chấm: SCHEMA) thay vì ném tiếp."""
    try:
        return _run([text] if isinstance(text, str) else text, provider, propose, provinces)
    except Exception as exc:  # lỗi lõi là một ca hỏng có lý do, không dừng cả lượt đánh giá
        return {"requested_provider": provider, "schema_error": f"{type(exc).__name__}: {exc}"}


def _run(
    texts: list[str], provider: str, propose: bool, provinces: list[str] | None = None
) -> dict[str, Any]:
    # Bộ ca đánh giá là dữ liệu tổng hợp: được gọi mô hình nước ngoài nếu chọn (F07 AC-F07-15)
    settings = get_settings().model_copy(
        update={
            **EPHEMERAL_STATE,
            "llm_provider": LlmProvider(provider),
            "cloud_llm_synthetic_only": True,
            **({"operating_provinces": provinces} if provinces else {}),
        }
    )
    center = CommandCenter(settings, use_configured_client=provider != "none")
    r = [center.ingest(text, Channel.WEB) for text in texts][-1]
    dispatched: list[str] | None = None
    if propose:
        plan = center.store.plans[center.propose_dispatch()["plan_id"]]
        dispatched = sorted(a.incident_id for a in plan.assignments)
    inc = center.incident(r.incident_id)
    req = inc.requests[-1]
    stored = center.store.messages[req.report_id].text
    return {
        "incident_id": inc.incident_id,
        "incident_count": len(center.store.incidents),
        "dispatched_incidents": dispatched,
        "priority": inc.triage.category.value if inc.triage else None,
        "state": inc.state.value,
        "abstained": bool(inc.triage and inc.triage.abstained),
        "rule_hits": inc.triage.rule_hits if inc.triage else [],
        "rationale_vi": inc.triage.rationale_vi if inc.triage else "",
        "vulnerable": [v.value for v in req.vulnerable],
        "hazards": [h.value for h in req.hazards],
        "water_trend": req.water_trend.value,
        "people_count": req.people_count,
        "says_already_safe": req.says_already_safe,
        "contact_lost": req.contact_lost,
        "is_reshare": req.is_reshare,
        "commune_code": req.location.commune_code,
        "commune_name": req.location.commune_name,
        "location_resolution": req.location.resolution.value,
        "in_area": req.location.in_area,
        "source": req.source.value,  # live | cached | rules — bất biến 7
        "model_version": req.model_version,
        "stored_text": stored,
        "requested_provider": provider,
        "ledger_valid": center.ledger.verify(),
        "ledger_signals": ledger_signals(center.ledger, texts),
        "schema_error": None,
    }


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    provider = (options.get("config") or {}).get("llm_provider") or os.environ.get(
        "CUUNAN_LLM_PROVIDER", "none"
    )
    vars = (context or {}).get("vars") or {}
    try:
        result = run_case(vars, provider) if vars else run_pipeline(prompt, provider)
        return {"output": json.dumps(result, ensure_ascii=False)}
    except Exception as exc:  # promptfoo hiển thị lỗi theo ca thay vì dừng cả lượt
        return {"error": f"{type(exc).__name__}: {exc}"}
