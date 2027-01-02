/**
 * Nhà cao tầng: tầng đế, các tầng ô cửa, tum và máy trên mái. Chân nhà và chiều cao đúng dữ liệu; kiểu mặt tiền là minh họa.
 * Xa thì một khối vỏ, mặt tiền vẽ bằng shader; trong vài trăm mét thì từng ô cửa thay bằng mẫu dựng trong Blender, trùng nhịp, trùng màu.
 * Khối vỏ ở xa do lớp nhà cả nước vẽ (`farTowers`), trong vùng nhìn gần do `createTowers` vẽ để có bóng đổ.
 */
import { BufferAttribute, BufferGeometry, DoubleSide, DynamicDrawUsage, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial, type IUniform, type Scene, type Vector3 } from "three";
import { SHADOW_PASS_FRAG } from "@/components/province3d/detail-shaders";
import { applyKit, parseModels } from "@/components/province3d/kit";
import { primer } from "./primer";
import { BAY_FRAG, BAY_M, BAY_VERT, TOWER_FAR_FRAG, TOWER_FAR_VERT, TOWER_NEAR_FRAG, TOWER_NEAR_VERT } from "./towers-glsl";
import { TOWER_FOOT_M, TOWER_M } from "./towers-size";

const STYLE = { flats: 0, hotel: 1, glass: 2, strip: 3 } as const;
/** Mẫu trong nha-cao.bin. */
const BAY = { balcony: 0, window: 1, hotel: 2, glass: 3, strip: 4, base: 5, roofFlats: 6, roofOffice: 7 } as const;
const BAYS = 6;
const STOREY_M = [3.3, 3.5, 3.8, 3.7] as const;
const MAX_TOWERS = 2400;
/** Trong tầm này thì dựng từng ô cửa; hết chỗ thì tầm tự thu lại. */
const DETAIL_M = 420;
const MAX_BAYS = 15000;
const MAX_ROOFS = 200;

export const isTower = (length: number, width: number, height: number) => height >= TOWER_M && Math.min(length, width) >= TOWER_FOOT_M;

export type TowerShape = { style: number; storey: number; base: number; crown: number; floors: number; beat: [every: number, shift: number] };

/** Kiểu và cách chia tầng. `id`: số hiệu 0–255 cố định của căn nhà. Đế + các tầng + tum cộng lại đúng bằng chiều cao trong dữ liệu. */
export function towerShape(length: number, width: number, height: number, id: number): TowerShape {
  const roll = ((id * 83 + 29) % 251) / 251;
  const slim = length / width;
  const [glass, hotel, strip] = height < 24 ? [0.04, 0.36, 0.66] : slim > 2.2 ? [0.06, 0.18, 0.28] : height > 80 ? [0.3, 0.46, 0.56] : [0.17, 0.4, 0.56];
  const style = roll < glass ? STYLE.glass : roll < hotel ? STYLE.hotel : roll < strip ? STYLE.strip : STYLE.flats;
  const crown = height >= 30 ? 4.2 : 3;
  const base = height >= 45 ? 8 : 4.6;
  const floors = Math.max(Math.round((height - crown - base) / STOREY_M[style]), 1);
  return { style, storey: (height - crown - base) / floors, base, crown, floors, beat: [2 + (id % 3), (id >> 2) % 4] };
}
const packed = (s: TowerShape): [number, number, number, number] => [s.style + 8 * (s.beat[0] * 4 + s.beat[1]), s.storey, s.base, s.crown];

export const baysOf = (span: number, style: number) => Math.max(Math.floor(span / BAY_M[style] + 0.5), 1);
/** Trùng `windowBay` trong shader. */
const windowBay = (i: number, n: number, [every, shift]: [number, number], side: number) => side % 2 === 1 || (Math.min(i, n - 1 - i) + shift) % every === 0;

