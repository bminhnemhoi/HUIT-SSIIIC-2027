"""Cấu hình ứng dụng, đọc từ biến môi trường (tiền tố CUUNAN_) hoặc file .env.

Không bao giờ đặt khóa bí mật trực tiếp trong mã. Mẫu biến: backend/env.example.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class OperatingMode(StrEnum):
    """Ba chế độ vận hành (bất biến 7: demo phải chạy OFFLINE)."""

    ONLINE = "ONLINE"  # LLM đám mây + API trực tiếp
    DEGRADED = "DEGRADED"  # LLM đám mây qua 4G, bản đồ và dữ liệu môi trường lưu sẵn
    OFFLINE = "OFFLINE"  # chỉ mô hình cục bộ (Ollama) + bộ đệm + quy tắc


class LlmProvider(StrEnum):
    NONE = "none"  # chỉ dùng bộ trích xuất quy tắc (kiểm thử, demo không mô hình)
    OLLAMA = "ollama"
    ANTHROPIC = "anthropic"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CUUNAN_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    mode: OperatingMode = OperatingMode.OFFLINE
    data_dir: Path = REPO_ROOT / "data"
    state_dir: Path = REPO_ROOT / "backend" / ".state"  # checkpoint, ledger (không commit)
    persist_ledger: bool = False  # ghi nhật ký quyết định ra .state/ledger.jsonl
    # Bộ đệm kết quả LLM. Bản cho kịch bản demo nằm trong data/cache/ (dữ liệu tổng hợp, không PII)
    llm_cache_path: Path = REPO_ROOT / "data" / "cache" / "llm_cache.json"

    # --- LLM: mô hình nhỏ trước, chuyển lên mô hình lớn khi bất định (mục 5 đề án)
    llm_provider: LlmProvider = LlmProvider.NONE
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:1.7b"  # đổi sang gemma4:e4b khi đã kéo về máy
    anthropic_model_small: str = "claude-haiku-5-5"
    anthropic_model_large: str = "claude-opus-5-5"
    escalate_below_confidence: float = Field(default=0.6, ge=0, le=1)
    llm_timeout_s: float = 60.0

    # --- Địa bàn hoạt động: kết quả giải địa chỉ ngoài các tỉnh này bị loại (tránh khớp bậy)
    operating_provinces: list[str] = Field(default_factory=lambda: ["Đắk Lắk"])
    # Gợi ý địa bàn: tỉnh CŨ ưu tiên khi tên xã trơn trùng giữa hai vùng của tỉnh mới
    # (S1: Đông Đắk Lắk = Phú Yên cũ). Không phải bộ lọc — ứng viên ngoài gợi ý vẫn được xét.
    area_hint_old_provinces: list[str] = Field(default_factory=lambda: ["Phú Yên"])
    scenario: str = "S1-dong-dak-lak-2025-11"

    # --- Gộp trùng
    dedup_radius_m: float = 800.0
    dedup_window_min: int = 1440  # tin cập nhật/đăng lại về cùng hộ có thể đến sau cả ngày
    dedup_text_threshold: float = 0.55
    # F09: ngưỡng cờ "có thể trùng" ≤ điểm < ngưỡng gộp thì để riêng và gắn cờ cho người trực, không tự gộp.
    dedup_flag_threshold: float = Field(default=0.35, ge=0, le=1)

    # --- Triage
    abstain_below_extraction_confidence: float = Field(default=0.5, ge=0, le=1)
    p1_escalation_minutes: int = 30  # bất biến I4
    stale_after_hours: float = 6.0  # bất biến I5

    # --- Báo cáo: CAP 1.2 <status>. Dữ liệu GĐ0 là tổng hợp nên mặc định Exercise; chỉ đặt
    # Actual khi vận hành thật với dữ liệu thật và có chỉ huy ký duyệt (POL-006).
    cap_status: Literal["Actual", "Exercise", "Test"] = "Exercise"

    # --- Phân quyền demo (thay bằng đăng nhập thật ở GĐ1)
    demo_commander_id: str = "chi-huy-demo"


@lru_cache
def get_settings() -> Settings:
    return Settings()
