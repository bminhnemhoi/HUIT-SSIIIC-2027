/**
 * Bóng nắng hai lớp (gần thì nét, xa thì rộng) và độ khuất trời: bản đồ độ cao nhìn thẳng từ trên xuống cho biết chỗ nào
 * nằm sát tường, dưới hiên, dưới tán cây thì tối lại. Cả ba tấm dựng một lần rồi dùng lại tới khi khung nhìn đi xa.
 */
export const SHADE = /* glsl */ `
uniform sampler2D uShadowMap;
uniform sampler2D uShadowNear;
uniform sampler2D uTopMap;
uniform mat4 uShadowMat;
uniform mat4 uShadowNearMat;
uniform mat4 uTopMat;
uniform float uShadowOn;
float pcf(sampler2D map, vec3 c, float bias) {
  float size = float(textureSize(map, 0).x);
  vec2 t = c.xy * size - 0.5;
  vec2 f = fract(t);
  ivec2 b = ivec2(floor(t));
  float s = 0.0;
  for (int y = -1; y <= 2; y++)
    for (int x = -1; x <= 2; x++) {
      float w = (x == -1 ? 1.0 - f.x : x == 2 ? f.x : 1.0) * (y == -1 ? 1.0 - f.y : y == 2 ? f.y : 1.0);
      s += w * step(c.z - bias, texelFetch(map, clamp(b + ivec2(x, y), ivec2(0), ivec2(int(size) - 1)), 0).r);
    }
  return s / 9.0;
}
float insideOf(vec3 c) {
  vec2 e = min(c.xy, 1.0 - c.xy);
  return c.z > 1.0 ? 0.0 : smoothstep(0.0, 0.04, min(e.x, e.y));
}
float shade(vec3 p) {
  if (uShadowOn < 0.5) return 1.0;
  vec3 c = (uShadowNearMat * vec4(p, 1.0)).xyz * 0.5 + 0.5;
  float k = insideOf(c);
  float s = k > 0.0 ? pcf(uShadowNear, c, 0.00012) : 1.0;
  if (k > 0.999) return s;
  vec3 w = (uShadowMat * vec4(p, 1.0)).xyz * 0.5 + 0.5;
  float j = insideOf(w);
  return mix(j > 0.0 ? mix(1.0, pcf(uShadowMap, w, 0.00045), j) : 1.0, s, k);
}
/** 1 là thoáng, nhỏ dần khi bị nhà và cây vây quanh. */
float skylight(vec3 p) {
  if (uShadowOn < 0.5) return 1.0;
  vec3 c = (uTopMat * vec4(p, 1.0)).xyz * 0.5 + 0.5;
  float k = insideOf(c);
  if (k <= 0.0) return 1.0;
  float size = float(textureSize(uTopMap, 0).x);
  float turn = fract(sin(dot(floor(p.xy * 3.0), vec2(12.9898, 78.233))) * 43758.5453) * 1.2;
  float o = 0.0, sum = 0.0;
  for (int i = 0; i < 14; i++) {
    float r = sqrt((float(i) + 0.5) / 14.0);
    float a = float(i) * 2.39996 + turn;
    vec2 q = c.xy + vec2(cos(a), sin(a)) * r * 11.0 / size;
    // Chênh cao tính bằng mét: tấm này phủ 400 m chiều đứng.
    float over = (c.z - textureLod(uTopMap, q, 0.0).r) * 400.0;
    float w = 1.25 - r;
    o += w * smoothstep(0.35, 2.6, over);
    sum += w;
  }
  return mix(1.0, 1.0 - 0.62 * o / sum, k);
}
vec3 sunlit(vec3 col, vec3 n, float sh, float open) {
  vec3 sky = mix(vec3(0.33, 0.31, 0.28), vec3(0.42, 0.49, 0.60), n.z * 0.5 + 0.5) * open;
  vec3 c = col * (sky + vec3(1.22, 1.08, 0.86) * max(dot(n, uSun), 0.0) * sh);
  // Nén vùng sáng, giữ chi tiết trên mái tôn và tường trắng.
  return c / (1.0 + max(c - 0.72, 0.0) * 0.55);
}
vec3 sunlight(vec3 col, vec3 n, float sh) { return sunlit(col, n, sh, 1.0); }
`;
