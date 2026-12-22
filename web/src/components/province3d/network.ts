/**
 * Tìm đường trên mạng đường thật (net.json), chạy ngay trong trình duyệt: tới đúng một căn nhà theo ngày đang xem, và tới
 * chỗ khô gần nhất. Đoạn ngập bị phạt theo độ sâu nên tuyến chỉ lội khi không còn cách nào khác.
 */
export type NetFile = { nodes: [number, number][]; edges: number[][] };
export type Net = {
  x: Float32Array;
  y: Float32Array;
  edges: NetEdge[];
  /** Với mỗi nút: danh sách số thứ tự đoạn. */
  at: number[][];
  /** 1 với nút thuộc mạng liền mạch lớn nhất; đoạn cụt rời rạc thì 0. */
  main: Uint8Array;
  /** Nút bị cắt ở mép ô dữ liệu: cầu qua đó còn nối tiếp ở ô bên, không hạ xuống. */
  open?: Set<number>;
};
export type NetEdge = { a: number; b: number; rank: number; bridge: boolean; depth: [number, number, number]; /** Mực dư (m) ở điểm thấp nhất của đoạn, từng ngày; âm là còn cao hơn mặt nước. */ spare: [number, number, number]; pts: [number, number][]; m: number };
export type Path = { pts: [number, number][]; km: number; floodedKm: number; maxDepth: number };

/** Sâu từ mức này thì tính là ngập với xe cứu hộ (m). */
export const WET_M = 0.5;

export function parseNet(f: NetFile): Net {
  const n = f.nodes.length;
  const net: Net = { x: new Float32Array(n), y: new Float32Array(n), edges: [], at: Array.from({ length: n }, () => []), main: new Uint8Array(n) };
  f.nodes.forEach(([x, y], i) => {
    net.x[i] = x / 10;
    net.y[i] = y / 10;
  });
  for (const [a, b, rank, bridge, d0, d1, d2, ...mid] of f.edges) {
    const pts: [number, number][] = [[net.x[a], net.y[a]]];
    for (let i = 0; i + 1 < mid.length; i += 2) pts.push([mid[i] / 10, mid[i + 1] / 10]);
    pts.push([net.x[b], net.y[b]]);
    let m = 0;
    for (let i = 1; i < pts.length; i++) m += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    net.at[a].push(net.edges.length);
    if (b !== a) net.at[b].push(net.edges.length);
    net.edges.push({ a, b, rank, bridge: bridge === 1, depth: [d0 / 100, d1 / 100, d2 / 100], spare: [-50, -50, -50], pts, m });
  }
  const seen = new Uint8Array(n);
  let best: number[] = [];
  for (let i = 0; i < n; i++) {
    if (seen[i]) continue;
    const group = [i];
    seen[i] = 1;
    for (let k = 0; k < group.length; k++)
      for (const ei of net.at[group[k]]) {
        const e = net.edges[ei];
        for (const o of [e.a, e.b])
          if (!seen[o]) {
            seen[o] = 1;
            group.push(o);
          }
      }
    if (group.length > best.length) best = group;
  }
  for (const i of best) net.main[i] = 1;
  return net;
}

/** Đo mực dư dọc từng đoạn, cứ khoảng 20 m một điểm, để biết đường đang khô có ngập khi nước lên thêm không. */
export function fillSpare(net: Net, spareAt: (day: number, x: number, y: number) => number) {
  for (const e of net.edges) {
    if (e.bridge) continue;
    for (let i = 1; i < e.pts.length; i++) {
      const [a, b] = [e.pts[i - 1], e.pts[i]];
      const n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 20));
      for (let k = 0; k <= n; k++)
        for (const d of [0, 1, 2] as const) e.spare[d] = Math.max(e.spare[d], spareAt(d, a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n));
    }
  }
}

/** Độ sâu một đoạn khi nước lên thêm `rise` mét; cầu luôn coi là khô. */
export const edgeDepth = (e: NetEdge, day: number, rise = 0) => {
  if (e.bridge) return 0;
  if (rise <= 0) return e.depth[day];
  return e.depth[day] > 0.02 ? e.depth[day] + rise : Math.max(Math.min(e.spare[day], 0) + rise, 0);
};
const cost = (e: NetEdge, day: number, rise: number) => {
  const d = edgeDepth(e, day, rise);
  return e.m * (1 + e.rank * 0.06) * (d < 0.15 ? 1 : d < WET_M ? 2 : d < 1 ? 12 : 30);
};

