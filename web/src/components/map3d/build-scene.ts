import {
  BoxGeometry,
  BufferGeometry,
  Color,
  ConeGeometry,
  CylinderGeometry,
  ExtrudeGeometry,
  Group,
  InstancedMesh,
  Material,
  MeshStandardMaterial,
  Object3D,
  PlaneGeometry,
  Shape,
  SRGBColorSpace,
} from "three";
import type { ObjectType, Scene, SceneObject } from "./generate";
import { PALETTE_3D } from "./palette";

/** Ngân sách khởi điểm (sẽ đo trên máy demo): mỗi loại đối tượng một lần vẽ, tổng dưới 150 nghìn tam giác. */
export const MAX_DRAW_CALLS = 8;
export const MAX_TRIANGLES = 150_000;

/** Độ cao theo vị trí (mét, hệ cục bộ gốc tại điểm nhấn), hoặc một số cho vùng phẳng. */
export type Elevation = number | ((x: number, z: number) => number);

export type BuildOptions = {
  /** Nền đặt nhà và cây; sườn dốc thì truyền hàm lấy mẫu DEM. */
  groundY?: Elevation;
  /** Mặt đất thấy được (DSM) cho ruộng; mặc định cao hơn nền 0,2 m để không chìm hay chớp với địa hình. */
  surfaceY?: Elevation;
};

export type BuiltScene = {
  group: Group;
  meshes: InstancedMesh[];
  triangles: number;
  /** Giải phóng hình, vật liệu và thể hiện; gọi nhiều lần vẫn an toàn. */
  dispose: () => void;
};

const FIELD_LIFT_M = 0.2;
const at = (e: Elevation, x: number, z: number) => (typeof e === "number" ? e : e(x, z));
const trianglesOf = (g: BufferGeometry) => (g.index ? g.index.count : (g.attributes.position?.count ?? 0)) / 3;

/** Hình đơn vị: đáy ở y = 0, cao 1, rộng 1 × 1; ma trận thể hiện co giãn theo từng đối tượng. */
function unitBox(): BufferGeometry {
  const g = new BoxGeometry(1, 1, 1);
  g.translate(0, 0.5, 0);
  return g;
}

/** Mái hai dốc dạng lăng trụ tam giác, đáy ở y = 0. */
function unitRoof(): BufferGeometry {
  const s = new Shape();
  s.moveTo(-0.5, 0);
  s.lineTo(0.5, 0);
  s.lineTo(0, 1);
  s.closePath();
  const g = new ExtrudeGeometry(s, { depth: 1, bevelEnabled: false });
  g.translate(0, 0, -0.5);
  return g;
}

/** Thân cây và tán cây là hai lớp riêng để màu thân (nâu) không bị nhân với màu lá. */
function unitTrunk(): BufferGeometry {
  const g = new CylinderGeometry(0.06, 0.08, 0.3, 6);
  g.translate(0, 0.15, 0);
  return g;
}

function unitCrown(): BufferGeometry {
  const g = new ConeGeometry(0.5, 0.8, 7);
  g.translate(0, 0.7, 0);
  return g;
}

function unitField(): BufferGeometry {
  const g = new PlaneGeometry(1, 1);
  g.rotateX(-Math.PI / 2);
  return g;
}

type Layer = {
  key: string;
  types: ObjectType[];
  geometry: () => BufferGeometry;
  color: (o: SceneObject, i: number) => Color;
  /** `roof`: đặt trên đỉnh nhà; `flat`: dán lên mặt đất thấy được. */
  part?: "roof" | "flat";
};

/** Lệch sáng trong không gian sRGB (mắt thấy), biên độ `amount` quanh màu gốc, ổn định theo chỉ số. */
function tint(hex: string, amount: number, i: number): Color {
  const c = new Color(hex);
  const hsl = { h: 0, s: 0, l: 0 };
  c.getHSL(hsl, SRGBColorSpace);
  const jitter = (((i * 2654435761) >>> 0) % 1000) / 1000;
  return c.setHSL(hsl.h, hsl.s, Math.min(1, Math.max(0, hsl.l + jitter * amount - amount / 2)), SRGBColorSpace);
}

const LAYERS: Layer[] = [
  { key: "nha_than", types: ["nha_thap"], geometry: unitBox, color: (_o, i) => tint(PALETTE_3D.tuong_nha, 0.06, i) },
  { key: "nha_mai", types: ["nha_thap"], geometry: unitRoof, color: (_o, i) => tint(PALETTE_3D.mai_nha, 0.08, i), part: "roof" },
  { key: "cao_oc", types: ["cao_oc"], geometry: unitBox, color: (o, i) => tint(o.h > 90 ? PALETTE_3D.kinh_cao_oc : PALETTE_3D.than_cao_oc, 0.06, i) },
  { key: "than_cay", types: ["cay"], geometry: unitTrunk, color: (_o, i) => tint("#8a7461", 0.08, i) },
  { key: "tan_cay", types: ["cay"], geometry: unitCrown, color: (_o, i) => tint(PALETTE_3D.rung, 0.16, i) },
  { key: "ruong", types: ["thua_ruong"], geometry: unitField, part: "flat", color: (_o, i) => new Color(i % 3 === 0 ? PALETTE_3D.dat_ruong : PALETTE_3D.lua) },
];

/**
 * Dựng cảnh thành các `InstancedMesh` (một lần vẽ cho mỗi loại). Không dùng WebGL ở đây nên chạy và kiểm thử được
 * trong Node; lớp bản đồ chỉ việc thêm `group` vào cảnh three.js.
 */
export function buildScene(scene: Scene, { groundY = 0, surfaceY }: BuildOptions = {}): BuiltScene {
  const group = new Group();
  const meshes: InstancedMesh[] = [];
  const geometries = new Set<BufferGeometry>();
  const materials = new Set<Material>();
  const placer = new Object3D();
  let triangles = 0;

  for (const layer of LAYERS) {
    const objects = scene.objects.filter((o) => layer.types.includes(o.type));
    if (objects.length === 0) continue;
    const geometry = layer.geometry();
    const material = new MeshStandardMaterial({ roughness: 0.95, metalness: 0 });
    const mesh = new InstancedMesh(geometry, material, objects.length);
    mesh.name = layer.key;
    objects.forEach((o, i) => {
      const roof = layer.part === "roof";
      const flat = layer.part === "flat";
      const base = flat ? at(surfaceY ?? groundY, o.x, o.z) + FIELD_LIFT_M : at(groundY, o.x, o.z);
      placer.position.set(o.x, base + (roof ? o.h : 0), o.z);
      placer.rotation.set(0, o.rotY, 0);
      placer.scale.set(o.w, roof ? Math.min(o.w, o.d) * 0.35 : o.h, o.d);
      placer.updateMatrix();
      mesh.setMatrixAt(i, placer.matrix);
      mesh.setColorAt(i, layer.color(o, i));
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    mesh.computeBoundingSphere();
    mesh.matrixAutoUpdate = false;
    mesh.updateMatrix();
    group.add(mesh);
    meshes.push(mesh);
    geometries.add(geometry);
    materials.add(material);
    triangles += trianglesOf(geometry) * objects.length;
  }

  let disposed = false;
  const dispose = () => {
    if (disposed) return;
    disposed = true;
    for (const m of meshes) m.dispose();
    for (const g of geometries) g.dispose();
    for (const m of materials) m.dispose();
    group.clear();
  };
  return { group, meshes, triangles, dispose };
}
