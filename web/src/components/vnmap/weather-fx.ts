/**
 * Thời tiết sống trên bản đồ trang chủ (Lâm Tiến 03/12): gió dạng dòng hạt, bóng mây, vệt sóng ngoài khơi, mưa, sông dâng
 * và ánh sáng rê chuột. Số liệu từ /weather-now (Open-Meteo) hoặc số lưu sẵn của kịch bản S1 (`data/weather-s1.json`).
 *
 * Thứ tự vẽ trên một canvas (dưới → trên): mây → sóng → gió → mưa → sông; canvas nằm giữa lớp tỉnh và lớp chữ của SVG
 * (foreignObject), nên tên tỉnh, số cấp, nút và ngăn luôn ở trên. Ánh sáng: khoét mờ các lớp quanh con trỏ (destination-out)
 * rồi phủ một quầng màu cấp độ của tỉnh. Mép canvas mờ dần bằng CSS mask (vietnam-map.css).
 *
 * Nhẹ máy: một vòng requestAnimationFrame cho mọi lớp, 24 khung/giây (điện thoại 20), canvas 1x; trường gió nội suy IDW
 * trên lưới thô một lần mỗi khi có số mới; mây là vài ảnh vẽ sẵn chỉ dời chỗ; vệt gió gom theo màu và độ mờ thành vài lần
 * stroke. Dừng hẳn khi phóng vào tỉnh, thẻ ẩn, bản đồ ra khỏi màn hình; giảm chuyển động thì không tạo (vietnam-map.tsx).
 */
import { TOKENS } from '@/design/tokens';
import type { WaveNow, WeatherPointNow } from './types';
import { project, WORLD_H, WORLD_W } from './projection';

/** Màu lớp thời tiết đọc từ token (F41 T019), cùng giá trị với mã cũ. */
const MASK = TOKENS.dark['vnmap-mask'];
const GLOW_INK = TOKENS.dark['vnmap-glow'];
const GLOW_BASE = TOKENS.dark['vnmap-glow-base'];
const WAVE_INK = TOKENS.dark['vnmap-wave'];
const WIND_DARK = TOKENS.dark['vnmap-wind-dark'];
const WIND_LIGHT = TOKENS.dark['vnmap-wind-light'];
const WIND_GUST = TOKENS.dark['vnmap-wind-gust'];
const RAIN_INK = TOKENS.dark['vnmap-rain'];
const HALO_INK = TOKENS.dark['vnmap-halo'];

/** Màu token là #rrggbb; canvas nhận thêm alpha bằng 2 số hex cuối (lượng tử 1/255). */
function tint(hex: string, alpha: number): string {
  const a = Math.round(Math.min(1, Math.max(0, alpha)) * 255);
  return `${hex}${a.toString(16).padStart(2, '0')}`;
}

/** Bậc mưa theo cường độ mm/giờ, nhỏ từ 1 (dưới 1 mm/giờ là mưa phùn, lấm tấm, người ở đó thường không thấy mưa nên không vẽ), vừa từ 2,5, to trên 7,6. */
export function rateTier(mmh: number): 0 | 1 | 2 | 3 {
  return mmh > 7.6 ? 3 : mmh >= 2.5 ? 2 : mmh >= 1 ? 1 : 0;
}

type Pt = [number, number];
/** Một vùng mưa: `key` ổn định giữa hai lần cập nhật để mưa mờ dần sang chứ không giật. `c`, `r` theo tọa độ thế giới. */
export type RainCell = { key: string; code: string; tier: 1 | 2 | 3; c: Pt; r: number };
export type WeatherView = { map: (p: Pt) => Pt; k: number; dim: boolean };
export type WeatherInput = { rain: RainCell[]; points: WeatherPointNow[]; waves: WaveNow[] };

type Drop = { x: number; y: number; v: number; l: number };
type Storm = RainCell & { drops: Drop[]; a: number; to: number };
type Area = { tier: number; c: Pt; r: number; a: number; seed: number };
type Particle = { x: number; y: number; age: number; life: number };
type Cloud = { x: number; y: number; s: number; i: number };
type Crest = { x: number; y: number; big: boolean; seed: number };

