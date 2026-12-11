/**
 * Lớp vẽ cháy rừng: ngọn lửa (nón chớp tắt) trên cây đang cháy, khói bốc lên từ một phần số cây đó, và đổi màu cây, nhà theo
 * trạng thái (chưa cháy, đang cháy ngả cam, cháy trụi thành than). Lửa và khói mỗi thứ một lần vẽ (InstancedMesh, tối đa
 * MAX_FLAMES, MAX_SMOKE), chớp và bay hoàn toàn trong shader nên mỗi khung chỉ phải cập nhật ma trận của cây đang cháy.
 * Màu lửa buộc phải cam nên luôn đi kèm khói và chữ mô tả; không dùng màu làm tín hiệu duy nhất.
 */
import {
  BufferGeometry,
  Color,
  ConeGeometry,
  IcosahedronGeometry,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  type Mesh,
  ShaderMaterial,
} from "three";
import { at, type Elevation } from "./elevation";
import type { HazardEvent } from "./events";
import { createFireField, FIRE_3D, FIRE_TIME_SCALE, type FireField, STATIC_FIRE_S, treeState } from "./fire";
import type { SceneObject } from "./generate";

export const MAX_FLAMES = 240;
export const MAX_SMOKE = 120;
/** Mỗi cây đang cháy cho một ngọn lửa; cứ bấy nhiêu cây đang cháy mới có một cụm khói. */
const SMOKE_EVERY = 2;
const EMBER_MIX = 0.55;
const CHAR_MIX = 0.88;

export type Burnable = { mesh: InstancedMesh; base: Color[]; objects: readonly SceneObject[]; tree: boolean };

export type FireFx = {
  flames: Mesh;
  smoke: Mesh;
  set: (e: HazardEvent) => void;
  update: (elapsed: number) => void;
  setMotion: (on: boolean) => void;
  animating: () => boolean;
  /** Đồng hồ cháy (giây mô phỏng) cho lớp phủ nền. */
  clock: () => number;
  /** Vẽ lại màu theo trạng thái hiện tại (sau khi nơi khác ghi đè màu thể hiện). */
  reapply: () => void;
  field: () => FireField | null;
  drawCalls: number;
  dispose: () => void;
};

const flameMaterial = () =>
  new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { uTime: { value: 0 } },
    vertexShader: [
      "attribute float aPhase;",
      "uniform float uTime;",
      "varying float vH;",
      "void main() {",
      "  vH = position.y;",
      "  float flick = 0.82 + 0.18 * sin( uTime * 9.0 + aPhase * 6.2831 ) + 0.08 * sin( uTime * 17.0 + aPhase * 12.0 );",
      "  vec3 p = position;",
      "  p.y *= flick;",
      "  p.x += 0.07 * sin( uTime * 7.0 + aPhase * 9.0 ) * vH;",
      "  gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4( p, 1.0 );",
      "}",
    ].join("\n"),
    fragmentShader: [
      "varying float vH;",
      "void main() {",
      "  vec3 col = mix( vec3( 1.0, 0.86, 0.25 ), vec3( 0.95, 0.30, 0.06 ), smoothstep( 0.0, 1.0, vH ) );",
      "  gl_FragColor = vec4( col, 0.92 - 0.35 * vH );",
      "}",
    ].join("\n"),
  });

const smokeMaterial = () =>
  new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { uTime: { value: 0 } },
    vertexShader: [
      "attribute float aPhase;",
      "uniform float uTime;",
      "varying float vA;",
      "void main() {",
      "  float t = fract( uTime * 0.12 + aPhase );",
      "  float r = 3.5 + t * 11.0;",
      "  vec3 p = position * r + vec3( t * 22.0, 6.0 + t * 48.0, 0.0 );",
      "  vA = 0.5 * ( 1.0 - t ) * smoothstep( 0.0, 0.12, t );",
      "  gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4( p, 1.0 );",
      "}",
    ].join("\n"),
    fragmentShader: ["varying float vA;", "void main() {", "  gl_FragColor = vec4( vec3( 0.30, 0.30, 0.32 ), vA );", "}"].join("\n"),
  });

