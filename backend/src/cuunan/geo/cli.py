"""``uv run cuunan-geo-check`` — kiểm tra khóa và cấu hình Goong bằng 2–3 lượt gọi THẬT.

Đọc biến môi trường ``CUUNAN_*`` hoặc ``backend/.env`` (chạy trong ``backend/``). Không bao giờ in khóa:
chỉ in "đã đặt (N ký tự)". Lệnh này LUÔN gọi trực tiếp, kể cả khi ``CUUNAN_MODE=OFFLINE``, vì chính
người vận hành chủ động chạy nó; truy vấn là địa danh công khai cố định, vẫn đi qua POL-007.

Ví dụ:
    uv run cuunan-geo-check
    uv run cuunan-geo-check --matrix          # thêm 1 ma trận khoảng cách 1×1 giữa hai tâm xã công khai
    uv run cuunan-geo-check --query "my xuan hoa thinh"
Mã thoát: 0 = gọi được Goong; 1 = thiếu khóa, bị chặn hoặc lỗi.
"""

from __future__ import annotations

import argparse
import io
import sys

import httpx

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import ActorKind
from cuunan.domain.models import ProposedAction
from cuunan.geo.admin import AdminResolver
from cuunan.geo.online.goong import GoongClient, GoongError
from cuunan.geo.service import GeoService
from cuunan.policy import PolicyEngine

DEFAULT_QUERY = "hoa thinh tay hoa"
# Tâm xã công khai (gói vietnamadminunits) — không phải vị trí của người dân
HOA_THINH = (12.8896, 109.257)
PHU_HOA_1 = (13.0296, 109.176)
_HINTS = {
    "API_KEY_INVALID": "Kiểm tra lại khóa REST trong backend/.env (chép đủ, không có dấu cách/ngoặc kép thừa).",
    "API_KEY_UNAUTHORIZED": "Khóa chưa được cấp quyền cho dịch vụ này, hoặc bị giới hạn theo IP/URL trên account.goong.io.",
    "RATE_LIMITED": "Đã vượt hạn mức của khóa (theo phút hoặc theo ngày). Thử lại sau.",
    "TIMEOUT": "Mạng chậm hoặc chặn rsapi.goong.io. Tăng CUUNAN_GEO_TIMEOUT_S hoặc kiểm tra tường lửa.",
    "NETWORK": "Không ra được Internet hoặc DNS lỗi.",
}


def _say(line: str = "") -> None:
    print(line, flush=True)


def main(
    argv: list[str] | None = None,
    *,
    settings: Settings | None = None,
    transport: httpx.BaseTransport | None = None,
) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):  # Windows: bảng mã mặc định không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(
        prog="cuunan-geo-check", description="Kiểm tra khóa và cấu hình Goong (gọi thật 2–3 lượt)"
    )
    ap.add_argument(
        "--query", default=DEFAULT_QUERY, help=f'truy vấn gợi ý địa danh (mặc định "{DEFAULT_QUERY}")'
    )
    ap.add_argument(
        "--matrix", action="store_true", help="gọi thêm 1 ma trận khoảng cách 1×1 giữa hai tâm xã công khai"
    )
    args = ap.parse_args(argv)

    s = settings or Settings()
    _say("== Kiểm tra dịch vụ bản đồ trực tuyến (Goong REST v2)")
    _say(f"Chế độ vận hành (CUUNAN_MODE):        {s.mode.value}")
    _say(f"Nhà cung cấp (CUUNAN_GEO_PROVIDER):  {s.geo_provider}")
    _say(f"Khóa (CUUNAN_GOONG_API_KEY):         {s.goong_key_masked}")
    _say(f"Máy chủ:                             {httpx.URL(s.goong_base_url).host}")
    _say(f"Trần lượt gọi/ngày của hệ thống:     {s.geo_daily_limit}; bộ đệm {s.geo_cache_ttl_h:g} giờ")
    _say(f"Gửi tọa độ người dân ra ngoài:       {'CÓ' if s.geo_allow_coords_online else 'KHÔNG'}")
    ok, reason = GeoService(s, PolicyEngine(), AdminResolver([], gazetteer=False)).configured()
    _say(
        f"Khi hệ thống chạy:                   {'GỌI TRỰC TIẾP' if ok else 'KHÔNG gọi trực tiếp'} — {reason}"
    )
    if s.geo_provider != "goong":
        _say("  Lưu ý: CUUNAN_GEO_PROVIDER chưa là goong nên hệ thống sẽ không dùng Goong dù khóa đúng.")
    if s.goong_api_key is None or not s.goong_api_key.get_secret_value().strip():
        _say("KẾT QUẢ: chưa có khóa. Thêm CUUNAN_GOONG_API_KEY=<khóa REST> vào backend/.env rồi chạy lại.")
        return 1
    if s.mode != OperatingMode.ONLINE:
        _say(
            f"Lệnh kiểm tra này vẫn gọi Goong trực tiếp (bỏ qua CUUNAN_MODE={s.mode.value}) vì bạn chủ động chạy nó."
        )

    decision = PolicyEngine().check(
        ProposedAction(
            action="GOI_DICH_VU_BAN_DO",
            actor_kind=ActorKind.HUMAN,
            actor_id="cuunan-geo-check",
            payload={"kind": "autocomplete", "mode": "ONLINE", "query": args.query, "has_coords": False},
        )
    )
    if not decision.allowed:
        _say("KẾT QUẢ: truy vấn bị chặn: " + "; ".join(decision.reasons_vi))
        return 1

    client = GoongClient(s.goong_api_key, s.goong_base_url, s.geo_timeout_s, transport)
    try:
        preds = client.autocomplete(args.query, limit=5)
        _say(f'\n[1] Gợi ý địa danh cho "{args.query}": {len(preds)} kết quả')
        for p in preds:
            old = f"  (cũ: {p.old_label})" if p.old_label else ""
            _say(f"    - {p.label} | {p.secondary or ''}{old}")
        if preds and preds[0].place_ref:
            first = preds[0].place_ref.removeprefix("goong:")
            cand = client.place_detail(first)
            _say("\n[2] Chi tiết gợi ý đầu tiên:")
            if cand is None:
                _say("    (Goong không trả kết quả)")
            else:
                _say(
                    f"    {cand.label}: {cand.lat:.5f}, {cand.lon:.5f} — {cand.resolution.value}, ±{cand.uncertainty_m} m"
                )
                old_units = ", ".join(x for x in (cand.commune_old, cand.district_old) if x) or "—"
                _say(f"    Đơn vị mới: {cand.commune_new}, {cand.province}; đơn vị cũ: {old_units}")
        if args.matrix:
            cell = client.distance_matrix([HOA_THINH], [PHU_HOA_1])[0][0]
            _say("\n[3] Ma trận 1×1 (tâm xã Hòa Thịnh → tâm xã Phú Hòa 1, ô tô):")
            _say(
                f"    {cell[0] / 1000:.1f} km, {cell[1] / 60:.0f} phút"
                if cell
                else "    không tìm được đường"
            )
    except GoongError as err:
        _say(f"\nKẾT QUẢ: LỖI {err}")
        if hint := _HINTS.get(err.code):
            _say(f"Gợi ý: {hint}")
        return 1
    finally:
        client.close()
    limit = f"/{client.quota_limit}" if client.quota_limit is not None else ""
    _say(
        f"\nĐã gọi {client.calls} lượt. Hạn mức khóa còn lại hôm nay (X-RateLimit-Remaining): {client.quota_remaining}{limit}"
    )
    _say("KẾT QUẢ: OK — khóa dùng được.")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