const DROPS = { 1: 8, 2: 18, 3: 30 } as const;
const FADE_S = 1.2;
const GLOW = 64;
const GUST_WARM = 39; // km/h: gió giật từ cấp 6 trở lên thì vệt gió ấm màu
const CELL = 20; // ô lưới trường gió, đơn vị thế giới
const GX = Math.ceil(WORLD_W / CELL) + 1;
const GY = Math.ceil(WORLD_H / CELL) + 1;

function glowSprite(alpha: number): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = c.height = GLOW * 2;
  const g = c.getContext('2d')!;
  const grad = g.createRadialGradient(GLOW, GLOW, 0, GLOW, GLOW, GLOW);
  grad.addColorStop(0, GLOW_INK);
  grad.addColorStop(1, tint(GLOW_INK, 0));
  g.globalAlpha = alpha;
  g.fillStyle = grad;
  g.fillRect(0, 0, GLOW * 2, GLOW * 2);
  return c;
}

/** Ảnh bóng mây mềm: vài đốm tròn mờ chồng nhau, vẽ một lần. */
function cloudSprite(ink: string, seed: number): HTMLCanvasElement {
  const S = 128;
  const c = document.createElement('canvas');
  c.width = c.height = S;
  const g = c.getContext('2d')!;
  let s = seed;
  const r = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  for (let i = 0; i < 6; i++) {
    const x = S * (0.3 + r() * 0.4);
    const y = S * (0.35 + r() * 0.3);
    const rad = S * (0.18 + r() * 0.16);
    const grad = g.createRadialGradient(x, y, 0, x, y, rad);
    grad.addColorStop(0, ink);
    grad.addColorStop(1, tint(ink, 0));
    g.globalAlpha = 0.55;
    g.fillStyle = grad;
    g.fillRect(0, 0, S, S);
  }
  return c;
}