export function createFireFx({ groundY = 0, getBurnables }: { groundY?: Elevation; getBurnables: () => readonly Burnable[] }): FireFx {
  const flameGeo = new ConeGeometry(0.5, 1, 7, 1, true);
  flameGeo.translate(0, 0.5, 0);
  const flamePhase = new InstancedBufferAttribute(new Float32Array(MAX_FLAMES), 1);
  flameGeo.setAttribute("aPhase", flamePhase);
  const flameMat = flameMaterial();
  const flames = new InstancedMesh(flameGeo, flameMat, MAX_FLAMES);
  flames.name = "lua";
  flames.renderOrder = 4;
  flames.visible = false;
  flames.frustumCulled = false;
  flames.count = 0;

  const smokeGeo = new IcosahedronGeometry(1, 0) as BufferGeometry;
  const smokePhase = new InstancedBufferAttribute(new Float32Array(MAX_SMOKE), 1);
  smokeGeo.setAttribute("aPhase", smokePhase);
  const smokeMat = smokeMaterial();
  const smoke = new InstancedMesh(smokeGeo, smokeMat, MAX_SMOKE);
  smoke.name = "khoi";
  smoke.renderOrder = 5;
  smoke.visible = false;
  smoke.frustumCulled = false;
  smoke.count = 0;

  const ember = new Color(FIRE_3D.lua);
  const charred = new Color(FIRE_3D.chay);
  const tmp = new Color();
  const m = new Matrix4();

  let field: FireField | null = null;
  let burnables: readonly Burnable[] = [];
  let arrivals: Float32Array[] = [];
  let states: Int8Array[] = [];
  let simTime = 0;
  let lastElapsed = -1;
  let motion = true;
  let active = false;
  let disposed = false;

  const restoreColors = () => {
    for (const b of burnables) {
      b.base.forEach((c, i) => b.mesh.setColorAt(i, c));
      if (b.mesh.instanceColor) b.mesh.instanceColor.needsUpdate = true;
    }
  };

  const refresh = () => {
    if (!field) return;
    let nFlames = 0;
    let nSmoke = 0;
    burnables.forEach((b, bi) => {
      let dirty = false;
      b.objects.forEach((o, i) => {
        const s = treeState(simTime, arrivals[bi][i]);
        if (s !== states[bi][i]) {
          states[bi][i] = s;
          tmp.copy(b.base[i]);
          if (s === 1) tmp.lerp(ember, EMBER_MIX);
          else if (s === 2) tmp.lerp(charred, CHAR_MIX);
          b.mesh.setColorAt(i, tmp);
          dirty = true;
        }
        // Ngọn lửa và khói chỉ lấy từ tán cây (mỗi cây một lần), không lấy từ thân.
        if (s === 1 && b.tree && b.mesh.name === "tan_cay" && nFlames < MAX_FLAMES) {
          const y = at(groundY, o.x, o.z);
          m.makeScale(o.w * 0.75, o.h * 0.8, o.d * 0.75).setPosition(o.x, y + o.h * 0.12, o.z);
          flames.setMatrixAt(nFlames, m);
          const ph = ((i * 2654435761) >>> 0) / 4294967296;
          flamePhase.setX(nFlames, ph);
          nFlames++;
          if (nFlames % SMOKE_EVERY === 0 && nSmoke < MAX_SMOKE) {
            m.makeTranslation(o.x, y + o.h * 0.7, o.z);
            smoke.setMatrixAt(nSmoke, m);
            smokePhase.setX(nSmoke, ph);
            nSmoke++;
          }
        }
      });
      if (dirty && b.mesh.instanceColor) b.mesh.instanceColor.needsUpdate = true;
    });
    flames.count = nFlames;
    smoke.count = nSmoke;
    flames.instanceMatrix.needsUpdate = true;
    smoke.instanceMatrix.needsUpdate = true;
    flamePhase.needsUpdate = true;
    smokePhase.needsUpdate = true;
  };

  const start = (level: HazardEvent["level"]) => {
    field = createFireField(groundY, level);
    const f = field;
    burnables = getBurnables();
    arrivals = burnables.map((b) => Float32Array.from(b.objects, (o) => f.arrival(o.x, o.z)));
    states = burnables.map((b) => new Int8Array(b.objects.length).fill(-1));
    simTime = motion ? 0 : STATIC_FIRE_S;
    lastElapsed = -1;
    refresh();
  };

  const stop = () => {
    if (!active) return;
    active = false;
    restoreColors();
    field = null;
    flames.visible = false;
    smoke.visible = false;
    flames.count = 0;
    smoke.count = 0;
  };

  return {
    flames,
    smoke,
    drawCalls: 2,
    set(e) {
      if (e.kind !== "chay_rung") {
        stop();
        return;
      }
      if (active) restoreColors();
      active = true;
      flames.visible = true;
      smoke.visible = true;
      start(e.level);
    },
    setMotion(on) {
      if (motion === on) return;
      motion = on;
      if (active && field) {
        simTime = on ? 0 : STATIC_FIRE_S;
        lastElapsed = -1;
        states.forEach((s) => s.fill(-1));
        refresh();
      }
    },
    animating: () => active && motion && field !== null && simTime < field.endS,
    clock: () => simTime,
    reapply() {
      if (!active || !field) return;
      states.forEach((s) => s.fill(-1));
      refresh();
    },
    field: () => field,
    update(elapsed) {
      flameMat.uniforms.uTime.value = elapsed;
      smokeMat.uniforms.uTime.value = elapsed;
      if (!active || !field || !motion || simTime >= field.endS) {
        lastElapsed = elapsed;
        return;
      }
      const dt = lastElapsed < 0 ? 0 : Math.min(0.25, Math.max(0, elapsed - lastElapsed));
      lastElapsed = elapsed;
      simTime = Math.min(field.endS, simTime + dt * FIRE_TIME_SCALE);
      refresh();
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      flameGeo.dispose();
      smokeGeo.dispose();
      flameMat.dispose();
      smokeMat.dispose();
      flames.dispose();
      smoke.dispose();
    },
  };
}

