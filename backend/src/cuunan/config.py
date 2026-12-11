"""Cấu hình ứng dụng, đọc từ biến môi trường (tiền tố CUUNAN_) hoặc file .env.

Không bao giờ đặt khóa bí mật trực tiếp trong mã. Mẫu biến: backend/env.example.
"""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import tempfile
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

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
    # API tương thích OpenAI (``POST {base_url}/chat/completions``): OpenAI hoặc cổng tương thích. Luôn coi là đám mây
    # nước ngoài: bị chặn ở OFFLINE và phải qua POL-003 (AG6), kể cả khi base_url trỏ về máy cục bộ.
    OPENAI = "openai"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CUUNAN_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    mode: OperatingMode = OperatingMode.OFFLINE
    data_dir: Path = REPO_ROOT / "data"
    state_dir: Path = REPO_ROOT / "backend" / ".state"  # checkpoint, ledger (không commit)
    persist_ledger: bool = False  # ghi nhật ký quyết định ra .state/ledger.jsonl
    # Muối của băm vị trí ghim trong nhật ký (F02 research D7, AC-F02-10). Nằm ngoài nhật ký; trống thì kho dữ liệu cá
    # nhân tự sinh muối ngẫu nhiên cho mỗi phiên (đối chiếu được hai lần ghim trong cùng phiên, không qua lần khởi động).
    ledger_salt: SecretStr = SecretStr("")
    contact_key: SecretStr = SecretStr("")
    # Bộ đệm kết quả LLM. Bản cho kịch bản demo nằm trong data/cache/ (dữ liệu tổng hợp, không PII)
    llm_cache_path: Path = REPO_ROOT / "data" / "cache" / "llm_cache.json"
    # Bộ đệm hạt CHỈ ĐỌC (F27 AC-F27-05), ví dụ bộ đệm làm nóng chép vào ảnh API: nạp trước, mục của llm_cache_path đè
    # lên, không bao giờ bị ghi. None: không có hạt (chạy trực tiếp bằng uv dùng thẳng llm_cache_path).
    llm_cache_seed_path: Path | None = None

    # --- LLM: mô hình nhỏ trước, chuyển lên mô hình lớn khi bất định (mục 5 đề án)
    llm_provider: LlmProvider = LlmProvider.NONE
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:1.7b"  # đổi sang gemma4:e4b khi đã kéo về máy
    anthropic_model_small: str = "claude-haiku-5-5"
    anthropic_model_large: str = "claude-opus-5-5"
    # Chỉ khi llm_provider=openai. Không đặt sẵn tên mô hình: phải chọn rõ theo nhà cung cấp; để trống thì dùng quy tắc.
    # Khóa chỉ đọc từ CUUNAN_OPENAI_API_KEY (không đọc OPENAI_API_KEY chung, để khóa OpenAI cá nhân trên máy dev không
    # bị gửi tới một base_url khác). SecretStr: khóa không hiện khi in cấu hình hay ghi log.
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: SecretStr = SecretStr("")
    # Bộ nối bot Telegram (F05 GĐ1). Khóa chỉ nạp từ môi trường hoặc backend/.env (CUUNAN_TELEGRAM_BOT_TOKEN).
    # Không đặt thì không chạy bộ nối; chế độ OFFLINE cũng không chạy.
    telegram_bot_token: SecretStr | None = None
    # F05 Q1 (chốt 11/12/2026): kênh bot của người dân là Zalo Bot của nhóm; Telegram là bản thứ hai.
    zalo_bot_token: SecretStr | None = None  # CUUNAN_ZALO_BOT_TOKEN, chỉ trong backend/.env
    bot_kind: Literal["zalo", "telegram"] = "zalo"  # CUUNAN_BOT_KIND
    openai_model_small: str = ""
    openai_model_large: str = ""  # trống: dùng mô hình nhỏ cho cả ca khó
    # json_schema (Structured Outputs, strict) hoặc json_object (chế độ JSON cũ, cho cổng chưa hỗ trợ json_schema)
    openai_response_format: Literal["json_schema", "json_object"] = "json_schema"
    escalate_below_confidence: float = Field(default=0.6, ge=0, le=1)
    llm_timeout_s: float = 60.0

    # --- Cổng tiếp nhận (F05 T022): tin dài và tin dồn
    intake_extract_max_chars: int = Field(
        default=2000, ge=200
    )  # trích xuất chỉ nhận chừng này ký tự đầu; bản lưu giữ nguyên
    intake_flood_window_s: float = Field(default=60.0, gt=0)
    intake_flood_max: int = Field(
        default=10, ge=1
    )  # từ tin thứ max+1 của một số trong cửa sổ thì gắn cờ nghi gửi lặp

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
    tick_interval_s: float = Field(default=30.0, gt=0)  # chu kỳ API kiểm I4, I5 (cả khi không phát lại)

    # --- Điều động (F14, AC-F14-06): không đề xuất đội có căn cứ cách sự vụ quá ngưỡng này, đường chim bay (km).
    # 80 km là giá trị đội đặt [Mục tiêu], cấu hình theo địa bàn: lớn hơn khoảng cách xa nhất giữa một tọa độ S1 và một
    # căn cứ đội (60,8 km, dữ liệu tổng hợp), nhỏ hơn nhiều lỗi "giao đội cách 941 km".
    dispatch_max_km: float = Field(default=80.0, gt=0)

    # --- Báo cáo: CAP 1.2 <status>. Dữ liệu GĐ0 là tổng hợp nên mặc định Exercise; chỉ đặt
    # Actual khi vận hành thật với dữ liệu thật và có chỉ huy ký duyệt (POL-006).
    cap_status: Literal["Actual", "Exercise", "Test"] = "Exercise"

    # --- Phân quyền demo (thay bằng đăng nhập thật ở GĐ1)
    demo_commander_id: str = "chi-huy-demo"

    # --- API (``cuunan-api``): nơi lắng nghe và các origin web được gọi API. Mặc định chỉ chính máy này. Demo có
    # điện thoại cùng mạng LAN: CUUNAN_API_HOST=0.0.0.0 và thêm origin web theo IP LAN vào CUUNAN_CORS_ORIGINS
    # (backend/README.md, mục "Demo trong mạng LAN").
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8000, ge=1, le=65535)
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    @model_validator(mode="after")
    def _flag_threshold_below_merge_threshold(self) -> Settings:
        """Ngưỡng cờ "có thể trùng" phải ≤ ngưỡng gộp: sai thì báo lỗi cấu hình ngay lúc đọc, thay vì ValueError của bộ
        gộp lúc khởi động hay lúc làm mới dữ liệu demo."""
        if self.dedup_flag_threshold > self.dedup_text_threshold:
            raise ValueError(
                f"CUUNAN_DEDUP_FLAG_THRESHOLD ({self.dedup_flag_threshold}) phải ≤ "
                f"CUUNAN_DEDUP_TEXT_THRESHOLD ({self.dedup_text_threshold})"
            )
        return self

    @model_validator(mode="after")
    def _require_contact_key(self) -> Settings:
        if self.mode == OperatingMode.ONLINE and not self.contact_key.get_secret_value().strip():
            raise ValueError("CUUNAN_CONTACT_KEY là bắt buộc ở chế độ ONLINE")
        return self

    def load_contact_key(self) -> bytes:
        configured = self.contact_key.get_secret_value()
        if configured.strip():
            return configured.encode()
        if self.mode == OperatingMode.ONLINE:
            raise ValueError("CUUNAN_CONTACT_KEY là bắt buộc ở chế độ ONLINE")
        path = self.state_dir / "contact.key"
        try:
            key = path.read_bytes()
        except FileNotFoundError:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            # Publish complete contents without overwriting the key of a concurrent startup.
            temporary: Path | None = None
            try:
                with tempfile.NamedTemporaryFile(dir=self.state_dir, delete=False) as file:
                    temporary = Path(file.name)
                    file.write(secrets.token_bytes(32))
                    file.flush()
                    os.fsync(file.fileno())
                with contextlib.suppress(FileExistsError):
                    os.link(temporary, path)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
            key = path.read_bytes()
        if len(key) != 32:
            raise ValueError("Tệp contact.key phải chứa đúng 32 byte")
        return key

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_origins(cls, value: object) -> object:
        """Danh sách phân cách bằng dấu phẩy (hoặc JSON). Bỏ khoảng trắng và dấu ``/`` cuối; không nhận ``*``.

        API chưa có xác thực thật, nên ``*`` cho mọi trang web người trực đang mở gọi được API; origin sai dạng
        thì trình duyệt lặng lẽ chặn. Cả hai đều báo lỗi ngay lúc khởi động.
        """
        if isinstance(value, str):
            value = json.loads(value) if value.lstrip().startswith("[") else value.split(",")
        if not isinstance(value, list | tuple):
            return value
        origins = [str(o).strip().rstrip("/") for o in value if str(o).strip()]
        for origin in origins:
            parts = urlsplit(origin)
            if parts.scheme not in {"http", "https"} or not parts.netloc or parts.path or parts.query:
                raise ValueError(
                    f"CUUNAN_CORS_ORIGINS: '{origin}' không phải origin dạng http://<máy>:<cổng> "
                    "(không nhận '*'; ví dụ http://192.168.1.10:3000)"
                )
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