export function createWeatherFx(canvas: HTMLCanvasElement, opts: { root: HTMLElement; svg: SVGSVGElement; outline: string; view: () => WeatherView | null }) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return { update() {}, setSel() {}, destroy() {} };
  const small = window.innerWidth <= 1023;
  const FPS = small ? 20 : 24;
  const dropCap = small ? 120 : 260;
  const partCap = small ? 350 : 900;
  const glows = { 2: glowSprite(0.2), 3: glowSprite(0.34) };
  // Kairos: tối là mặc định, chỉ sáng khi <html data-theme="light">.
  const isDark = () => document.documentElement.dataset.theme !== 'light';
  let sprites: { dark: boolean; list: HTMLCanvasElement[] } | null = null;
  const cloudsOf = () => {
    const d = isDark();
    if (sprites?.dark !== d) sprites = { dark: d, list: [11, 23, 37].map((sd) => cloudSprite(d ? TOKENS.dark['vnmap-cloud-dark'] : TOKENS.dark['vnmap-cloud-light'], sd)) };
    return sprites.list;
  };
  const land = new Path2D(opts.outline);
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

  // ---- số liệu ----
  let storms: Storm[] = [];
  const seeds = new Map<string, number>();
  /** Trường gió trên lưới: hướng thổi tới (x đông, y nam) nhân km/h, gió giật, % mây; nan là chưa có số. */
  let fu = new Float32Array(0);
  let fv = new Float32Array(0);
  let fg = new Float32Array(0);
  let fc = new Float32Array(0);
  let hasWind = false;
  let parts: Particle[] = [];
  let clouds: Cloud[] = [];
  let crests: Crest[] = [];

  function makeStorm(c: RainCell, scale: number, a: number): Storm {
    const n = Math.max(3, Math.round(DROPS[c.tier] * scale));
    return { ...c, a, to: 1, drops: Array.from({ length: n }, () => ({ x: rnd() * 2 - 1, y: rnd(), v: 0.5 + rnd() * 0.9, l: 0.5 + rnd() * 0.8 })) };
  }

  function setRain(cells: RainCell[], instant: boolean) {
    const want = cells.reduce((s, c) => s + DROPS[c.tier], 0);
    const scale = want ? Math.min(1, dropCap / want) : 1;
    const byKey = new Map(storms.map((s) => [s.key, s]));
    const next: Storm[] = [];
    for (const c of cells) {
      const old = byKey.get(c.key);
      byKey.delete(c.key);
      if (old && old.tier === c.tier) next.push({ ...old, c: c.c, r: c.r, to: 1 });
      else next.push(makeStorm(c, scale, instant ? 1 : (old?.a ?? 0)));
    }
    for (const gone of byKey.values()) if (gone.a > 0.01) next.push({ ...gone, to: 0 });
    storms = next;
  }

  /** Nội suy IDW (lũy thừa 2) lên lưới thô; xa mọi điểm đo quá ~240 đơn vị thì gió lặng dần về 0. */
  function setField(points: WeatherPointNow[]) {
    const n = GX * GY;
    fu = new Float32Array(n);
    fv = new Float32Array(n);
    fg = new Float32Array(n);
    fc = new Float32Array(n);
    hasWind = points.length > 0;
    if (!hasWind) return;
    const pts = points.map((p) => {
      const [x, y] = project(p.lon, p.lat);
      const th = (p.windFromDeg * Math.PI) / 180;
      return { x, y, u: -Math.sin(th) * p.windKmh, v: Math.cos(th) * p.windKmh, g: p.gustKmh, c: p.cloudPct };
    });
    for (let j = 0; j < GY; j++)
      for (let i = 0; i < GX; i++) {
        const x = i * CELL;
        const y = j * CELL;
        let w = 0;
        let u = 0;
        let v = 0;
        let g = 0;
        let c = 0;
        let dmin = Infinity;
        for (const p of pts) {
          const d2 = (p.x - x) ** 2 + (p.y - y) ** 2 + 25;
          dmin = Math.min(dmin, d2);
          const k = 1 / d2;
          w += k;
          u += p.u * k;
          v += p.v * k;
          g += p.g * k;
          c += p.c * k;
        }
        const fall = Math.max(0, Math.min(1, 1 - (Math.sqrt(dmin) - 120) / 120));
        const at = j * GX + i;
        fu[at] = (u / w) * fall;
        fv[at] = (v / w) * fall;
        fg[at] = g / w;
        fc[at] = (c / w) * fall;
      }
  }

  /** Đọc lưới song tuyến tại (x, y) thế giới; trả vào `out` để khỏi tạo mảng mỗi hạt. */
  const out = [0, 0, 0, 0];
  function sample(x: number, y: number) {
    const gx = Math.max(0, Math.min(GX - 1.001, x / CELL));
    const gy = Math.max(0, Math.min(GY - 1.001, y / CELL));
    const i = gx | 0;
    const j = gy | 0;
    const tx = gx - i;
    const ty = gy - j;
    const a = j * GX + i;
    const b = a + 1;
    const c = a + GX;
    const d = c + 1;
    const lerp = (f: Float32Array) => (f[a]! * (1 - tx) + f[b]! * tx) * (1 - ty) + (f[c]! * (1 - tx) + f[d]! * tx) * ty;
    out[0] = lerp(fu);
    out[1] = lerp(fv);
    out[2] = lerp(fg);
    out[3] = lerp(fc);
    return out;
  }

  function spawn(p: Particle) {
    for (let k = 0; k < 4; k++) {
      p.x = rnd() * WORLD_W;
      p.y = rnd() * WORLD_H;
      const s = sample(p.x, p.y);
      if (Math.hypot(s[0]!, s[1]!) > 2) break;
    }
    p.age = 0;
    p.life = 1.6 + rnd() * 2.4;
  }

  function update(input: WeatherInput, instant = false) {
    setRain(input.rain, instant);
    setField(input.points);
    parts = hasWind
      ? Array.from({ length: partCap }, () => {
          const p = { x: 0, y: 0, age: 0, life: 1 };
          spawn(p);
          p.age = rnd() * p.life;
          return p;
        })
      : [];
    const cloudy = input.points.some((p) => p.cloudPct > 5);
    clouds = cloudy ? Array.from({ length: small ? 8 : 16 }, (_, i) => ({ x: rnd() * WORLD_W, y: rnd() * WORLD_H, s: 70 + rnd() * 80, i: i % 3 })) : [];
    // Vệt sóng: quanh từng điểm biển, bỏ chỗ rơi vào đất liền (kiểm một lần theo đường viền cả nước).
    crests = [];
    for (const w of input.waves) {
      const [cx, cy] = project(w.lon, w.lat);
      const n = Math.max(2, Math.min(8, Math.round(2 + w.heightM * 2)));
      for (let k = 0; k < n; k++) {
        const a = rnd() * Math.PI * 2;
        const r = 6 + rnd() * 26;
        const x = cx + Math.cos(a) * r;
        const y = cy + Math.sin(a) * r;
        if (!ctx!.isPointInPath(land, x, y)) crests.push({ x, y, big: w.heightM > 2.5, seed: rnd() * 10 });
      }
    }
    run();
  }

  // ---- ánh sáng rê chuột ----
  const light = { x: 0, y: 0, tx: 0, ty: 0, a: 0, to: 0, ink: GLOW_BASE as string, r: 130, world: null as Pt | null };
  let selArea: { c: Pt; r: number } | null = null;
  let selLight: { code: string; c: Pt; r: number; lvl: number } | null = null;
  const inkCache = new Map<string, string>();
  /** Màu cấp rủi ro đọc từ biến --lvl-* (đã trỏ về token), đổi sang #rrggbb cho canvas. */
  function lvlInk(lvl: number): string {
    if (!lvl) return GLOW_BASE;
    const key = `${lvl}:${isDark()}`;
    let v = inkCache.get(key);
    if (!v) {
      const probe = document.createElement('span');
      probe.style.color = `var(--lvl-${lvl})`;
      opts.root.appendChild(probe);
      const parts = (getComputedStyle(probe).color.match(/[\d.]+/g) ?? ['246', '242', '233']).slice(0, 3);
      v = `#${parts.map((n) => Number(n).toString(16).padStart(2, '0')).join('')}`;
      probe.remove();
      inkCache.set(key, v);
    }
    return v;
  }
  const hoverMq = window.matchMedia('(hover: hover)');
  const onMove = (e: PointerEvent) => {
    if (e.pointerType !== 'mouse' || !hoverMq.matches || small) return;
    const prov = (e.target as Element).closest<SVGPathElement>('.prov');
    if (!prov) {
      light.to = 0;
      return;
    }
    const b = (box ??= canvas.getBoundingClientRect());
    light.tx = e.clientX - b.left;
    light.ty = e.clientY - b.top;
    if (light.a < 0.02) {
      light.x = light.tx;
      light.y = light.ty;
    }
    light.ink = lvlInk(Number(prov.dataset.lvl || 0));
    light.world = null;
    light.r = 130;
    light.to = 1;
    run();
  };
  const onLeave = () => {
    light.to = 0;
    box = null;
  };
  /** Điện thoại: ánh sáng đứng ở tỉnh đang chọn. */
  function setSel(code: string | null, c?: Pt, r?: number, lvl = 0) {
    // Tỉnh đang chọn: khi phóng vào, thời tiết vẫn chạy quanh nhưng khoét mờ trên tỉnh để ảnh tỉnh rõ.
    selArea = code && c ? { c, r: r ?? 40 } : null;
    if (!(small || !hoverMq.matches)) return;
    selLight = code && c ? { code, c, r: r ?? 40, lvl } : null;
    light.to = selLight ? 1 : 0;
    if (selLight) {
      light.ink = lvlInk(selLight.lvl);
      light.world = selLight.c;
    }
    run();
  }

  // ---- vòng khung ----
  let raf = 0;
  let last = 0;
  let visible = true;
  let zoomed = opts.root.classList.contains('zoomed');
  let cleared = true;
  const t0 = performance.now();
  // Gom vệt gió: [màu][mức mờ] → tọa độ đoạn thẳng.
  const LV = 5;
  const segs: number[][] = Array.from({ length: 2 * LV }, () => []);

  // Cỡ canvas đo bằng ResizeObserver, không đọc bố cục trong vòng khung.
  let cw = canvas.clientWidth;
  let ch = canvas.clientHeight;
  let box: DOMRect | null = null;
  const ro = new ResizeObserver(([e]) => {
    if (!e) return;
    cw = Math.round(e.contentRect.width);
    ch = Math.round(e.contentRect.height);
    box = null;
  });
  ro.observe(canvas);
  function size() {
    const w = cw;
    const h = ch;
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    return [w, h] as const;
  }

  /**
   * Gom vùng mưa cho quầng và vòng gợn: chỉ nối các điểm mưa có vệt mưa chạm nhau (khoảng cách ≤ tổng bán kính),
   * không gom cả tỉnh, để quầng không phủ sang chỗ khô ở tỉnh rộng như Gia Lai (Pleiku mưa, Quy Nhơn khô).
   */
  function areas(): Area[] {
    const n = storms.length;
    const root = storms.map((_, i) => i);
    const find = (i: number): number => (root[i] === i ? i : (root[i] = find(root[i]!)));
    for (let i = 0; i < n; i++)
      for (let j = i + 1; j < n; j++) {
        const a = storms[i]!;
        const b = storms[j]!;
        if (Math.hypot(a.c[0] - b.c[0], a.c[1] - b.c[1]) <= a.r + b.r) root[find(i)] = find(j);
      }
    const by = new Map<number, Storm[]>();
    storms.forEach((s, i) => by.set(find(i), [...(by.get(find(i)) ?? []), s]));
    return [...by.values()].map((ss) => {
      const cx = ss.reduce((t, s) => t + s.c[0], 0) / ss.length;
      const cy = ss.reduce((t, s) => t + s.c[1], 0) / ss.length;
      const r = Math.max(...ss.map((s) => Math.hypot(s.c[0] - cx, s.c[1] - cy) + s.r));
      // Hạt giống theo điểm đầu của vùng, để vòng gợn không nhảy pha khi danh sách đổi thứ tự.
      const key = ss.map((s) => s.key).sort()[0]!;
      if (!seeds.has(key)) seeds.set(key, rnd());
      return { tier: Math.max(...ss.map((s) => s.tier)), c: [cx, cy] as Pt, r, a: Math.max(...ss.map((s) => s.a)), seed: seeds.get(key)! };
    });
  }

  const busy = () => storms.length > 0 || parts.length > 0 || clouds.length > 0 || crests.length > 0 || light.a > 0.01 || light.to > 0;

  function frame(now: number) {
    raf = requestAnimationFrame(frame);
    const dt = (now - last) / 1000;
    if (dt < 1 / FPS - 0.002) return;
    last = now;
    const v = opts.view();
    const [w, h] = size();
    if (!v) {
      if (!cleared) ctx!.clearRect(0, 0, w, h);
      cleared = true;
      return;
    }
    const g = ctx!;
    g.clearRect(0, 0, w, h);
    cleared = false;
    const t = (now - t0) / 1000;
    const step = Math.min(dt, 0.1);
    const k = v.k;
    const inView = (x: number, y: number, m: number) => x > -m && x < w + m && y > -m && y < h + m;

    // Mây: trôi theo gió (chậm hơn hạt), độ mờ theo % mây tại chỗ, tối đa ~15%.
    if (clouds.length) {
      const list = cloudsOf();
      for (const c of clouds) {
        const s = sample(c.x, c.y);
        c.x += s[0]! * 0.25 * step;
        c.y += s[1]! * 0.25 * step;
        if (c.x < -c.s) c.x += WORLD_W + 2 * c.s;
        else if (c.x > WORLD_W + c.s) c.x -= WORLD_W + 2 * c.s;
        if (c.y < -c.s) c.y += WORLD_H + 2 * c.s;
        else if (c.y > WORLD_H + c.s) c.y -= WORLD_H + 2 * c.s;
        const a = (s[3]! / 100) * 0.15;
        if (a < 0.01) continue;
        const [x, y] = v.map([c.x, c.y]);
        const sz = c.s * k;
        if (!inView(x, y, sz)) continue;
        g.globalAlpha = a;
        g.drawImage(list[c.i]!, x - sz / 2, y - sz / 2, sz, sz * 0.7);
      }
    }

    // Sóng: vệt cong mảnh nhấp nhô; cao trên 2,5 m thì dày và sáng hơn.
    if (crests.length) {
      g.strokeStyle = WAVE_INK;
      for (const big of [false, true]) {
        g.lineWidth = big ? 1.7 : 1.1;
        for (let b = 0; b < 3; b++) {
          g.globalAlpha = (big ? 0.5 : 0.3) + b * 0.15;
          g.beginPath();
          for (const c of crests) {
            if (c.big !== big) continue;
            const ph = Math.sin(t * 1.4 + c.seed);
            if (Math.min(2, Math.floor((ph + 1) * 1.5)) !== b) continue;
            const [x0, y0] = v.map([c.x, c.y]);
            const len = (big ? 9 : 6) * Math.max(0.8, Math.min(1.6, k * 1.2));
            const x = x0 + Math.sin(t * 0.7 + c.seed) * 3;
            if (!inView(x, y0, 20)) continue;
            g.moveTo(x - len, y0);
            g.quadraticCurveTo(x, y0 - len * 0.45, x + len, y0);
          }
          g.stroke();
        }
      }
    }

    // Gió: hạt trôi theo trường gió; mỗi hạt một vệt ngắn, hiện dần lúc sinh và nhạt dần lúc tắt (đuôi mờ theo vòng đời),
    // gom theo màu và mức mờ. Không thêm đoạn đuôi riêng và đầu tròn: đo ở 1440 px, hai thứ đó tốn gấp đôi công vẽ.
    if (parts.length) {
      for (const s of segs) s.length = 0;
      for (const p of parts) {
        p.age += step;
        if (p.age > p.life) spawn(p);
        const s = sample(p.x, p.y);
        const u = s[0]!;
        const vv = s[1]!;
        const kmh = Math.hypot(u, vv);
        if (kmh < 1) {
          p.age = p.life + 1;
          continue;
        }
        p.x += u * 1.1 * step;
        p.y += vv * 1.1 * step;
        const [x, y] = v.map([p.x, p.y]);
        if (!inView(x, y, 30)) continue;
        const L = Math.min(24, Math.max(5, kmh * 0.55)) * Math.max(0.7, Math.min(1.5, k));
        const dx = (u / kmh) * L;
        const dy = (vv / kmh) * L;
        const fade = Math.min(1, p.age / 0.5, (p.life - p.age) / 0.6);
        const lv = Math.max(0, Math.min(LV - 1, Math.floor(fade * LV)));
        const col = s[2]! >= GUST_WARM ? LV : 0;
        segs[col + lv]!.push(x - dx, y - dy, x, y);

      }
      g.lineCap = 'butt';
      // Gió: nét mảnh màu giấy, nhạt hơn mưa, để không lẫn với giọt mưa xanh.
      g.lineWidth = small ? 0.9 : 1;
      const dark = isDark();
      for (let c = 0; c < 2; c++) {
        g.strokeStyle = c ? WIND_GUST : dark ? WIND_DARK : WIND_LIGHT;
        for (let lv = 0; lv < LV; lv++) {
          const s = segs[c * LV + lv]!;
          if (!s.length) continue;
          g.globalAlpha = (0.08 + 0.42 * ((lv + 1) / LV)) * (dark ? 0.85 : 0.75);
          g.beginPath();
          for (let i = 0; i < s.length; i += 4) {
            g.moveTo(s[i]!, s[i + 1]!);
            g.lineTo(s[i + 2]!, s[i + 3]!);
          }
          g.stroke();
        }
      }
    }

    // Mưa: quầng ở tỉnh mưa vừa trở lên, vệt mưa rơi chéo, vòng gợn ở nơi mưa to.
    if (storms.length) {
      const fs = step / FADE_S;
      storms = storms.filter((s) => {
        s.a += Math.sign(s.to - s.a) * Math.min(fs, Math.abs(s.to - s.a));
        return s.to > 0 || s.a > 0.01;
      });
      const list = areas();
      for (const ar of list) {
        if (ar.tier < 2) continue;
        const [cx, cy] = v.map(ar.c);
        const r = ar.r * k * 1.3;
        if (!inView(cx, cy, r)) continue;
        g.globalAlpha = ar.a;
        g.drawImage(glows[ar.tier as 2 | 3], cx - r, cy - r, r * 2, r * 2);
      }
      g.lineCap = 'round';
      g.strokeStyle = RAIN_INK;
      g.lineWidth = 1.1;
      for (const s of storms) {
        const [cx, cy] = v.map(s.c);
        const r = s.r * k;
        if (r < 1.5 || !inView(cx, cy, r * 1.5)) continue;
        g.globalAlpha = s.a * (0.45 + 0.15 * s.tier);
        g.beginPath();
        const len = 6 + 3 * s.tier;
        for (const d of s.drops) {
          const yy = ((d.y + t * 0.6 * d.v) % 1) * 2 - 1;
          if (d.x * d.x + yy * yy > 1) continue;
          const px = cx + d.x * r;
          const py = cy + yy * r;
          g.moveTo(px, py);
          g.lineTo(px - len * d.l * 0.22, py + len * d.l);
        }
        g.stroke();
      }
      g.lineWidth = 1.6;
      g.strokeStyle = HALO_INK;
      for (const ar of list) {
        if (ar.tier < 3) continue;
        const [cx, cy] = v.map(ar.c);
        const q = (t / 2.8 + ar.seed) % 1;
        g.globalAlpha = ar.a * (1 - q) * 0.75;
        g.beginPath();
        g.arc(cx, cy, ar.r * k * (0.25 + q * 0.85), 0, Math.PI * 2);
        g.stroke();
      }
    }

    // Đang phóng vào tỉnh: khoét mềm thời tiết trên tỉnh đang chọn, ảnh tỉnh không bị vệt gió mưa che.
    if (v.dim && selArea) {
      const [x, y] = v.map(selArea.c);
      const R = selArea.r * k * 1.15;
      const cut = g.createRadialGradient(x, y, R * 0.35, x, y, R);
      cut.addColorStop(0, MASK);
      cut.addColorStop(1, tint(MASK, 0));
      g.globalAlpha = 0.92;
      g.globalCompositeOperation = 'destination-out';
      g.fillStyle = cut;
      g.fillRect(x - R, y - R, 2 * R, 2 * R);
      g.globalCompositeOperation = 'source-over';
    }

    // Ánh sáng: đi theo con trỏ có làm mượt; khoét mờ các lớp thời tiết rồi phủ quầng màu cấp độ.
    light.a += Math.sign(light.to - light.a) * Math.min(step * 4, Math.abs(light.to - light.a));
    if (light.a > 0.01) {
      if (light.world) {
        const [x, y] = v.map(light.world);
        light.tx = x;
        light.ty = y;
        light.r = Math.max(70, Math.min(150, (selLight?.r ?? 40) * k * 1.4));
      }
      const e = Math.min(1, step * 9);
      light.x += (light.tx - light.x) * e;
      light.y += (light.ty - light.y) * e;
      const R = light.r;
      const cut = g.createRadialGradient(light.x, light.y, 0, light.x, light.y, R);
      cut.addColorStop(0, tint(MASK, 0.85 * light.a));
      cut.addColorStop(0.5, tint(MASK, 0.55 * light.a));
      cut.addColorStop(1, tint(MASK, 0));
      g.globalAlpha = 1;
      g.globalCompositeOperation = 'destination-out';
      g.fillStyle = cut;
      g.fillRect(light.x - R, light.y - R, 2 * R, 2 * R);
      g.globalCompositeOperation = 'source-over';
      const glow = g.createRadialGradient(light.x, light.y, 0, light.x, light.y, R);
      glow.addColorStop(0, tint(light.ink, 0.3 * light.a));
      glow.addColorStop(1, tint(light.ink, 0));
      g.fillStyle = glow;
      g.fillRect(light.x - R, light.y - R, 2 * R, 2 * R);
    }
    g.globalAlpha = 1;
    if (!busy()) stop();
  }

  function stop() {
    cancelAnimationFrame(raf);
    raf = 0;
    canvas.classList.remove('on');
    ctx!.clearRect(0, 0, canvas.width, canvas.height);
    cleared = true;
  }
  function run() {
    const on = visible && !document.hidden && busy();
    if (on) {
      canvas.classList.add('on');
      if (!raf) raf = requestAnimationFrame(frame);
    } else if (raf) stop();
  }
  const io = new IntersectionObserver(([e]) => {
    visible = !!e?.isIntersecting;
    run();
  });
  io.observe(canvas);
  // Phóng vào tỉnh: map-controller.ts bật cờ `zoomed` trên gốc trang; dừng hẳn vòng khung cho tới khi thu về.
  const mo = new MutationObserver(() => {
    const z = opts.root.classList.contains('zoomed');
    if (z === zoomed) return;
    zoomed = z;
    run();
  });
  mo.observe(opts.root, { attributes: true, attributeFilter: ['class'] });
  document.addEventListener('visibilitychange', run);
  opts.svg.addEventListener('pointermove', onMove, { passive: true });
  opts.svg.addEventListener('pointerleave', onLeave);

  return {
    update,
    setSel,
    destroy() {
      stop();
      io.disconnect();
      ro.disconnect();
      mo.disconnect();
      document.removeEventListener('visibilitychange', run);
      opts.svg.removeEventListener('pointermove', onMove);
      opts.svg.removeEventListener('pointerleave', onLeave);
    },
  };
}

