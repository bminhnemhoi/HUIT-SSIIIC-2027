/**
 * Hiệu ứng thiên tai vẽ trên sa bàn: mặt nước dâng và mưa. Hai lần vẽ, đều chạy trên GPU: mưa là các vệt chạy theo thời gian
 * trong shader (không cập nhật mảng đỉnh từng khung), mặt nước là một mặt phẳng ở đúng mực nước, mờ rìa, có sóng lăn tăn; mỗi
 * đỉnh mang độ cao nền để chỗ đất cao hơn mực nước không bị phủ nước. Không dùng WebGL ở đây
 * nên kiểm thử được trong Node. Đây là hình minh họa, không phải mô hình thủy văn (xem hazard.ts).
 */
import { BufferAttribute, BufferGeometry, CircleGeometry, Group, LineSegments, Mesh, PlaneGeometry, ShaderMaterial, Vector3 } from "three";
import { type Elevation, at } from "./elevation";
import { RADIUS_M } from "./generate";
import { type Hazard, NO_HAZARD, STORMS } from "./hazard";
import { hexToRgb, PALETTE_3D } from "./palette";
import { QUALITY_LEVELS, type QualityLevel } from "./quality";
import { mulberry32 } from "./random";

/** Mặt nước nhấc nhẹ lên trên mực tính toán để không chìm vào ruộng (ruộng nằm cao hơn nền 0,2 m). */
export const WATER_VISUAL_LIFT_M = 0.22;
export const RAIN_MAX_STREAKS = 12_000;
export const RAIN_HEIGHT_M = 90;
const RAIN_FALL_MPS = 38;
const RAIN_LENGTH_M = 4.5;
/** Cùng tỷ lệ với đĩa nền trong build-scene để rìa nước mờ đúng chỗ rìa nền. */
const WATER_RADIUS_SCALE = 1.12;
/** Số ô mỗi chiều của lưới mặt nước trên nền dốc: ô khoảng 7 m, mịn hơn dữ liệu độ cao 30 m nên bờ nước không răng cưa. */
const WATER_GRID = 64;

/** ShaderMaterial không đổi không gian màu, nên truyền thẳng giá trị sRGB 0..1 (khung hình của MapLibre cũng là sRGB). */
const srgb = (hex: string) => new Vector3(...hexToRgb(hex).map((v) => v / 255));

export type HazardFx = {
  group: Group;
  water: Mesh<BufferGeometry, ShaderMaterial>;
  rain: LineSegments<BufferGeometry, ShaderMaterial>;
  set: (h: Hazard) => void;
  /** Giây kể từ lúc hiện cảnh; chỉ gán thời gian cho shader. */
  update: (elapsed: number) => void;
  /** 1 khi trời quang, nhỏ hơn khi bão kéo mây; lớp bản đồ nhân vào cường độ đèn. */
  lightScale: () => number;
  /** Cần vẽ lại liên tục (mưa rơi, nước lăn tăn). */
  animating: () => boolean;
  drawCalls: number;
  dispose: () => void;
};

