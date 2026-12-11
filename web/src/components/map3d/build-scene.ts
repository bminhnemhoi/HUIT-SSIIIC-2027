import {
  BoxGeometry,
  BufferGeometry,
  Color,
  ConeGeometry,
  CylinderGeometry,
  ExtrudeGeometry,
  Float32BufferAttribute,
  Group,
  InstancedMesh,
  Material,
  MeshStandardMaterial,
  Object3D,
  PlaneGeometry,
  Shape,
} from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import type { ObjectType, Scene, SceneObject } from "./generate";
import { PALETTE_3D } from "./palette";

/** Ngân sách khởi điểm (sẽ đo trên máy demo): mỗi loại đối tượng một lần vẽ, tổng dưới 150 nghìn tam giác. */
export const MAX_DRAW_CALLS = 8;
export const MAX_TRIANGLES = 150_000;

export type BuiltScene = {
  group: Group;
  meshes: InstancedMesh[];
  triangles: number;
  /** Giải phóng hình, vật liệu và thể hiện; gọi nhiều lần vẫn an toàn. */
  dispose: () => void;
};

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

/** Cây: thân cộng tán nón, màu theo đỉnh (thân nâu, tán trắng để màu thể hiện nhân lên). */
function unitTree(): BufferGeometry {
  const trunk = new CylinderGeometry(0.06, 0.08, 0.3, 6);
  trunk.translate(0, 0.15, 0);
  const crown = new ConeGeometry(0.5, 0.8, 7);
  crown.translate(0, 0.7, 0);
  const paint = (g: BufferGeometry, hex: string) => {
    const c = new Color(hex);
    const n = g.attributes.position.count;
    const arr = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) arr.set([c.r, c.g, c.b], i * 3);
    g.setAttribute("color", new Float32BufferAttribute(arr, 3));
  };
  paint(trunk, "#8a7461");
  paint(crown, "#ffffff");
  // Khử chỉ mục để hai hình cùng loại thuộc tính khi gộp.
  const merged = mergeGeometries([trunk.toNonIndexed(), crown.toNonIndexed()]);
  trunk.dispose();
  crown.dispose();
  return merged;
}

function unitField(): BufferGeometry {
  const g = new PlaneGeometry(1, 1);
  g.rotateX(-Math.PI / 2);
  return g;
}

type Layer = { key: string; types: ObjectType[]; geometry: () => BufferGeometry; color: (o: SceneObject, i: number) => Color; vertexColors?: boolean; part?: "roof" };

const tint = (hex: string, amount: number, i: number) => new Color(hex).offsetHSL(0, 0, ((i * 2654435761) % 1000) / 1000 * amount - amount / 2);

const LAYERS: Layer[] = [
  { key: "nha_than", types: ["nha_thap"], geometry: unitBox, color: (_o, i) => tint(PALETTE_3D.tuong_nha, 0.06, i) },
  { key: "nha_mai", types: ["nha_thap"], geometry: unitRoof, color: (_o, i) => tint(PALETTE_3D.mai_nha, 0.08, i), part: "roof" },
  { key: "cao_oc", types: ["cao_oc"], geometry: unitBox, color: (o, i) => tint(o.h > 90 ? PALETTE_3D.kinh_cao_oc : PALETTE_3D.than_cao_oc, 0.06, i) },
  { key: "cay", types: ["cay"], geometry: unitTree, vertexColors: true, color: (_o, i) => tint(PALETTE_3D.rung, 0.16, i) },
  { key: "ruong", types: ["thua_ruong"], geometry: unitField, color: (_o, i) => new Color(i % 3 === 0 ? PALETTE_3D.dat_ruong : PALETTE_3D.lua) },
];

/**
 * Dựng cảnh thành các `InstancedMesh` (một lần vẽ cho mỗi loại), đặt trên độ cao nền `groundY` (mét).
 * Không dùng WebGL ở đây nên chạy và kiểm thử được trong Node; lớp bản đồ chỉ việc thêm `group` vào cảnh three.js.
 */
export function buildScene(scene: Scene, { groundY = 0 }: { groundY?: number } = {}): BuiltScene {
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
    const material = new MeshStandardMaterial({ roughness: 0.95, metalness: 0, vertexColors: layer.vertexColors ?? false });
    const mesh = new InstancedMesh(geometry, material, objects.length);
    mesh.name = layer.key;
    objects.forEach((o, i) => {
      const roof = layer.part === "roof";
      const roofH = Math.min(o.w, o.d) * 0.35;
      placer.position.set(o.x, groundY + (roof ? o.h : 0), o.z);
      placer.rotation.set(0, o.rotY, 0);
      placer.scale.set(o.w, roof ? roofH : o.h, o.d);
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
