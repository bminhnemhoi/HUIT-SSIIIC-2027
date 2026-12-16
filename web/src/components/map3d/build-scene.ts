import {
  BoxGeometry,
  BufferGeometry,
  CircleGeometry,
  Color,
  CylinderGeometry,
  DataTexture,
  ExtrudeGeometry,
  Group,
  IcosahedronGeometry,
  InstancedBufferAttribute,
  InstancedMesh,
  LinearFilter,
  type Material,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  Object3D,
  PlaneGeometry,
  RGBAFormat,
  Shape,
  SRGBColorSpace,
  type Texture,
} from "three";
import type { AreaKind } from "./classify";
import { at, type Elevation } from "./elevation";
import { type ObjectType, RADIUS_M, type Scene, type SceneObject } from "./generate";
import { clampHazard, FLOOD_MIX, type FloodClass, floodClass, type Hazard, MAX_SWAY_M, NO_HAZARD, STORMS } from "./hazard";
import { droughtMix, DROUGHT_3D } from "./drought";
import { type Burnable, createFireFx } from "./fire-fx";
import { createFlashFloodFx } from "./flash-flood-fx";
import { clampEvent, type HazardEvent, NO_EVENT } from "./events";
import { createGroundOverlay } from "./ground-overlay";
import { createHazardFx } from "./hazard-fx";
import { COLLAPSE_DROP, COLLAPSE_FRACTION, COLLAPSE_LEAN, quakeRand, SHAKE_AMPLITUDE, SHAKE_CAP_M, SHAKE_GAIN } from "./quake";
import { FLOOD_3D, PALETTE_3D } from "./palette";
import { QUALITY_LEVELS, type QualityLevel } from "./quality";
import { REVEAL_GROW_S, revealDelay, revealProgress } from "./reveal";

/** Ngân sách khởi điểm (sẽ đo trên máy demo): mỗi lớp một lần vẽ, tổng dưới 150 nghìn tam giác. */
export const MAX_DRAW_CALLS = 8;
export const MAX_TRIANGLES = 150_000;
/** Từ 78 % bán kính trở ra, màu khối pha dần sang màu nền để sa bàn tan vào bản đồ thay vì cắt cụt. */
export const RIM_START = 0.78;
const RIM_MIX = 0.65;
/** Đĩa nền rộng hơn vùng dựng một chút để rìa mờ dần nằm ngoài các khối. */
const GROUND_SCALE = 1.12;

export type { Elevation };

export type BuildOptions = {
  /** Nền đặt nhà và cây; sườn dốc thì truyền hàm lấy mẫu DEM. */
  groundY?: Elevation;
  /** Mặt đất thấy được (DSM) cho ruộng; mặc định cao hơn nền 0,2 m để không chìm hay chớp với địa hình. */
  surfaceY?: Elevation;
  /** 0 đầy đủ, 1 vừa, 2 nhẹ (xem quality.ts); mặc định 0. */
  quality?: QualityLevel;
};

export type BuiltScene = {
  group: Group;
  /** Các lớp đối tượng (nhà, mái, cao ốc, thân cây, tán cây, ruộng); mỗi đối tượng đúng một thể hiện mỗi lớp. */
  meshes: InstancedMesh[];
  /** Tổng số lần vẽ, gồm cả đĩa nền và lớp bóng mềm. */
  drawCalls: number;
  triangles: number;
  /** Đặt tư thế hoạt cảnh tại `elapsed` giây kể từ lúc hiện; trả `true` khi đã xong hẳn. */
  reveal: (elapsed: number) => boolean;
  /** Bỏ qua hoạt cảnh, về ngay trạng thái cuối (người dùng bật giảm chuyển động). */
  finishReveal: () => void;
  /**
   * Đặt thiên tai (mực nước, mưa bão): nhà đổi màu theo độ ngập, cây nghiêng theo gió, hiện mặt nước và mưa. Không đổi
   * bố cục: ma trận các thể hiện giữ nguyên, nên gọi lúc nào cũng được, kể cả giữa hoạt cảnh.
   */
  setHazard: (h: Hazard) => void;
  /**
   * Đặt thiên tai thứ hai (lũ quét, sạt lở, cháy rừng, hạn hán, động đất) hoặc bỏ nó (`kind: null`). Cũng không đổi bố cục, nên
   * gọi lúc nào cũng được.
   */
  setEvent: (e: HazardEvent) => void;
  /** Tắt chuyển động (giảm chuyển động của hệ thống): sự kiện đang chạy hiện sẵn trạng thái ổn định thay vì diễn biến. */
  setMotion: (on: boolean) => void;
  /** Giây kể từ lúc hiện cảnh, cho mưa, sóng nước và gió; chỉ gán thời gian cho shader. */
  tick: (elapsed: number) => void;
  /** 1 khi trời quang, nhỏ hơn khi bão; lớp bản đồ nhân vào cường độ đèn. */
  lightScale: () => number;
  /** Cần vẽ lại liên tục (mưa rơi, nước lăn tăn, cây đung đưa). */
  animating: () => boolean;
  /** Số lần vẽ thêm khi có thiên tai (mặt nước và mưa), tách khỏi `drawCalls` của cảnh nền. */
  hazardDrawCalls: number;
  /** Số lần vẽ thêm tối đa của thiên tai thứ hai (lớp phủ nền và các hiệu ứng riêng của nó). */
  eventDrawCalls: number;
  /** Giải phóng hình, vật liệu, kết cấu và thể hiện; gọi nhiều lần vẫn an toàn. */
  dispose: () => void;
};