export function createHazardFx({ groundY = 0, quality = 0, seed = 1 }: { groundY?: Elevation; quality?: QualityLevel; seed?: number }): HazardFx {
  const datum = at(groundY, 0, 0);
  const group = new Group();
  group.name = "thien_tai";

  // Nền phẳng: một đĩa là đủ. Nền dốc: lưới vuông để mỗi đỉnh mang độ cao nền riêng; rìa tròn do shader cắt.
  const waterRadius = RADIUS_M * WATER_RADIUS_SCALE;
  const waterGeometry: BufferGeometry =
    typeof groundY === "function" ? new PlaneGeometry(2 * waterRadius, 2 * waterRadius, WATER_GRID, WATER_GRID) : new CircleGeometry(waterRadius, 96);
  waterGeometry.rotateX(-Math.PI / 2);
  const wpos = waterGeometry.getAttribute("position");
  const ground = new Float32Array(wpos.count);
  // Độ cao nền cùng gốc với mực nước (gốc = nền tại tâm), nên độ sâu tại đỉnh = mực nước - độ cao nền.
  for (let i = 0; i < wpos.count; i++) ground[i] = at(groundY, wpos.getX(i), wpos.getZ(i)) - datum;
  waterGeometry.setAttribute("aGround", new BufferAttribute(ground, 1));
  const waterMaterial = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {
      uTime: { value: 0 },
      uColor: { value: srgb(PALETTE_3D.nuoc_mo_phong) },
      uDeep: { value: srgb("#4f86ad") },
      uOpacity: { value: 0.66 },
      uRadius: { value: waterRadius },
      uWater: { value: 0 },
      // Nền dốc: nước mờ dần ở mép ướt cho tự nhiên; nền phẳng: dải rất hẹp để nước nông vẫn thấy rõ.
      uWetRamp: { value: typeof groundY === "function" ? 0.3 : 0.02 },
    },
    vertexShader: [
      "attribute float aGround;",
      "uniform float uWater;",
      "varying vec2 vXZ;",
      "varying float vDepth;",
      "void main() {",
      "  vXZ = position.xz;",
      "  vDepth = uWater - aGround;",
      "  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );",
      "}",
    ].join("\n"),
    fragmentShader: [
      "uniform float uTime;",
      "uniform vec3 uColor;",
      "uniform vec3 uDeep;",
      "uniform float uOpacity;",
      "uniform float uRadius;",
      "uniform float uWetRamp;",
      "varying vec2 vXZ;",
      "varying float vDepth;",
      "void main() {",
      "  float edge = 1.0 - smoothstep( 0.84, 1.0, length( vXZ ) / uRadius );",
      "  float wet = smoothstep( 0.0, uWetRamp, vDepth );",
      "  if ( wet <= 0.0 ) discard;",
      "  float w1 = sin( vXZ.x * 0.22 + uTime * 0.8 ) * sin( vXZ.y * 0.19 - uTime * 0.6 );",
      "  float w2 = sin( ( vXZ.x + vXZ.y ) * 0.41 + uTime * 1.3 );",
      "  float shimmer = clamp( 0.5 + 0.28 * w1 + 0.12 * w2, 0.0, 1.0 );",
      "  vec3 tone = mix( mix( uDeep, uColor, shimmer ), uDeep, 0.5 * smoothstep( 0.3, 3.0, vDepth ) );",
      "  gl_FragColor = vec4( tone, uOpacity * edge * wet );",
      "}",
    ].join("\n"),
  });
  const water = new Mesh(waterGeometry, waterMaterial);
  water.name = "nuoc";
  water.renderOrder = 3;
  water.visible = false;
  group.add(water);

  // Mưa: mỗi vệt là một đoạn thẳng hai đỉnh chung gốc (đầu và đuôi); shader đưa vệt rơi xuống theo thời gian và bẻ nghiêng theo gió.
  const maxStreaks = Math.round(RAIN_MAX_STREAKS * QUALITY_LEVELS[quality].rainKeep);
  const rand = mulberry32(seed >>> 0);
  const positions = new Float32Array(maxStreaks * 2 * 3);
  const ends = new Float32Array(maxStreaks * 2);
  for (let i = 0; i < maxStreaks; i++) {
    const r = RADIUS_M * Math.sqrt(rand());
    const a = 2 * Math.PI * rand();
    const y = RAIN_HEIGHT_M * rand();
    for (let k = 0; k < 2; k++) {
      positions.set([r * Math.cos(a), y, r * Math.sin(a)], (2 * i + k) * 3);
      ends[2 * i + k] = k;
    }
  }
  const rainGeometry = new BufferGeometry();
  rainGeometry.setAttribute("position", new BufferAttribute(positions, 3));
  rainGeometry.setAttribute("aEnd", new BufferAttribute(ends, 1));
  rainGeometry.setDrawRange(0, 0);
  const rainMaterial = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {
      uTime: { value: 0 },
      uWind: { value: 0 },
      uHeight: { value: RAIN_HEIGHT_M },
      uSpeed: { value: RAIN_FALL_MPS },
      uLen: { value: RAIN_LENGTH_M },
      uRadius: { value: RADIUS_M },
      uColor: { value: srgb("#dbe8f2") },
      uOpacity: { value: 0.7 },
    },
    vertexShader: [
      "attribute float aEnd;",
      "uniform float uTime;",
      "uniform float uWind;",
      "uniform float uHeight;",
      "uniform float uSpeed;",
      "uniform float uLen;",
      "uniform float uRadius;",
      "varying float vAlpha;",
      "void main() {",
      "  float y = mod( position.y - uTime * uSpeed, uHeight );",
      "  float slant = uWind * 0.45;",
      "  vec3 p = vec3( position.x + slant * ( uHeight - y ), y, position.z );",
      "  p += aEnd * vec3( -slant * uLen, uLen, 0.0 );",
      "  float r = length( p.xz ) / uRadius;",
      "  vAlpha = ( 1.0 - smoothstep( 0.75, 1.0, r ) ) * smoothstep( 0.0, 4.0, y ) * ( 1.0 - smoothstep( uHeight - 12.0, uHeight, y ) );",
      "  vAlpha *= mix( 1.0, 0.15, aEnd );",
      "  gl_Position = projectionMatrix * modelViewMatrix * vec4( p, 1.0 );",
      "}",
    ].join("\n"),
    fragmentShader: [
      "uniform vec3 uColor;",
      "uniform float uOpacity;",
      "varying float vAlpha;",
      "void main() {",
      "  gl_FragColor = vec4( uColor, vAlpha * uOpacity );",
      "}",
    ].join("\n"),
  });
  const rain = new LineSegments(rainGeometry, rainMaterial);
  rain.name = "mua";
  rain.renderOrder = 4;
  rain.visible = false;
  // Hình bao tính từ vị trí gốc, còn shader đưa vệt đi xa hơn (gió, rơi): không để bị cắt nhầm khi xoay camera.
  rain.frustumCulled = false;
  group.add(rain);

  let hazard = NO_HAZARD;
  let disposed = false;
  return {
    group,
    water,
    rain,
    drawCalls: 2,
    set(h) {
      hazard = h;
      const storm = STORMS[h.storm];
      water.visible = h.water > 0;
      water.position.y = datum + h.water + WATER_VISUAL_LIFT_M;
      waterMaterial.uniforms.uWater.value = h.water;
      const streaks = Math.round(maxStreaks * storm.rain);
      rain.visible = streaks > 0;
      rain.geometry.setDrawRange(0, 2 * streaks);
      rainMaterial.uniforms.uWind.value = storm.wind;
    },
    update(elapsed) {
      waterMaterial.uniforms.uTime.value = elapsed;
      rainMaterial.uniforms.uTime.value = elapsed;
    },
    lightScale: () => 1 - STORMS[hazard.storm].dim,
    animating: () => hazard.water > 0 || hazard.storm > 0,
    dispose() {
      if (disposed) return;
      disposed = true;
      for (const o of [water, rain]) {
        o.geometry.dispose();
        o.material.dispose();
      }
      group.clear();
    },
  };
}
