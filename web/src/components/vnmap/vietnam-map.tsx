'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import { SimulatedLabel } from '@/components/atlas/simulated';
import { t } from './dict';
import { createMapController, type MapCallbacks, type MapController, type MapData } from './map-controller';
import { photoOf, shotsOf } from './photos';
import { BoundaryCredit, WeatherCredit } from './credits';
import { createWeatherFx, dir8, provinceNow, rateTier, type RainCell, type WeatherInput } from './weather-fx';
import { formatDegree, project } from './projection';
import { levelName, pad2, unitName, zoneOrder } from './regions-view';
import { parseWeather, type RegionSummary, type WeatherNowResponse } from './types';
import './vietnam-map.css';

/** Mã tỉnh có bàn trực thật (Đắk Lắk sau sáp nhập). */
export const DESK_PROVINCE = '66';

type WxFrame = Omit<WeatherNowResponse, 'fetchedAt' | 'source'> & { at: string };
let s1Frames: Promise<WxFrame[]> | null = null;
/** Số thời tiết lưu sẵn của kịch bản S1 (scripts/build-weather-s1.mjs), nạp khi cần. */
const loadS1 = () => (s1Frames ??= import('./data/weather-s1.json').then((m) => (m.default as { frames: WxFrame[] }).frames));
/** Khung lưu sẵn gần một thời điểm nhất; không có thời điểm thì lấy khung cuối. */
function nearest(frames: WxFrame[], at: string | null): WxFrame {
  if (!at) return frames[frames.length - 1]!;
  const tt = Date.parse(at);
  return frames.reduce((a, b) => (Math.abs(Date.parse(b.at) - tt) < Math.abs(Date.parse(a.at) - tt) ? b : a));
}
const fromFrame = (f: WxFrame): WeatherNowResponse => ({ fetchedAt: f.at, points: f.points, waves: f.waves, rivers: f.rivers, source: 'cached' });

/**
 * Bản đồ toàn quốc: 34 tỉnh nét mực tô theo cấp độ rủi ro lũ, danh sách "Nơi cần nhất lúc này" kèm thước,
 * chọn tỉnh thì zoom vào và mở ngăn tỉnh. Chuyển động của bản đồ nằm ở `map-controller.ts`.
 */

// Nhãn quần đảo có `ring`: đặt ngay trên vòng nét đứt của quần đảo đó (map-controller.ts), để không đè chấm đảo
// ở mọi cỡ màn hình; `lon`, `lat` chỉ dùng khi chưa có vòng. "Biển Đông" nằm giữa hai vòng, trên nhãn Trường Sa.
const SEAS: { lon: number; lat: number; text: keyof typeof t.sea; cls: string; kind: string; dy?: number; ring?: string; enLon?: number }[] = [
  { lon: 111.95, lat: 17.25, text: 'hoangSa', cls: 'isl-label', kind: 'far', dy: -14, ring: '20333' },
  { lon: 111.95, lat: 17.25, text: 'hoangSaOf', cls: 'isl-label', kind: 'far', ring: '20333' },
  { lon: 113.7, lat: 11.85, text: 'truongSa', cls: 'isl-label', kind: 'far', dy: -14, ring: '22736' },
  { lon: 113.7, lat: 11.85, text: 'truongSaOf', cls: 'isl-label', kind: 'far', ring: '22736' },
  { lon: 113.6, lat: 14.75, text: 'eastSea', cls: 'sea-label', kind: 'far' },
  { lon: 108.3, lat: 19.6, text: 'tonkin', cls: 'sea-label sea-sm', kind: 'far-sm', enLon: 109.3 },
  { lon: 104.3, lat: 8.35, text: 'thailand', cls: 'sea-label sea-sm', kind: 'far-sm', enLon: 101.5 },
];

/** Lưới kinh vĩ 2° trên biển, theo tọa độ thế giới. */
const GRATICULE = (() => {
  const seg = (a: [number, number], b: [number, number]) => `M${a[0].toFixed(1)} ${a[1].toFixed(1)}L${b[0].toFixed(1)} ${b[1].toFixed(1)}`;
  let d = '';
  for (let lon = 102; lon <= 116; lon += 2) d += seg(project(lon, 5.5), project(lon, 23.5));
  for (let lat = 6; lat <= 22; lat += 2) d += seg(project(101, lat), project(118, lat));
  return d;
})();

const PLUS = (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
    <path d="M5 12h14M12 5v14" />
  </svg>
);
const CHEVRON_L = <path d="m15 18-6-6 6-6" />;
const CHEVRON_R = <path d="m9 18 6-6-6-6" />;

const noSubscribe = () => () => {};
const swatch = (lv: number) => ({ background: `var(--lvl-${lv})`, color: `var(--on-lvl-${lv})` });