function shell() {
  const hold: number[] = [];
  const position: number[] = [];
  const normal: number[] = [];
  const part: number[] = [];
  const side: number[] = [];
  type P = [hx: number, hy: number, hz: number, x: number, y: number, z: number];
  const quad = (k: number, s: number, n: [number, number, number], a: P, b: P, c: P, d: P) => {
    for (const p of [a, b, c, a, c, d]) {
      hold.push(p[0], p[1], p[2]);
      position.push(p[3], p[4], p[5]);
      normal.push(...n);
      part.push(k);
      side.push(s);
    }
  };
  const h = 0.5;
  const corner = [[-h, -h], [h, -h], [h, h], [-h, h]] as const;
  const out: [number, number, number][] = [[0, -1, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0]];
  const box = (k: number, x0: [number, number], x1: [number, number], y0: [number, number], y1: [number, number], z0: [number, number], z1: [number, number], under = false) => {
    const at = (i: number, z: [number, number]): P => {
      const [x, y] = [i === 1 || i === 2 ? x1 : x0, i > 1 ? y1 : y0];
      return [x[0], y[0], z[0], x[1], y[1], z[1]];
    };
    for (let i = 0; i < 4; i++) quad(k, i, out[i], at(i, z0), at((i + 1) % 4, z0), at((i + 1) % 4, z1), at(i, z1));
    quad(k, 0, [0, 0, 1], at(0, z1), at(1, z1), at(2, z1), at(3, z1));
    if (under) quad(k, 0, [0, 0, -1], at(0, z0), at(3, z0), at(2, z0), at(1, z0));
  };
  const [rim, wide] = [1.1, 0.25];
  for (let i = 0; i < 4; i++) {
    const [a, b] = [corner[i], corner[(i + 1) % 4]];
    const [nx, ny] = out[i];
    quad(0, i, out[i], [...a, 0, 0, 0, -1.2], [...b, 0, 0, 0, -1.2], [...b, 1, 0, 0, rim], [...a, 1, 0, 0, rim]);
    const inner = (c: readonly [number, number], z: number): P => [c[0], c[1], 1, -c[0] * 2 * wide, -c[1] * 2 * wide, z];
    quad(2, i, [-nx, -ny, 0], inner(b, 0), inner(a, 0), inner(a, rim), inner(b, rim));
    quad(2, i, [0, 0, 1], [...a, 1, 0, 0, rim], [...b, 1, 0, 0, rim], inner(b, rim), inner(a, rim));
  }
  quad(1, 0, [0, 0, 1], [-h, -h, 1, 0, 0, 0], [h, -h, 1, 0, 0, 0], [h, h, 1, 0, 0, 0], [-h, h, 1, 0, 0, 0]);
  box(3, [-0.22, 0], [0.22, 0], [-0.2, 0], [0.2, 0], [1, 0], [2, 0]);
  for (const [x, y] of [[-0.36, 0.3], [0.36, 0.3], [-0.36, -0.3], [0.36, -0.3]]) box(4, [x, -0.8], [x, 0.8], [y, -0.7], [y, 0.7], [1, 0], [1, 1.2]);
  box(5, [0, -2.6], [0, 2.6], [-h, -2.4], [-h, 0], [0, 3.3], [0, 3.6], true);
  return {
    aHold: new BufferAttribute(new Float32Array(hold), 3),
    position: new BufferAttribute(new Float32Array(position), 3),
    normal: new BufferAttribute(new Float32Array(normal), 3),
    aPart: new BufferAttribute(new Float32Array(part), 1),
    aSide: new BufferAttribute(new Float32Array(side), 1),
  };
}
const SHELL = shell();
const shellGeometry = () => {
  const g = new InstancedBufferGeometry();
  for (const [k, a] of Object.entries(SHELL)) g.setAttribute(k, a);
  g.instanceCount = 0;
  return g;
};

export const farTowerMaterial = (uniforms: Record<string, IUniform>) => new ShaderMaterial({ vertexShader: TOWER_FAR_VERT, fragmentShader: TOWER_FAR_FRAG, uniforms, side: DoubleSide });

/** Các tòa cao của một ô z14, lấy từ bộ đệm nhà của ô đó. `paint` chép lại màu mái sau khi đọc ảnh vệ tinh. */
export function farTowers(pos: Float32Array, size: Float32Array, tint: Uint8Array): { geometry: InstancedBufferGeometry; paint: () => void } | null {
  const pick: number[] = [];
  for (let i = 0; i * 4 < size.length; i++) if (isTower(size[i * 4], size[i * 4 + 1], size[i * 4 + 2])) pick.push(i);
  if (!pick.length) return null;
  const geometry = shellGeometry();
  const take = <T extends Float32Array | Uint8Array>(from: T, n: number, to: T) => {
    pick.forEach((i, j) => to.set(from.subarray(i * n, i * n + n), j * n));
    return to;
  };
  const tone = new InstancedBufferAttribute(take(tint, 4, new Uint8Array(pick.length * 4)), 4, true);
  geometry.setAttribute("aPos", new InstancedBufferAttribute(take(pos, 3, new Float32Array(pick.length * 3)), 3));
  geometry.setAttribute("aSize", new InstancedBufferAttribute(take(size, 4, new Float32Array(pick.length * 4)), 4));
  geometry.setAttribute("aTint", tone);
  geometry.setAttribute("aTower", new InstancedBufferAttribute(new Float32Array(pick.flatMap((i) => packed(towerShape(size[i * 4], size[i * 4 + 1], size[i * 4 + 2], tint[i * 4 + 3])))), 4));
  geometry.instanceCount = pick.length;
  return {
    geometry,
    paint() {
      take(tint, 4, tone.array as Uint8Array);
      tone.needsUpdate = true;
    },
  };
}

