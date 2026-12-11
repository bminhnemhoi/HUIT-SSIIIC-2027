/**
 * Lớp vẽ lũ quét: một lưới 96×96 bám địa hình, độ cao mỗi đỉnh = nền + độ sâu nước từ mô phỏng ống ảo (flash-flood.ts), một lần
 * vẽ. Shader bỏ ô có độ sâu dưới ngưỡng nên chỉ thấy dòng nước thật sự; đầu dòng và chỗ chảy xiết có bọt trắng. Màu xám xanh
 * của đá và bùn, khác màu nước dâng (xanh lam) và khác các màu mức ưu tiên (đỏ, cam, vàng).
 */
import { BufferAttribute, type BufferGeometry, Mesh, PlaneGeometry, ShaderMaterial, Vector3 } from "three";
import type { Elevation } from "./elevation";
import type { HazardEvent } from "./events";
import {
  createFlashFlood,
  FLOW_DT_S,
  FLOW_GRID,
  FLOW_HALF_M,
  FLOW_TIME_SCALE,
  type FlowSim,
  MAX_FLOW_S,
  runFlow,
  sampleTerrain,
  STATIC_FLOW_S,
} from "./flash-flood";
import { hexToRgb } from "./palette";

export const FLASH_3D = { nuoc: "#566a78", bot: "#eef3f5" } as const;
/** Nhấc nhẹ khỏi nền để không chớp với đĩa nền (hai lưới khác độ phân giải). */
const LIFT_M = 0.12;
/** Độ sâu (m) dưới mức này thì không vẽ. */
const DRY_CUTOFF_M = 0.04;
const MAX_STEPS_PER_FRAME = 4;

const srgb = (hex: string) => new Vector3(...hexToRgb(hex).map((v) => v / 255));

export type FlashFloodFx = {
  mesh: Mesh<BufferGeometry, ShaderMaterial>;
  set: (e: HazardEvent) => void;
  /** `elapsed`: giây kể từ lúc cảnh hiện (như `tick`). */
  update: (elapsed: number) => void;
  setMotion: (on: boolean) => void;
  animating: () => boolean;
  drawCalls: number;
  dispose: () => void;
};

export function createFlashFloodFx({ groundY = 0 }: { groundY?: Elevation }): FlashFloodFx {
  const n = FLOW_GRID;
  const cell = (2 * FLOW_HALF_M) / n;
  const geometry = new PlaneGeometry(2 * FLOW_HALF_M - cell, 2 * FLOW_HALF_M - cell, n - 1, n - 1);
  geometry.rotateX(-Math.PI / 2);
  const pos = geometry.getAttribute("position");
  // Chỉ số đỉnh (i, j) trùng chỉ số ô (i, j): hàng theo z tăng dần, cột theo x tăng dần.
  const depthAttr = new BufferAttribute(new Float32Array(pos.count), 1);
  const speedAttr = new BufferAttribute(new Float32Array(pos.count), 1);
  geometry.setAttribute("aDepth", depthAttr);
  geometry.setAttribute("aSpeed", speedAttr);

  const material = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { uRadius: { value: FLOW_HALF_M }, uWater: { value: srgb(FLASH_3D.nuoc) }, uFoam: { value: srgb(FLASH_3D.bot) } },
    vertexShader: [
      "attribute float aDepth;",
      "attribute float aSpeed;",
      "varying float vDepth;",
      "varying float vSpeed;",
      "varying vec2 vXZ;",
      "void main() {",
      "  vDepth = aDepth;",
      "  vSpeed = aSpeed;",
      "  vXZ = position.xz;",
      "  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );",
      "}",
    ].join("\n"),
    fragmentShader: [
      "uniform float uRadius;",
      "uniform vec3 uWater;",
      "uniform vec3 uFoam;",
      "varying float vDepth;",
      "varying float vSpeed;",
      "varying vec2 vXZ;",
      "void main() {",
      `  if ( vDepth < ${DRY_CUTOFF_M.toFixed(2)} ) discard;`,
      "  float edge = 1.0 - smoothstep( 0.84, 1.0, length( vXZ ) / uRadius );",
      "  if ( edge <= 0.0 ) discard;",
      // Bọt ở mép nông và ở chỗ chảy xiết: chỉ báo thêm ngoài màu để người xem phân biệt nước chảy với nước đọng.
      "  float foam = max( 1.0 - smoothstep( 0.04, 0.35, vDepth ), smoothstep( 2.5, 7.0, vSpeed ) );",
      "  vec3 col = mix( uWater * ( 1.0 - 0.35 * smoothstep( 0.2, 2.5, vDepth ) ), uFoam, foam * 0.55 );",
      "  float a = ( 0.62 + 0.3 * smoothstep( 0.05, 0.8, vDepth ) ) * edge;",
      "  gl_FragColor = vec4( col, a );",
      "}",
    ].join("\n"),
  });
  const mesh = new Mesh(geometry, material);
  mesh.name = "lu_quet";
  mesh.renderOrder = 3;
  mesh.visible = false;
  mesh.frustumCulled = false;

  let sim: FlowSim | null = null;
  let terrain: Float32Array | null = null;
  let simTime = 0;
  let acc = 0;
  let lastElapsed = -1;
  let motion = true;
  let active: HazardEvent | null = null;
  let disposed = false;

  const upload = () => {
    if (!sim || !terrain) return;
    const sp = sim.speed();
    for (let k = 0; k < pos.count; k++) {
      const d = sim.depth[k];
      depthAttr.setX(k, d);
      speedAttr.setX(k, sp[k]);
      pos.setY(k, terrain[k] + d + LIFT_M);
    }
    depthAttr.needsUpdate = true;
    speedAttr.needsUpdate = true;
    pos.needsUpdate = true;
  };

  const restart = () => {
    if (!active || active.kind !== "lu_quet") return;
    sim = createFlashFlood(groundY, active.level);
    terrain = sampleTerrain(groundY, FLOW_GRID, FLOW_HALF_M);
    simTime = 0;
    acc = 0;
    lastElapsed = -1;
    if (!motion) {
      runFlow(sim, STATIC_FLOW_S);
      simTime = STATIC_FLOW_S;
    }
    upload();
  };

  return {
    mesh,
    drawCalls: 1,
    set(e) {
      const on = e.kind === "lu_quet";
      active = on ? e : null;
      mesh.visible = on;
      if (on) restart();
      else {
        sim = null;
        terrain = null;
      }
    },
    setMotion(on) {
      if (motion === on) return;
      motion = on;
      if (active) restart();
    },
    animating: () => active !== null && motion && simTime < MAX_FLOW_S,
    update(elapsed) {
      if (!sim || !active || !motion || simTime >= MAX_FLOW_S) {
        lastElapsed = elapsed;
        return;
      }
      // Lần gọi đầu sau khi bật: coi như bắt đầu từ lúc này. Khoảng nghỉ dài (tab ẩn) thì không tua bù.
      const dt = lastElapsed < 0 ? 0 : Math.min(0.25, Math.max(0, elapsed - lastElapsed));
      lastElapsed = elapsed;
      acc += dt * FLOW_TIME_SCALE;
      let steps = 0;
      while (acc >= FLOW_DT_S && steps < MAX_STEPS_PER_FRAME) {
        sim.step(FLOW_DT_S);
        acc -= FLOW_DT_S;
        simTime += FLOW_DT_S;
        steps++;
      }
      if (steps === MAX_STEPS_PER_FRAME) acc = 0;
      if (steps > 0) upload();
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      geometry.dispose();
      material.dispose();
    },
  };
}