export function VietnamMap({
  geo: initialGeo,
  regions,
  needMost,
  footLine,
  weather,
  children,
}: {
  geo: MapData;
  regions: RegionSummary[];
  needMost: string[];
  /** Một dòng tình hình ở góc dưới phải. */
  footLine: string;
  /**
   * Nguồn thời tiết: `replay` dùng số lưu sẵn của kịch bản S1, khung gần đồng hồ kịch bản nhất (`at`); `live` lấy
   * Open-Meteo qua /weather-now, mất mạng thì quay về số lưu sẵn. `null` là tắt lớp thời tiết.
   */
  weather: { mode: 'replay'; at: string | null } | { mode: 'live' } | null;
  /** Nhãn, tiêu đề và đoạn mô tả của cột trái. */
  children: ReactNode;
}) {
  // Đường tỉnh không đổi; làm mới phần server (đổi ngôn ngữ, đổi ngày) trả object mới, giữ bản đầu để bản đồ không dựng lại và mất zoom.
  const [geo] = useState(initialGeo);
  const router = useRouter();
  const byCode = useMemo(() => new Map(regions.map((r) => [r.code, r])), [regions]);
  const shapes = useMemo(() => new Map(geo.provinces.map((p) => [p.code, p])), [geo]);
  const { top, all } = useMemo(() => zoneOrder(regions, needMost), [regions, needMost]);
  const ring = top.length ? top : all;

  // Tỉnh người dùng tự chọn thì giữ qua mọi ngày phát lại; chưa chọn thì ghim theo tỉnh đứng đầu "Nơi cần nhất",
  // danh sách trống thì không ghim tỉnh nào.
  const [picked, setPicked] = useState<string | null>(null);
  const sel = picked ?? top[0] ?? null;
  const [open, setOpen] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [ghost, setGhost] = useState<{ code: string; key: number } | null>(null);

  const rootRef = useRef<HTMLDivElement>(null);
  const introRef = useRef<HTMLElement>(null);
  const panelRef = useRef<HTMLElement>(null);
  const panelBodyRef = useRef<HTMLDivElement>(null);
  const ghostRef = useRef<HTMLDivElement>(null);
  const wrapRef = useRef<HTMLElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const camRef = useRef<SVGGElement>(null);
  const fitRef = useRef<SVGGElement>(null);
  const ovlRef = useRef<SVGGElement>(null);
  const selImgRef = useRef<SVGImageElement>(null);
  const selNextRef = useRef<SVGImageElement>(null);
  const clipRef = useRef<SVGPathElement>(null);
  const selLayerRef = useRef<SVGGElement>(null);
  const selFadeRef = useRef<SVGRectElement>(null);
  const hovLayerRef = useRef<SVGGElement>(null);
  const hovImgRef = useRef<SVGImageElement>(null);
  const hovNextRef = useRef<SVGImageElement>(null);
  const hovFadeRef = useRef<SVGRectElement>(null);
  const hovClipRef = useRef<SVGPathElement>(null);
  const fxRef = useRef<HTMLCanvasElement>(null);
  const pinRef = useRef<HTMLButtonElement>(null);
  const pinTagRef = useRef<HTMLSpanElement>(null);
  const recenterRef = useRef<HTMLButtonElement>(null);
  const resetRef = useRef<HTMLButtonElement>(null);
  const chipsRef = useRef<HTMLUListElement>(null);
  const zonesRef = useRef<HTMLElement>(null);
  const swipe = useRef<{ x: number; y: number; inList: boolean; listTop: boolean } | null>(null);
  const scaleBarRef = useRef<HTMLElement>(null);
  const scaleLabelRef = useRef<HTMLElement>(null);
  const listRef = useRef<HTMLOListElement>(null);
  const rulerRef = useRef<HTMLDivElement>(null);
  const markRef = useRef<HTMLSpanElement>(null);
  const ctl = useRef<MapController | null>(null);
  const cb = useRef<MapCallbacks>({ onProvince: () => {}, onBackground: () => {} });
  // Đang hydrate nghĩa là mở thẳng trang; dựng mới ở trình duyệt nghĩa là đi từ trang khác tới (map-controller.ts, `arrival`).
  const hydrating = useSyncExternalStore(noSubscribe, () => false, () => true);
  const [arrival] = useState<'load' | 'nav'>(hydrating ? 'load' : 'nav');
  const prev = useRef({ sel, open });

  /** Chọn tỉnh. Ngăn kênh đang mở thì bản cũ thành lớp phủ mờ dần (luật chống nhấp nháy, DESIGN.md mục 10). */
  const choose = useCallback(
    (code: string, openPanel = false) => {
      if (!byCode.has(code)) return;
      if (open && sel && code !== sel) setGhost({ code: sel, key: Date.now() });
      setPicked(code);
      if (openPanel) setOpen(true);
    },
    [byCode, open, sel],
  );
  const step = useCallback(
    (d: number) => {
      const i = sel ? ring.indexOf(sel) : -1;
      choose(ring[(i < 0 ? 0 : i + d + ring.length) % ring.length]!);
    },
    [ring, sel, choose],
  );
  const close = useCallback((restoreFocus: boolean) => {
    setOpen(false);
    setGhost(null);
    if (restoreFocus) requestAnimationFrame(() => listRef.current?.querySelector<HTMLButtonElement>('button[aria-current="true"]')?.focus());
  }, []);

  // Bấm tỉnh trên bản đồ: chưa mở ngăn kênh thì mở; đã mở thì đổi tỉnh. Bấm ra biển khi đang zoom thì đóng.
  useLayoutEffect(() => {
    cb.current = { onProvince: (code) => choose(code, true), onBackground: () => close(false) };
  }, [choose, close]);

  useLayoutEffect(() => {
    const els = {
      root: rootRef.current!,
      intro: introRef.current!,
      panel: panelRef.current!,
      wrap: wrapRef.current!,
      svg: svgRef.current!,
      cam: camRef.current!,
      fit: fitRef.current!,
      ovl: ovlRef.current!,
      selImg: selImgRef.current!,
      selNext: selNextRef.current!,
      clip: clipRef.current!,
      selLayer: selLayerRef.current!,
      selFade: selFadeRef.current!,
      hovLayer: hovLayerRef.current!,
      hovImg: hovImgRef.current!,
      hovNext: hovNextRef.current!,
      hovFade: hovFadeRef.current!,
      hovClip: hovClipRef.current!,
      fx: fxRef.current!,
      pin: pinRef.current!,
      pinTag: pinTagRef.current!,
      recenter: recenterRef.current!,
      reset: resetRef.current!,
      scaleBar: scaleBarRef.current!,
      scaleLabel: scaleLabelRef.current!,
    };
    const c = createMapController(els, geo, cb, prev.current.sel, arrival);
    ctl.current = c;
    return () => {
      c.destroy();
      ctl.current = null;
    };
  }, [geo, arrival]);

  // Lớp thời tiết. Số liệu (cho ngăn tỉnh và chú thích) vẫn lấy khi giảm chuyển động; lớp vẽ thì không chạy.
  const wxRef = useRef<HTMLCanvasElement>(null);
  const wxFx = useRef<ReturnType<typeof createWeatherFx> | null>(null);
  const [wx, setWx] = useState<WeatherNowResponse | null>(null);
  const mode = weather?.mode ?? null;
  const replayAt = weather?.mode === 'replay' ? weather.at : null;
  const sizes = useMemo(
    () =>
      new Map(
        geo.provinces.map((p) => {
          const [x0 = 0, y0 = 0, x1 = 0, y1 = 0] = p.bbox;
          return [p.code, { c: [(x0 + x1) / 2, (y0 + y1) / 2] as [number, number], s: Math.max(x1 - x0, y1 - y0) }];
        }),
      ),
    [geo],
  );
  const show = useCallback(
    (body: WeatherNowResponse, instant = false) => {
      setWx(body);
      const input: WeatherInput = {
        ...body,
        rain: body.points.flatMap((pt): RainCell[] => {
          const tier = rateTier(pt.rainMmh);
          const z = pt.code ? sizes.get(pt.code) : undefined;
          return tier ? [{ key: `${pt.lat},${pt.lon}`, code: pt.code ?? `sea:${pt.lat},${pt.lon}`, tier, c: project(pt.lon, pt.lat), r: z ? Math.min(24, Math.max(14, z.s * 0.18)) : 20 }] : [];
        }),
      };
      wxFx.current?.update(input, instant);
    },
    [sizes],
  );
  // Dựng lớp vẽ một lần theo chế độ; chế độ thật thì làm mới 10 phút, lỗi hay rỗng thì dùng số lưu sẵn.
  useEffect(() => {
    if (!mode) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const fx =
      !reduced && wxRef.current && rootRef.current && svgRef.current
        ? createWeatherFx(wxRef.current, { root: rootRef.current, svg: svgRef.current, outline: geo.outline, view: () => ctl.current?.weatherView() ?? null })
        : null;
    wxFx.current = fx;
    let stop = false;
    let timer = 0;
    if (mode === 'live') {
      const load = async () => {
        let body: WeatherNowResponse | null = null;
        try {
          const res = await fetch('/weather-now', { cache: 'no-store' });
          if (res.ok) body = parseWeather(await res.json());
        } catch {
          /* lượt sau thử lại */
        }
        if (stop) return;
        if (body && body.points.length) show({ ...body, source: 'live' });
        else show(fromFrame(nearest(await loadS1(), null)), true);
      };
      void load();
      timer = window.setInterval(() => void load(), 10 * 60_000);
    }
    return () => {
      stop = true;
      window.clearInterval(timer);
      fx?.destroy();
      wxFx.current = null;
    };
  }, [mode, geo, show]);
  // Phát lại: đổi khung khi đồng hồ kịch bản sang mốc 3 giờ khác.
  const frameAt = useRef<string | null>(null);
  useEffect(() => {
    if (mode !== 'replay') return;
    let stop = false;
    void loadS1().then((frames) => {
      const f = nearest(frames, replayAt);
      if (stop || frameAt.current === f.at) return;
      const first = frameAt.current == null;
      frameAt.current = f.at;
      show(fromFrame(f), first);
    });
    return () => {
      stop = true;
    };
  }, [mode, replayAt, show]);

  // Nạp trước nhẹ ảnh của tỉnh cần nhất khi trình duyệt rảnh (chỉ một ảnh; không nạp cả bộ).
  const first = top[0];
  useEffect(() => {
    const p = first ? photoOf(first) : undefined;
    if (!p) return;
    const idle = window.requestIdleCallback ?? ((f: () => void) => window.setTimeout(f, 1500));
    const id = idle(() => {
      const im = new Image();
      im.src = p.href;
    });
    return () => (window.cancelIdleCallback ?? window.clearTimeout)(id);
  }, [first]);

  // Đổi ngày xem làm đổi số cấp và nhãn: gom lại lớp chữ.
  useEffect(() => {
    ctl.current?.refresh();
  }, [regions]);

  // Cờ trên gốc trang ghi thẳng vào classList (className của React cố định), vì map-controller cũng bật tắt cờ ở đây.
  useLayoutEffect(() => {
    rootRef.current?.classList.toggle('panel-open', open);
  }, [open]);

  // Camera theo tỉnh đang chọn và ngăn kênh.
  useEffect(() => {
    const c = ctl.current;
    const p = prev.current;
    prev.current = { sel, open };
    if (!c) return;
    if (open && !p.open && sel) {
      c.select(sel, 'none');
      c.zoomTo(sel);
    } else if (!open && p.open) {
      c.select(sel, sel === p.sel ? 'none' : 'instant');
      c.zoomOut();
    } else if (sel !== p.sel) c.select(sel, 'glide');
  }, [sel, open]);

  // Vạch chỉ trên thước trượt tới tỉnh đang chọn.
  useLayoutEffect(() => {
    const ruler = rulerRef.current;
    const mark = markRef.current;
    const btn = listRef.current?.querySelector<HTMLButtonElement>('button[aria-current="true"]');
    if (!ruler || !mark) return;
    if (btn && ruler.offsetHeight && btn.offsetParent) {
      const rb = ruler.getBoundingClientRect();
      const bb = btn.getBoundingClientRect();
      mark.style.transform = `translateY(${(bb.top + bb.height / 2 - rb.top - 1).toFixed(1)}px)`;
      mark.style.opacity = '1';
    } else mark.style.opacity = '0';
  }, [sel, expanded, open]);

  // Đổi tỉnh khi ngăn kênh đang mở: bản mới đậm ngay bên dưới, bản cũ (nền giấy đặc) mờ dần 200ms; tên tỉnh lật vào.
  useLayoutEffect(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const body = panelBodyRef.current;
    if (!body || !open || reduced) return;
    const g = ghostRef.current;
    if (g) {
      g.style.top = `${body.offsetTop}px`;
      g.style.height = `${body.offsetHeight}px`;
      g.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, easing: 'cubic-bezier(0.4, 0, 0.2, 1)', fill: 'forwards' }).onfinish = () => setGhost(null);
      body.animate([{ transform: 'translateY(6px)' }, { transform: 'none' }], { duration: 260, easing: 'cubic-bezier(0.23, 1, 0.32, 1)' });
    }
    body.scrollTop = 0;
    const t = body.querySelector<HTMLElement>('.panel-title');
    t?.animate(
      [
        { opacity: 0, filter: 'blur(2px)', transform: 'perspective(600px) translateY(0.6em) rotateX(-80deg)' },
        { opacity: 1, filter: 'blur(0)', transform: 'none' },
      ],
      { duration: 560, delay: 60, easing: 'cubic-bezier(0.22, 0.8, 0.25, 1)', fill: 'backwards' },
    );
    // Không phụ thuộc ghost: ghost đặt cùng lượt với đổi tỉnh; setGhost(null) lúc mờ xong mà chạy lại thì tên tỉnh lật lần hai.
  }, [sel, open]);

  // Esc đóng ngăn kênh; ← → chuyển giữa các tỉnh cần nhất khi ngăn đang mở.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        if (open) close(true);
      } else if (open && (e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !/INPUT|TEXTAREA/.test((document.activeElement as HTMLElement | null)?.tagName ?? '')) {
        e.preventDefault();
        step(e.key === 'ArrowRight' ? 1 : -1);
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [open, close, step]);

  const onListKey = (e: React.KeyboardEvent<HTMLOListElement>) => {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    const bs = Array.from(e.currentTarget.querySelectorAll<HTMLButtonElement>('button')).filter((b) => b.offsetParent);
    const i = bs.indexOf(document.activeElement as HTMLButtonElement);
    if (i < 0) return;
    e.preventDefault();
    const n = bs[(i + (e.key === 'ArrowDown' ? 1 : bs.length - 1)) % bs.length]!;
    n.focus();
    choose(n.dataset.code!);
  };

  // Hàng chip (điện thoại): mép phải hoặc trái mờ dần khi còn vuốt được (DESIGN.md mục 7).
  const edgeChips = useCallback(() => {
    const el = chipsRef.current;
    if (!el) return;
    el.classList.toggle('more-l', el.scrollLeft > 4);
    el.classList.toggle('more-r', el.scrollLeft + el.clientWidth < el.scrollWidth - 4);
  }, []);
  useEffect(() => {
    edgeChips();
    window.addEventListener('resize', edgeChips);
    return () => window.removeEventListener('resize', edgeChips);
  }, [edgeChips, top]);
  // Chip đang chọn luôn nằm trong tầm nhìn của hàng chip.
  useEffect(() => {
    const el = chipsRef.current;
    const b = el?.querySelector<HTMLElement>('[aria-current="true"]');
    if (!el || !b || !el.offsetParent) return;
    const l = b.offsetLeft - el.offsetLeft;
    if (l < el.scrollLeft || l + b.offsetWidth > el.scrollLeft + el.clientWidth) el.scrollTo({ left: l - 16, behavior: 'smooth' });
  }, [sel]);

  /**
   * Vuốt ngăn tỉnh (điện thoại): lên thì mở, xuống thì thu. Không tranh với cuộn bên trong: ngăn mở tự cuộn, nên ngoài
   * tay nắm và đầu ngăn thì chỉ thu khi đang ở đầu. Dùng sự kiện chạm (không chặn cuộn), chỉ đọc hướng lúc nhấc tay.
   */
  const onSwipeStart = (e: React.TouchEvent) => {
    const z = zonesRef.current;
    const inList = !!z?.classList.contains('expanded') && !(e.target as Element).closest('.zones-head');
    swipe.current = { x: e.touches[0]!.clientX, y: e.touches[0]!.clientY, inList, listTop: !z || z.scrollTop <= 0 };
  };
  const swipeDir = (e: React.TouchEvent): 'up' | 'down' | null => {
    const s0 = swipe.current;
    swipe.current = null;
    const p = e.changedTouches[0];
    if (!s0 || !p || e.touches.length) return null;
    const dx = p.clientX - s0.x;
    const dy = p.clientY - s0.y;
    if (Math.abs(dy) < 36 || Math.abs(dy) < 1.5 * Math.abs(dx)) return null;
    return dy < 0 ? 'up' : 'down';
  };
  const onZonesSwipeEnd = (e: React.TouchEvent) => {
    const s0 = swipe.current;
    const dir = swipeDir(e);
    if (dir === 'up' && !expanded && !s0?.inList) setExpanded(true);
    else if (dir === 'down' && expanded && (!s0?.inList || (s0.listTop && (zonesRef.current?.scrollTop ?? 0) <= 0))) setExpanded(false);
  };
  const onPanelSwipeEnd = (e: React.TouchEvent) => {
    if (swipeDir(e) === 'down') close(false);
  };

  const onPin = () => {
    if (!sel) return;
    if (ctl.current?.isZoomed() && sel === DESK_PROVINCE) router.push('/');
    else choose(sel, true);
  };

  const onMost = () => {
    if (top[0]) choose(top[0], true);
    else {
      setExpanded(true);
      requestAnimationFrame(() => listRef.current?.querySelector<HTMLButtonElement>('button')?.focus());
    }
  };

  const selRegion = sel ? byCode.get(sel) : undefined;
  const selShape = sel ? shapes.get(sel) : undefined;
  const lv = selRegion?.severity ?? 0;
  const ti = sel ? top.indexOf(sel) : -1;
  // Điện thoại: ánh sáng của lớp thời tiết đứng ở tỉnh đang chọn (máy tính: theo con trỏ, weather-fx.ts).
  useEffect(() => {
    if (!sel || !selShape) return wxFx.current?.setSel(null);
    const [x0 = 0, y0 = 0, x1 = 0, y1 = 0] = selShape.bbox;
    wxFx.current?.setSel(sel, [(x0 + x1) / 2, (y0 + y1) / 2], Math.max(x1 - x0, y1 - y0) / 2, lv);
  }, [sel, selShape, lv, wx]);
  /** Dòng "Lúc này: …" của ngăn tỉnh, từ trung bình các điểm đo của tỉnh; không có số thì không hiện. */
  const nowLine = (code: string) => {
    const n = wx ? provinceNow(wx.points, code) : null;
    return n ? t.wxNow(n.rainMmh, t.dirs[dir8(n.fromDeg)]!, n.windKmh, n.gustKmh, n.tempC) : null;
  };
  /** Giờ của số thời tiết, giờ Việt Nam; số lưu sẵn thì kèm ngày. */
  const wxCached = wx?.source === 'cached';
  const wxTime = wx?.fetchedAt
    ? new Date(wx.fetchedAt).toLocaleString('vi-VN', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
        timeZone: 'Asia/Ho_Chi_Minh',
        ...(wxCached ? { day: '2-digit', month: '2-digit' } : {}),
      })
    : null;
  /** Sông của tỉnh đang vượt mức thường ngày (chỉ số GloFAS, không phải cấp báo động chính thức). */
  const riversOf = (code: string) => {
    const shape = shapes.get(code);
    if (!wx || !shape) return [];
    const [x0 = 0, y0 = 0, x1 = 0, y1 = 0] = shape.bbox;
    return wx.rivers.filter((r) => {
      const [x, y] = project(r.lon, r.lat);
      return x >= x0 && x <= x1 && y >= y0 && y <= y1;
    });
  };
  const ghostRegion = ghost ? byCode.get(ghost.code) : undefined;

  return (
    <div ref={rootRef} className={arrival === 'nav' ? 'home-page filled' : 'home-page'}>
      <section ref={introRef} className="intro" aria-labelledby="hero-title">
        {children}
        <div className="actions">
          <button type="button" className="btn btn-primary" onClick={onMost}>
            Xem nơi cần nhất
          </button>
        </div>
      </section>

      <figure ref={wrapRef} className="map-wrap">
        <svg ref={svgRef} className="map" role="img" aria-label={t.map}>
          <defs>
            {/* Hoa văn "chấm hạt địa hình" cho tỉnh chưa có ảnh địa hình. */}
            <pattern id="kairos-stipple" width="10" height="10" patternUnits="userSpaceOnUse">
              <circle cx="2" cy="2.5" r="0.85" className="stipple-dot" fillOpacity="0.45" />
              <circle cx="7" cy="5.5" r="0.7" className="stipple-dot" fillOpacity="0.36" />
              <circle cx="4.5" cy="8.5" r="0.75" className="stipple-dot" fillOpacity="0.4" />
            </pattern>
            <clipPath id="clip-sel">
              <path ref={clipRef} d="" />
            </clipPath>
            <clipPath id="clip-hov">
              <path ref={hovClipRef} d="" />
            </clipPath>
            {/* Màu cấp độ loang từ đáy hình tỉnh lên trên ảnh (DESIGN.md mục 10): 1/4 khi phóng, 1/3 khi rê chuột. Màu do map-controller.ts đặt. */}
            <linearGradient id="fade-sel" x1="0" y1="1" x2="0" y2="0">
              <stop offset="0" />
              <stop offset="0.25" />
            </linearGradient>
            <pattern id="pattern-no-data" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <path d="M0 0V7" className="no-data-stroke" />
            </pattern>
            <linearGradient id="fade-hov" x1="0" y1="1" x2="0" y2="0">
              <stop offset="0" />
              <stop offset="0.33" />
            </linearGradient>
          </defs>
          <g ref={camRef} className="cam">
            <g ref={fitRef}>
              <path className="grat" d={GRATICULE} />
              <g className="provs">
                {geo.provinces.map((p) => {
                  const r = byCode.get(p.code);
                  const s = r?.severity ?? 0;
                  return (
                    <path
                      key={p.code}
                      className={`prov${p.code === sel ? ' is-sel' : ''}${s ? '' : ' pattern-no-data'}`}
                      d={p.d}
                      data-code={p.code}
                      data-lvl={s || undefined}
                      style={s ? ({ '--f': `var(--lvl-${s})` } as React.CSSProperties) : undefined}
                    />
                  );
                })}
              </g>
              {/* Ảnh tỉnh đang phóng (hoặc địa hình dự phòng). Cắt ở nhóm ngoài để ảnh trôi chậm mà đường cắt đứng yên. */}
              <g ref={selLayerRef} className="sel-layer" clipPath="url(#clip-sel)">
                <image ref={selImgRef} className="sel-img" preserveAspectRatio="none" />
                <image ref={selNextRef} className="sel-next is-photo" preserveAspectRatio="xMidYMid slice" opacity="0" />
                <rect ref={selFadeRef} className="sel-fade" fill="url(#fade-sel)" />
              </g>
              {/* Ảnh tỉnh đang rê chuột khi nhìn cả nước (máy tính). */}
              <g ref={hovLayerRef} className="hov-layer" clipPath="url(#clip-hov)" aria-hidden="true">
                <image ref={hovImgRef} className="hov-img is-photo" preserveAspectRatio="xMidYMid slice" />
                <image ref={hovNextRef} className="hov-img is-photo" preserveAspectRatio="xMidYMid slice" opacity="0" />
                <rect ref={hovFadeRef} className="hov-fade" fill="url(#fade-hov)" />
              </g>
              <path className="land-outline" d={geo.outline} />
              <path className="sel-halo" d={selShape?.d ?? ''} />
              <path className="sel-overlay" d={selShape?.d ?? ''} />
            </g>
          </g>
          {/* Lớp thời tiết nằm giữa màu tỉnh và lớp chữ (tên tỉnh, số cấp), nên không đè chữ. */}
          {weather && (
            <foreignObject className="wx-fo" x="0" y="0" width="100%" height="100%" aria-hidden="true">
              <canvas ref={wxRef} className="weather-fx" />
            </foreignObject>
          )}
          <g ref={ovlRef} className="ovl">
            {geo.archipelagos.map((a) => (
              <g key={a.code} data-isl={a.code}>
                {a.ring && <ellipse className="isl-ring" />}
                {a.dots.map((d, i) => (
                  <circle key={i} r={1.8} className="island" data-wx={d[0]} data-wy={d[1]} />
                ))}
              </g>
            ))}
            {SEAS.map((s) => {
              // Tên vịnh tiếng Anh dài hơn: lùi ra biển để không đè bờ.
              const w = project(s.lon, s.lat);
              return (
                <text key={s.text} className={s.cls} textAnchor="middle" data-kind={s.kind} data-wx={w[0].toFixed(1)} data-wy={w[1].toFixed(1)} data-dy={s.dy ?? 0} data-ring={s.ring}>
                  {t.sea[s.text]}
                </text>
              );
            })}
            {geo.provinces.map((p) => (
              <text key={p.code} className="nb-label" textAnchor="middle" data-kind="near" data-code={p.code} data-wx={p.center[0]} data-wy={p.center[1]} data-dy={byCode.get(p.code)?.severity ? 22 : 4}>
                {p.name}
              </text>
            ))}
            {geo.provinces.map((p) => {
              const s = byCode.get(p.code)?.severity ?? 0;
              return s ? (
                <g key={p.code} className="badge" data-kind="badge" data-code={p.code} data-wx={p.center[0]} data-wy={p.center[1]}>
                  <circle r={9} />
                  <text textAnchor="middle" dy="0.35em">
                    {s}
                  </text>
                </g>
              ) : null;
            })}
          </g>
        </svg>

        <canvas ref={fxRef} className="photo-fx" aria-hidden="true" />
        <button ref={pinRef} type="button" className="pin" onClick={onPin} aria-label={open ? t.pinOpen(selRegion?.name ?? '') : t.pinSee(selRegion?.name ?? '')}>
          <span className="pin-dot" aria-hidden="true" />
          <span className="pin-lead" aria-hidden="true" />
          <span ref={pinTagRef} className="pin-tag">
            {lv > 0 && <i style={swatch(lv)}>{lv}</i>}
            <span>
              {selRegion?.name}
              <span className="k">{t.pinCount(selRegion?.incidents ?? null)}</span>
            </span>
            {PLUS}
          </span>
          <span className="pin-ring" aria-hidden="true">
            {PLUS}
            <svg className="pin-text" viewBox="0 0 104 104">
              <defs>
                <path id="ring-path" d="M52 52 m-40 0 a40 40 0 1 1 80 0 a40 40 0 1 1 -80 0" />
              </defs>
              <text>
                <textPath href="#ring-path" textLength="246" lengthAdjust="spacing">
                  {t.pinRing}
                </textPath>
              </text>
            </svg>
          </span>
        </button>
        <button ref={recenterRef} type="button" className="recenter" hidden>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <circle cx="12" cy="12" r="3" />
            <path d="M12 2v3M12 19v3M2 12h3M19 12h3" />
            <circle cx="12" cy="12" r="7" />
          </svg>
          <span>{t.recenter(selRegion?.name ?? '')}</span>
        </button>
        <button ref={resetRef} type="button" className="recenter reset-view" hidden>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />
          </svg>
          <span>{t.wholeCountry}</span>
        </button>
      </figure>
      {/* Chú thích: góc dưới trái màn hình trên máy tính, giữ cả lúc phóng vào tỉnh; điện thoại chỉ còn hàng thời tiết. */}
      <div className="map-key">
        {wxTime && (
          <div className="wx-key">
            <span className="k-wind">
              <svg viewBox="0 0 16 10" aria-hidden="true">
                <path d="M1 3h9M4 7h11" />
              </svg>
              {t.wxKey.wind}
            </span>
            <span className="k-rain">
              <svg viewBox="0 0 16 10" aria-hidden="true">
                <path d="M6 1 4 9M11 1 9 9" />
              </svg>
              {t.wxKey.rain}
            </span>
            <span className="k-glow">
              <svg viewBox="0 0 16 10" aria-hidden="true">
                <circle cx="8" cy="5" r="5" />
              </svg>
              {t.wxKey.heavy}
            </span>
            <span className="k-gust">
              <svg viewBox="0 0 16 10" aria-hidden="true">
                <path d="M1 3h9M4 7h11" />
              </svg>
              {t.wxKey.gust}
            </span>
            <span>
              <svg viewBox="0 0 16 10" aria-hidden="true">
                <path d="M1 7q3.5-5 7 0t7 0" />
              </svg>
              {t.wxKey.wave}
            </span>
            <span className="wx-time">
              {t.wxUpdated(wxTime, wxCached)}
              <span className={wxCached ? 'src-tag' : 'src-tag live'}>{wxCached ? 'cached' : 'live'}</span>
            </span>
            <WeatherCredit />
          </div>
        )}
        <div className="legend">
          <svg className="compass" viewBox="0 0 32 32" aria-label={t.compass}>
            <circle cx="16" cy="18" r="10" fill="none" stroke="currentColor" strokeWidth="1" />
            <path d="M16 9 19 18 16 16.5 13 18Z" fill="currentColor" />
            <path d="M16 27 19 18 16 19.5 13 18Z" fill="none" stroke="currentColor" strokeWidth="0.8" />
            <text x="16" y="6.5" textAnchor="middle" fontSize="7" fontWeight="600" fill="currentColor">
              {t.north}
            </text>
          </svg>
          <span>{t.legend}</span>
          <ol aria-label={t.scale}>
            {/* Gạch chéo như tỉnh trên bản đồ. Không có "cấp 0": vắng dữ liệu không phải là an toàn. */}
            <li className="lvl-0">
              <b aria-hidden="true" />
              {levelName(0)}
            </li>
            {[1, 2, 3, 4, 5].map((n) => (
              <li key={n} style={swatch(n)} aria-label={levelName(n)}>
                {n}
              </li>
            ))}
          </ol>
          <span className="scalebar" aria-hidden="true">
            <i ref={scaleBarRef} />
            <b ref={scaleLabelRef}>100 km</b>
          </span>
          <span className="sat-credit">{t.relief}</span>
        </div>
        <BoundaryCredit />
      </div>

      <aside ref={zonesRef} className={expanded ? 'zones expanded' : 'zones'} aria-labelledby="zones-label" onTouchStart={onSwipeStart} onTouchEnd={onZonesSwipeEnd}>
        <div className="zones-head">
          <p className="zones-label" id="zones-label">
            {t.needMost}
          </p>
          <button type="button" className="zones-more" aria-expanded={expanded} aria-controls="zone-list" onClick={() => setExpanded((x) => !x)}>
            {expanded ? (
              t.collapse
            ) : (
              <>
                {/* Máy tính: "Xem cả 34 tỉnh". Điện thoại: nút viên "Chọn tên tỉnh" có biểu tượng danh sách (B25, DESIGN.md mục 7). */}
                <span className="more-wide">{t.showAll(all.length)}</span>
                <span className="more-phone">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                    <path d="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01" />
                  </svg>
                  {t.pickByName}
                </span>
              </>
            )}
          </button>
        </div>
        {/* Điện thoại, ngăn thu gọn: hàng chip vuốt ngang. Không tỉnh nào cần thì một dòng báo trống. */}
        <ul className="zone-chips" ref={chipsRef} onScroll={edgeChips} aria-label={t.needMost}>
          {top.length === 0 && (
            <li className="chips-empty">
              <span>{t.calmList}</span>
            </li>
          )}
          {top.map((code) => {
            const r = byCode.get(code)!;
            return (
              <li key={code}>
                <button type="button" className="chip" aria-current={code === sel} onClick={() => choose(code, true)}>
                  <i className="zdot" style={r.severity ? swatch(r.severity) : undefined} aria-hidden="true">
                    {t.mark(r.severity)}
                  </i>
                  {r.name}
                  <span className="sr-only">, {t.level(r.severity).toLowerCase()}</span>
                </button>
              </li>
            );
          })}
        </ul>
        {top.length === 0 && !expanded && <p className="zones-empty">{t.calmList}</p>}
        <div className="zone-body">
          <ol className="zone-list" id="zone-list" ref={listRef} onKeyDown={onListKey}>
            {all.map((code) => {
              const r = byCode.get(code)!;
              return (
                <li key={code} className={top.includes(code) ? undefined : 'extra'}>
                  <button
                    type="button"
                    data-code={code}
                    aria-current={code === sel}
                    onClick={() => choose(code, true)}
                    onMouseEnter={() => ctl.current?.hover(code)}
                    onMouseLeave={() => ctl.current?.hover(null)}
                    onFocus={() => ctl.current?.hover(code)}
                    onBlur={() => ctl.current?.hover(null)}
                  >
                    <i className="zdot" style={r.severity ? swatch(r.severity) : undefined} aria-hidden="true">
                      {t.mark(r.severity)}
                    </i>
                    <span className="zname">{r.name}</span>
                    <span className="lvl">{t.row(r.severity, r.incidents)}</span>
                  </button>
                </li>
              );
            })}
          </ol>
          <div ref={rulerRef} className="ruler" aria-hidden="true">
            <span ref={markRef} className="ruler-mark" />
          </div>
        </div>
        <div className="zones-spacer" />
        {selRegion && selShape && (
          <p className="coords">
            {t.center(unitName(selRegion.name))}
            <br />
            {formatDegree(selShape.lonLat[1]!, t.north)}, {formatDegree(selShape.lonLat[0]!, t.east)}
          </p>
        )}
        <p className="zones-foot">{footLine}</p>
      </aside>

      <aside ref={panelRef} className="panel" aria-labelledby="panel-title" aria-hidden={!open} inert={!open}>
        <div className="panel-head" onTouchStart={onSwipeStart} onTouchEnd={onPanelSwipeEnd}>
          <button type="button" className="text-btn" onClick={() => close(true)}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              {CHEVRON_L}
            </svg>
            {t.list}
          </button>
          <span className="pnav">
            <button type="button" className="icon-btn icon-sm" onClick={() => step(-1)} aria-label={t.prev}>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                {CHEVRON_L}
              </svg>
            </button>
            <span className="pcount" aria-live="polite">
              {ti < 0 ? '' : `${pad2(ti + 1)} / ${pad2(top.length)}`}
            </span>
            <button type="button" className="icon-btn icon-sm" onClick={() => step(1)} aria-label={t.next}>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                {CHEVRON_R}
              </svg>
            </button>
          </span>
          <button type="button" className="icon-btn" onClick={() => close(true)} aria-label={t.close}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              <path d="M18 6 6 18M6 6l12 12" />
            </svg>
          </button>
        </div>
        <div ref={panelBodyRef} className="panel-body">
          {selRegion && <ProvinceBody region={selRegion} now={nowLine(selRegion.code)} rivers={riversOf(selRegion.code)} titleId="panel-title" />}
        </div>
        {ghost && ghostRegion && (
          <div key={ghost.key} ref={ghostRef} className="panel-body panel-ghost" aria-hidden="true">
            <ProvinceBody region={ghostRegion} now={nowLine(ghostRegion.code)} rivers={riversOf(ghostRegion.code)} />
          </div>
        )}
        <div className="panel-foot">
          {selRegion?.code === DESK_PROVINCE ? (
            <Link className="btn btn-primary" href="/">
              Mở bàn trực {selRegion.name}
            </Link>
          ) : selRegion ? (
            <p className="panel-sim">
              Chưa có bàn trực cho tỉnh này. <SimulatedLabel />
            </p>
          ) : null}
        </div>
      </aside>
    </div>
  );
}

