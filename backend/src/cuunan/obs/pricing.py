"""Bảng giá mô hình có ngày và chi phí của một lần gọi (F25 T012; data-model.md mục 5).

Chi phí = số token đo được trong phản hồi × giá trong ``data/reference/llm_pricing.json``. Mô hình cục bộ luôn 0
(``mo_hinh_cuc_bo``). Thiếu số token, thiếu mục trong bảng hay không có bảng thì ``chua_do``: không ước lượng (AG8).
Bảng sai lược đồ bị từ chối khi nạp; trong luồng xử lý tin, bảng hỏng chỉ làm mọi lần gọi đám mây thành ``chua_do``.
"""

from __future__ import annotations

import logging
import math
import threading
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

log = logging.getLogger(__name__)

CostStatus = Literal["do_duoc", "mo_hinh_cuc_bo", "chua_do"]

# Giá phẳng của bảng chỉ đúng tới ngưỡng này: trang giá của Anthropic (tra 2026-12-11) tính Claude Haiku 5.5 theo bậc,
# lời nhắc trên 100.000 token giá cao hơn. Lược đồ bảng giá chưa có trường bậc, nên lần gọi vượt ngưỡng là chưa đo.
_FLAT_PRICE_MAX_INPUT_TOKENS: dict[tuple[str, str], int] = {("anthropic", "claude-haiku-5-5"): 100_000}


class PriceTableError(ValueError):
    """Bảng giá không đúng contracts/llm-pricing.schema.json hay validator của data-model.md mục 5."""


class PriceEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: str = Field(min_length=1)
    model: str = Field(min_length=1)
    input_usd_per_mtok: float = Field(ge=0, strict=True)
    output_usd_per_mtok: float = Field(ge=0, strict=True)
    as_of: date
    source: AnyHttpUrl

    @field_validator("input_usd_per_mtok", "output_usd_per_mtok")
    @classmethod
    def _finite_rate(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("đơn giá phải là số hữu hạn")
        return value

    @field_validator("as_of")
    @classmethod
    def _not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("as_of ở tương lai: ngày tra trang giá phải là ngày đã qua")
        return value


class PriceTable(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: str = Field(min_length=1)
    currency: Literal["USD"]
    entries: tuple[PriceEntry, ...]

    @model_validator(mode="after")
    def _unique_models(self) -> PriceTable:
        seen: set[tuple[str, str]] = set()
        for entry in self.entries:
            pair = (entry.provider, entry.model)
            if pair in seen:
                raise ValueError(f"trùng mục bảng giá {entry.provider}/{entry.model}")
            seen.add(pair)
        return self

    def lookup(self, provider: str, model: str) -> PriceEntry | None:
        return next((e for e in self.entries if e.provider == provider and e.model == model), None)


def parse_price_table(raw: str | bytes) -> PriceTable:
    try:
        return PriceTable.model_validate_json(raw)
    except ValidationError as exc:
        raise PriceTableError(f"bảng giá không hợp lệ: {exc.error_count()} lỗi") from exc


def load_price_table(path: Path) -> PriceTable:
    return parse_price_table(path.read_bytes())


def price_call(
    table: PriceTable | None,
    provider: str,
    model: str,
    *,
    local: bool,
    ok: bool,
    input_tokens: int | None,
    output_tokens: int | None,
) -> tuple[float | None, CostStatus, date | None]:
    """Trả (chi phí USD, trạng thái, ngày bảng giá) của một lần gọi."""
    if local:
        return 0.0, "mo_hinh_cuc_bo", None
    if not ok or input_tokens is None or output_tokens is None or table is None:
        return None, "chua_do", None
    entry = table.lookup(provider, model)
    if entry is None:
        return None, "chua_do", None
    limit = _FLAT_PRICE_MAX_INPUT_TOKENS.get((provider, model))
    if limit is not None and input_tokens > limit:
        return None, "chua_do", None
    try:
        cost = (
            input_tokens * entry.input_usd_per_mtok + output_tokens * entry.output_usd_per_mtok
        ) / 1_000_000
    except OverflowError:
        return None, "chua_do", None
    if not math.isfinite(cost):
        return None, "chua_do", None
    return cost, "do_duoc", entry.as_of


_lock = threading.Lock()
_active: PriceTable | None = None
_configured = False


def use_price_table(table: PriceTable | None) -> None:
    """Đặt bảng giá dùng cho các lần gọi sau (None: mọi lần gọi đám mây là chưa đo)."""
    global _active, _configured
    with _lock:
        _active, _configured = table, True


def configure(path: Path) -> PriceTable | None:
    """Nạp bảng giá theo cấu hình. Không có tệp thì không có bảng; tệp sai lược đồ thì ném ``PriceTableError``."""
    table = load_price_table(path) if path.is_file() else None
    if table is None:
        log.warning("không thấy bảng giá %s: chi phí gọi mô hình đám mây là chưa đo", path)
    use_price_table(table)
    return table


def active_price_table() -> PriceTable | None:
    """Bảng giá hiện hành; lần đầu nạp theo ``llm_pricing_path`` của cấu hình. Bảng hỏng không làm hỏng xử lý tin."""
    with _lock:
        if _configured:
            return _active
    from cuunan.config import get_settings

    try:
        return configure(get_settings().llm_pricing_path)
    except (OSError, PriceTableError):
        log.exception("bảng giá không dùng được: chi phí gọi mô hình đám mây là chưa đo")
        use_price_table(None)
        return None