type Tower = { d: number; x: number; y: number; z: number; l: number; w: number; h: number; angle: number; id: number; shape: TowerShape };

export function createTowers(o: { shared: Record<string, IUniform>; castU: Record<string, IUniform>; scene: Scene; castScene: Scene; load: (name: string) => Promise<ArrayBuffer>; repaint: () => void }) {
  const reach = { value: 0 };
  const uniforms = { ...o.shared, uDetail: reach };
  const cast = { ...o.castU, uDetail: reach };
  const pair = (vertexShader: string, fragmentShader: string) =>
    [new ShaderMaterial({ vertexShader, fragmentShader, uniforms, side: DoubleSide }), new ShaderMaterial({ vertexShader, fragmentShader: SHADOW_PASS_FRAG, uniforms: cast, side: DoubleSide, defines: { SHADOW_PASS: 1 } })] as const;
  const [shellMat, shellCast] = pair(TOWER_NEAR_VERT, TOWER_NEAR_FRAG);
  const [bayMat, bayCast] = pair(BAY_VERT, BAY_FRAG);
  const set = (g: InstancedBufferGeometry, mats: readonly [ShaderMaterial, ShaderMaterial], max: number, sizes: Record<string, number>) => {
    const a = Object.fromEntries(
      Object.entries(sizes).map(([k, n]) => {
        const at = new InstancedBufferAttribute(new Float32Array(max * n), n);
        at.setUsage(DynamicDrawUsage);
        g.setAttribute(k, at);
        return [k, at];
      }),
    );
    const meshes = mats.map((m, i) => {
      const mesh = new Mesh<BufferGeometry, ShaderMaterial>(g, m);
      mesh.frustumCulled = false;
      mesh.visible = false;
      (i ? o.castScene : o.scene).add(mesh);
      return mesh;
    });
    return {
      a,
      g,
      max,
      n: 0,
      commit() {
        g.instanceCount = this.n;
        for (const m of meshes) m.visible = this.n > 0;
        if (!this.n) return;
        for (const at of Object.values(a)) {
          at.clearUpdateRanges();
          at.addUpdateRange(0, this.n * at.itemSize);
          at.needsUpdate = true;
        }
      },
    };
  };
  const shells = set(shellGeometry(), [shellMat, shellCast], MAX_TOWERS, { aPos: 3, aSize: 4, aTint: 4, aTower: 4, aOpen: 1 });
  const bays = Array.from({ length: BAYS + 2 }, (_, i) => set(primer(new InstancedBufferGeometry(), false), [bayMat, bayCast], i < BAYS ? MAX_BAYS : MAX_ROOFS, { aPos: 3, aSize: 4, aBay: 4, aCell: 4 }));
  let modelled = false;
  o.load("nha-cao")
    .then((buf) => {
      parseModels(buf).forEach((t, i) => applyKit(bays[i].g, t));
      modelled = true;
      o.repaint();
    })
    .catch((e: unknown) => {
      if (!(e instanceof DOMException && e.name === "AbortError")) console.warn("Không nạp được mẫu nhà cao tầng, dùng mặt tiền vẽ sẵn:", e);
    });

  let list: Tower[] = [];
  let used = 0;
  const stamp = (kind: number, t: Tower, bay: [number, number, number], cell: [number, number, number, number]) => {
    const s = bays[kind];
    if (s.n >= s.max) return;
    const j = s.n++;
    s.a.aPos.setXYZ(j, t.x, t.y, t.z);
    s.a.aSize.setXYZW(j, t.l, t.w, t.h, t.angle);
    s.a.aBay.setXYZW(j, ...bay, t.shape.style * 256 + t.id);
    s.a.aCell.setXYZW(j, ...cell);
  };
  /** Các mặt đang quay về phía mắt: 0 trước (-y), 1 phải (+x), 2 sau, 3 trái. */
  const facing = (t: Tower, eye: Vector3) => {
    const [dx, dy, c, s] = [eye.x - t.x, eye.y - t.y, Math.cos(t.angle), Math.sin(t.angle)];
    const [x, y] = [dx * c + dy * s, dy * c - dx * s];
    return [...(y < -t.w / 2 ? [0] : y > t.w / 2 ? [2] : []), ...(x > t.l / 2 ? [1] : x < -t.l / 2 ? [3] : [])];
  };
  const dress = (t: Tower, sides: number[]) => {
    const { style, storey, base, crown, floors, beat } = t.shape;
    for (const side of sides) {
      const span = side % 2 ? t.w : t.l;
      const n = baysOf(span, style);
      const wide = span / n;
      for (let i = 0; i < n; i++) {
        const win = style === STYLE.flats && windowBay(i, n, beat, side);
        const kind = style === STYLE.flats ? (win ? BAY.window : BAY.balcony) : style === STYLE.hotel ? BAY.hotel : style === STYLE.glass ? BAY.glass : BAY.strip;
        stamp(BAY.base, t, [side, i, -1], [wide, base, 0, 0]);
        for (let f = 0; f < floors; f++) stamp(kind, t, [side, i, f], [wide, storey, base + f * storey, win ? 1 : 0]);
      }
    }
    stamp(style === STYLE.flats ? BAY.roofFlats : BAY.roofOffice, t, [4, 0, 0], [t.l, crown, t.h - crown, 0]);
  };

  return {
    /** Một căn nhà trong bảng của lớp nhìn gần: x, y, z, dài, rộng, góc, màu mái, hạt. Trả về false nếu không phải nhà cao tầng. */
    put(at: ArrayLike<number>, height: number, dist: number): boolean {
      if (!isTower(at[3], at[4], height)) return false;
      if (list.length >= MAX_TOWERS) return true;
      const id = Math.round(at[9] * 255);
      const shape = towerShape(at[3], at[4], height, id);
      const j = list.length;
      const { a } = shells;
      a.aPos.setXYZ(j, at[0], at[1], at[2]);
      a.aSize.setXYZW(j, at[3], at[4], height, at[5]);
      a.aTint.setXYZW(j, at[6], at[7], at[8], at[9]);
      a.aTower.setXYZW(j, ...packed(shape));
      a.aOpen.setX(j, 0);
      list.push({ d: dist, x: at[0], y: at[1], z: at[2], l: at[3], w: at[4], h: height, angle: at[5], id, shape });
      return true;
    },
    /** Gọi sau khi đã đưa hết nhà vào: chọn các tòa được dựng từng ô cửa rồi nạp lên card. */
    commit() {
      const eye = o.shared.uEye.value as Vector3;
      for (const b of bays) b.n = 0;
      used = 0;
      let far = modelled ? DETAIL_M : 0;
      if (modelled) {
        const near = list.map((t, i) => ({ t, i, d: Math.hypot(eye.x - t.x, eye.y - t.y, Math.max(eye.z - t.z - t.h, 0)) })).filter((n) => n.d < DETAIL_M);
        for (const { t, i, d } of near.sort((a, b) => a.d - b.d)) {
          const sides = facing(t, eye);
          const need = sides.reduce((sum, side) => sum + baysOf(side % 2 ? t.w : t.l, t.shape.style), 0) * (t.shape.floors + 1);
          if (used + need > MAX_BAYS || bays[BAY.roofFlats].n + bays[BAY.roofOffice].n >= MAX_ROOFS) {
            far = d;
            break;
          }
          used += need;
          dress(t, sides);
          shells.a.aOpen.setX(i, sides.reduce((sum, side) => sum + 2 ** side, 16));
        }
      }
      reach.value = far;
      shells.n = list.length;
      shells.commit();
      for (const b of bays) b.commit();
      list = [];
    },
    stats: () => ({ towers: shells.n, bays: used, detail: Math.round(reach.value) }),
    dispose() {
      for (const s of [shells, ...bays]) s.g.dispose();
      for (const m of [shellMat, shellCast, bayMat, bayCast]) m.dispose();
    },
  };
}