export function nearestNode(net: Net, x: number, y: number, ok: (i: number) => boolean = () => true): number {
  let best = -1;
  let bd = Infinity;
  for (let i = 0; i < net.x.length; i++) {
    const d = (net.x[i] - x) ** 2 + (net.y[i] - y) ** 2;
    if (d < bd && ok(i)) {
      bd = d;
      best = i;
    }
  }
  return best;
}

/** Dijkstra từ `from` tới nút đầu tiên thỏa `goal`. Trả null khi không tới được. */
export function findPath(net: Net, from: number, goal: (node: number) => boolean, day: number, rise = 0): Path | null {
  const dist = new Float64Array(net.x.length).fill(Infinity);
  const via = new Int32Array(net.x.length).fill(-1);
  const heap: [number, number][] = [[0, from]];
  dist[from] = 0;
  const pop = () => {
    const top = heap[0];
    const last = heap.pop()!;
    if (heap.length) {
      let i = 0;
      for (;;) {
        let c = i * 2 + 1;
        if (c >= heap.length) break;
        if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++;
        if (heap[c][0] >= last[0]) break;
        heap[i] = heap[c];
        i = c;
      }
      heap[i] = last;
    }
    return top;
  };
  const push = (v: [number, number]) => {
    let i = heap.push(v) - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (heap[p][0] <= v[0]) break;
      heap[i] = heap[p];
      i = p;
    }
    heap[i] = v;
  };
  let end = -1;
  while (heap.length) {
    const [d, i] = pop();
    if (d > dist[i]) continue;
    if (goal(i)) {
      end = i;
      break;
    }
    for (const k of net.at[i]) {
      const e = net.edges[k];
      const j = e.a === i ? e.b : e.a;
      const nd = d + cost(e, day, rise);
      if (nd < dist[j]) {
        dist[j] = nd;
        via[j] = k;
        push([nd, j]);
      }
    }
  }
  if (end < 0) return null;
  const parts: [number, number][][] = [];
  let m = 0;
  let wet = 0;
  let maxDepth = 0;
  for (let i = end; i !== from; ) {
    const e = net.edges[via[i]];
    const d = edgeDepth(e, day, rise);
    m += e.m;
    if (d >= WET_M) wet += e.m;
    maxDepth = Math.max(maxDepth, d);
    parts.push(e.b === i ? e.pts : [...e.pts].reverse());
    i = e.b === i ? e.a : e.b;
  }
  const pts: [number, number][] = [[net.x[from], net.y[from]]];
  for (const p of parts.reverse()) pts.push(...p.slice(1));
  return { pts, km: m / 1000, floodedKm: wet / 1000, maxDepth };
}

/** Đường từ `from` tới nhà ở `to`: đi tới ngả đường gần nhà nhất. */
export function routeTo(net: Net, from: [number, number], to: [number, number], day: number, rise = 0): Path | null {
  const ok = (i: number) => net.main[i] === 1;
  const a = nearestNode(net, from[0], from[1], ok);
  const b = nearestNode(net, to[0], to[1], ok);
  const p = a < 0 || b < 0 ? null : findPath(net, a, (i) => i === b, day, rise);
  return p && { ...p, pts: [...p.pts, to] };
}

/** Đường tới chỗ khô gần nhất. `spareAt`: mực dư (m) tại một điểm, âm là còn cao hơn mặt nước. */
export function routeToDry(net: Net, from: [number, number], spareAt: (x: number, y: number) => number, day: number, rise = 0): Path | null {
  const a = nearestNode(net, from[0], from[1], (i) => net.main[i] === 1);
  if (a < 0) return null;
  const dry = (i: number) => spareAt(net.x[i], net.y[i]) + rise < -0.4 && net.at[i].every((k) => !net.edges[k].bridge && edgeDepth(net.edges[k], day, rise) < 0.05);
  const p = findPath(net, a, dry, day, rise);
  return p && { ...p, pts: [from, ...p.pts] };
}
