/**
 * Lớp phủ nền cho ba thiên tai nằm trên mặt đất: nguy cơ sạt lở (các sườn dốc tô nâu có gạch chéo), hạn hán (đất nhạt nứt
 * thành ô đa giác) và động đất (vài vết nứt lớn tối màu). Một lưới bám địa hình, một lần vẽ, hoàn toàn trong shader; không
 * dùng WebGL ở phần dựng nên kiểm thử được trong Node. Vẽ chồng lên đĩa nền nên phải mờ dần ra rìa cùng đĩa đó.
 */
import { BufferAttribute, type BufferGeometry, Mesh, PlaneGeometry, ShaderMaterial, Vector3 } from "three";
import { at, type Elevation } from "./elevation";
import type { HazardEvent } from "./events";
import { RADIUS_M } from "./generate";
import { LANDSLIDE_3D, riskAt } from "./landslide";
import { hexToRgb } from "./palette";

/** Số ô mỗi chiều của lưới (cùng lưới với đĩa nền dốc trong build-scene để hai mặt trùng nhau). */
export const OVERLAY_GRID = 48;
/** Cùng tỷ lệ với đĩa nền để rìa mờ đúng chỗ. */
const SCALE = 1.12;
/** Nhấc nhẹ khỏi nền để không chớp (z-fighting) với đĩa nền. */
const LIFT_M = 0.05;

const srgb = (hex: string) => new Vector3(...hexToRgb(hex).map((v) => v / 255));

const MODE = { sat_lo: 1, han_han: 2, dong_dat: 3, chay_rung: 4 } as const;

export type GroundOverlay = {
  mesh: Mesh<BufferGeometry, ShaderMaterial>;
  /** `arrival`: với cháy rừng, thời điểm lửa tới (giây mô phỏng) tại (x, z). */
  set: (e: HazardEvent, arrival?: (x: number, z: number) => number) => void;
  /** Đồng hồ cháy (giây mô phỏng); chỉ có nghĩa với cháy rừng. */
  setFireClock: (t: number) => void;
  update: (elapsed: number) => void;
  drawCalls: number;
  dispose: () => void;
};

