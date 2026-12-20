/** Bóng đổ thật: bản đồ bóng dựng một lần rồi dùng lại tới khi khung nhìn đi xa. */
export const SHADE = /* glsl */ `
uniform sampler2D uShadowMap;
uniform mat4 uShadowMat;
uniform float uShadowOn;
float shade(vec3 p) {
  if (uShadowOn < 0.5) return 1.0;
  vec3 c = (uShadowMat * vec4(p, 1.0)).xyz * 0.5 + 0.5;
  vec2 e = min(c.xy, 1.0 - c.xy);
  float inside = smoothstep(0.0, 0.04, min(e.x, e.y));
  if (inside <= 0.0 || c.z > 1.0) return 1.0;
  float size = float(textureSize(uShadowMap, 0).x);
  vec2 t = c.xy * size - 0.5;
  vec2 f = fract(t);
  ivec2 b = ivec2(floor(t));
  float s = 0.0;
  for (int y = -1; y <= 2; y++)
    for (int x = -1; x <= 2; x++) {
      float w = (x == -1 ? 1.0 - f.x : x == 2 ? f.x : 1.0) * (y == -1 ? 1.0 - f.y : y == 2 ? f.y : 1.0);
      s += w * step(c.z - 0.00035, texelFetch(uShadowMap, clamp(b + ivec2(x, y), ivec2(0), ivec2(int(size) - 1)), 0).r);
    }
  return mix(1.0, s / 9.0, inside);
}
vec3 sunlight(vec3 col, vec3 n, float sh) {
  vec3 sky = mix(vec3(0.40, 0.37, 0.33), vec3(0.50, 0.57, 0.67), n.z * 0.5 + 0.5);
  return col * (sky + vec3(1.06, 0.94, 0.76) * max(dot(n, uSun), 0.0) * sh);
}
`;