const FIELD_LIFT_M = 0.2;
const SHADOW_LIFT_M = 0.06;
/** Tỷ lệ nhỏ nhất khi đang mọc: tránh ma trận suy biến (pháp tuyến chia cho 0 trong shader). */
const EPS = 1e-4;
const trianglesOf = (g: BufferGeometry) => (g.index ? g.index.count : (g.attributes.position?.count ?? 0)) / 3;
const hashUnit = (i: number) => ((((i + 1) * 2654435761) >>> 0) % 1000) / 1000;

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

/** Thân cây và tán cây là hai lớp riêng để màu thân (nâu) không bị nhân với màu lá. Thân đơn vị cao 1, đáy ở y = 0. */
function unitTrunk(): BufferGeometry {
  const g = new CylinderGeometry(0.05, 0.07, 1, 6);
  g.translate(0, 0.5, 0);
  return g;
}

/** Tán lá tròn nhiều mặt (20 tam giác), đáy ở y = 0: hợp cây lá rộng nhiệt đới Tây Nguyên hơn tán nón kiểu thông. */
function unitCrown(): BufferGeometry {
  const g = new IcosahedronGeometry(0.5, 0);
  g.scale(1, 0.9, 1);
  g.translate(0, 0.45, 0);
  return g;
}

/**
 * Tán tròn theo bề rộng (không kéo dài theo chiều cao cây, kẻo thành cây bách), đặt trên thân; cây càng cao thì thân càng
 * lộ. Trả về chiều cao thân (chỗ tán bắt đầu) và chiều cao tán.
 */
export function treeParts(o: { w: number; d: number; h: number }) {
  // Tán sâu khoảng 45 % chiều cao cây (cây rừng lá rộng), không mỏng hơn 90 % bề rộng, không quá 80 % chiều cao.
  const crown = Math.min(o.h * 0.8, Math.max(o.h * 0.45, Math.max(o.w, o.d) * 0.9));
  return { trunk: Math.max(o.h - crown * 0.9, o.h * 0.3), crown };
}

function unitFlat(): BufferGeometry {
  const g = new PlaneGeometry(1, 1);
  g.rotateX(-Math.PI / 2);
  return g;
}

/**
 * Kết cấu độ trong suốt dựng bằng mảng (chạy được cả trong Node): `shape` nhận tọa độ [-1, 1] trả về độ phủ [0, 1].
 * Chỉ kênh G được alphaMap đọc, nhưng điền đủ bốn kênh cho dễ xem khi gỡ lỗi.
 */
function alphaTexture(shape: (u: number, v: number) => number, size = 64): DataTexture {
  const data = new Uint8Array(size * size * 4);
  for (let j = 0; j < size; j++)
    for (let i = 0; i < size; i++) {
      const a = Math.round(255 * Math.min(1, Math.max(0, shape(((i + 0.5) / size) * 2 - 1, ((j + 0.5) / size) * 2 - 1))));
      data.set([a, a, a, a], (j * size + i) * 4);
    }
  const t = new DataTexture(data, size, size, RGBAFormat);
  t.magFilter = LinearFilter;
  t.minFilter = LinearFilter;
  t.needsUpdate = true;
  return t;
}

const smoothstep = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/**
 * Pha màu khối sang màu nền theo khoảng cách tới tâm (vùng rìa từ `RIM_START`). Tọa độ cảnh là mét cục bộ, nên
 * khoảng cách tính thẳng từ vị trí sau ma trận thể hiện và ma trận mô hình.
 */
