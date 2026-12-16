import { BOUNDS, fitWorld, project, pxPerKm, scaleBar, type Fit } from './projection';
import { pinLead } from './regions-view';
import { createPhotoFx, canRunFx } from './photo-fx';
import { PHOTO_FX, photoOf, shotsOf, type Photo } from './photos';
import { reliefOf } from './relief';

/**
 * Phần chuyển động của bản đồ toàn quốc.
 * Camera, nút ghim, chữ, số cấp và đảo cập nhật trong cùng một vòng lặp từng khung hình (DESIGN.md mục 10), nên viết
 * thẳng lên DOM thay vì qua state của React (React chỉ giữ tỉnh đang chọn và ngăn kênh mở hay đóng).
 *
 * Ba hệ tọa độ: "thế giới" (đường SVG xuất sẵn, rộng 1000), "bản đồ" (pixel khi chưa zoom, sau phép vừa khung `fit`)
 * và "màn hình" (sau camera `cam`). Lớp chữ vẽ theo tọa độ màn hình nên không phóng to theo zoom.
 */

export type MapShape = { code: string; name: string; d: string; bbox: number[]; center: number[]; lonLat: number[] };
export type MapData = {
  width: number;
  height: number;
  provinces: MapShape[];
  outline: string;
  /** Quần đảo (có vòng nét đứt) và đảo xa bờ (không vòng), vẽ thành chấm. */
  archipelagos: { code: string; name: string; provinceCode: string; ring: boolean; dots: number[][] }[];
};

export type MapEls = {
  root: HTMLElement;
  intro: HTMLElement;
  panel: HTMLElement;
  wrap: HTMLElement;
  svg: SVGSVGElement;
  cam: SVGGElement;
  fit: SVGGElement;
  ovl: SVGGElement;
  selImg: SVGImageElement;
  /** Ảnh kế tiếp mờ dần lên trên `selImg` khi tỉnh có nhiều ảnh (tỉnh gộp từ nhiều tỉnh cũ). */
  selNext: SVGImageElement;
  clip: SVGPathElement;
  /** Nhóm cắt theo hình tỉnh chứa ảnh và lớp màu loang; độ mờ của ảnh đặt trên nhóm này. */
  selLayer: SVGGElement;
  selFade: SVGRectElement;
  hovLayer: SVGGElement;
  hovImg: SVGImageElement;
  hovNext: SVGImageElement;
  hovFade: SVGRectElement;
  hovClip: SVGPathElement;
  /** Canvas WebGL của hiệu ứng nước và mây (B). */
  fx: HTMLCanvasElement;
  pin: HTMLElement;
  pinTag: HTMLElement;
  recenter: HTMLElement;
  /** Nút "Cả nước": về khung cả nước sau khi chụm phóng tự do (điện thoại). */
  reset: HTMLElement;
  scaleBar: HTMLElement;
  scaleLabel: HTMLElement;
};

export type MapCallbacks = { onProvince: (code: string) => void; onBackground: () => void };

type Pt = [number, number];
type Cam = { k: number; tx: number; ty: number };
type Item = { n: SVGGraphicsElement; w: Pt; kind: string; code: string | null; dy: number; ring: string | null; box?: DOMRect };
type Rect = { x0: number; y0: number; x1: number; y1: number };

const EASE_OUT = 'cubic-bezier(0.23, 1, 0.32, 1)';
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);
const num = (v: string | undefined) => Number(v ?? 0);
const meets = (a: Rect, b: Rect) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;
const grow = (r: Rect, d: number): Rect => ({ x0: r.x0 - d, y0: r.y0 - d, x1: r.x1 + d, y1: r.y1 + d });
/** Hình chữ nhật chạm hình tròn (cộng lề `pad`). */
function hitsCircle(r: Rect, c: { cx: number; cy: number; r: number }, pad: number) {
  const x = Math.max(r.x0, Math.min(c.cx, r.x1));
  const y = Math.max(r.y0, Math.min(c.cy, r.y1));
  return Math.hypot(x - c.cx, y - c.cy) < c.r + pad;
}
/** Điện thoại và máy tính bảng dùng bố cục một cột (DESIGN.md mục 7). */
const phone = () => window.innerWidth <= 1023;
/** Mức phóng lớn nhất khi chụm hai ngón. */
const MAX_K = 8;
/** Tiêu đề điện thoại nằm trên biển, phía đông kinh tuyến này (bờ đông Quảng Ninh ở khoảng 108°). */
const TITLE_LON = 108.4;
const TITLE_PX = 24;

