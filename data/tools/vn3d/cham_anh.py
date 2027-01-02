"""Chấm ảnh chụp bản đồ 3D cả nước (bước hai của bộ dò lỗi, sau web/scripts/do-loi-ca-nuoc.mjs).

  python cham_anh.py <thư mục ảnh>              # cham.csv xếp theo mức nghi ngờ, và luoi-*.jpg để tự xem bằng mắt
  python cham_anh.py <thư mục ảnh> tu-kiem       # vẽ thêm mây, mảng đen, đường ghép, làm mờ lên ảnh tốt; bộ chấm phải nhận ra

Điểm chỉ để xếp hàng cho người xem, không thay mắt người. Mỗi điểm 0-1, từ 0,5 là đáng nghi. Chỉ xét phần đất trên màn, bỏ trời.
"""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
from scipy.interpolate import LinearNDInterpolator

W, H = 960, 540
KINDS = ["den", "trang", "mo", "ghep", "chua_xong", "loi"]


def ramp(x, lo, hi):
    return float(np.clip((x - lo) / (hi - lo), 0, 1))


def patches(mask, least):
    """Phần diện tích thuộc các mảng liền lớn hơn `least` điểm ảnh."""
    lab, n = nd.label(nd.binary_opening(mask, iterations=2))
    if not n:
        return 0.0
    size = np.bincount(lab.ravel())[1:]
    return size[size >= least].sum() / mask.size


