"""Bản tóm tắt lượt chạy (F24 T030, AC-F24-18): dùng chung cho bộ ca, script chỉ số và bộ chạy đầu–cuối.

Bản tóm tắt chỉ chép lại điều đã ghi lúc chạy: giờ, mã commit và phiên bản lấy từ khối ``run`` của lượt chạy, không lấy
lại lúc tính chỉ số. Nhờ vậy tính hai lần trên cùng một lượt chạy cho cùng một tệp. Trường nào lượt chạy không ghi thì
để ``None``, không đoán.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
from collections.abc import Mapping
from typing import Any

DEV_WARNING = "Số trên tập phát triển; không dùng làm kết quả"
UNREVIEWED_WARNING = "Nhãn chưa được người rà; không dùng làm kết quả"
REVIEWED = "DA_RA_SOAT"

# Vai trò trong ``scenario.json`` (F04) sang vai trò trong bảng khai và giao thức (F24)
ROLES = {"phat_trien": "phat-trien", "hieu_chuan": "hieu-chuan", "giu_rieng": "giu-rieng"}
SOURCES = ("live", "cached", "rules")


def normalise_role(role: str | None) -> str:
    """Vai trò thiếu hoặc lạ thì coi là tập phát triển: hướng sai an toàn hơn là gọi nhầm thành tập giữ riêng."""
    value = (role or "").replace("_", "-")
    return value if value in ROLES.values() else "phat-trien"


def machine_info() -> dict[str, Any]:
    """Cấu hình máy đi kèm mọi số đo thời gian. Không ghi tên máy hay tên người dùng."""
    return {
        "cpu": platform.processor() or platform.machine() or "không rõ",
        "cpu_count": os.cpu_count(),
        "ram_gb": _ram_gb(),
        "os": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
    }


def _ram_gb() -> float | None:
    """Tổng RAM bằng thư viện chuẩn; ``None`` khi hệ điều hành không cho đọc."""
    try:
        if platform.system() == "Windows":
            import ctypes

            class _Status(ctypes.Structure):
                _fields_ = [
                    ("length", ctypes.c_ulong),
                    ("load", ctypes.c_ulong),
                    *[
                        (name, ctypes.c_ulonglong)
                        for name in (
                            "total",
                            "avail",
                            "total_page",
                            "avail_page",
                            "total_v",
                            "avail_v",
                            "ext",
                        )
                    ],
                ]

            status = _Status()
            status.length = ctypes.sizeof(status)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):  # type: ignore[attr-defined]
                return None
            total = int(status.total)
        else:
            total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")  # type: ignore[attr-defined]
    except (AttributeError, OSError, ValueError):
        return None
    return round(total / 1024**3, 1)


def build_summary(
    *,
    dataset_role: str | None,
    run: Mapping[str, Any] | None = None,
    counts: Mapping[str, int] | None = None,
    by_source: Mapping[str, int] | None = None,
    label_review_status: str | None = None,
    seed: int | None = None,
    machine: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """``RunSummary`` (data-model F24). ``run`` là khối ``run`` do ``cuunan-replay --rows`` ghi."""
    r = dict(run or {})
    role = normalise_role(dataset_role)
    warnings = [DEV_WARNING] if role == "phat-trien" else []
    if label_review_status is not None and label_review_status != REVIEWED:
        warnings.append(UNREVIEWED_WARNING)
    sources = {k: int((by_source or {}).get(k, 0)) for k in SOURCES}
    body: dict[str, Any] = {
        "started_at": r.get("started_at"),
        "finished_at": r.get("finished_at"),
        "git_commit": r.get("git_commit"),
        "ruleset_version": r.get("ruleset_version"),
        "policy_version": r.get("policy_version"),
        "model_version": r.get("model_versions") or r.get("model_version"),
        "requested_provider": r.get("requested_provider"),
        "mode": r.get("mode"),
        "dataset_role": role,
        "label_review_status": label_review_status,
        "files": dict(r.get("files") or {}),
        "counts": {
            k: int((counts or {}).get(k, 0)) for k in ("total", "pass", "fail", "known_defect", "violations")
        },
        "by_source": sources,
        "seed": seed,
        "warning_vi": ". ".join(warnings) or None,
        "machine": dict(machine) if machine is not None else None,
    }
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {"run_id": digest[:12], **body}