/** Nội dung ngăn tỉnh: tên, cấp rủi ro, một dòng tình hình, số nơi cần cứu (Đắk Lắk), mưa, sông dâng, nguồn ảnh. */
function ProvinceBody({
  region,
  now,
  rivers,
  titleId,
}: {
  region: RegionSummary;
  now: string | null;
  rivers: WeatherNowResponse['rivers'];
  titleId?: string;
}) {
  const lv = region.severity;
  const chip = lv ? { background: `var(--lvl-${lv})`, color: `var(--on-lvl-${lv})` } : { border: '1px solid var(--rule)' };
  const photos = shotsOf(region.code);
  const hasWeather = region.rain72mm != null || now != null || rivers.length > 0;
  return (
    <>
      <h2 id={titleId} className="panel-title">
        {region.name}
      </h2>
      <span className="lvl-chip">
        <i style={chip}>{t.mark(lv)}</i>
        {lv ? `${t.level(lv)}, ${levelName(lv)}` : t.noLevel}
      </span>
      {region.note && <p className="panel-note">{region.note}</p>}
      <dl className="panel-stats">
        {region.incidents != null && (
          <div>
            <dt>nơi cần cứu</dt>
            <dd>{region.incidents}</dd>
          </div>
        )}
        {region.rain72mm != null && (
          <div>
            <dt>mưa 72 giờ</dt>
            <dd>
              {Math.round(region.rain72mm)}
              <small> mm</small>
            </dd>
          </div>
        )}
        {rivers.length > 0 && (
          <div>
            <dt>sông vượt mức</dt>
            <dd>{rivers.length}</dd>
          </div>
        )}
      </dl>
      {now ? <p className="panel-now">{now}</p> : null}
      {rivers.length > 0 && (
        <ul className="panel-rivers">
          {rivers.map((r) => (
            <li key={r.id}>
              <span className={`rv rv-${r.level}`} aria-hidden="true" />
              {r.name}: gấp {r.ratio.toFixed(1).replace('.', ',')} lần thường ngày
            </li>
          ))}
        </ul>
      )}
      {hasWeather && (
        <p className="panel-credit">
          Mưa, gió, sông: <WeatherCredit />
        </p>
      )}
      {photos.length > 0 && (
        <p className="panel-credit">
          Ảnh:{' '}
          {/* Mọi ảnh luân phiên, không chỉ ảnh đầu: ảnh nào hiện lên cũng phải có tên tác giả và nói rõ đã sửa gì. */}
          {photos.map((photo, i) => (
            <span key={photo.href}>
              {i > 0 && '; '}
              {photo.scene}, {photo.author},{' '}
              <a href={photo.page} target="_blank" rel="noreferrer">
                {photo.license}
              </a>
            </span>
          ))}
          . Đã {[...new Set(photos.map((photo) => photo.edit))].join('; ')}.
        </p>
      )}
    </>
  );
}