/** `initial`: tỉnh ghim lúc vào trang. `arrival`: `load` là mở thẳng trang chủ (nét bản đồ được tự vẽ), `nav` là đi từ trang khác tới (bản đồ vào cùng chuyển cảnh). */
export function createMapController(els: MapEls, geo: MapData, cb: { current: MapCallbacks }, initial: string | null, arrival: 'load' | 'nav') {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const zoomMs = reduced ? 0 : 700;
  const shapes = new Map(geo.provinces.map((p) => [p.code, p]));

  let fit: Fit = { k: 1, ox: 0, oy: 0 };
  let cam: Cam = { k: 1, tx: 0, ty: 0 };
  let camTarget: Cam | null = null; // khung nhìn chuẩn của tỉnh đang zoom, cho nút "Về <tỉnh>"
  let pinW: Pt | null = null; // vị trí nút ghim theo tọa độ bản đồ
  let sel = '';
  let zoomed = false;
  let anim = 0;
  let animating = false;
  let items: Item[] = [];
  let isl: { code: string; ring: SVGEllipseElement | null; dots: { n: SVGCircleElement; w: Pt }[] }[] = [];

  const W = () => els.wrap.clientWidth;
  const H = () => els.wrap.clientHeight;
  const flag = (name: string, on: boolean) => els.root.classList.toggle(name, on);
  const toMap = (p: number[]): Pt => [fit.ox + fit.k * p[0]!, fit.oy + fit.k * p[1]!];
  const scr = (p: Pt, c: Cam = cam): Pt => [c.k * p[0] + c.tx, c.k * p[1] + c.ty];
  const center = (code: string) => toMap(shapes.get(code)!.center);
  function box(code: string) {
    const b = shapes.get(code)!.bbox;
    const a = toMap([b[0]!, b[1]!]);
    const c = toMap([b[2]!, b[3]!]);
    return { x: a[0], y: a[1], width: c[0] - a[0], height: c[1] - a[1] };
  }

  // Lớp chữ do React vẽ; ở đây chỉ gom lại để mỗi khung hình dời vị trí và đổi độ mờ.
  function collect() {
    const world = (n: SVGElement) => toMap([num(n.dataset.wx), num(n.dataset.wy)]);
    items = Array.from(els.ovl.querySelectorAll<SVGGraphicsElement>('[data-kind]')).map((n) => ({
      n,
      w: world(n),
      kind: n.dataset.kind!,
      code: n.dataset.code ?? null,
      dy: num(n.dataset.dy),
      ring: n.dataset.ring ?? null,
    }));
    isl = Array.from(els.ovl.querySelectorAll<SVGGElement>('[data-isl]')).map((g) => ({
      code: g.dataset.isl!,
      ring: g.querySelector('ellipse'),
      dots: Array.from(g.querySelectorAll('circle')).map((n) => ({ n, w: world(n) })),
    }));
  }

  // Quần đảo, vòng và nhãn quần đảo là vật cản của nhãn ghim (điện thoại): không bao giờ bị che (DESIGN.md mục 7).
  let ringPos = new Map<string, { top: Pt; bottom: Pt }>(); // chỗ đặt nhãn quần đảo: trên vòng, hoặc dưới vòng khi trên bị nhãn ghim che
  let ringCircles: { cx: number; cy: number; r: number }[] = [];
  let islandRects: Rect[] = []; // chấm đảo không có vòng và nhãn quần đảo ở vị trí trên vòng
  let tagBox: Rect | null = null; // khung nhãn ghim khi xem cả nước trên điện thoại

  const rectAt = (it: Item, p: Pt): Rect => {
    const b = (it.box ??= it.n.getBBox());
    const y = p[1] + it.dy;
    return { x0: p[0] + b.x, y0: y + b.y, x1: p[0] + b.x + b.width, y1: y + b.y + b.height };
  };

  function placeIslands() {
    const z = clamp01((cam.k - 1.25) / 0.9); // 0 khi xem cả nước, 1 khi đã zoom vào tỉnh
    ringPos = new Map();
    ringCircles = [];
    islandRects = [];
    for (const g of isl) {
      let x0 = 1e9;
      let x1 = -1e9;
      let y0 = 1e9;
      let y1 = -1e9;
      const pts: Pt[] = [];
      for (const d of g.dots) {
        const p = scr(d.w);
        pts.push(p);
        d.n.setAttribute('cx', p[0].toFixed(1));
        d.n.setAttribute('cy', p[1].toFixed(1));
        x0 = Math.min(x0, p[0]);
        x1 = Math.max(x1, p[0]);
        y0 = Math.min(y0, p[1]);
        y1 = Math.max(y1, p[1]);
      }
      if (!g.ring) {
        islandRects.push({ x0: x0 - 3, y0: y0 - 3, x1: x1 + 3, y1: y1 + 3 });
        continue;
      }
      // Vòng tròn ôm mọi chấm: tâm giữa khung bao, bán kính là khoảng cách tới chấm xa nhất cộng lề.
      // (Elip theo nửa khung bao bỏ sót chấm ở gần góc khung, như các đảo phía tây Trường Sa.)
      const cx = (x0 + x1) / 2;
      const cy = (y0 + y1) / 2;
      let r = 0;
      for (const p of pts) r = Math.max(r, Math.hypot(p[0] - cx, p[1] - cy));
      r += 6 + 4 * z;
      g.ring.setAttribute('cx', cx.toFixed(1));
      g.ring.setAttribute('cy', cy.toFixed(1));
      g.ring.setAttribute('rx', r.toFixed(1));
      g.ring.setAttribute('ry', r.toFixed(1));
      ringPos.set(g.code, { top: [cx, cy - r - 6], bottom: [cx, cy + r + 30] });
      ringCircles.push({ cx, cy, r });
    }
    for (const it of items) {
      const ring = it.ring ? ringPos.get(it.ring) : undefined;
      if (ring && it.kind === 'far') islandRects.push(rectAt(it, ring.top));
    }
  }

  function placeLabels() {
    const w = W();
    const h = H();
    const z = clamp01((cam.k - 1.25) / 0.9);
    // Tên quần đảo bị nhãn ghim che (khi nhãn ghim hết chỗ né) thì xuống dưới vòng; tên biển bị che thì dời lên hoặc
    // xuống tới chỗ trống gần nhất, không đè vòng hay tên quần đảo.
    const tag = tagBox;
    const below = new Set<string>();
    if (tag) for (const it of items) if (it.ring && it.kind === 'far' && ringPos.has(it.ring) && meets(rectAt(it, ringPos.get(it.ring)!.top), tag)) below.add(it.ring);
    const pos = new Map<Item, Pt>();
    const taken: Rect[] = tag ? [tag, ...ringCircles.map((c) => ({ x0: c.cx - c.r, y0: c.cy - c.r, x1: c.cx + c.r, y1: c.cy + c.r }))] : [];
    for (const it of items) {
      const ring = it.ring ? ringPos.get(it.ring) : undefined;
      if (!ring) continue;
      const p = below.has(it.ring!) ? ring.bottom : ring.top;
      pos.set(it, p);
      if (tag) taken.push(rectAt(it, p));
    }
    for (const it of items) {
      let p = pos.get(it);
      if (!p) {
        p = scr(it.w);
        if (tag && it.kind === 'far' && meets(rectAt(it, p), tag)) {
          const base = p;
          const r0 = rectAt(it, base);
          const shifts = [tag.y0 - 2 - r0.y1, tag.y1 + 2 - r0.y0];
          for (let d = 12; d <= 120; d += 12) shifts.push(-d, d);
          shifts.sort((a, b) => Math.abs(a) - Math.abs(b));
          const free = shifts.find((d) => {
            const r = rectAt(it, [base[0], base[1] + d]);
            return r.y0 > 12 && r.y1 < h - 12 && !taken.some((t) => meets(r, t));
          });
          p = [base[0], base[1] + (free ?? shifts[0]!)];
        }
      }
      let o: number;
      if (it.kind === 'far') o = 1 - z;
      else if (it.kind === 'far-sm') o = w < 600 ? 0 : 1 - z;
      else if (it.kind === 'near') o = it.code === sel ? 0 : z;
      else o = it.code === sel ? 0 : 1;
      if (o > 0 && (p[0] < 20 || p[0] > w - 20 || p[1] < 12 || p[1] > h - 12)) o = 0;
      it.n.setAttribute('transform', `translate(${p[0].toFixed(1)},${(p[1] + it.dy).toFixed(1)})`);
      it.n.style.opacity = o.toFixed(3);
    }
  }

  // Thước tỉ lệ đổi theo mức zoom, như thước trên bản đồ in.
  function placeScale() {
    const s = scaleBar(pxPerKm(fit.k, cam.k));
    els.scaleBar.style.width = `${s.px.toFixed(1)}px`;
    els.scaleLabel.textContent = `${s.km} km`;
  }

  // Nút ghim: khi xem cả nước là chấm mực có đường dẫn ra biển và nhãn; khi đã zoom là vòng "+" ở giữa tỉnh.
  function placePin() {
    if (!pinW) return;
    const c = scr(pinW);
    els.pin.style.transform = `translate(${c[0].toFixed(1)}px,${c[1].toFixed(1)}px)`;
    tagBox = null;
    if (zoomed || !sel) return;
    const b = box(sel);
    const left = cam.k * b.x + cam.tx;
    const right = cam.k * (b.x + b.width) + cam.tx;
    const tw = els.pinTag.offsetWidth || 140;
    const { lead, flip } = pinLead(c[0], left, right, W(), tw);
    // Nhãn ghim không bao giờ che quần đảo, vòng hay tên quần đảo. Thử lần lượt: bên phải (dời lên/xuống),
    // dây ngắn hơn, rồi lật trái; dây nối nghiêng theo chỗ nhãn.
    const th = els.pinTag.offsetHeight || 26;
    const w = W();
    const h = H();
    const wantR = Math.max(18, right - c[0] + 18);
    const wantL = Math.max(18, c[0] - left + 18);
    const dys = [0, -20, 20, -40, 40, -60, 60, -80, 80, -100, 100];
    const cands: { flip: boolean; lead: number; dy: number }[] = [];
    for (const dy of dys) cands.push({ flip: false, lead: wantR, dy });
    for (const f of [0.6, 0.3]) for (const dy of dys) cands.push({ flip: false, lead: Math.max(18, wantR * f), dy });
    for (const dy of dys) cands.push({ flip: true, lead: wantL, dy });
    for (const f of [0.6, 0.3]) for (const dy of dys) cands.push({ flip: true, lead: Math.max(18, wantL * f), dy });
    const rectOf = (k: { flip: boolean; lead: number; dy: number }): Rect => {
      const x0 = k.flip ? c[0] - k.lead - tw : c[0] + k.lead;
      const y0 = c[1] + k.dy - th / 2;
      return { x0, y0, x1: x0 + tw, y1: y0 + th };
    };
    const clear = (r: Rect) =>
      r.x0 >= 8 && r.x1 <= w - 8 && r.y0 >= 8 && r.y1 <= h - 8 && !islandRects.some((o) => meets(r, grow(o, 4))) && !ringCircles.some((o) => hitsCircle(r, o, 4));
    const pick = cands.find((k) => clear(rectOf(k))) ?? { flip, lead, dy: 0 };
    const tx = pick.flip ? -pick.lead : pick.lead;
    els.pin.style.setProperty('--lead', `${pick.lead.toFixed(1)}px`);
    els.pin.style.setProperty('--dy', `${pick.dy}px`);
    els.pin.style.setProperty('--len', `${Math.hypot(tx, pick.dy).toFixed(1)}px`);
    els.pin.style.setProperty('--ang', `${Math.atan2(pick.dy, tx).toFixed(4)}rad`);
    els.pin.classList.toggle('flip', pick.flip);
    if (!els.pin.classList.contains('is-off')) tagBox = grow(rectOf(pick), 4);
  }

  // Nút "Về <tỉnh>": chỉ hiện khi đã kéo bản đồ lệch khỏi tỉnh đang ghim.
  function updateRecenter() {
    let show = false;
    if (zoomed && camTarget && !animating && sel) {
      const a = scr(center(sel), cam);
      const b = scr(center(sel), camTarget);
      show = Math.hypot(a[0] - b[0], a[1] - b[1]) > 48 || Math.abs(Math.log(cam.k / camTarget.k)) > 0.2;
    }
    toggleBtn(els.recenter, show);
    // Đang phóng tự do (chụm khi chưa mở tỉnh): nút về cả nước.
    toggleBtn(els.reset, !zoomed && !animating && moved());
  }
  function toggleBtn(btn: HTMLElement, show: boolean) {
    if (btn.hidden === !show) return;
    btn.hidden = !show;
    if (show && !reduced) btn.animate([{ opacity: 0, transform: 'translateY(6px) scale(0.96)' }, { opacity: 1, transform: 'none' }], { duration: 220, easing: EASE_OUT });
  }
  /** Camera lệch khỏi khung cả nước (đã phóng hoặc kéo). */
  function moved() {
    return cam.k > 1.01 || Math.abs(cam.tx) > 1 || Math.abs(cam.ty) > 1;
  }

  // Tiêu đề điện thoại: đè góc trên phải bản đồ, trên vùng biển cạnh miền Bắc (DESIGN.md mục 7). Thiếu chỗ thì thu chữ.
  function placeIntro() {
    const s = els.intro.style;
    const h1 = els.intro.querySelector('h1');
    if (!phone() || !h1) {
      s.left = s.top = s.width = '';
      if (h1) h1.style.fontSize = '';
      return;
    }
    const x = Math.max(8, toMap(project(TITLE_LON, BOUNDS.n))[0]);
    const width = W() - 8 - x;
    s.left = `${(els.wrap.offsetLeft + x).toFixed(1)}px`;
    s.top = `${(els.wrap.offsetTop + Math.max(8, fit.oy)).toFixed(1)}px`;
    s.width = `${width.toFixed(1)}px`;
    h1.style.fontSize = `${TITLE_PX}px`;
    const need = h1.scrollWidth;
    if (need > width) h1.style.fontSize = `${Math.max(12, Math.floor((TITLE_PX * width * 10) / need) / 10)}px`;
  }

  function applyCam() {
    els.cam.style.transform = `matrix(${cam.k},0,0,${cam.k},${cam.tx},${cam.ty})`;
    flag('moved', moved());
    placeIslands();
    placePin();
    placeLabels();
    placeScale();
    updateRecenter();
  }

  function flyTo(target: Cam, ms: number, done?: () => void) {
    cancelAnimationFrame(anim);
    const c0 = { ...cam };
    // Chưa ghim tỉnh nào (về cả nước sau khi chụm): camera vẫn bay, nút ghim không có.
    const p1 = sel ? center(sel) : pinW;
    const p0: Pt | null = pinW ? [pinW[0], pinW[1]] : p1;
    if (!ms || reduced) {
      cam = target;
      pinW = p1;
      animating = false;
      applyCam();
      done?.();
      return;
    }
    // Zoom theo thang log, tâm nội suy: điểm ở giữa khung nhìn đi thẳng từ chỗ cũ tới chỗ mới.
    const zb = zoomBox();
    const S: Pt = [(zb.x0 + zb.x1) / 2, (zb.y0 + zb.y1) / 2];
    const w0: Pt = [(S[0] - c0.tx) / c0.k, (S[1] - c0.ty) / c0.k];
    const w1: Pt = [(S[0] - target.tx) / target.k, (S[1] - target.ty) / target.k];
    const t0 = performance.now();
    animating = true;
    const frame = (now: number) => {
      const t = Math.min(1, (now - t0) / ms);
      const e = ease(t);
      const k = c0.k * Math.pow(target.k / c0.k, e);
      cam = { k, tx: S[0] - k * (w0[0] + (w1[0] - w0[0]) * e), ty: S[1] - k * (w0[1] + (w1[1] - w0[1]) * e) };
      if (p0 && p1) pinW = [p0[0] + (p1[0] - p0[0]) * e, p0[1] + (p1[1] - p0[1]) * e];
      if (t >= 1) {
        cam = target;
        pinW = p1;
        animating = false;
      }
      applyCam();
      if (t < 1) anim = requestAnimationFrame(frame);
      else {
        anim = 0;
        done?.();
      }
    };
    anim = requestAnimationFrame(frame);
  }

  // Khung còn trống để đặt tỉnh khi zoom: giữa cột chữ và ngăn kênh (máy tính), phần trên ngăn kênh (điện thoại).
  function zoomBox() {
    const w = W();
    const h = H();
    const wr = els.wrap.getBoundingClientRect();
    if (window.innerWidth <= 1023) {
      const visibleBottom = els.root.clientHeight * 0.42 - els.wrap.offsetTop;
      return { x0: 16, x1: w - 16, y0: 8, y1: Math.max(120, visibleBottom - 8) };
    }
    const left = els.intro.getBoundingClientRect().right + 32 - wr.left;
    const right = window.innerWidth - 32 - els.panel.offsetWidth - 32 - wr.left;
    return { x0: Math.max(16, left), x1: Math.min(w - 16, right), y0: h * 0.1, y1: h * 0.9 };
  }

  function targetFor(code: string): Cam {
    const bb = box(code);
    const zb = zoomBox();
    const k = Math.max(1, Math.min(5, 0.8 * Math.min((zb.x1 - zb.x0) / bb.width, (zb.y1 - zb.y0) / bb.height)));
    const cx = bb.x + bb.width / 2;
    const cy = bb.y + bb.height / 2;
    return { k, tx: (zb.x0 + zb.x1) / 2 - k * cx, ty: (zb.y0 + zb.y1) / 2 - k * cy };
  }

  // ---- ảnh tỉnh đang zoom: ảnh phong cảnh (T106), địa hình NASA làm dự phòng ----
  let imgAnim: Animation | null = null;
  let imgTok = 0;
  let imgCode: string | null = null;
  let imgKind: 'photo' | 'relief' | 'none' = 'none';
  let imgEl: HTMLImageElement | null = null;
  /** Ảnh đang hiện trong vòng luân phiên của tỉnh (shotsOf), và hẹn giờ đổi ảnh. */
  let shotIdx = 0;
  let shotTimer = 0;
  const SHOT_MS = 3000;
  const fx = createPhotoFx(els.fx);
  const fxOk = PHOTO_FX && canRunFx();

  const lvlOf = (code: string) => Number(els.svg.querySelector(`.prov[data-code="${code}"]`)?.getAttribute('data-lvl') || 0);
  /** Lớp màu cấp độ loang từ đáy hình tỉnh (cấp 0: không màu). */
  function setFade(rect: SVGRectElement, id: string, code: string) {
    const b = shapes.get(code)!.bbox;
    rect.setAttribute('x', String(b[0]));
    rect.setAttribute('y', String(b[1]));
    rect.setAttribute('width', String(b[2]! - b[0]!));
    rect.setAttribute('height', String(b[3]! - b[1]!));
    const lv = lvlOf(code);
    rect.style.visibility = lv ? '' : 'hidden';
    const stops = els.svg.querySelectorAll<SVGStopElement>(`#${id} stop`);
    stops.forEach((st, i) => {
      st.style.stopColor = `var(--lvl-${lv || 1})`;
      st.style.stopOpacity = i ? '0' : '0.92';
    });
  }
  function placePhoto(img: SVGImageElement, p: Photo, href: string) {
    img.setAttribute('href', href);
    img.setAttribute('x', String(p.box[0]));
    img.setAttribute('y', String(p.box[1]));
    img.setAttribute('width', String(p.box[2] - p.box[0]));
    img.setAttribute('height', String(p.box[3] - p.box[1]));
  }
  function loadImage(href: string | undefined): Promise<HTMLImageElement | null> {
    if (!href) return Promise.resolve(null);
    return new Promise((res) => {
      const im = new Image();
      im.onload = () => im.decode().then(() => res(im), () => res(im));
      im.onerror = () => res(null);
      im.src = href;
    });
  }

  function fadeImg(to: number, ms: number, after?: () => void) {
    const el = els.selLayer;
    const from = parseFloat(getComputedStyle(el).opacity) || 0;
    if (imgAnim) {
      imgAnim.onfinish = null;
      imgAnim.cancel();
      imgAnim = null;
    }
    el.style.opacity = String(to);
    if (reduced || !ms || from === to) {
      after?.();
      return;
    }
    imgAnim = el.animate([{ opacity: from }, { opacity: to }], { duration: ms, easing: to ? 'ease-out' : 'ease-in' });
    imgAnim.onfinish = () => {
      imgAnim = null;
      after?.();
    };
  }

  /**
   * Mờ ảnh cũ ra (160ms) rồi mới đổi đường cắt và ảnh, nên không có khung hình nào ảnh cũ nằm trong hình tỉnh mới.
   * Ảnh phong cảnh tải lỗi hay tỉnh chưa có ảnh thì dùng địa hình như trước.
   */
  function setImage(code: string): Promise<number> {
    const tok = ++imgTok;
    stopShots();
    stopFx();
    const photo = photoOf(code);
    const relief = reliefOf(code);
    const ready = loadImage(photo?.href).then(async (im) =>
      im ? { kind: 'photo' as const, im } : { kind: (await loadImage(relief?.href)) ? ('relief' as const) : ('none' as const), im: null },
    );
    const faded =
      imgCode === code && parseFloat(getComputedStyle(els.selLayer).opacity) > 0 ? Promise.resolve() : new Promise<void>((res) => fadeImg(0, 160, res));
    return Promise.all([ready, faded]).then(([r]) => {
      if (tok !== imgTok) return tok;
      els.clip.setAttribute('d', shapes.get(code)!.d);
      flag('no-sat', r.kind === 'none');
      flag('photo', r.kind === 'photo');
      imgCode = code;
      imgKind = r.kind;
      imgEl = r.im;
      const img = els.selImg;
      img.classList.toggle('is-photo', r.kind === 'photo');
      img.classList.remove('fx-js');
      img.style.transform = '';
      if (r.kind === 'photo') {
        img.setAttribute('preserveAspectRatio', 'xMidYMid slice');
        placePhoto(img, photo!, photo!.href);
        setFade(els.selFade, 'fade-sel', code);
      } else if (r.kind === 'relief') {
        // Ảnh địa hình nằm trong nhóm tọa độ thế giới, cùng nhóm với đường tỉnh.
        const tl = project(relief!.bbox[0], relief!.bbox[3]);
        const br = project(relief!.bbox[2], relief!.bbox[1]);
        img.setAttribute('preserveAspectRatio', 'none');
        img.setAttribute('href', relief!.href);
        img.setAttribute('x', tl[0].toFixed(1));
        img.setAttribute('y', tl[1].toFixed(1));
        img.setAttribute('width', (br[0] - tl[0]).toFixed(1));
        img.setAttribute('height', (br[1] - tl[1]).toFixed(1));
      } else img.removeAttribute('href');
      return tok;
    });
  }

  // ---- hiệu ứng B: nước và mây (photo-fx.ts), chạy chung nhịp trôi chậm với ảnh SVG ----
  const KB_S = 14; // giây một chiều của nhịp trôi chậm (hiệu ứng A, cùng số với keyframes trong vietnam-map.css)
  function kbAt(sec: number) {
    const q = (sec % (2 * KB_S)) / KB_S;
    return (1 - Math.cos(Math.PI * (q <= 1 ? q : 2 - q))) / 2;
  }
  function stopFx() {
    if (fx.running()) fx.stop();
    els.selImg.classList.remove('fx-js');
    els.selImg.style.transform = '';
  }
  function startFx(code: string) {
    const p = photoOf(code);
    const mask = shotsOf(code)[shotIdx]?.fx;
    if (!fxOk || imgKind !== 'photo' || !p || !mask || !imgEl) return;
    const lv = lvlOf(code);
    const rgb = lv ? cssRgb(`var(--lvl-${lv})`) : null;
    // Cùng điều kiện với bộ lọc hạ sáng ảnh trong vietnam-map.css (data-theme, hoặc theo hệ điều hành khi chưa chọn).
    const dark = () => {
      // Kairos: tối là mặc định, chỉ sáng khi <html data-theme="light">.
      return document.documentElement.dataset.theme !== 'light';
    };
    const shape = shapes.get(code)!;
    const img = els.selImg;
    void fx
      .start({
        image: imgEl,
        mask,
        shape: shape.d,
        box: p.box,
        fade: rgb,
        dark,
        frame: (sec) => {
          if (!zoomed || sel !== code) return null;
          const e = kbAt(sec);
          const s = 1 + 0.06 * e;
          img.style.transform = `translate(${(-2 * e).toFixed(3)}%, ${(-1.2 * e).toFixed(3)}%) scale(${s.toFixed(4)})`;
          const [x0, y0, x1, y1] = p.box;
          const w = x1 - x0;
          const h = y1 - y0;
          const a = scr(toMap([(x0 + x1) / 2 - (s * w) / 2 - 0.02 * e * w, (y0 + y1) / 2 - (s * h) / 2 - 0.012 * e * h]));
          const k = cam.k * fit.k;
          const b = shape.bbox;
          const pa = scr(toMap([b[0]!, b[1]!]));
          return { img: [a[0], a[1], s * w * k, s * h * k], prov: [pa[0], pa[1], (b[2]! - b[0]!) * k, (b[3]! - b[1]!) * k] };
        },
      })
      .then((ok) => {
        if (ok && zoomed && sel === code) img.classList.add('fx-js');
      });
  }
  function cssRgb(value: string): [number, number, number] | null {
    const probe = document.createElement('span');
    probe.style.color = value;
    els.root.appendChild(probe);
    const m = getComputedStyle(probe).color.match(/[\d.]+/g);
    probe.remove();
    return m ? [Number(m[0]) / 255, Number(m[1]) / 255, Number(m[2]) / 255] : null;
  }

  // ---- tỉnh gộp từ nhiều tỉnh cũ: ảnh của từng tỉnh cũ luân phiên, ảnh sau mờ dần lên trên ảnh trước ----
  function stopShots() {
    window.clearTimeout(shotTimer);
    shotTimer = 0;
    shotIdx = 0;
    const n = els.selNext;
    n.getAnimations().forEach((a) => a.cancel());
    n.style.opacity = '0';
    n.removeAttribute('href');
    els.selImg.style.animation = '';
  }
  function queueShot(code: string, tok: number) {
    window.clearTimeout(shotTimer);
    if (shotsOf(code).length < 2) return;
    shotTimer = window.setTimeout(() => void nextShot(code, tok), SHOT_MS);
  }
  async function nextShot(code: string, tok: number) {
    const shots = shotsOf(code);
    const p = photoOf(code);
    const live = () => tok === imgTok && zoomed && sel === code && imgKind === 'photo';
    if (!p || !live()) return;
    // Thẻ đang ẩn (document.hidden) thì chờ lượt sau, không tải ảnh vô ích.
    if (document.hidden) return queueShot(code, tok);
    const i = (shotIdx + 1) % shots.length;
    const im = await loadImage(shots[i]!.href);
    if (!live()) return;
    if (!im) return queueShot(code, tok);
    const cur = els.selImg;
    const next = els.selNext;
    // Giữ ảnh cũ đứng yên đúng chỗ đang trôi tới, để ảnh mới mờ lên trên không thấy giật.
    const at = getComputedStyle(cur).transform;
    stopFx();
    cur.style.animation = 'none';
    cur.style.transform = at === 'none' ? '' : at;
    placePhoto(next, p, shots[i]!.href);
    next.style.opacity = '0';
    const swap = () => {
      if (!live()) return;
      shotIdx = i;
      imgEl = im;
      cur.setAttribute('href', shots[i]!.href);
      cur.style.transform = '';
      cur.style.animation = '';
      next.style.opacity = '0';
      next.removeAttribute('href');
      startFx(code);
      queueShot(code, tok);
    };
    if (reduced) return swap();
    next.style.opacity = '1';
    next.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 1100, easing: 'ease-in-out' }).onfinish = swap;
  }

  // ---- máy tính, nhìn cả nước: rê chuột vào tỉnh thì ảnh hiện trong đúng hình tỉnh ----
  let hovCode: string | null = null;
  let hovTimer = 0;
  let hovTok = 0;
  const hoverMq = window.matchMedia('(hover: hover)');
  const canHover = () => hoverMq.matches && !zoomed && !phone();
  let hovShot = 0;
  let hovShotTimer = 0;
  function hideHover(snap: boolean) {
    els.hovLayer.classList.toggle('snap', snap);
    els.hovLayer.classList.remove('on');
    stopHovShots();
  }
  // Rê chuột cũng luân phiên ảnh như khi phóng: ảnh sau mờ dần lên trên ảnh trước, mỗi SHOT_MS.
  function stopHovShots() {
    window.clearTimeout(hovShotTimer);
    hovShotTimer = 0;
    hovShot = 0;
    const n = els.hovNext;
    n.getAnimations().forEach((a) => a.cancel());
    n.style.opacity = '0';
    n.removeAttribute('href');
  }
  function queueHovShot(code: string, tok: number) {
    window.clearTimeout(hovShotTimer);
    if (reduced || shotsOf(code).length < 2) return;
    hovShotTimer = window.setTimeout(() => void nextHovShot(code, tok), SHOT_MS);
  }
  async function nextHovShot(code: string, tok: number) {
    const live = () => tok === hovTok && hovCode === code && !zoomed;
    const p = photoOf(code);
    if (!p || !live()) return;
    if (document.hidden) return queueHovShot(code, tok);
    const shots = shotsOf(code);
    const i = (hovShot + 1) % shots.length;
    // Ảnh chính có bản nhỏ 420 px; ảnh tỉnh cũ chỉ có bản 1440 px.
    const href = i ? shots[i]!.href : p.sm;
    const im = await loadImage(href);
    if (!live()) return;
    if (!im) return queueHovShot(code, tok);
    const next = els.hovNext;
    placePhoto(next, p, href);
    next.style.opacity = '1';
    next.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 900, easing: 'ease-in-out' }).onfinish = () => {
      if (!live()) return;
      hovShot = i;
      els.hovImg.setAttribute('href', href);
      next.style.opacity = '0';
      next.removeAttribute('href');
      queueHovShot(code, tok);
    };
  }
  function setHover(code: string | null) {
    if (code === hovCode) return;
    window.clearTimeout(hovTimer);
    hovCode = code;
    if (!code || !photoOf(code)) return hideHover(false);
    // Chờ 100 ms: lướt chuột qua nhiều tỉnh không làm ảnh nháy.
    hovTimer = window.setTimeout(() => showHover(code), 100);
  }
  function showHover(code: string) {
    const p = photoOf(code)!;
    const tok = ++hovTok;
    // Ảnh cũ tắt ngay, không mờ dần, để ảnh tỉnh cũ không lộ trong hình tỉnh mới.
    hideHover(true);
    void loadImage(p.sm).then((im) => {
      if (!im || tok !== hovTok || hovCode !== code || zoomed) return;
      els.hovClip.setAttribute('d', shapes.get(code)!.d);
      placePhoto(els.hovImg, p, p.sm);
      setFade(els.hovFade, 'fade-hov', code);
      void els.hovLayer.getBoundingClientRect();
      els.hovLayer.classList.remove('snap');
      els.hovLayer.classList.add('on');
      queueHovShot(code, tok);
    });
  }
  const onOver = (e: PointerEvent) => {
    if (e.pointerType !== 'mouse' || !canHover()) return;
    const p = (e.target as Element).closest<SVGPathElement>('.prov');
    setHover(p?.dataset.code ?? null);
  };
  const onLeave = () => setHover(null);

  function zoomTo(code: string, instant = false) {
    zoomed = true;
    flag('zoomed', true);
    window.clearTimeout(hovTimer);
    hovCode = null;
    hideHover(true);
    const loaded = setImage(code);
    camTarget = targetFor(code);
    const flown = new Promise<void>((res) => flyTo(camTarget!, instant ? 0 : zoomMs, res));
    void Promise.all([loaded, flown]).then(([tok]) => {
      if (tok !== imgTok || !zoomed || sel !== code || !els.selImg.getAttribute('href')) return;
      fadeImg(1, instant ? 0 : 360, () => {
        if (tok !== imgTok || !zoomed || sel !== code) return;
        startFx(code);
        queueShot(code, tok);
      });
    });
  }

  function zoomOut() {
    if (!zoomed) return;
    zoomed = false;
    camTarget = null;
    imgTok++;
    stopFx();
    window.clearTimeout(shotTimer);
    fadeImg(0, 200, () => {
      if (!zoomed) stopShots();
    });
    flag('zoomed', false);
    flyTo({ k: 1, tx: 0, ty: 0 }, zoomMs);
  }

  // Nét bản đồ tự vẽ ra (chỉ lần đầu trong phiên), rồi mới tô màu cấp độ.
  function drawIn() {
    flag('filled', false);
    const paths = Array.from(els.fit.querySelectorAll<SVGPathElement>('.prov, .land-outline'));
    paths.forEach((p, i) => {
      const len = p.getTotalLength();
      p.style.strokeDasharray = String(len);
      const outline = p.classList.contains('land-outline');
      const a = p.animate([{ strokeDashoffset: len }, { strokeDashoffset: 0 }], { duration: 1300, delay: outline ? 0 : i * 12, easing: EASE_OUT, fill: 'both' });
      a.onfinish = () => {
        p.style.strokeDasharray = '';
        a.cancel();
      };
    });
    for (const g of [els.ovl, els.pin]) g.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 500, delay: 1200, easing: 'ease-out', fill: 'backwards' });
    window.setTimeout(() => flag('filled', true), 900);
  }

  // Điện thoại: bản đồ to nhất có thể mà cả vòng nét đứt quần đảo (Trường Sa lấn ra ngoài khung kinh vĩ) vẫn nằm trọn.
  const ringExtent = (() => {
    const e = { x0: 0, y0: 0, x1: geo.width, y1: geo.height };
    for (const a of geo.archipelagos) {
      if (!a.ring || !a.dots.length) continue;
      const xs = a.dots.map((d) => d[0]!);
      const ys = a.dots.map((d) => d[1]!);
      const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
      const cy = (Math.min(...ys) + Math.max(...ys)) / 2;
      const r = Math.max(...a.dots.map((d) => Math.hypot(d[0]! - cx, d[1]! - cy)));
      e.x0 = Math.min(e.x0, cx - r);
      e.y0 = Math.min(e.y0, cy - r);
      e.x1 = Math.max(e.x1, cx + r);
      e.y1 = Math.max(e.y1, cy + r);
    }
    return e;
  })();
  function fitPhone(w: number, h: number): Fit {
    const pad = 8 + 8; // lề khung + lề vòng (bán kính vòng cộng 6px, nét 1px)
    const ew = ringExtent.x1 - ringExtent.x0;
    const eh = ringExtent.y1 - ringExtent.y0;
    const k = Math.min((w - 2 * pad) / ew, (h - 2 * pad) / eh);
    return { k, ox: (w - k * ew) / 2 - k * ringExtent.x0, oy: (h - k * eh) / 2 - k * ringExtent.y0 };
  }

  function layout(animate: boolean) {
    const w = W();
    const h = H();
    if (!w || !h) return;
    fit = phone() ? fitPhone(w, h) : fitWorld(w, h, 12);
    els.svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    els.fit.setAttribute('transform', `matrix(${fit.k},0,0,${fit.k},${fit.ox},${fit.oy})`);
    cancelAnimationFrame(anim);
    animating = false;
    cam = { k: 1, tx: 0, ty: 0 };
    collect();
    pinW = sel ? center(sel) : null;
    applyCam();
    placeIntro();
    flag('ready', true);
    if (animate && !reduced) drawIn();
    else flag('filled', true);
  }

  /**
   * Đổi tỉnh đang chọn. `glide`: nút ghim lướt sang tỉnh mới (hoặc zoom sang nếu đang zoom); `instant`: nhảy thẳng; `none`: chỉ ghi nhận.
   * `null`: không ghim tỉnh nào (danh sách "Nơi cần nhất" trống), nút ghim mờ đi tại chỗ.
   */
  function select(code: string | null, how: 'glide' | 'instant' | 'none') {
    els.pin.classList.toggle('is-off', !code);
    if (!code) {
      sel = '';
      pinW = null;
      return;
    }
    const changed = sel !== code;
    sel = code;
    if (how === 'none') return;
    if (zoomed && changed) zoomTo(code);
    else if (how === 'instant' || !changed || !pinW) {
      pinW = center(code);
      applyCam();
    } else {
      // Nhãn ghim mờ nhòe khi đổi chữ (DESIGN.md mục 10), cùng lúc nút lướt sang tỉnh mới.
      if (!reduced) els.pinTag.animate([{ opacity: 0.4, filter: 'blur(2px)' }, { opacity: 1, filter: 'blur(0)' }], { duration: 260, easing: EASE_OUT });
      flyTo({ ...cam }, 320);
    }
  }

  // ---- kéo bản đồ khi đã zoom; nhích dưới 5px vẫn tính là bấm ----
  // Ngón tay (DESIGN.md mục 10, 30/11): chụm hai ngón để phóng (1 tới MAX_K), kéo một ngón khi đã phóng, kể cả lúc chưa
  // chọn tỉnh. Cùng vòng camera: sự kiện con trỏ tới theo từng khung hình nên mỗi lần ghi là một khung.
  let drag: { x: number; y: number; tx: number; ty: number; moved: boolean; id: number } | null = null;
  let justDragged = false;
  let quietTimer = 0;
  const touches = new Map<number, Pt>(); // ngón tay đang chạm, tọa độ màn hình
  let pinch: { d0: number; k0: number; m: Pt } | null = null; // m: điểm bản đồ dưới tâm hai ngón lúc bắt đầu

  /** Sau khi kéo hoặc chụm thì cú bấm kèm theo không tính là bấm tỉnh. */
  function suppressClick(ms: number) {
    justDragged = true;
    window.clearTimeout(quietTimer);
    quietTimer = window.setTimeout(() => (justDragged = false), ms);
  }
  function clampCam(c: Cam): Cam {
    const w = W();
    const h = H();
    return { k: c.k, tx: Math.min(w * 0.5, Math.max(w * 0.5 - c.k * w, c.tx)), ty: Math.min(h * 0.5, Math.max(h * 0.5 - c.k * h, c.ty)) };
  }
  /** Tâm hai ngón theo tọa độ khung bản đồ (viewBox trùng pixel của khung). */
  function midpoint(): { mid: Pt; d: number } {
    const [a, b] = Array.from(touches.values()) as [Pt, Pt];
    const r = els.svg.getBoundingClientRect();
    return { mid: [(a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top], d: Math.max(1, Math.hypot(a[0] - b[0], a[1] - b[1])) };
  }
  function startDrag(id: number, x: number, y: number, alreadyMoved = false) {
    drag = { x, y, tx: cam.tx, ty: cam.ty, moved: alreadyMoved, id };
  }
  function startPinch() {
    const { mid, d } = midpoint();
    cancelAnimationFrame(anim);
    animating = false;
    drag = null;
    pinch = { d0: d, k0: cam.k, m: [(mid[0] - cam.tx) / cam.k, (mid[1] - cam.ty) / cam.k] };
    flag('dragging', true);
  }

  const onDown = (e: PointerEvent) => {
    if (e.pointerType === 'mouse') {
      if (!zoomed || e.button !== 0) return;
      startDrag(e.pointerId, e.clientX, e.clientY);
      return;
    }
    touches.set(e.pointerId, [e.clientX, e.clientY]);
    if (touches.size === 2) startPinch();
    else if (touches.size === 1 && (zoomed || moved())) startDrag(e.pointerId, e.clientX, e.clientY);
  };
  const onMove = (e: PointerEvent) => {
    if (touches.has(e.pointerId)) touches.set(e.pointerId, [e.clientX, e.clientY]);
    if (pinch) {
      if (touches.size < 2) return;
      const { mid, d } = midpoint();
      const k = Math.min(MAX_K, Math.max(1, (pinch.k0 * d) / pinch.d0));
      cam = clampCam({ k, tx: mid[0] - k * pinch.m[0], ty: mid[1] - k * pinch.m[1] });
      applyCam();
      return;
    }
    if (!drag || drag.id !== e.pointerId) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    if (!drag.moved) {
      if (Math.hypot(dx, dy) < 5) return;
      drag.moved = true;
      cancelAnimationFrame(anim);
      animating = false;
      flag('dragging', true);
      try {
        els.svg.setPointerCapture(drag.id);
      } catch {
        /* con trỏ đã nhả */
      }
    }
    cam = clampCam({ k: cam.k, tx: drag.tx + dx, ty: drag.ty + dy });
    applyCam();
  };
  const onUp = (e: PointerEvent) => {
    touches.delete(e.pointerId);
    if (pinch) {
      if (touches.size >= 2) return;
      pinch = null;
      suppressClick(350);
      // Còn một ngón: kéo tiếp từ chỗ ngón đó đang đứng.
      const rest = Array.from(touches.entries())[0];
      if (rest) {
        startDrag(rest[0], rest[1][0], rest[1][1], true);
        return;
      }
      flag('dragging', false);
      // Thả tay gần 1 lần khi chưa mở tỉnh: tự về khung cả nước.
      if (!zoomed && cam.k < 1.05) flyTo({ k: 1, tx: 0, ty: 0 }, zoomMs ? 260 : 0);
      else updateRecenter();
      return;
    }
    if (!drag || drag.id !== e.pointerId) return;
    if (drag.moved) suppressClick(e.pointerType === 'mouse' ? 0 : 350);
    drag = null;
    flag('dragging', false);
    updateRecenter();
  };
  const onClick = (e: MouseEvent) => {
    if (justDragged) return;
    const p = (e.target as Element).closest<SVGPathElement>('.prov');
    if (p?.dataset.code) cb.current.onProvince(p.dataset.code);
    else if (zoomed) cb.current.onBackground();
  };
  const onRecenter = () => {
    if (camTarget) flyTo(camTarget, 520);
  };
  const onReset = () => flyTo({ k: 1, tx: 0, ty: 0 }, zoomMs ? 420 : 0);
  // Bề ngang tiêu đề đổi khi font web tải xong: đo lại.
  void document.fonts?.ready.then(() => placeIntro());

  els.svg.addEventListener('pointerover', onOver);
  els.svg.addEventListener('pointerleave', onLeave);
  els.svg.addEventListener('pointerdown', onDown);
  els.svg.addEventListener('click', onClick);
  window.addEventListener('pointermove', onMove);
  window.addEventListener('pointerup', onUp);
  window.addEventListener('pointercancel', onUp);
  els.recenter.addEventListener('click', onRecenter);
  els.reset.addEventListener('click', onReset);

  // Xếp bản đồ ngay trong khung đầu (trước khi chuyển cảnh chụp trang mới), không đợi ResizeObserver: đợi thì bản đồ đứng
  // sai chỗ một hai khung hình. Khi đi từ trang khác
  // tới, React đã đặt sẵn `filled` (vietnam-map.tsx) để màu cấp độ không chạy transition sau chuyển cảnh.
  const draw = arrival === 'load' && firstVisit();
  let lastSize = `${W()}x${H()}`;
  let raf = 0;
  select(initial, 'none');
  layout(draw);
  const ro = new ResizeObserver(() => {
    const size = `${W()}x${H()}`;
    if (size === lastSize) return;
    lastSize = size;
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(() => {
      const wasZoomed = zoomed;
      zoomed = false;
      layout(false);
      if (wasZoomed) zoomTo(sel, true);
    });
  });
  ro.observe(els.wrap);

  return {
    select,
    zoomTo,
    zoomOut,
    isZoomed: () => zoomed,
    /** Tọa độ thế giới của bản đồ sang pixel của khung bản đồ, cho lớp thời tiết (weather-fx.ts). */
    weatherView: () => ({ map: (p: Pt) => scr(toMap(p)), k: cam.k * fit.k, dim: zoomed }),
    /** Rê chuột hoặc focus vào tên tỉnh trong danh sách: như rê trên bản đồ (máy tính, nhìn cả nước). */
    hover: (code: string | null) => setHover(code && canHover() ? code : null),
    /** Gom lại lớp chữ sau khi React vẽ lại (đổi ngày xem, đổi dữ liệu). */
    refresh() {
      collect();
      applyCam();
      // Đổi ngày phát lại làm đổi cấp: màu loang trên ảnh theo cấp mới.
      if (imgKind === 'photo' && imgCode) setFade(els.selFade, 'fade-sel', imgCode);
      placeIntro();
    },
    destroy() {
      ro.disconnect();
      cancelAnimationFrame(anim);
      cancelAnimationFrame(raf);
      els.svg.removeEventListener('pointerover', onOver);
      els.svg.removeEventListener('pointerleave', onLeave);
      window.clearTimeout(hovTimer);
      window.clearTimeout(shotTimer);
      window.clearTimeout(hovShotTimer);
      fx.destroy();
      els.svg.removeEventListener('pointerdown', onDown);
      els.svg.removeEventListener('click', onClick);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onUp);
      els.recenter.removeEventListener('click', onRecenter);
      els.reset.removeEventListener('click', onReset);
      window.clearTimeout(quietTimer);
    },
  };
}

export type MapController = ReturnType<typeof createMapController>;

/** Nét bản đồ chỉ tự vẽ ra ở lần đầu mở thẳng trang chủ trong phiên (DESIGN.md mục 9). sessionStorage có thể bị chặn. */
function firstVisit(): boolean {
  try {
    if (sessionStorage.getItem('kairos-map-drawn')) return false;
    sessionStorage.setItem('kairos-map-drawn', '1');
  } catch {
    /* không nhớ được thì vẫn vẽ */
  }
  return true;
}