export function applyRimFade(material: Material, rimColor: Color): void {
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uRimColor = { value: rimColor };
    shader.uniforms.uRimRadius = { value: RADIUS_M };
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nuniform float uRimRadius;\nvarying float vRimR;")
      .replace(
        "#include <project_vertex>",
        [
          "#include <project_vertex>",
          "vec4 rimPos = vec4( transformed, 1.0 );",
          "#ifdef USE_INSTANCING",
          "  rimPos = instanceMatrix * rimPos;",
          "#endif",
          "rimPos = modelMatrix * rimPos;",
          "vRimR = length( rimPos.xz ) / uRimRadius;",
        ].join("\n"),
      );
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", "#include <common>\nuniform vec3 uRimColor;\nvarying float vRimR;")
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>\ndiffuseColor.rgb = mix( diffuseColor.rgb, uRimColor, ${RIM_MIX.toFixed(2)} * smoothstep( ${RIM_START.toFixed(2)}, 1.0, vRimR ) );`,
      );
  };
  material.customProgramCacheKey = () => "sa-ban-rim-fade";
}

export type WindUniforms = { uTime: { value: number }; uWind: { value: number } };

/**
 * Gió làm cây nghiêng ngay trong shader (không đụng ma trận thể hiện): sau khi đã có vị trí trong không gian nhìn, đẩy đỉnh
 * về hướng đông theo `windSway` (hazard.ts; công thức chép sang GLSL, sửa một nơi phải sửa nơi kia). `aBase` là độ cao chân
 * của phần đó so với gốc cây (thân 0, tán bằng chiều cao thân) để thân và tán nghiêng liền một khối.
 */
export function applyWind(material: Material, u: WindUniforms): void {
  const rim = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    rim.call(material, shader, renderer);
    shader.uniforms.uTime = u.uTime;
    shader.uniforms.uWind = u.uWind;
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nattribute float aBase;\nuniform float uTime;\nuniform float uWind;")
      .replace(
        "#include <project_vertex>",
        [
          "#include <project_vertex>",
          "#ifdef USE_INSTANCING",
          "  float swH = aBase + transformed.y * length( instanceMatrix[1].xyz );",
          "  float swPh = instanceMatrix[3].x * 0.11 + instanceMatrix[3].z * 0.17;",
          "  float swL = pow( min( swH, 30.0 ) / 20.0, 2.0 );",
          `  float swA = uWind * ${MAX_SWAY_M.toFixed(1)} * swL;`,
          "  float swO = 0.6 * sin( uTime * ( 1.6 + 2.0 * uWind ) + swPh ) + 0.4 * sin( uTime * 3.1 + swPh * 1.7 );",
          "  mvPosition.xyz += mat3( modelViewMatrix ) * vec3( swA * ( 0.5 + 0.5 * swO ), 0.0, 0.0 );",
          "  gl_Position = projectionMatrix * mvPosition;",
          "#endif",
        ].join("\n"),
      );
  };
  material.customProgramCacheKey = () => "sa-ban-rim-fade+wind";
}

export type ShakeUniforms = { uTime: { value: number }; uShake: { value: number }; uCollapse: { value: number } };

/**
 * Động đất làm nhà rung và sập một phần ngay trong shader (không đụng ma trận thể hiện). `aBase` là độ cao chân của phần đó
 * so với nền nhà (tường 0, mái bằng chiều cao tường) và `aQuake` là số ngẫu nhiên của nhà (cùng giá trị cho tường và mái), nên
 * hai phần rung và sập liền một khối. Công thức rung chép từ `shakeOffset` (quake.ts); sửa một nơi phải sửa nơi kia.
 */
export function applyShake(material: Material, u: ShakeUniforms): void {
  const rim = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    rim.call(material, shader, renderer);
    shader.uniforms.uTime = u.uTime;
    shader.uniforms.uShake = u.uShake;
    shader.uniforms.uCollapse = u.uCollapse;
    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        "#include <common>\nattribute float aBase;\nattribute float aQuake;\nuniform float uTime;\nuniform float uShake;\nuniform float uCollapse;",
      )
      .replace(
        "#include <project_vertex>",
        [
          "#include <project_vertex>",
          "#ifdef USE_INSTANCING",
          "  float qH = aBase + transformed.y * length( instanceMatrix[1].xyz );",
          "  float qPh = aQuake * 6.2831;",
          `  float qS = uShake * min( qH, ${SHAKE_CAP_M.toFixed(1)} ) * ${SHAKE_GAIN.toFixed(2)};`,
          "  float qX = qS * sin( uTime * 18.0 + qPh );",
          "  float qZ = qS * 0.75 * cos( uTime * 15.0 + qPh * 1.3 );",
          "  float qC = 1.0 - step( uCollapse, aQuake );",
          `  qX += qC * qH * ${COLLAPSE_LEAN.toFixed(2)};`,
          `  mvPosition.xyz += mat3( modelViewMatrix ) * vec3( qX, -qC * qH * ${COLLAPSE_DROP.toFixed(2)}, qZ );`,
          "  gl_Position = projectionMatrix * mvPosition;",
          "#endif",
        ].join("\n"),
      );
  };
  material.customProgramCacheKey = () => "sa-ban-rim-fade+shake";
}

type Motion = "rise" | "roof" | "grow" | "spread";

type Layer = {
  key: string;
  types: ObjectType[];
  geometry: () => BufferGeometry;
  color: (o: SceneObject, i: number, kind: AreaKind) => Color;
  motion: Motion;
  /** Kích thước thể hiện (sx, sy, sz) và độ nâng khỏi nền (`lift`, ví dụ mái trên tường, tán trên thân). */
  shape: (o: SceneObject) => { sx: number; sy: number; sz: number; lift: number };
  flatShading?: boolean;
  /** Cây: nghiêng theo gió. */
  sway?: boolean;
  /** Nhà: rung và sập một phần khi động đất. */
  shake?: boolean;
  /** Tán cây: đổi màu khi hạn hán hay cháy rừng. */
  foliage?: boolean;
  /** Nhà: đổi màu theo độ ngập; tường đổi từ lúc nước chạm nền, mái chỉ đổi khi nước đã quá đỉnh tường. */
  flood?: "wall" | "roof";
};

const box = (o: SceneObject) => ({ sx: o.w, sy: o.h, sz: o.d, lift: 0 });

/** Lệch sáng trong không gian sRGB (mắt thấy), biên độ `amount` quanh màu gốc, ổn định theo chỉ số. */
function tint(hex: string, amount: number, i: number): Color {
  const c = new Color(hex);
  const hsl = { h: 0, s: 0, l: 0 };
  c.getHSL(hsl, SRGBColorSpace);
  return c.setHSL(hsl.h, hsl.s, Math.min(1, Math.max(0, hsl.l + hashUnit(i) * amount - amount / 2)), SRGBColorSpace);
}

const CROWN_TONES: Record<AreaKind, string[]> = {
  dothi_dong: [PALETTE_3D.cay_thap, PALETTE_3D.rung],
  dancu_thua: [PALETTE_3D.cay_thap, PALETTE_3D.rung, PALETTE_3D.ca_phe],
  nongthon: [PALETTE_3D.rung, PALETTE_3D.ca_phe],
  rungnui: [PALETTE_3D.rung, PALETTE_3D.rung_toi, PALETTE_3D.rung, PALETTE_3D.cay_thap],
};
const FIELD_TONES = [PALETTE_3D.lua, PALETTE_3D.lua, PALETTE_3D.ca_phe, PALETTE_3D.dat_ruong];
/** Cây trồng của thửa thứ `i` (ổn định theo chỉ số), dùng chung cho màu thửa và lớp luống cà phê. */
const fieldTone = (i: number) => FIELD_TONES[Math.floor(hashUnit(i * 13) * FIELD_TONES.length)];
/** Luống cà phê: hàng cách 3 m, cây cách 2,6 m, chừa mép thửa 1,5 m; bụi rộng 2 m, cao 1,7 m. */
const COFFEE = { rowM: 3, stepM: 2.6, marginM: 1.5, w: 2, h: 1.7 };
const GROUND_TONE: Record<AreaKind, string> = {
  dothi_dong: PALETTE_3D.dat_thap,
  dancu_thua: PALETTE_3D.dat_thap,
  nongthon: PALETTE_3D.dat_cao,
  rungnui: PALETTE_3D.dat_cao,
};

const LAYERS: Layer[] = [
  {
    key: "nha_than",
    types: ["nha_thap"],
    geometry: unitBox,
    motion: "rise",
    shape: box,
    flood: "wall",
    shake: true,
    color: (_o, i) => tint(PALETTE_3D.tuong_nha, 0.06, i),
  },
  {
    key: "nha_mai",
    types: ["nha_thap"],
    geometry: unitRoof,
    motion: "roof",
    flood: "roof",
    shake: true,
    shape: (o) => ({ sx: o.w, sy: Math.min(o.w, o.d) * 0.35, sz: o.d, lift: o.h }),
    color: (_o, i) => tint(PALETTE_3D.mai_nha, 0.08, i),
  },
  {
    key: "cao_oc",
    types: ["cao_oc"],
    geometry: unitBox,
    motion: "rise",
    shape: box,
    flood: "wall",
    shake: true,
    color: (o, i) => tint(o.h > 90 ? PALETTE_3D.kinh_cao_oc : PALETTE_3D.than_cao_oc, 0.06, i),
  },
  {
    key: "than_cay",
    types: ["cay"],
    geometry: unitTrunk,
    motion: "grow",
    sway: true,
    // Thân dài tới giữa tán để không hở khe giữa thân và tán; bề ngang theo tán.
    shape: (o) => {
      const t = treeParts(o);
      return { sx: o.w, sy: t.trunk + t.crown * 0.3, sz: o.d, lift: 0 };
    },
    color: (_o, i) => tint("#8a7461", 0.08, i),
  },
  {
    key: "tan_cay",
    types: ["cay"],
    geometry: unitCrown,
    motion: "grow",
    sway: true,
    foliage: true,
    shape: (o) => {
      const t = treeParts(o);
      return { sx: o.w, sy: t.crown, sz: o.d, lift: t.trunk };
    },
    flatShading: true,
    color: (_o, i, kind) => tint(CROWN_TONES[kind][Math.floor(hashUnit(i * 7) * CROWN_TONES[kind].length)], 0.1, i),
  },
  {
    key: "ruong",
    types: ["thua_ruong"],
    geometry: unitFlat,
    motion: "spread",
    shape: (o) => ({ sx: o.w, sy: 1, sz: o.d, lift: 0 }),
    color: (_o, i) => tint(fieldTone(i), 0.05, i),
  },
];

/** `lift`: độ nâng khỏi nền ở trạng thái cuối, mọc dần theo tiến độ để mái và tán luôn bám đỉnh tường và thân. */
type Instance = { x: number; y: number; z: number; rotY: number; sx: number; sy: number; sz: number; lift: number; delay: number };

/** Đặt một thể hiện ở tiến độ `p` (1 là trạng thái cuối); dùng chung cho lúc dựng và lúc hoạt cảnh để kết quả khớp từng bit. */
function place(placer: Object3D, inst: Instance, motion: Motion, p: number) {
  const q = Math.max(p, EPS);
  placer.position.set(inst.x, inst.y + inst.lift * q, inst.z);
  if (motion === "rise" || motion === "roof") placer.scale.set(inst.sx, inst.sy * q, inst.sz);
  else if (motion === "grow") placer.scale.set(inst.sx * q, inst.sy * q, inst.sz * q);
  else placer.scale.set(inst.sx * q, inst.sy, inst.sz * q);
  placer.rotation.set(0, inst.rotY, 0);
  placer.updateMatrix();
}

/**
 * Dựng cảnh thành các `InstancedMesh` (một lần vẽ cho mỗi loại) cùng đĩa nền mờ rìa và bóng mềm dưới khối. Không dùng
 * WebGL ở đây nên chạy và kiểm thử được trong Node; lớp bản đồ chỉ việc thêm `group` vào cảnh three.js.
 */
export function buildScene(scene: Scene, { groundY = 0, surfaceY, quality = 0 }: BuildOptions = {}): BuiltScene {
  const level = QUALITY_LEVELS[quality];
  const group = new Group();
  const meshes: InstancedMesh[] = [];
  const geometries = new Set<BufferGeometry>();
  const materials = new Set<Material>();
  const textures = new Set<Texture>();
  const animated: { mesh: InstancedMesh; motion: Motion; instances: Instance[] }[] = [];
  const floodables: { mesh: InstancedMesh; role: "wall" | "roof"; objects: SceneObject[]; base: Color[] }[] = [];
  const wind: WindUniforms = { uTime: { value: 0 }, uWind: { value: 0 } };
  const quake: ShakeUniforms = { uTime: wind.uTime, uShake: { value: 0 }, uCollapse: { value: 0 } };
  const foliage: { mesh: InstancedMesh; base: Color[] }[] = [];
  const burnables: Burnable[] = [];
  const placer = new Object3D();
  const rimColor = new Color(GROUND_TONE[scene.kind]);
  const delays = scene.objects.map((o, i) => revealDelay(o, i));
  let triangles = 0;

  const addInstanced = (key: string, geometry: BufferGeometry, material: Material, motion: Motion, instances: Instance[], colors?: Color[]) => {
    const mesh = new InstancedMesh(geometry, material, instances.length);
    mesh.name = key;
    instances.forEach((inst, i) => {
      place(placer, inst, motion, 1);
      mesh.setMatrixAt(i, placer.matrix);
      if (colors) mesh.setColorAt(i, colors[i]);
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    // Hình bao tính ở trạng thái cuối (lớn nhất), nên trong lúc mọc vẫn bao trọn, không bị cắt nhầm.
    mesh.computeBoundingSphere();
    mesh.matrixAutoUpdate = false;
    mesh.updateMatrix();
    group.add(mesh);
    geometries.add(geometry);
    materials.add(material);
    triangles += trianglesOf(geometry) * instances.length;
    animated.push({ mesh, motion, instances });
    return mesh;
  };

  // Mức chất lượng thấp tỉa bớt cây mô phỏng (theo băm ổn định); nhà và mọi đối tượng từ dữ liệu thật luôn giữ.
  const kept = scene.objects
    .map((o, idx) => ({ o, idx }))
    .filter(({ o, idx }) => !(o.type === "cay" && o.simulated && hashUnit(idx * 31 + 5) >= level.treeKeep));
  const extras: Object3D[] = [];

  for (const layer of LAYERS) {
    const picked = kept.filter(({ o }) => layer.types.includes(o.type));
    if (picked.length === 0) continue;
    const flat = layer.motion === "spread";
    const instances = picked.map(({ o, idx }) => ({
      x: o.x,
      y: flat ? at(surfaceY ?? groundY, o.x, o.z) + FIELD_LIFT_M : at(groundY, o.x, o.z),
      z: o.z,
      rotY: o.rotY,
      ...layer.shape(o),
      delay: delays[idx],
    }));
    const material = new MeshStandardMaterial({ roughness: 0.95, metalness: 0, flatShading: layer.flatShading ?? false });
    applyRimFade(material, rimColor);
    const geometry = layer.geometry();
    if (layer.sway) {
      applyWind(material, wind);
      geometry.setAttribute("aBase", new InstancedBufferAttribute(Float32Array.from(instances.map((inst) => inst.lift)), 1));
    }
    if (layer.shake) {
      applyShake(material, quake);
      geometry.setAttribute("aBase", new InstancedBufferAttribute(Float32Array.from(instances.map((inst) => inst.lift)), 1));
      // Số ngẫu nhiên theo chỉ số của đối tượng trong cảnh (không theo chỉ số sau khi tỉa), để tường và mái cùng số.
      geometry.setAttribute("aQuake", new InstancedBufferAttribute(Float32Array.from(picked.map(({ idx }) => quakeRand(idx))), 1));
    }
    const colors = picked.map(({ o }, i) => layer.color(o, i, scene.kind));
    // Thửa cà phê có luống thì nền thửa là đất giữa các hàng; không vẽ luống (mức nhẹ) thì giữ màu xanh cà phê.
    if (layer.key === "ruong" && level.coffeeRows)
      picked.forEach((_f, i) => {
        if (fieldTone(i) === PALETTE_3D.ca_phe) colors[i] = tint(PALETTE_3D.dat_ruong, 0.04, i).multiplyScalar(0.9);
      });
    const layerMesh = addInstanced(layer.key, geometry, material, layer.motion, instances, colors);
    meshes.push(layerMesh);
    if (layer.foliage) foliage.push({ mesh: layerMesh, base: colors.map((c) => c.clone()) });
    if (layer.flood || layer.types.includes("cay"))
      burnables.push({ mesh: layerMesh, base: colors.map((c) => c.clone()), objects: picked.map(({ o }) => o), tree: layer.types.includes("cay") });
    if (layer.flood) floodables.push({ mesh: layerMesh, role: layer.flood, objects: picked.map(({ o }) => o), base: colors.map((c) => c.clone()) });

    // Luống cà phê, đặc trưng nông thôn Đắk Lắk: bụi tròn xếp hàng trên thửa cà phê, mọc ngay sau khi thửa trải ra.
    if (layer.key === "ruong" && level.coffeeRows) {
      const bushes: Instance[] = [];
      picked.forEach(({ o, idx }, i) => {
        if (fieldTone(i) !== PALETTE_3D.ca_phe) return;
        const [c, s] = [Math.cos(o.rotY), Math.sin(o.rotY)];
        const base = instances[i].y;
        for (let v = -o.d / 2 + COFFEE.marginM; v <= o.d / 2 - COFFEE.marginM; v += COFFEE.rowM)
          for (let u = -o.w / 2 + COFFEE.marginM; u <= o.w / 2 - COFFEE.marginM; u += COFFEE.stepM)
            bushes.push({
              x: o.x + u * c + v * s,
              y: base,
              z: o.z - u * s + v * c,
              rotY: o.rotY,
              sx: COFFEE.w,
              sy: COFFEE.h,
              sz: COFFEE.w,
              lift: 0,
              delay: delays[idx] + 0.08,
            });
      });
      if (bushes.length > 0) {
        const bushMaterial = new MeshStandardMaterial({ roughness: 0.95, metalness: 0, flatShading: true });
        applyRimFade(bushMaterial, rimColor);
        const colors = bushes.map((_b, k) => tint(PALETTE_3D.ca_phe, 0.08, k));
        extras.push(addInstanced("ca_phe", unitCrown(), bushMaterial, "grow", bushes, colors));
      }
    }
  }

  // Bóng mềm dưới nhà và cây (bóng "nướng sẵn", không bật shadow map): một lần vẽ, rẻ mà cho khối cảm giác đứng trên đất.
  const casters = level.shadows ? kept.filter(({ o }) => o.type !== "thua_ruong") : [];
  // Có ruộng thì bóng phải nằm trên mặt ruộng (ruộng đục, vẽ trước, sẽ che bóng nằm dưới nó qua phép thử độ sâu).
  const hasFields = scene.objects.some((o) => o.type === "thua_ruong");
  const shadowBase = (x: number, z: number) =>
    hasFields ? Math.max(at(groundY, x, z), at(surfaceY ?? groundY, x, z) + FIELD_LIFT_M) : at(groundY, x, z);
  if (casters.length > 0) {
    const shadowMap = alphaTexture((u, v) => 1 - smoothstep(0.35, 1, (u ** 4 + v ** 4) ** 0.25));
    textures.add(shadowMap);
    const material = new MeshBasicMaterial({ color: "#33413a", transparent: true, opacity: 0.24, alphaMap: shadowMap, depthWrite: false });
    const instances = casters.map(({ o, idx }) => {
      const tree = o.type === "cay";
      const spread = tree ? 1.25 : 1.45;
      // Nắng chiếu từ đông nam lên: bóng lệch nhẹ về tây bắc, nhà cao lệch nhiều hơn (có trần).
      const shift = Math.min(8, o.h * 0.06);
      return {
        x: o.x - shift,
        y: shadowBase(o.x, o.z) + SHADOW_LIFT_M,
        z: o.z - shift,
        rotY: o.rotY,
        sx: o.w * spread + shift,
        sy: 1,
        sz: o.d * spread + shift,
        lift: 0,
        delay: delays[idx],
      };
    });
    const shadows = addInstanced("bong", unitFlat(), material, "spread", instances);
    shadows.renderOrder = 2;
    extras.push(shadows);
  }

  // Đĩa nền: màu đất dịu theo kiểu khu vực, mờ dần ra rìa để sa bàn tan vào bản đồ.
  const groundMap = alphaTexture((u, v) => 1 - smoothstep(0.72, 1, Math.hypot(u, v)));
  textures.add(groundMap);
  // Nền phẳng: đĩa tròn. Nền dốc (hàm DEM): lưới vuông 48 × 48 ô bám độ cao từng đỉnh; kết cấu mờ rìa tròn cắt nó thành đĩa.
  const sloped = typeof groundY === "function";
  const groundGeometry = sloped
    ? new PlaneGeometry(2 * RADIUS_M * GROUND_SCALE, 2 * RADIUS_M * GROUND_SCALE, 48, 48)
    : new CircleGeometry(RADIUS_M * GROUND_SCALE, 96);
  groundGeometry.rotateX(-Math.PI / 2);
  if (sloped) {
    const pos = groundGeometry.attributes.position;
    for (let i = 0; i < pos.count; i++) pos.setY(i, at(groundY, pos.getX(i), pos.getZ(i)));
    pos.needsUpdate = true;
    groundGeometry.computeVertexNormals();
  }
  const groundMaterial = new MeshStandardMaterial({
    color: rimColor,
    roughness: 1,
    metalness: 0,
    transparent: true,
    opacity: 0.92,
    alphaMap: groundMap,
    depthWrite: false,
  });
  const ground = new Mesh(groundGeometry, groundMaterial);
  ground.name = "nen";
  ground.position.y = (sloped ? 0 : at(groundY, 0, 0)) + 0.02;
  ground.renderOrder = 1;
  ground.updateMatrix();
  ground.matrixAutoUpdate = false;
  group.add(ground);
  geometries.add(groundGeometry);
  materials.add(groundMaterial);
  triangles += trianglesOf(groundGeometry);
  extras.push(ground);

  // Thiên tai: mặt nước, mưa và ánh sáng (hazard-fx.ts) cùng màu nhà theo độ ngập. Mặt nước và mưa không tính vào `drawCalls`.
  const fx = createHazardFx({ groundY, quality, seed: scene.objects.length * 7919 + 1 });
  group.add(fx.group);
  const floodColors: Record<Exclude<FloodClass, "kho">, Color> = {
    nong: new Color(FLOOD_3D.nong),
    sau: new Color(FLOOD_3D.sau),
    rat_sau: new Color(FLOOD_3D.rat_sau),
    ngap_mai: new Color(FLOOD_3D.ngap_mai),
  };
  const overlay = createGroundOverlay({ groundY });
  fx.group.add(overlay.mesh);
  const flash = createFlashFloodFx({ groundY });
  fx.group.add(flash.mesh);
  const fire = createFireFx({ groundY, getBurnables: () => burnables });
  fx.group.add(fire.flames, fire.smoke);
  let event: HazardEvent = NO_EVENT;
  const scratchEvent = new Color();
  // Tắt chuyển động thì không rung (một khung rung giữa chừng trông như bị méo), nhưng nhà sập vẫn sập.
  let motionOn = true;
  const applyQuake = () => {
    const quaking = event.kind === "dong_dat";
    quake.uShake.value = quaking && motionOn ? SHAKE_AMPLITUDE[event.level] : 0;
    quake.uCollapse.value = quaking ? COLLAPSE_FRACTION[event.level] : 0;
  };
  const setEvent = (input: HazardEvent) => {
    const was = event.kind;
    event = clampEvent(input);
    flash.set(event);
    fire.set(event);
    overlay.set(event, fire.field()?.arrival);
    overlay.setFireClock(fire.clock());
    applyQuake();
    // Cháy rừng tự lo màu mọi cây nên bỏ qua; ngoài ra chỉ hạn hán (và lúc rời hạn hán) mới đổi màu tán ở đây.
    if (event.kind === "han_han" || (was === "han_han" && event.kind !== "chay_rung"))
      for (const { mesh, base } of foliage) {
        base.forEach((b, i) => {
          scratchEvent.copy(b);
          if (event.kind === "han_han") scratchEvent.lerp(droughtLeaf, droughtMix(event.level));
          mesh.setColorAt(i, scratchEvent);
        });
        if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      }
  };
  const droughtLeaf = new Color(DROUGHT_3D.la);
  const eventAnimating = () => (event.kind === "dong_dat" && motionOn) || flash.animating() || fire.animating();
  const scratch = new Color();
  const burnOf = new Map<InstancedMesh, Burnable>(burnables.map((b) => [b.mesh, b]));
  const setHazard = (input: Hazard) => {
    const h = clampHazard(input);
    fx.set(h);
    wind.uWind.value = STORMS[h.storm].wind;
    const surface = at(groundY, 0, 0) + h.water;
    for (const { mesh, role, objects, base } of floodables) {
      objects.forEach((o, i) => {
        // Mực nước 0 là không có nước: nhà thấp hơn điểm nhấn trên nền dốc vẫn khô.
        const cls = h.water > 0 ? floodClass(surface - at(groundY, o.x, o.z), o.h) : "kho";
        scratch.copy(base[i]);
        // Mái chỉ đổi màu khi nước đã quá đỉnh tường; tường đổi ngay từ cấp nông.
        if (cls !== "kho" && (role === "wall" || cls === "ngap_mai")) scratch.lerp(floodColors[cls], FLOOD_MIX[cls]);
        mesh.setColorAt(i, scratch);
        // Cháy rừng lấy màu ngập làm màu nền của nhà, để trả lại đúng màu khi lửa tắt và không làm mất màu ngập khi lửa bắt đầu.
        burnOf.get(mesh)?.base[i].copy(scratch);
      });
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    }
    // Màu nhà vừa bị ghi đè theo mực nước: nếu đang cháy rừng thì vẽ lại màu cháy lên trên.
    if (event.kind === "chay_rung") fire.reapply();
  };
  const tick = (elapsed: number) => {
    wind.uTime.value = elapsed;
    fx.update(elapsed);
    overlay.update(elapsed);
    flash.update(elapsed);
    fire.update(elapsed);
    overlay.setFireClock(fire.clock());
  };
  setHazard(NO_HAZARD);

  let finished = false;
  const settle = (p: (delay: number) => number) => {
    for (const { mesh, motion, instances } of animated) {
      instances.forEach((inst, i) => {
        place(placer, inst, motion, p(inst.delay));
        mesh.setMatrixAt(i, placer.matrix);
      });
      mesh.instanceMatrix.needsUpdate = true;
    }
  };
  const end = Math.max(0, ...delays) + REVEAL_GROW_S;
  const reveal = (elapsed: number) => {
    if (finished) return true;
    const done = elapsed >= end;
    settle(done ? () => 1 : (delay) => revealProgress(elapsed, delay));
    finished = done;
    return done;
  };
  const finishReveal = () => {
    settle(() => 1);
    finished = true;
  };

  let disposed = false;
  const dispose = () => {
    if (disposed) return;
    disposed = true;
    for (const { mesh } of animated) mesh.dispose();
    for (const g of geometries) g.dispose();
    for (const m of materials) m.dispose();
    for (const t of textures) t.dispose();
    fx.dispose();
    overlay.dispose();
    flash.dispose();
    fire.dispose();
    group.clear();
  };
  return {
    group,
    meshes,
    drawCalls: meshes.length + extras.length,
    triangles,
    reveal,
    finishReveal,
    setHazard,
    setEvent,
    tick,
    lightScale: fx.lightScale,
    animating: () => fx.animating() || eventAnimating(),
    hazardDrawCalls: fx.drawCalls,
    eventDrawCalls: overlay.drawCalls + flash.drawCalls + fire.drawCalls,
    setMotion: (on) => {
      motionOn = on;
      applyQuake();
      flash.setMotion(on);
      fire.setMotion(on);
      overlay.setFireClock(fire.clock());
    },
    dispose,
  };
}
