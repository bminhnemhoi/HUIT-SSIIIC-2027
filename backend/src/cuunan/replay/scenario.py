"""Đọc kịch bản phát lại ``data/scenarios/<mã>/`` (định dạng: skill tao-kich-ban-phat-lai)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from cuunan.config import Settings
from cuunan.domain.enums import Channel, SenderKind
from cuunan.replay.attachments import row_images
from cuunan.replay.labels import reject_operating_labels
from cuunan.service.images import ImageUpload

CHANNEL_MAP = {
    "zalo": Channel.ZALO,
    "sms": Channel.SMS,
    "web": Channel.WEB,
    "hotline_transcript": Channel.HOTLINE,
    "hotline": Channel.HOTLINE,
    "telegram": Channel.TELEGRAM,
}
SENDER_MAP = {
    "nan_nhan": SenderKind.NAN_NHAN,
    "nguoi_than": SenderKind.NGUOI_THAN,
    "tinh_nguyen": SenderKind.TINH_NGUYEN,
}
DEFAULT_BASE = "2025-11-19T18:00:00+07:00"


@dataclass(frozen=True, slots=True)
class ScenarioMessage:
    """Một tin của kịch bản. ``origin_channel`` là kênh gốc mô phỏng (cột ``channel`` của tệp): bộ chấm, phiếu gán nhãn
    và màn Diễn tập đọc trường này. Tin được tiêm luôn mang kênh ``replay`` (F04 T010, AC-F04-05), nên mọi tin phản hồi
    của sự vụ phát lại cũng mang kênh đó và không bao giờ rời hệ thống (``comms/delivery.py``)."""

    msg_id: str
    t_offset_s: int
    origin_channel: Channel
    sender_kind: SenderKind
    text: str
    images: tuple[ImageUpload, ...] = ()  # ảnh có tệp thật trong thư mục kịch bản (F21 T040)

    @property
    def channel(self) -> Channel:
        """Kênh tiêm vào cổng: luôn ``replay``."""
        return Channel.REPLAY


@dataclass
class Scenario:
    scenario_id: str
    base_time: datetime
    messages: list[ScenarioMessage]
    labels: dict[str, dict[str, Any]] = field(default_factory=dict)
    meta: dict[str, Any] = field(default_factory=dict)

    def at(self, m: ScenarioMessage) -> datetime:
        return self.base_time + timedelta(seconds=m.t_offset_s)

    @property
    def duration_s(self) -> int:
        return max((m.t_offset_s for m in self.messages), default=0)


def _jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def list_scenarios(data_dir: Path) -> list[str]:
    root = data_dir / "scenarios"
    return sorted(p.name for p in root.iterdir() if (p / "messages.jsonl").exists()) if root.exists() else []


# Khóa của ``suggested_env`` trong ``scenario.json`` được áp, và chỉ các khóa này: địa bàn, không phải ngưỡng hay mô hình
_AREA_ENV = {
    "CUUNAN_OPERATING_PROVINCES": "operating_provinces",
    "CUUNAN_AREA_HINT_OLD_PROVINCES": "area_hint_old_provinces",
}
# Tệp gắn với đúng một sự kiện (ảnh ngập, mưa của những ngày đó): kịch bản nào khai thì chỉ kịch bản đó dùng
_EVENT_FILES = {
    "CUUNAN_FLOOD_LAYER_FILE": "flood_layer_file",
    "CUUNAN_RAINFALL_FILE": "rainfall_file",
}


def settings_for(settings: Settings, scenario: Scenario) -> Settings:
    """Cấu hình để phát ``scenario``: tỉnh hoạt động, gợi ý tỉnh cũ, đội, tên cũ, vùng ngập và mưa của chính kịch bản đó.

    Không có bước này thì S2 hay S4 được phát với tỉnh và đội của Đắk Lắk, và số đo vị trí, điều động sai theo. Giá trị
    người chạy đặt rõ (biến môi trường hay tham số) luôn thắng. S1 chỉ khai ảnh ngập và mưa của ngày 19 đến 21/11/2025;
    phần còn lại giữ mặc định.
    """
    env = scenario.meta.get("suggested_env")
    env = env if isinstance(env, dict) else {}
    update: dict[str, Any] = {"scenario": scenario.scenario_id}
    for key, name in _AREA_ENV.items():
        value = env.get(key)
        if name not in settings.model_fields_set and isinstance(value, list) and value:
            update[name] = [str(v) for v in value]
    for key, name in _EVENT_FILES.items():
        value = env.get(key)
        if name not in settings.model_fields_set and isinstance(value, str) and value.strip():
            update[name] = settings.data_dir.parent / value  # ghi từ gốc repo, như trong scenario.json
    folder = settings.data_dir / "scenarios" / scenario.scenario_id / "reference"
    if "area_reference_dir" not in settings.model_fields_set and folder.is_dir():
        update["area_reference_dir"] = folder
    return settings.model_copy(update=update)


def settings_at_startup(settings: Settings) -> Settings:
    """Cấu hình lúc API khởi động: theo địa bàn của ``CUUNAN_SCENARIO``; không có kịch bản đó thì giữ nguyên."""
    try:
        return settings_for(settings, load_scenario(settings.data_dir, settings.scenario))
    except FileNotFoundError:
        return settings


def load_scenario(data_dir: Path, scenario_id: str) -> Scenario:
    folder = data_dir / "scenarios" / scenario_id
    if not (folder / "messages.jsonl").exists():
        raise FileNotFoundError(f"không thấy kịch bản {scenario_id} tại {folder}")
    meta: dict[str, Any] = {}
    if (folder / "scenario.json").exists():
        meta = json.loads((folder / "scenario.json").read_text(encoding="utf-8"))
    base = datetime.fromisoformat(meta.get("base_time") or meta.get("base_timestamp") or DEFAULT_BASE)
    msgs = [
        ScenarioMessage(
            msg_id=r["msg_id"],
            t_offset_s=int(r.get("t_offset_s", 0)),
            origin_channel=CHANNEL_MAP.get(r.get("channel", "web"), Channel.REPLAY),
            sender_kind=SENDER_MAP.get(r.get("sender_kind", ""), SenderKind.KHONG_RO),
            text=r["text"],
            images=row_images(folder, r),
        )
        for r in _jsonl(folder / "messages.jsonl")
    ]
    msgs.sort(key=lambda m: (m.t_offset_s, m.msg_id))
    rows = _jsonl(folder / "labels.jsonl")
    reject_operating_labels(rows)  # F13 AC-F13-28: nhãn vận hành chưa rà không vào tập đóng băng
    labels = {r["msg_id"]: r for r in rows}
    return Scenario(scenario_id, base, msgs, labels, meta)