def tile_edges(meta):
    """Mép ô ảnh trên màn cho ảnh chụp trước khi script chụp ghi sẵn `seams`: nội suy ngược từ lưới `ground`."""
    cols, rows, (_, _, w, h) = meta["cols"], meta["rows"], meta["box"]
    seen = [(i, v) for i, v in enumerate(meta["ground"]) if v]
    if len(seen) < 9:
        return []
    px = np.array([((i % cols + 0.5) / cols * w, (i // cols + 0.5) / rows * h) for i, _ in seen])
    lng, lat = np.array([v for _, v in seen]).T
    merc = np.stack([(lng + 180) / 360, (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2], 1)
    mid, span = merc.mean(0), np.ptp(merc, 0)
    screen = LinearNDInterpolator((merc - mid) / span, px)
    run = (np.arange(16) + 0.5) / 16
    out = []
    for z in range(int(meta["zoom"]) - 2, int(meta["zoom"]) + 2):
        n = 2**z
        for tx, ty in np.unique(np.floor(merc * n).astype(int), axis=0):
            for down in (0, 1):
                lines = []
                for off in (0, 0.37):
                    a, b = np.repeat(run, 2), np.tile([off - 0.035, off + 0.035], 16)
                    at = np.stack([tx + b, ty + a] if down else [tx + a, ty + b], 1) / n
                    lines.append(
                        np.nan_to_num(screen((at - mid) / span), nan=-99).round().astype(int).ravel().tolist()
                    )
                out.append([z, int(tx), int(ty), down, *lines])
    return out


def seam(img, seams):
    """Đường ghép: dọc một mép ô ảnh, 24 cặp điểm liền nhau chênh màu cùng chiều, mạnh hơn mọi đường đối chứng giữa ô.

    Chỉ thấy đường ghép nằm trên mép ô. Mép chéo của dải ảnh vệ tinh (Lai Châu, Tuyên Quang nhìn xa) phải tìm bằng mắt.
    """
    rgb = nd.uniform_filter(np.asarray(img.convert("RGB"), np.float32) / 255, (5, 5, 0))
    h, w = rgb.shape[:2]
    top = []
    for which in (4, 5):
        lines, steps = {}, [0.0, 0.0]
        for e in seams:
            z, x, y, down = e[:4]
            lines.setdefault((z, down, x if down else y), []).append((y if down else x, e[which]))
        for parts in lines.values():
            p = np.concatenate([np.array(v).reshape(16, 2, 2) for _, v in sorted(parts, key=lambda t: t[0])])
            p = p[((p >= 3) & (p < [w - 3, h - 3])).all((1, 2)) & (np.hypot(*(p[:, 0] - p[:, 1]).T) > 5)]
            d = rgb[p[:, 0, 1], p[:, 0, 0]] - rgb[p[:, 1, 1], p[:, 1, 0]]
            for i in range(0, len(d) - 23, 8):
                if np.hypot(*(p[i + 23, 0] - p[i, 0])) >= 90:
                    mid = np.median(d[i : i + 24], 0)
                    same = (d[i : i + 24] * np.sign(mid) > 0.3 * np.abs(mid)).mean(0)
                    steps.append(float((np.abs(mid) * (same >= 0.85)).max()))
        top.append(sorted(steps)[:-3:-1])
    # Một đoạn đơn lẻ có thể trùng con đường: lấy trung bình hai đoạn mạnh nhất.
    return max(sum(top[0]) / 2 - top[1][0], 0.0)


def grade(img, meta):
    rgb = np.asarray(img.convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255
    g = np.array([bool(v) for v in meta["ground"]]).reshape(meta["rows"], meta["cols"])
    ground = np.asarray(Image.fromarray(g).resize((W, H), Image.NEAREST))
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    top, low = rgb.max(2), rgb.min(2)
    sat = (top - low) / np.maximum(top, 0.02)
    rough = np.hypot(nd.sobel(lum, 0), nd.sobel(lum, 1))
    area = max(ground.mean(), 0.05)
    black = patches(ground & (nd.uniform_filter(lum, 9) < 0.085), 900) / area
    # Mây: sáng, nhạt màu, mềm. Mái nhà sáng thì sắc cạnh và nhỏ, cát thì ngả vàng.
    soft = nd.uniform_filter(rough, 15) < 0.55
    white = (
        patches(
            ground & (nd.uniform_filter(lum, 7) > 0.62) & (nd.uniform_filter(sat, 7) < 0.17) & soft,
            2500 if meta["muc"] == "gan" else 260,
        )
        / area
    )
    full = np.asarray(img.convert("L"), np.float32) / 255
    k = 60
    h, w = full.shape[0] // k * k, full.shape[1] // k * k
    detail = np.abs(nd.laplace(full))[:h, :w].reshape(h // k, k, w // k, k).mean((1, 3))
    on = np.asarray(Image.fromarray(g).resize((w // k, h // k), Image.NEAREST)).copy()
    # Mờ tính ở phần gần mắt; mặt nước lặng cũng mờ nên chỉ là gợi ý.
    on[: on.shape[0] // 3] = False
    flat = float((detail[on] < 0.011).mean()) if on.any() else 0.0
    return {
        "den": ramp(black, 0.002, 0.016),
        "trang": ramp(white, 0.001, 0.02),
        "mo": ramp(flat, 0.35, 1.0),
        "ghep": ramp(seam(img, meta.get("seams") or tile_edges(meta)), 0.01, 0.035),
        "chua_xong": 0.0 if meta["done"] else 1.0,
        "loi": 1.0 if meta["errors"] else 0.0,
    }


def work(path):
    path = Path(path)
    meta = json.loads(path.read_text(encoding="utf-8"))
    return path.stem, meta, grade(Image.open(path.with_suffix(".jpg")), meta)


def sheets(folder, rows, per=(3, 3), size=(660, 383)):
    """Tấm lưới 9 ảnh, mỗi hàng một nơi: xa, vừa, gần."""
    order = {"xa": 0, "vua": 1, "gan": 2}
    rows = sorted(rows, key=lambda r: (r[1]["phieu"], r[1]["id"], order.get(r[1]["muc"], 3)))
    font = ImageFont.truetype("arial.ttf", 15)
    n = per[0] * per[1]
    for s in range(0, len(rows), n):
        page = Image.new("RGB", (per[0] * size[0], per[1] * size[1]), "black")
        d = ImageDraw.Draw(page)
        for i, (name, _, score) in enumerate(rows[s : s + n]):
            at = (i % per[0] * size[0], i // per[0] * size[1])
            page.paste(
                Image.open(folder / f"{name}.jpg").resize((size[0] - 6, size[1] - 6), Image.LANCZOS), at
            )
            bad = " ".join(f"{k}{v:.1f}" for k, v in score.items() if v >= 0.3)
            d.rectangle((*at, at[0] + 420, at[1] + 20), fill="black")
            d.text((at[0] + 6, at[1] + 2), f"{name}  {bad}", fill="white", font=font)
        page.save(folder / f"luoi-{s // n + 1:02d}.jpg", quality=86)


def row_side(seams, w, h):
    """Phần màn nằm dưới một hàng mép ngang của ô ảnh, chọn hàng dài nhất."""
    rows = {}
    for z, _, y, down, edge, _ in seams:
        if not down:
            p = np.array(edge).reshape(16, 2, 2).mean(1)
            rows.setdefault((z, y), []).append(p[((p >= 0) & (p < [w, h])).all(1)])
    line = max((np.concatenate(v) for v in rows.values()), key=len)
    line = line[np.argsort(line[:, 0])]
    return (np.arange(h)[:, None] > np.interp(np.arange(w), line[:, 0], line[:, 1])[None])[..., None]


def spoil(job):
    """Làm hỏng một ảnh sạch theo bốn cách, trả những cách bộ chấm nhận ra."""
    file, meta, seed = job
    rng = np.random.default_rng(seed)
    a = np.asarray(Image.open(file).convert("RGB"), np.float32)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = rng.uniform(0.3, 0.7) * w, rng.uniform(0.5, 0.8) * h
    wavy = np.asarray(
        Image.fromarray(rng.normal(0, 0.25, (18, 32)).astype(np.float32)).resize((w, h), Image.BILINEAR)
    )
    blob = np.clip(1.6 - np.hypot((xx - cx) / 190, (yy - cy) / 110) + wavy, 0, 1)[..., None]
    # Đường ghép vẽ dọc theo các mép ô ảnh thật: tô tối nửa màn bên dưới một đường gấp khúc đi qua các mép đó.
    side = row_side(meta.get("seams") or tile_edges(meta), w, h)
    broken = {
        "den": a * (1 - blob) + 6 * blob,
        "trang": a * (1 - blob) + 226 * blob,
        "mo": nd.gaussian_filter(a, (6, 6, 0)),
        "ghep": np.where(side, a * 0.72, a),
    }
    return [
        k
        for k, v in broken.items()
        if grade(Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)), meta)[k] >= 0.5
    ]


def self_check(pool, folder, rows):
    clean = [r for r in rows if max(r[2][k] for k in ("den", "trang", "ghep", "mo")) < 0.4][:8]
    found = [
        k
        for hits in pool.map(spoil, [(str(folder / f"{n}.jpg"), m, i) for i, (n, m, _) in enumerate(clean)])
        for k in hits
    ]
    hit = {k: found.count(k) for k in ("den", "trang", "mo", "ghep")}
    print(f"tự kiểm trên {len(clean)} ảnh sạch, số lần nhận ra lỗi vẽ thêm: {hit}")
    return bool(clean) and min(hit.values()) >= 0.75 * len(clean)


def main():
    folder = Path(sys.argv[1])
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(work, [str(p) for p in sorted(folder.glob("*--*.json"))], chunksize=2))
        rows.sort(key=lambda r: -max(r[2].values()) - sum(r[2].values()) / 10)
        if sys.argv[2:] == ["tu-kiem"]:
            sys.exit(0 if self_check(pool, folder, rows[::-1]) else 1)
    with open(folder / "cham.csv", "w", newline="", encoding="utf-8-sig") as f:
        out = csv.writer(f)
        out.writerow(["anh", "noi", "phieu", "muc", *KINDS, "loi_ghi"])
        for name, m, s in rows:
            out.writerow(
                [
                    name,
                    m["ten"],
                    m["phieu"],
                    m["muc"],
                    *(f"{s[k]:.2f}" for k in KINDS),
                    " | ".join(m["errors"]),
                ]
            )
    sheets(folder, rows)
    print(
        f"{len(rows)} ảnh; đáng nghi: " + ", ".join(f"{k} {sum(r[2][k] >= 0.5 for r in rows)}" for k in KINDS)
    )


if __name__ == "__main__":
    main()
