/** Thước đo 0–4 m và hình người 1,6 m dựng trước nhà đang chọn, luôn quay mặt về phía mắt. */
import { BufferAttribute, BufferGeometry, DoubleSide, Mesh, ShaderMaterial, Vector3, type IUniform } from "three";

const VERT = /* glsl */ `
uniform vec3 uEye;
uniform vec3 uAt;
varying vec2 vP;
void main() {
  vec2 to = normalize(uEye.xy - uAt.xy);
  vP = vec2(position.x * 3.4, position.y * 4.6);
  gl_Position = projectionMatrix * vec4(uAt + vec3(vec2(-to.y, to.x) * vP.x, vP.y), 1.0);
}`;
const FRAG = /* glsl */ `
precision highp float;
uniform vec3 uGauge;
uniform vec3 uTint;
varying vec2 vP;
float seg(vec2 p, vec2 a, vec2 b, float r) {
  vec2 q = p - a, d = b - a;
  return length(q - d * clamp(dot(q, d) / dot(d, d), 0.0, 1.0)) - r;
}
void main() {
  float px = max(length(vec2(dFdx(vP.x), dFdy(vP.y))), 1e-4);
  // Người lớn cao 1,6 m.
  vec2 h = vP - vec2(0.75, 0.0);
  h.x = abs(h.x);
  float man = length(h - vec2(0.0, 1.47)) - 0.13;
  man = min(man, seg(h, vec2(0.08, 0.86), vec2(0.10, 1.20), 0.12));
  man = min(man, seg(h, vec2(0.09, 0.08), vec2(0.09, 0.80), 0.08));
  man = min(man, seg(h, vec2(0.25, 1.20), vec2(0.30, 0.74), 0.05));
  // Thước: mỗi khoang nửa mét đổi màu.
  float bar = max(abs(vP.x + 0.75) - 0.14, abs(vP.y - 2.0) - 2.0);
  vec3 c = mix(vec3(0.97, 0.96, 0.92), vec3(0.13, 0.14, 0.15), step(0.5, fract(vP.y)));
  float a = smoothstep(px, 0.0, bar);
  float m = smoothstep(px, 0.0, man);
  float rim = smoothstep(px, 0.0, min(man, bar) - max(0.035, px)) * (1.0 - max(a, m));
  c = mix(c, vec3(0.98, 0.97, 0.94), m);
  a = max(a, m);
  c = mix(c, vec3(0.08), rim);
  a = max(a, rim * 0.8);
  // Khoảng mực nước: dải mờ giữa hai mức, vạch đậm ở mức cao nhất.
  if (uGauge.y > 0.01) {
    float edge = smoothstep(1.7, 1.5, abs(vP.x));
    float in01 = step(uGauge.x, vP.y) * step(vP.y, uGauge.y) * edge;
    float under = step(vP.y, uGauge.x) * edge;
    float line = smoothstep(max(0.03, px) + px, max(0.03, px), abs(vP.y - uGauge.y)) * edge;
    float w = max(line, in01 * 0.42 + under * 0.62);
    c = mix(c, uTint, a > 0.0 ? max(w * 0.8, line) : 1.0);
    a = max(a, w);
  }
  a *= uGauge.z;
  if (a < 0.01) discard;
  gl_FragColor = vec4(c, a);
}`;

export function createGauge(u: Record<string, IUniform>) {
  const at = { value: new Vector3() };
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array([-0.5, 0, 0, 0.5, 0, 0, 0.5, 1, 0, -0.5, 0, 0, 0.5, 1, 0, -0.5, 1, 0]), 3));
  // Không so độ sâu: cây hay nhà bên cạnh không được che mất thước.
  const m = new ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: { ...u, uAt: at }, transparent: true, depthTest: false, depthWrite: false, side: DoubleSide });
  const mesh = new Mesh(g, m);
  mesh.frustumCulled = false;
  mesh.visible = false;
  mesh.renderOrder = 6;
  return {
    mesh,
    place: (x: number, y: number, z: number) => at.value.set(x, y, z),
    dispose() {
      g.dispose();
      m.dispose();
    },
  };
}
