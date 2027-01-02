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


# F11: ngưỡng xếp mức khi không có luật tính mạng. U ≥ θ1 thì chờ người (gợi ý xem xét P1), U ≥ θ2 thì P2, dưới θ2
# thì P3. Giá trị khởi đầu minh họa, hiệu chuẩn theo địa bàn ở GĐ1. Đổi mặc định thì đổi TRIAGE_MODEL_VERSION.
TRIAGE_THETA1_DEFAULT = 65.0
TRIAGE_THETA2_DEFAULT = 40.0

# Lượt đo, đánh giá và phát lại bằng dòng lệnh chạy trên bộ nhớ, dù biến môi trường bật kho bền: chúng không được đọc hay
# ghi dữ liệu của bàn trực (F03 research R4). Dùng: ``settings.model_copy(update={**EPHEMERAL_STATE, …})``.
EPHEMERAL_STATE: dict[str, object] = {
    "store_backend": "memory",
    "checkpoint_backend": "memory",
    "persist_ledger": False,
}


class LlmProvider(StrEnum):
    NONE = "none"  # chỉ dùng bộ trích xuất quy tắc (kiểm thử, demo không mô hình)
    OLLAMA = "ollama"
    ANTHROPIC = "anthropic"
    # API tương thích OpenAI (``POST {base_url}/chat/completions``): OpenAI hoặc cổng tương thích. Luôn coi là đám mây
    # nước ngoài: bị chặn ở OFFLINE và phải qua POL-003 (AG6), kể cả khi base_url trỏ về máy cục bộ.
    OPENAI = "openai"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # utf-8-sig: file .env do Notepad/PowerShell ghi có BOM vẫn đọc đúng biến đầu tiên
        env_prefix="CUUNAN_",
        env_file=".env",
        env_file_encoding="utf-8-sig",
        extra="ignore",
    )

    mode: OperatingMode = OperatingMode.OFFLINE
    # F19 US4, research R7: bộ theo dõi kết nối. Không có địa chỉ dò thì không dò gì (mặc định; demo chạy OFFLINE).
    mode_probe_url: str | None = None
    mode_probe_interval_s: float = Field(default=15.0, gt=0)  # [Mục tiêu]
    mode_probe_timeout_s: float = Field(default=5.0, gt=0)
    mode_probe_failures: int = Field(default=3, ge=1)  # AC-F19-03
    mode_upgrade_stable_min: float = Field(default=10.0, ge=0)  # [Mục tiêu] AC-F19-14
    data_dir: Path = REPO_ROOT / "data"
    state_dir: Path = REPO_ROOT / "backend" / ".state"  # checkpoint, ledger (không commit)
    # Lưu nhật ký quyết định vào kho chỉ ghi thêm .state/ledger.sqlite3 (F02 T016); tệp .state/ledger.jsonl cũ được
    # nhập một lần khi kho còn rỗng. Tắt: nhật ký chỉ trong bộ nhớ (vẫn cất vào ledger-archive/ khi làm mới demo).
    persist_ledger: bool = False
    # NORMAL: không mất giao dịch đã xác nhận khi tiến trình chết (AC-F02-06). FULL: bền cả khi mất điện, ghi chậm hơn.
    ledger_sync: Literal["NORMAL", "FULL"] = "NORMAL"
    # F03 T016, T017: kho và điểm lưu còn sau khi tiến trình tắt (``<state_dir>/store.sqlite``, ``vault.sqlite``,
    # ``checkpoints.sqlite``). ``memory`` là mặc định cho kiểm thử và phát lại; máy trực dùng ``sqlite`` cho cả hai, kèm
    # ``persist_ledger``: kho bền mà nhật ký mất thì sự vụ không còn dấu vết quyết định.
    store_backend: Literal["memory", "sqlite"] = "memory"
    checkpoint_backend: Literal["memory", "sqlite"] = "memory"
    # Muối của băm vị trí ghim trong nhật ký (F02 research D7, AC-F02-10). Nằm ngoài nhật ký; trống thì kho dữ liệu cá
    # nhân tự sinh muối ngẫu nhiên cho mỗi phiên (đối chiếu được hai lần ghim trong cùng phiên, không qua lần khởi động);
    # với ``store_backend=sqlite`` thì muối tự sinh nằm trong ``vault.sqlite`` và giữ qua lần khởi động.
    ledger_salt: SecretStr = SecretStr("")
    contact_key: SecretStr = SecretStr("")
    # F26 GĐ1 (data-model mục 7, research R4, R5, R6): ``demo`` lấy danh tính từ X-Actor-Id, X-Actor-Role (tự khai, không
    # phải xác thực); ``login`` lấy từ phiên đăng nhập bằng tài khoản cục bộ. Các thời hạn và ngưỡng là [Mục tiêu].
    auth_mode: Literal["demo", "login"] = "demo"
    session_secret: SecretStr = SecretStr("")  # khóa ký cookie phiên; bắt buộc khi auth_mode là login
    session_ttl_h: float = Field(default=8.0, gt=0, le=24)
    login_max_failures: int = Field(default=5, ge=1, le=20)
    login_lock_min: int = Field(default=15, ge=1, le=24 * 60)
    reauth_ttl_min: int = Field(default=5, ge=1, le=60)
    accounts_path: Path | None = None  # mặc định <state_dir>/accounts.json (ngoài kho mã)
    # Bộ đệm kết quả LLM. Bản cho kịch bản demo nằm trong data/cache/ (dữ liệu tổng hợp, không PII)
    llm_cache_path: Path = REPO_ROOT / "data" / "cache" / "llm_cache.json"
    # F21 (research R-04): ảnh đã xóa EXIF, đặt tên theo sha256, không commit. Giới hạn là [Mục tiêu], chỉnh được.
    media_dir: Path = REPO_ROOT / "backend" / ".data" / "media"
    image_max_bytes: int = (
        10 * 1024 * 1024
    )  # mỗi ảnh sau giải mã base64; lớn hơn thì giữ, gắn cờ, không mô tả
    max_images: int = 10  # mỗi tin nhận tối đa
    described_images: int = 3  # chỉ mô tả bấy nhiêu ảnh đầu của một tin
    # Mô tả ảnh bằng mô hình CỤC BỘ (F21 contracts/vision-output.md). Mặc định tắt: ảnh vẫn được nhận, lưu và gắn cờ
    # "chưa mô tả được"; bật bằng CUUNAN_VISION_PROVIDER=ollama khi máy demo đã kéo mô hình đọc ảnh về.
    vision_provider: Literal["none", "ollama"] = "none"
    vision_url: str | None = None  # trống: dùng ollama_url. Chỉ nhận máy này hoặc tên khai ở local_hosts
    # Tên máy khai thêm là "máy này" cho bộ đọc ảnh, ví dụ máy GPU trong phòng chỉ huy (CUUNAN_LOCAL_HOSTS=gpu-box,…)
    local_hosts: Annotated[list[str], NoDecode] = Field(default_factory=list)
    vision_model: str = "gemma4:e4b"
    vision_timeout_s: float = Field(default=60.0, gt=0)  # [Mục tiêu]
    vision_max_retries: int = Field(default=2, ge=0, le=2)  # AC-F21-06: tối đa 1 lần gọi và 2 lần thử lại
    # Bộ đệm mô tả ảnh: chỉ khóa băm và trường quan sát, không chứa ảnh (dữ liệu tổng hợp, không PII)
    vision_cache: Path = REPO_ROOT / "data" / "cache" / "vision_cache.json"
    # Bộ đệm hạt CHỈ ĐỌC (F27 AC-F27-05), ví dụ bộ đệm làm nóng chép vào ảnh API: nạp trước, mục của llm_cache_path đè
    # lên, không bao giờ bị ghi. None: không có hạt (chạy trực tiếp bằng uv dùng thẳng llm_cache_path).
    llm_cache_seed_path: Path | None = None

    # Truy vết tắt mặc định. Khóa chỉ được nạp từ môi trường hoặc .env.
    trace_enabled: bool = False
    trace_endpoint: str = "http://127.0.0.1:3035/api/public/otel/v1/traces"
    trace_allowed_hosts: list[str] = Field(default_factory=list)
    trace_headers: SecretStr | None = None
    # Bảng giá có ngày (F25 T012): chi phí = token đo được × giá; mô hình không có trong bảng thì chi phí là chưa đo.
    llm_pricing_path: Path = REPO_ROOT / "data" / "reference" / "llm_pricing.json"

    # --- LLM: mô hình nhỏ trước, chuyển lên mô hình lớn khi bất định (mục 5 đề án)
    llm_provider: LlmProvider = LlmProvider.NONE
    # F07 AC-F07-15: khai báo rõ rằng dữ liệu đi qua mô hình ĐẶT Ở NƯỚC NGOÀI (anthropic, openai) chỉ là dữ liệu tổng
    # hợp (phát lại, đánh giá). Chưa khai báo thì không tạo nhà cung cấp đó, hệ thống chạy bằng quy tắc và ghi lý do.
    # Bỏ cờ này khi bộ che họ tên của F06 (T019, T020) đã gộp. CLI phát lại và bộ đánh giá tự khai báo.
    cloud_llm_synthetic_only: bool = False

    # F10 GĐ1: gọi lại xác nhận hoặc báo sai phải kèm bốn câu (ai, ở đâu, bao nhiêu người, nguy hiểm gì). Tắt tới khi
    # ô bốn câu của bàn trực (F10 T041, Vai D) có, để bàn trực hiện tại không bị trả 422.
    callback_answers_required: bool = False
    # F10 GĐ1 (research.md R-08): "đồng loạt" khi từ chừng này số mới gửi cùng một nội dung trong khoảng này. Công khai ở
    # /api/meta. Chỉ đổi số nguồn, không hạ mức.
    credibility_burst_min_numbers: int = Field(default=3, ge=2)
    credibility_burst_window_minutes: int = Field(default=10, ge=1)
    # F10 research.md R-09: cờ "số từng báo sai" là hồ sơ hành vi của một số liên lạc, tắt tới khi Vai A rà căn cứ
    credibility_false_report_flag: bool = False
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:1.7b"  # đổi sang gemma4:e4b khi đã kéo về máy
    anthropic_model_small: str = "claude-haiku-5-5"
    anthropic_model_large: str = "claude-opus-5-5"
    # Chỉ khi llm_provider=openai. Không đặt sẵn tên mô hình: phải chọn rõ theo nhà cung cấp; để trống thì dùng quy tắc.
    # Khóa chỉ đọc từ CUUNAN_OPENAI_API_KEY (không đọc OPENAI_API_KEY chung, để khóa OpenAI cá nhân trên máy dev không
    # bị gửi tới một base_url khác). SecretStr: khóa không hiện khi in cấu hình hay ghi log.
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: SecretStr = SecretStr("")
    openai_model_small: str = ""
    openai_model_large: str = ""  # trống: dùng mô hình nhỏ cho cả ca khó
    # json_schema (Structured Outputs, strict) hoặc json_object (chế độ JSON cũ, cho cổng chưa hỗ trợ json_schema)
    openai_response_format: Literal["json_schema", "json_object"] = "json_schema"
    escalate_below_confidence: float = Field(default=0.6, ge=0, le=1)
    llm_timeout_s: float = 60.0
    # F03 data-model mục 6, F07 T041: số lần thử lại khi đầu ra của mô hình sai cấu trúc hoặc sai nghĩa
    extract_max_retries: int = Field(default=2, ge=0, le=2)
    # F19 T024 (AC-F19-16, research.md R6): ở DEGRADED, tin đã che không dài quá ngưỡng này đi mô hình đám mây nhỏ; tin
    # dài hơn đi mô hình cục bộ, không có thì bộ quy tắc. Số đo chọn ngưỡng ở research.md R6 (T025).
    degraded_cloud_max_chars: int = Field(default=280, ge=1)
    # Mô hình Ollama cục bộ (ở ``ollama_url``) cho tin dài ở DEGRADED khi máy khách chính là đám mây. Trống: không có
    # mô hình cục bộ, tin dài dùng bộ quy tắc. Ollama trỏ sang máy khác hay mô hình ``:cloud`` không được nhận làm cục bộ.
    degraded_local_model: str | None = None

    # --- F38 US6: tầng vùng im lặng. Ô có từ ngần này nhà trong vùng ngập và không có tin có vị trí trong khung giờ là
    # "vùng im lặng". Cả hai là [Mục tiêu] (research.md Q2, chờ Vai A hỏi cán bộ xã).
    silence_min_buildings: int = Field(default=30, ge=1)
    silence_window_hours: int = Field(default=6, ge=1, le=72)

    # --- Cổng tiếp nhận (F05 T022): tin dài và tin dồn
    intake_extract_max_chars: int = Field(
        default=2000, ge=200
    )  # trích xuất chỉ nhận chừng này ký tự đầu; bản lưu giữ nguyên
    intake_flood_window_s: float = Field(default=60.0, gt=0)
    intake_flood_max: int = Field(
        default=10, ge=1
    )  # từ tin thứ max+1 của một số trong cửa sổ thì gắn cờ nghi gửi lặp

    # --- Tin thoại (F20): phiên âm trên máy này, không gửi âm thanh đi đâu. faster-whisper là gói cài riêng; thiếu gói
    # hay thiếu mô hình thì hệ thống vẫn chạy, tin thoại được giữ và chờ người nghe.
    asr_engine: Literal["none", "faster_whisper"] = "none"
    asr_model_dir: Path | None = None  # thư mục mô hình CTranslate2 có sẵn trên đĩa; không tải gì qua mạng
    asr_compute_type: str = "int8"
    # Có chữ của người dân. Trống: kho bền dùng <state_dir>/asr_cache.json, kho trong bộ nhớ không ghi ra đĩa
    asr_cache_path: Path | None = None
    asr_max_seconds: float = Field(default=120, gt=0, le=120)  # [Mục tiêu]
    asr_max_bytes: int = Field(
        default=10_000_000, gt=0
    )  # [Mục tiêu]; lớn hơn thì giữ âm thanh, chờ người nghe
    # Nghe một tin lâu hơn mức này là bộ nhận dạng treo: tin đó và các tin sau chờ người nghe. [Mục tiêu]
    asr_timeout_s: float = Field(default=300, gt=0)
    # Đoạn có độ tin cậy dưới ngưỡng này thì trường đọc từ nó mang cờ "đọc lại". [Mục tiêu], chọn lại trên phần chọn của
    # tập ghi âm (F20 research R4). Chỉ gắn cờ, không bao giờ đổi mức.
    asr_reread_below: float = Field(default=0.6, ge=0, le=1)

    # --- Địa bàn hoạt động: kết quả giải địa chỉ ngoài các tỉnh này bị loại (tránh khớp bậy)
    operating_provinces: list[str] = Field(default_factory=lambda: ["Đắk Lắk"])
    # Gợi ý địa bàn: tỉnh CŨ ưu tiên khi tên xã trơn trùng giữa hai vùng của tỉnh mới
    # (S1: Đông Đắk Lắk = Phú Yên cũ). Không phải bộ lọc — ứng viên ngoài gợi ý vẫn được xét.
    area_hint_old_provinces: list[str] = Field(default_factory=lambda: ["Phú Yên"])
    scenario: str = "S1-dong-dak-lak-2025-11"

    # --- Gộp trùng
    dedup_radius_m: float = 800.0
    dedup_window_min: int = 1440  # tin cập nhật/đăng lại về cùng hộ có thể đến sau cả ngày
    # Quá cửa sổ gộp nhưng còn trong cửa sổ này thì chỉ gắn cờ: tin cũ đăng lại nhiều ngày sau khi hộ đã được cứu
    dedup_flag_window_min: int = Field(default=7 * 1440, ge=0)
    dedup_text_threshold: float = 0.55
    # F09: ngưỡng cờ "có thể trùng" ≤ điểm < ngưỡng gộp thì để riêng và gắn cờ cho người trực, không tự gộp.
    dedup_flag_threshold: float = Field(default=0.35, ge=0, le=1)
    # F09 US8: so khớp theo nghĩa bằng mô hình nhúng trên máy này (Ollama ở ``ollama_url``), chỉ để gắn cờ, không tự gộp.
    # Tắt cho tới khi đo được trên tập giữ riêng: tỉ lệ cờ trên S1 đang 20%, quá mục tiêu 15% (F09 T017).
    dedup_embed_provider: Literal["none", "ollama"] = "none"
    dedup_embed_model: str = "bge-m3"
    dedup_embed_timeout_s: float = Field(default=3.0, gt=0, le=30)
    # F09 US8: mô hình phân xử cặp vùng biên, chỉ ở ONLINE và DEGRADED. ``tat``; ``goi_y``: ghi ý kiến vào lý do cờ, người
    # trực quyết. Không có chế độ để mô hình tự gộp: Vai A quyết ngày 23/12/2026 (F09 research Q2) vì lần thử gộp nhầm 2/5
    # cặp khác hộ; cấu hình cũ còn đặt ``gop`` thì hệ thống không khởi động.
    dedup_adjudication: Literal["tat", "goi_y"] = "tat"

    # --- Triage
    # F07 T053: bộ phân loại chữ nhỏ, chạy tại chỗ, soát lại các tin quy tắc xếp P3. Nghi có người đang nguy thì đưa tin
    # sang người trực; không đặt hay hạ mức nào. Mặc định tắt; Chung kết bật (Vai A, 25/12/2026, infra/offline/demo.env).
    second_reader: bool = False
    abstain_below_extraction_confidence: float = Field(default=0.5, ge=0, le=1)
    # F22: lớp nguy cơ đã tính (mặc định <data_dir>/reference/commune_risk_s1.json, thiếu thì rơi về lớp minh họa
    # commune_risk_static.json, lớp này chỉ để vẽ). Điểm xã vào bộ chấm chỉ khi bật cờ; tắt cho tới khi phần chia tầng
    # P1 của F14 đã gộp và Vai A quyết (F22 T019, T029). Lớp tính từ mưa dựng không tự nạp: muốn xem thì trỏ tới
    # data/reference/commune_risk_s1_tong_hop.json (F22 T013).
    commune_risk_file: Path | None = None
    commune_risk_in_triage: bool = False
    triage_theta1: float = TRIAGE_THETA1_DEFAULT  # phải thỏa 0 ≤ θ2 < θ1 ≤ 100 (_triage_thresholds_in_order)
    triage_theta2: float = TRIAGE_THETA2_DEFAULT
    p1_escalation_minutes: int = 30  # bất biến I4; Vai A chốt 30 phút ngày 19/12/2026 (F01 research R-07)
    stale_after_hours: float = 6.0  # bất biến I5
    # Báo đội im lặng (F29 AC-F29-03; Vai A quyết 24/12/2026, hai mốc là [Mục tiêu]): chưa bấm Nhận sau chừng này phút
    # từ lúc giao; đã bấm Nhận mà chừng này phút không có tin. Máy chỉ báo, không đổi trạng thái hay lệnh.
    team_accept_minutes: int = Field(default=10, ge=1)
    team_silence_minutes: int = Field(default=30, ge=1)
    # Chu kỳ API kiểm I4, I5 (cả khi không phát lại); 0 là tắt (F03 T019)
    tick_interval_s: float = Field(default=30.0, ge=0)

    # F15 US5: kênh nhắn tin gửi thẻ cho đội. Bản mô phỏng không gửi đi đâu và chỉ bật khi dữ liệu là tổng hợp: với dữ
    # liệu thật, cờ "đã nhận" của nó sẽ báo sai cho bàn trực. ``telegram`` (T025): bot thật, chỉ chạy ở ONLINE. Thẻ mang tọa
    # độ và nhóm dễ tổn thương của người gặp nạn ra máy chủ nước ngoài: chỉ bật khi đã được duyệt (F28).
    team_channel: Literal["none", "simulated", "telegram"] = "simulated"
    team_telegram_bot_token: SecretStr | None = None  # bot riêng của đội, không dùng chung với bot nhận tin

    # F05 US4: khóa bot nhận tin của người dân, chỉ đặt trong backend/.env. Có khóa nào thì chạy bot đó khi có mạng;
    # không có khóa thì không có kết nối nào. Bot thật nhận dữ liệu của người thật: chỉ bật khi đã được duyệt (F28).
    zalo_bot_token: SecretStr | None = None
    telegram_bot_token: SecretStr | None = None
    # F30 US4: cổng SMS. ``auto``: chạy bản giả lập khi mode=OFFLINE và dữ liệu là tổng hợp; ``simulated``: người vận hành
    # bật bản giả lập ở mọi chế độ; ``none``: tắt. Bản giả lập không gửi đi đâu, nên không bao giờ chạy với dữ liệu thật.
    # Chưa có cổng thật; khi có thì là một giá trị khác của chính mục này, nên hai cổng không chạy cùng lúc.
    sms_channel: Literal["auto", "none", "simulated"] = "auto"

    # --- Điều động (F14, AC-F14-06): không đề xuất đội có căn cứ cách sự vụ quá ngưỡng này, đường chim bay (km).
    # 80 km là giá trị đội đặt [Mục tiêu], cấu hình theo địa bàn: lớn hơn khoảng cách xa nhất giữa một tọa độ S1 và một
    # căn cứ đội (60,8 km, dữ liệu tổng hợp), nhỏ hơn nhiều lỗi "giao đội cách 941 km".
    dispatch_max_km: float = Field(default=80.0, gt=0)

    # --- Định tuyến tránh vùng ngập (F23 GĐ1). Mặc định ``none``: bộ giải dùng ước lượng như GĐ0, nhãn "ước lượng,
    # chưa tránh vùng ngập". ``local``: tìm đường ngay trong tiến trình, trên mạng đường dựng sẵn ở
    # data/reference/road_graph (ADR-0010). ``valhalla``: dịch vụ định tuyến chạy cục bộ, bộ nối chưa có (T013).
    router: Literal["none", "local", "valhalla"] = "none"
    # Chỉ dịch vụ trong máy hoặc trong mạng nội bộ của compose: định tuyến không bao giờ gọi ra Internet (F23).
    router_url: str = "http://127.0.0.1:8002"
    router_timeout_s: float = Field(default=3.0, gt=0, le=60)
    # Tuyến được coi là cắt vùng chặn khi đi cách mép đa giác không quá chừng này (m) (data-model F23, crosses).
    closure_tolerance_m: float = Field(default=5.0, ge=0, le=100)
    # Ca nô tính theo mặt nước, đường chim bay, không hệ số đường vòng (F23 US3); 12 km/h khớp ước lượng GĐ0.
    boat_speed_kmh: float = Field(default=12.0, gt=0, le=80)

    # --- Báo cáo: CAP 1.2 <status>. Dữ liệu GĐ0 là tổng hợp nên mặc định Exercise; chỉ đặt
    # Actual khi vận hành thật với dữ liệu thật và có chỉ huy ký duyệt (POL-006).
    cap_status: Literal["Actual", "Exercise", "Test"] = "Exercise"
    # F17 R5: người gửi và tiền tố mã bản CAP. Mặc định là tên của diễn tập, không phải địa chỉ mẫu example.com; vận
    # hành thật (Actual) phải đặt tên của đơn vị gửi.
    cap_sender: str = "ban-truc.dien-tap"
    cap_identifier_prefix: str = "cuunan"
    # F17 R6: tệp mô tả mẫu báo cáo nhanh (mục, thứ tự, câu chữ). Để trống thì dùng mẫu tám mục của đội đi kèm gói;
    # khi có mẫu thật của Ban Chỉ huy (T023) thì trỏ tới tệp đó, ví dụ data/reference/sitrep_template.json.
    sitrep_template: Path | None = None
    # F17 R7: cho mô hình viết lại câu chữ báo cáo nhanh (chỉ ONLINE, DEGRADED; số phải khớp bảng số, lệch là dùng mẫu)
    sitrep_rewrite_enabled: bool = False
    # Dữ liệu đang nạp là tổng hợp (mặc định, vì mọi dữ liệu GĐ0 là tổng hợp). Chỉ đặt False khi vận hành với tin thật;
    # khi đó CAP mới có thể mang Actual (F17 R5). Dữ liệu nạp từ kịch bản phát lại luôn tính là tổng hợp.
    data_synthetic: bool = True
    # F10 T031: tệp lớp ngập làm bằng chứng (lớp quan trắc lưu sẵn, ví dụ EMSR848). Trống: lớp minh họa của kịch bản,
    # data/reference/flood_zones.geojson. Hệ thống chỉ đọc tệp, không gọi mạng.
    # Đường dẫn tương đối tính từ gốc repo khi không có ở thư mục đang chạy.
    flood_layer_file: Path | None = None
    # Ảnh vệ tinh chụp cách tin quá chừng này giờ (trước hay sau) thì không làm bằng chứng cho tin đó [Mục tiêu], đặt tay
    flood_image_max_gap_h: float = Field(default=48.0, gt=0)
    # F40: thư mục gói dữ liệu sa bàn nước dâng (không nằm trong Git). Trống: <data_dir>/sandbox/build.
    sandbox_dir: Path | None = None
    # F10 T033: bản lưu lượng mưa theo xã (research.md R-06). Trống: không sinh bằng chứng mưa. Chỉ đọc tệp.
    rainfall_file: Path | None = None
    rain_threshold_mm: float = Field(default=50.0, gt=0)  # [Mục tiêu], đặt tay, chưa hiệu chỉnh
    # Dữ liệu địa bàn của kịch bản đang phát (đội, tên cũ, vùng ngập), ví dụ data/scenarios/S2-…/reference. Tệp nào
    # không có ở đây thì lấy ở data/reference. ``cuunan-replay`` tự đặt theo kịch bản (``replay.scenario.settings_for``).
    area_reference_dir: Path | None = None

    # --- F13 đánh giá độc lập (GĐ1, AC-F13-18): bật thì ca "có thể là P1" không mang đề xuất của máy tới bàn trực
    # cho tới khi người đó chọn mức của mình. Tắt (mặc định) thì mọi đầu ra giữ nguyên.
    blind_assessment: bool = False
    # Độ chính xác nền đo trên tập giữ riêng của F24 (AC-F13-20); thiếu hoặc hỏng thì báo "chưa đo".
    base_accuracy_path: Path = REPO_ROOT / "eval" / "results" / "base_accuracy.json"

    # --- Phân quyền demo (thay bằng đăng nhập thật ở GĐ1)
    demo_commander_id: str = "chi-huy-demo"

    # --- Dịch vụ bản đồ trực tuyến (Goong REST v2). Mặc định TẮT: mọi thứ chạy bằng danh bạ cục bộ.
    # Chỉ gọi trực tiếp khi provider=goong, có khóa, và mode=ONLINE (hoặc DEGRADED + geo_live_in_degraded).
    # OFFLINE: không tạo máy khách, chỉ dùng kết quả cục bộ và bộ đệm còn hạn (nhãn "cached").
    geo_provider: Literal["none", "goong"] = "none"
    goong_api_key: SecretStr | None = None  # đặt trong backend/.env, KHÔNG commit
    goong_base_url: str = "https://rsapi.goong.io"  # đổi được để trỏ vào máy chủ giả khi kiểm thử
    geo_timeout_s: float = Field(default=3.0, gt=0, le=30)
    # Trần lượt gọi/ngày của riêng hệ thống, dưới hạn mức 1000/ngày của khóa; về 0 lúc 0h giờ Việt Nam
    geo_daily_limit: int = Field(default=800, ge=0)
    geo_cache_ttl_h: float = Field(default=24.0, ge=0)
    geo_cache_path: Path | None = None  # mặc định <state_dir>/geo_cache.json (không commit)
    geo_live_in_degraded: bool = False
    # Tọa độ người dân là dữ liệu nhạy cảm (Luật 91/2025, NĐ 356/2025): mặc định không gửi ra ngoài
    geo_allow_coords_online: bool = False
    geo_breaker_fails: int = Field(default=3, ge=1)
    geo_breaker_cooldown_s: int = Field(default=300, ge=1)
    routing_provider: Literal["haversine", "goong"] = "haversine"

    # --- Lớp thiên tai của bản đồ (GET /api/hazards): ngập, mưa, bão, sông. Chỉ gọi nguồn ngoài khi mode=ONLINE và cờ này
    # bật; DEGRADED, OFFLINE dùng bộ đệm (<state_dir>/hazard_cache) và bản chụp data/reference/hazard_snapshot.
    hazard_live: bool = True
    hazard_timeout_s: float = Field(default=20.0, gt=0, le=120)
    # Trần số ĐIỂM hỏi Open-Meteo mỗi ngày (UTC), dưới mức 10.000 của gói miễn phí (chỉ cho dùng phi thương mại)
    hazard_open_meteo_daily_limit: int = Field(default=8000, ge=0)

    @property
    def geo_cache_file(self) -> Path:
        """Tính lúc dùng (không điền sẵn) để ``model_copy(update={"state_dir": ...})`` vẫn đúng."""
        return self.geo_cache_path or self.state_dir / "geo_cache.json"

    @property
    def goong_key_masked(self) -> str:
        """Chỉ cho biết khóa đã đặt hay chưa, không bao giờ lộ giá trị."""
        key = self.goong_api_key.get_secret_value().strip() if self.goong_api_key else ""
        return f"đã đặt ({len(key)} ký tự)" if key else "chưa đặt"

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
    def _cap_identity(self) -> Settings:
        """F17 R5: người gửi CAP không là tên miền mẫu; vận hành thật phải đặt người gửi của đơn vị."""
        from cuunan.domain.models import CAP_TOKEN, is_placeholder_sender

        if not CAP_TOKEN.match(self.cap_sender) or is_placeholder_sender(self.cap_sender):
            raise ValueError(
                f"CUUNAN_CAP_SENDER '{self.cap_sender}' là tên miền mẫu hoặc kiểm thử, hoặc có ký tự CAP cấm"
            )
        if not CAP_TOKEN.match(self.cap_identifier_prefix):
            raise ValueError(
                "CUUNAN_CAP_IDENTIFIER_PREFIX: identifier CAP không có khoảng trắng, dấu phẩy, '<', '&'"
            )
        if self.cap_status == "Actual" and self.cap_sender == type(self).model_fields["cap_sender"].default:
            raise ValueError(
                "CUUNAN_CAP_STATUS=Actual cần đặt cap_sender (CUUNAN_CAP_SENDER) của đơn vị gửi, "
                "không để mặc định diễn tập"
            )
        return self

    @field_validator(
        "flood_layer_file",
        "rainfall_file",
        "commune_risk_file",
        "area_reference_dir",
        "sandbox_dir",
        mode="before",
    )
    @classmethod
    def _blank_is_unset(cls, v: object) -> object:
        """``CUUNAN_…=`` để trống trong .env là không đặt, không phải đường dẫn tới thư mục đang chạy."""
        return None if isinstance(v, str) and not v.strip() else v

    @field_validator(
        "flood_layer_file", "rainfall_file", "commune_risk_file", "area_reference_dir", "sandbox_dir"
    )
    @classmethod
    def _from_repo_root(cls, v: Path | None) -> Path | None:
        """``data/…`` trong cấu hình phải trỏ đúng tệp dù chạy từ gốc repo hay từ ``backend/``."""
        if v is None or v.is_absolute() or v.exists():
            return v
        return REPO_ROOT / v

    @property
    def sandbox_folder(self) -> Path:
        return self.sandbox_dir or self.data_dir / "sandbox" / "build"

    def reference_file(self, name: str) -> Path:
        """Tệp tham chiếu của địa bàn: ưu tiên thư mục của kịch bản, không có thì ``data/reference``."""
        if self.area_reference_dir is not None and (local := self.area_reference_dir / name).exists():
            return local
        return self.data_dir / "reference" / name

    @field_validator("mode_probe_url")
    @classmethod
    def _probe_is_http(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        parts = urlsplit(value.strip())
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise ValueError(f"CUUNAN_MODE_PROBE_URL: '{value}' không phải địa chỉ http(s)://<máy>/<đường>")
        if parts.username or parts.password or parts.query:
            raise ValueError("CUUNAN_MODE_PROBE_URL: lời dò không mang tên đăng nhập, mật khẩu hay tham số")
        return value.strip()

    @field_validator("router_url")
    @classmethod
    def _router_is_local(cls, value: str) -> str:
        """Dịch vụ định tuyến phải ở trong máy hoặc mạng nội bộ: loopback, IP riêng, hoặc tên dịch vụ compose (không
        có dấu chấm). Tên miền công khai bị từ chối để định tuyến không gửi tọa độ sự vụ ra Internet."""
        import ipaddress

        parts = urlsplit(value)
        host = parts.hostname or ""
        if parts.scheme not in {"http", "https"} or not host:
            raise ValueError(f"CUUNAN_ROUTER_URL: '{value}' không phải địa chỉ http://<máy>:<cổng>")
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            local = host == "localhost" or "." not in host
        else:
            local = ip.is_loopback or ip.is_private
        if not local:
            raise ValueError(
                f"CUUNAN_ROUTER_URL: '{host}' không phải máy cục bộ hay mạng nội bộ; định tuyến không gọi ra Internet"
            )
        return value.rstrip("/")

    @field_validator("local_hosts", mode="before")
    @classmethod
    def _parse_hosts(cls, value: object) -> object:
        if isinstance(value, str):
            return [h.strip().lower() for h in value.split(",") if h.strip()]
        return value

    @model_validator(mode="after")
    def _vision_is_local(self) -> Settings:
        """Ảnh chứa dữ liệu cá nhân không che được: bộ đọc ảnh chỉ gọi máy này (contracts/vision-output.md)."""
        if self.vision_url is None:
            return self
        host = (urlsplit(self.vision_url).hostname or "").lower()
        allowed = {"localhost", "127.0.0.1", "::1", "host.docker.internal", "ollama", *self.local_hosts}
        if host not in allowed:
            raise ValueError(
                f"CUUNAN_VISION_URL: '{host}' không phải máy cục bộ; ảnh chỉ được mô tả bằng mô hình trên máy này "
                "(khai thêm tên máy ở CUUNAN_LOCAL_HOSTS)"
            )
        return self

    def vision_endpoint(self) -> str:
        return (self.vision_url or self.ollama_url).rstrip("/")

    @model_validator(mode="after")
    def _durable_parts_go_together(self) -> Settings:
        """Kho bền cần cả điểm lưu bền và nhật ký bền; thiếu một phần thì lần khởi động sau không dựng lại được phiên."""
        if self.store_backend == "sqlite" and not (
            self.checkpoint_backend == "sqlite" and self.persist_ledger
        ):
            raise ValueError(
                "CUUNAN_STORE_BACKEND=sqlite cần kèm CUUNAN_CHECKPOINT_BACKEND=sqlite và CUUNAN_PERSIST_LEDGER=true"
            )
        return self

    @model_validator(mode="after")
    def _team_bot_is_its_own(self) -> Settings:
        """F15 T025: kênh thật của đội cần khóa riêng và đăng nhập, vì người duyệt ở chế độ demo là do người gọi tự khai."""
        if self.team_channel != "telegram":
            return self
        token = (
            self.team_telegram_bot_token.get_secret_value().strip() if self.team_telegram_bot_token else ""
        )
        if not token:
            raise ValueError("CUUNAN_TEAM_CHANNEL=telegram cần CUUNAN_TEAM_TELEGRAM_BOT_TOKEN")
        if self.telegram_bot_token and token == self.telegram_bot_token.get_secret_value().strip():
            raise ValueError(
                "CUUNAN_TEAM_TELEGRAM_BOT_TOKEN phải khác CUUNAN_TELEGRAM_BOT_TOKEN: hai nơi cùng lấy tin của một bot thì "
                "mất tin của người dân"
            )
        if self.auth_mode != "login":
            raise ValueError("CUUNAN_TEAM_CHANNEL=telegram cần CUUNAN_AUTH_MODE=login")
        return self

    @model_validator(mode="after")
    def _simulated_sms_needs_synthetic_data(self) -> Settings:
        if self.sms_channel == "simulated" and not self.data_synthetic:
            raise ValueError(
                "CUUNAN_SMS_CHANNEL=simulated chỉ dùng với dữ liệu tổng hợp (CUUNAN_DATA_SYNTHETIC=true): cổng giả lập "
                "không gửi tin tới ai"
            )
        return self

    @property
    def sms_simulated(self) -> bool:
        """Có chạy cổng SMS giả lập không (F30 T050)."""
        if self.sms_channel == "auto":
            return self.mode == OperatingMode.OFFLINE and self.data_synthetic
        return self.sms_channel == "simulated" and self.data_synthetic

    @model_validator(mode="after")
    def _triage_thresholds_in_order(self) -> Settings:
        """θ1, θ2 sai thì từ chối khởi động, không âm thầm dùng giá trị mặc định (F11, AC-F11-08)."""
        if not 0 <= self.triage_theta2 < self.triage_theta1 <= 100:
            raise ValueError(
                "Ngưỡng xếp mức sai: cần 0 ≤ CUUNAN_TRIAGE_THETA2 "
                f"({self.triage_theta2}) < CUUNAN_TRIAGE_THETA1 ({self.triage_theta1}) ≤ 100"
            )
        return self

    @model_validator(mode="after")
    def _require_session_secret(self) -> Settings:
        if self.auth_mode == "login" and len(self.session_secret.get_secret_value().strip()) < 32:
            raise ValueError(
                "CUUNAN_SESSION_SECRET (ít nhất 32 ký tự) là bắt buộc khi CUUNAN_AUTH_MODE=login"
            )
        return self

    def accounts_file(self) -> Path:
        """Tính lúc dùng để ``model_copy(update={"state_dir": ...})`` vẫn đúng (như ``geo_cache_file``)."""
        return self.accounts_path or self.state_dir / "accounts.json"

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