export type WeatherFx = ReturnType<typeof createWeatherFx>;

const DIRS = 8;
/** Hướng gió thổi từ (độ) sang chỉ số 8 phương: 0 Bắc, 1 Đông Bắc, … 7 Tây Bắc. */
export const dir8 = (deg: number) => Math.round((((deg % 360) + 360) % 360) / (360 / DIRS)) % DIRS;

/** Thời tiết một tỉnh: mưa ở điểm mưa nhiều nhất (dưới ngưỡng vẽ thì 0, khớp bản đồ); gió (cộng véc-tơ), giật, nhiệt độ lấy trung bình. Không có điểm thì null. */
export function provinceNow(points: WeatherPointNow[], code: string) {
  const ps = points.filter((p) => p.code === code);
  if (!ps.length) return null;
  let u = 0;
  let v = 0;
  for (const p of ps) {
    const th = (p.windFromDeg * Math.PI) / 180;
    u += Math.sin(th) * p.windKmh;
    v += Math.cos(th) * p.windKmh;
  }
  const temps = ps.flatMap((p) => (p.tempC == null ? [] : [p.tempC]));
  const avg = (f: (p: WeatherPointNow) => number) => ps.reduce((s, p) => s + f(p), 0) / ps.length;
  return {
    rainMmh: ((m) => (rateTier(m) ? m : 0))(Math.max(...ps.map((p) => p.rainMmh))),
    windKmh: avg((p) => p.windKmh),
    fromDeg: ((Math.atan2(u, v) * 180) / Math.PI + 360) % 360,
    gustKmh: avg((p) => p.gustKmh),
    tempC: temps.length ? temps.reduce((s, x) => s + x, 0) / temps.length : null,
  };
}
