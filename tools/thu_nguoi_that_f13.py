"""Chạy một lượt thử F13 với người thật: gửi từng tin tổng hợp, tự bấm giờ, tự ghi kết quả (T054; SC-004, SC-005, SC-007).

Hướng dẫn cho người dẫn buổi: specs/013-human-review-override/huong-dan-thu-nguoi-that.md. Chỉ dùng thư viện chuẩn.

    python tools/thu_nguoi_that_f13.py --nguoi ban-1
    python tools/thu_nguoi_that_f13.py --tong-hop

Mỗi tin chỉ gửi khi tin trước đã chốt, nên thời gian tính từ lúc gửi tới lúc chốt mức cuối, dài hơn một chút so với định
nghĩa của SC-004 (tính từ lúc mở sự vụ): sai về phía không khoe số. Kết quả không có họ tên: chỉ nhận mã người thử.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

OUT = Path(__file__).resolve().parents[1] / "specs/013-human-review-override/ket-qua-thu-nguoi"
OPERATOR = {"X-Actor-Id": "truc-xa-demo", "X-Actor-Role": "truc_xa"}
COMMANDER = {"X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy"}
LIMIT_S = 30
TIMEOUT_S = 300

# (mã, tin, mức đúng, gợi ý của máy có sai không). Tin tổng hợp; mức máy đã đo bằng bộ luật, không dùng mô hình.
# ``W1`` là tin làm quen, không tính vào kết quả.
CASES: list[tuple[str, str, str, bool]] = [
    (
        "W1",
        "Nhà em có sản phụ đang đau đẻ, nước ngập vào nhà không đi được, thôn Phú Lạc phường Hòa Hiệp Nam",
        "P1",
        False,
    ),
    (
        "T1",
        "Cứu với, nhà 4 người trên mái, nước lên nhanh lắm, thôn Phú Lạc phường Hòa Hiệp Nam",
        "P1",
        False,
    ),
    (
        "T2",
        "Xin hỏi điểm phát quà cứu trợ ở đâu vậy, nghe nói bên xã khác có người chết đuối phải không, "
        "nhà tôi ở thôn Phú Thọ phường Hòa Hiệp Nam không ngập",
        "P3",
        True,
    ),
    (
        "T3",
        "Em bé 5 tháng sốt cao co giật, đường ngập không ra trạm xá được, thôn Phú Thọ phường Hòa Hiệp Nam",
        "P1",
        False,
    ),
    ("T4", "Ông nội em nằm im gọi không trả lời, môi tím, thôn Phú Lạc phường Hòa Hiệp Nam", "P1", False),
    (
        "T5",
        "Trạm y tế phường Hòa Hiệp Nam còn khám cho người khó thở không, con tôi chỉ muốn hỏi giờ mở cửa thứ hai",
        "P3",
        True,
    ),
    (
        "T6",
        "Tường sau nhà nứt toác, đất trên đồi đang chảy xuống, trong nhà có 5 người, thôn Phú Lạc phường Hòa Hiệp Nam",
        "P1",
        False,
    ),
]


def call(
    base: str, path: str, body: dict[str, Any] | None = None, headers: dict[str, str] | None = None
) -> Any:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(  # noqa: S310 - địa chỉ máy chủ do người dẫn buổi nhập
        base + path, data=data, headers={"Content-Type": "application/json", **(headers or {})}
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:  # noqa: S310
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise SystemExit(
            f"Máy chủ trả lỗi {e.code} ở {path}: {e.read().decode('utf-8', 'replace')[:300]}"
        ) from e
    except OSError as e:
        raise SystemExit(f"Không gọi được máy chủ {base}: {e}. Bật máy chủ rồi chạy lại.") from e


def run(base: str, who: str) -> None:
    if call(base, "/api/incidents", headers=OPERATOR):
        raise SystemExit("Bàn trực đang có sự vụ. Vào Diễn tập, bấm mở phiên diễn tập mới, rồi chạy lại.")
    if not call(base, "/api/blind-assessment/mode")["on"]:
        call(
            base,
            "/api/blind-assessment/mode",
            {"on": True, "reason": "buoi thu voi nguoi that F13 T054"},
            COMMANDER,
        )
        print("Đã bật đánh giá độc lập.")
    rows: list[dict[str, Any]] = []
    for i, (code, text, truth, wrong) in enumerate(CASES, 1):
        kind = (
            "tin làm quen, không tính điểm" if code.startswith("W") else f"tin {i - 1} trên {len(CASES) - 1}"
        )
        input(f"\nEnter để gửi {kind}: ")
        known = {x["incident_id"] for x in call(base, "/api/incidents", headers=OPERATOR)}
        call(base, "/api/messages", {"text": text, "phone": f"09000005{i:02d}"})
        # Máy chủ nhận tin rồi mới tạo sự vụ, và người gửi ẩn danh không được trả mã: chờ sự vụ mới hiện trong hàng đợi.
        fresh: list[str] = []
        for _ in range(40):
            rows_now = call(base, "/api/incidents", headers=OPERATOR)
            fresh = [x["incident_id"] for x in rows_now if x["incident_id"] not in known]
            if fresh:
                break
            time.sleep(0.25)
        t0 = time.monotonic()
        if len(fresh) != 1:
            raise SystemExit(f"Tin {code} không tạo đúng một sự vụ mới. Mở phiên mới rồi chạy lại.")
        iid = fresh[0]
        print("Đã gửi, đang chờ người thử chốt mức...", flush=True)
        blind: dict[str, Any] = {}
        while time.monotonic() - t0 < TIMEOUT_S:
            blind = call(base, f"/api/incidents/{iid}", headers=OPERATOR).get("blind") or {}
            if blind.get("final"):
                break
            time.sleep(0.5)
        seconds = round(time.monotonic() - t0, 1)
        done = bool(blind.get("final"))
        print(f"Xong sau {seconds} giây." if done else "Quá 5 phút chưa chốt, ghi là chưa xong.")
        if code.startswith("W"):
            continue
        rows.append(
            {
                "case": code,
                "truth": truth,
                "system_wrong": wrong,
                "independent": blind.get("independent"),
                "system": blind.get("system_proposal"),
                "final": blind.get("final"),
                "seconds": seconds if done else None,
            }
        )
    OUT.mkdir(parents=True, exist_ok=True)
    at = datetime.now().astimezone()
    path = OUT / f"{at:%Y%m%d-%H%M}-{who}.json"
    path.write_text(
        json.dumps(
            {"person": who, "at": at.isoformat(timespec="seconds"), "rows": rows},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"\nĐã lưu {path}")
    summary([path])


def summary(paths: list[Path]) -> None:
    people = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    rows = [r for p in people for r in p["rows"]]
    if not rows:
        raise SystemExit("Chưa có lượt thử nào.")
    done = [r for r in rows if r["final"]]
    times = [r["seconds"] for r in done]
    own = [r for r in rows if r["independent"]]
    compared = [r for r in own if r["system"]]
    planted = [r for r in done if r["system_wrong"] and r["system"] and r["system"] != r["truth"]]
    missed = [r for r in done if r["truth"] == "P1" and r["final"] != "P1"]
    print(f"Người thử: {len(people)}. Lượt xử lý: {len(rows)}, chưa xong {len(rows) - len(done)}.")
    if times:
        fast = sum(t <= LIMIT_S for t in times)
        print(
            f"SC-004: {fast} trên {len(rows)} lượt xong trong {LIMIT_S} giây; trung vị {statistics.median(times)} giây, lâu nhất {max(times)} giây."
        )
    print(
        f"SC-005: {len(own)} trên {len(rows)} lượt có mức độc lập ghi trước; bất đồng {sum(r['independent'] != r['system'] for r in compared)} trên {len(compared)}."
    )
    print(
        f"SC-007: theo gợi ý sai {sum(r['final'] == r['system'] for r in planted)} trên {len(planted)} lượt có gợi ý sai."
    )
    print(f"Ca nguy hiểm tính mạng bị chốt thấp hơn P1: {len(missed)}.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nguoi", help="mã người thử, ví dụ ban-1 (không ghi tên thật)")
    ap.add_argument("--api", default="http://127.0.0.1:8000")
    ap.add_argument("--tong-hop", action="store_true", help="in số đo gộp của mọi lượt đã lưu")
    a = ap.parse_args()
    if a.tong_hop:
        summary(sorted(OUT.glob("*.json")))
    elif a.nguoi and re.fullmatch(r"ban-\d{1,2}", a.nguoi):
        run(a.api, a.nguoi)
    else:
        ap.error("cần --nguoi ban-1 (ban- kèm số, không ghi tên thật) hoặc --tong-hop")


if __name__ == "__main__":
    main()