export function createGroundOverlay({ groundY = 0 }: { groundY?: Elevation }): GroundOverlay {
  const half = RADIUS_M * SCALE;
  const geometry = new PlaneGeometry(2 * half, 2 * half, OVERLAY_GRID, OVERLAY_GRID);
  geometry.rotateX(-Math.PI / 2);
  const pos = geometry.getAttribute("position");
  for (let i = 0; i < pos.count; i++) pos.setY(i, at(groundY, pos.getX(i), pos.getZ(i)) + LIFT_M);
  const riskAttr = new BufferAttribute(new Float32Array(pos.count), 1);
  geometry.setAttribute("aRisk", riskAttr);

  const material = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {
      uMode: { value: 0 },
      uLevel: { value: 0 },
      uTime: { value: 0 },
      uFire: { value: 0 },
      uRadius: { value: half },
      uSlide: { value: srgb(LANDSLIDE_3D) },
    },
    vertexShader: [
      "attribute float aRisk;",
      "varying vec2 vXZ;",
      "varying float vRisk;",
      "void main() {",
      "  vXZ = position.xz;",
      "  vRisk = aRisk;",
      "  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );",
      "}",
    ].join("\n"),
    fragmentShader: [
      "uniform float uMode;",
      "uniform float uLevel;",
      "uniform float uRadius;",
      "uniform float uFire;",
      "uniform vec3 uSlide;",
      "varying vec2 vXZ;",
      "varying float vRisk;",
      "vec2 hash2( vec2 p ) {",
      "  p = vec2( dot( p, vec2( 127.1, 311.7 ) ), dot( p, vec2( 269.5, 183.3 ) ) );",
      "  return fract( sin( p ) * 43758.5453 );",
      "}",
      // Khoảng cách tới biên ô Voronoi (F2 - F1): gần 0 ở biên, nên vết nứt là chỗ giá trị nhỏ.
      "float voronoiEdge( vec2 x ) {",
      "  vec2 n = floor( x );",
      "  vec2 f = fract( x );",
      "  float d1 = 8.0;",
      "  float d2 = 8.0;",
      "  for ( int j = -1; j <= 1; j++ ) {",
      "    for ( int i = -1; i <= 1; i++ ) {",
      "      vec2 g = vec2( float( i ), float( j ) );",
      "      vec2 r = g + hash2( n + g ) - f;",
      "      float d = dot( r, r );",
      "      if ( d < d1 ) { d2 = d1; d1 = d; } else if ( d < d2 ) { d2 = d; }",
      "    }",
      "  }",
      "  return sqrt( d2 ) - sqrt( d1 );",
      "}",
      "float valueNoise( vec2 p ) {",
      "  vec2 i = floor( p );",
      "  vec2 f = fract( p );",
      "  vec2 u = f * f * ( 3.0 - 2.0 * f );",
      "  float a = hash2( i ).x;",
      "  float b = hash2( i + vec2( 1.0, 0.0 ) ).x;",
      "  float c = hash2( i + vec2( 0.0, 1.0 ) ).x;",
      "  float d = hash2( i + vec2( 1.0, 1.0 ) ).x;",
      "  return mix( mix( a, b, u.x ), mix( c, d, u.x ), u.y );",
      "}",
      "void main() {",
      "  float edge = 1.0 - smoothstep( 0.84, 1.0, length( vXZ ) / uRadius );",
      "  if ( edge <= 0.0 ) discard;",
      "  vec4 col = vec4( 0.0 );",
      "  if ( uMode < 1.5 ) {",
      // Nguy cơ sạt lở: nâu đất, thêm gạch chéo để không chỉ phân biệt bằng màu.
      "    float hatch = step( 0.5, fract( ( vXZ.x + vXZ.y ) * 0.18 ) );",
      "    col = vec4( uSlide * ( 0.8 + 0.35 * hatch ), vRisk * ( 0.5 + 0.25 * hatch ) );",
      "  } else if ( uMode < 2.5 ) {",
      // Hạn hán: bụi đất nhạt và nứt thành ô đa giác cỡ 20 m, nứt đậm dần theo mức.
      "    float e = voronoiEdge( vXZ * 0.05 );",
      "    float crack = 1.0 - smoothstep( 0.0, 0.05 + 0.05 * uLevel, e );",
      "    vec3 dust = vec3( 0.80, 0.72, 0.55 );",
      "    col = vec4( mix( dust, vec3( 0.30, 0.22, 0.15 ), crack ), uLevel * ( 0.32 + 0.55 * crack ) );",
      "  } else if ( uMode > 3.5 ) {",
      // Cháy rừng: sau mặt lửa đất thành tro sẫm; ngay mặt lửa có dải sáng cam. vRisk là thời điểm lửa tới (giây mô phỏng).
      "    float burnt = smoothstep( vRisk, vRisk + 8.0, uFire );",
      "    float front = smoothstep( vRisk - 2.0, vRisk, uFire ) * ( 1.0 - smoothstep( vRisk, vRisk + 7.0, uFire ) );",
      "    vec3 ash = vec3( 0.13, 0.11, 0.10 );",
      "    vec3 glow = vec3( 1.0, 0.42, 0.08 );",
      "    col = vec4( mix( ash, glow, front ), max( burnt * 0.78, front * 0.8 ) );",
      "  } else {",
      // Động đất: ô lớn cỡ 55 m, chỉ giữ một số biên (mặt nạ nhiễu) nên thành vài vết nứt dài, rộng dần theo mức.
      "    float e = voronoiEdge( vXZ * 0.018 );",
      "    float mask = smoothstep( 0.42, 0.72, valueNoise( vXZ * 0.022 + 3.7 ) );",
      "    float crack = ( 1.0 - smoothstep( 0.0, 0.012 + 0.03 * uLevel, e ) ) * mask;",
      "    col = vec4( vec3( 0.12, 0.09, 0.07 ), crack * 0.92 );",
      "  }",
      "  if ( col.a <= 0.01 ) discard;",
      "  gl_FragColor = vec4( col.rgb, col.a * edge );",
      "}",
    ].join("\n"),
  });

  const mesh = new Mesh(geometry, material);
  mesh.name = "nen_phu";
  mesh.renderOrder = 2;
  mesh.visible = false;
  mesh.frustumCulled = false;

  let disposed = false;
  return {
    mesh,
    drawCalls: 1,
    setFireClock(t) {
      material.uniforms.uFire.value = t;
    },
    set(e, arrival) {
      const mode = e.kind === "sat_lo" || e.kind === "han_han" || e.kind === "dong_dat" || e.kind === "chay_rung" ? MODE[e.kind] : 0;
      material.uniforms.uMode.value = mode;
      material.uniforms.uLevel.value = e.level / 3;
      let any = false;
      for (let i = 0; i < pos.count; i++) {
        const r =
          e.kind === "sat_lo"
            ? riskAt(groundY, pos.getX(i), pos.getZ(i), e.level)
            : e.kind === "chay_rung" && arrival
              ? arrival(pos.getX(i), pos.getZ(i))
              : 0;
        riskAttr.setX(i, r);
        if (r > 0.01) any = true;
      }
      riskAttr.needsUpdate = true;
      // Sạt lở mà nền phẳng thì không có sườn nào để tô: không vẽ.
      mesh.visible = mode === 1 ? any : mode !== 0;
    },
    update(elapsed) {
      material.uniforms.uTime.value = elapsed;
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      geometry.dispose();
      material.dispose();
    },
  };
}
