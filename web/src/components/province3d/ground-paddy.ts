/**
 * Ruộng lúa chín trên đất trồng trọt của ESA WorldCover 2021 (dat-trong.png, dựng bằng data/tools/build_dat_trong_3d.py).
 * Dữ liệu chỉ cho biết đâu là đất trồng trọt. Loại cây, màu chín, bờ thửa và khóm lúa đều là minh họa.
 *
 * Tán lúa cao hơn bờ PADDY_M: với mỗi điểm trên mặt đất, dò ngược tia nhìn tới độ cao ngọn lúa rồi hỏi chỗ đó có lúa không.
 * Nhờ vậy ruộng nhô lên, thấy cả mặt bên thân lúa và bóng đổ xuống bờ mà lưới địa hình không đổi.
 */
const PADDY_M = 0.6;
/** Cạnh ô ảnh lúa (m), khớp RICE_M của build_mat_dat_3d.py. */
const RICE_M = 4;

/** Cần sẵn: uLand, uClock, uSun, uEye, hash(). Lớp ảnh lúa truyền vào qua `layer`. */
export const paddyGlsl = (layer: string) => /* glsl */ `
uniform sampler2D uField;
uniform float uClock;
const mat2 PLOT = mat2(0.906, 0.423, -0.423, 0.906);
// Thửa dài 58 m, rộng 17–31 m, xếp so le; bờ hơi cong. Trả về khoảng cách tới giữa bờ gần nhất và số hiệu thửa.
vec3 plotAt(vec2 q, vec2 bend) {
  vec2 p = PLOT * q + bend;
  float row = floor(p.y / 24.0);
  float low = row * 24.0 + (hash(vec2(row, 3.0)) - 0.5) * 7.0;
  float high = (row + 1.0) * 24.0 + (hash(vec2(row + 1.0, 3.0)) - 0.5) * 7.0;
  if (p.y < low) { high = low; row -= 1.0; low = row * 24.0 + (hash(vec2(row, 3.0)) - 0.5) * 7.0; }
  else if (p.y > high) { low = high; row += 1.0; high = (row + 1.0) * 24.0 + (hash(vec2(row + 1.0, 3.0)) - 0.5) * 7.0; }
  float x = p.x / 58.0 + hash(vec2(row, 7.0));
  float col = floor(x);
  float side = min(fract(x), 1.0 - fract(x)) * 58.0;
  return vec3(min(side, min(p.y - low, high - p.y)), col, row);
}
struct Paddy { vec3 col; vec2 slope; float cover; float verge; };
Paddy paddyAt(vec2 q, vec2 dx, vec2 dy, float px, vec3 toEye, float big, float mid, float field) {
  Paddy o;
  vec2 bend = vec2(sin(q.y / 31.0 + sin(q.x / 53.0) * 1.4), sin(q.x / 37.0 + sin(q.y / 47.0) * 1.7)) * 1.3;
  vec3 plot = plotAt(q, bend);
  // Bờ rộng 1,5–2 m, mép lúa lô nhô nhẹ theo khóm.
  float half_ = 0.86 + 0.22 * (mid - 0.5) + 0.10 * sin(dot(q, vec2(2.1, 1.7)));
  float soft = max(px * 0.6, 0.06);
  // Tia nhìn cắt mặt ngọn lúa ở đâu.
  vec2 lean = toEye.xy / max(toEye.z, 0.28) * ${PADDY_M.toFixed(2)};
  vec3 crown = plotAt(q + lean, bend);
  float inside = smoothstep(half_ - soft, half_ + soft, crown.x) * smoothstep(0.42, 0.55, field);
  float stem = smoothstep(half_ - soft, half_ + soft, plot.x) * (1.0 - inside) * smoothstep(0.42, 0.55, field);
  vec2 sunward = uSun.xy / max(uSun.z, 0.25) * ${PADDY_M.toFixed(2)};
  float shadow = smoothstep(half_ - 0.15, half_ + 0.25, plotAt(q + sunward, bend).x) * clamp(1.6 - px / 0.7, 0.0, 1.0);
  float seed = hash(crown.yz + 0.5), kind = hash(crown.zy * 1.7 + 11.0);

  vec2 at = PLOT * (q + lean);
  vec2 ax = PLOT * dx / ${RICE_M.toFixed(1)}, ay = PLOT * dy / ${RICE_M.toFixed(1)};
  vec4 r = textureGrad(uLand, vec3(at / ${RICE_M.toFixed(1)} + seed * 7.0, ${layer}), ax, ay);
  vec2 rn = r.xy * 2.0 - 1.0;
  // Vạt lúa đổ rạp sau gió bão: khóm bị kéo dài theo một hướng, mặt lúa sáng và phẳng hơn.
  float fallen = smoothstep(0.60, 0.70, big * 0.55 + mid * 0.30 + kind * 0.22);
  if (fallen > 0.01) {
    float way = seed * 6.28;
    mat2 turn = mat2(cos(way), sin(way), -sin(way), cos(way));
    vec2 pull = vec2(0.30, 1.35) / ${RICE_M.toFixed(1)};
    vec4 f = textureGrad(uLand, vec3((turn * at) * pull, ${layer}), (turn * (PLOT * dx)) * pull, (turn * (PLOT * dy)) * pull);
    r = mix(r, vec4(f.xy, f.b * 1.12, f.a), fallen);
    rn = mix(rn, vec2(cos(way), sin(way)) * 0.35 + (f.xy * 2.0 - 1.0) * 0.5, fallen);
  }
  // Mỗi thửa chín một độ; trong thửa cũng loang vàng, loang xanh.
  float ripe = clamp(0.30 + seed * 0.62 + (big - 0.5) * 0.55 + (mid - 0.5) * 0.20, 0.0, 1.0);
  vec3 leaf = mix(vec3(0.33, 0.37, 0.14), vec3(0.60, 0.48, 0.20), ripe);
  vec3 ear = mix(vec3(0.60, 0.54, 0.24), vec3(0.86, 0.64, 0.29), ripe);
  vec3 rice = mix(leaf, ear, clamp(r.a * 1.15, 0.0, 1.0)) * mix(1.0, r.b * 2.35, clamp(1.35 - px * 1.1, 0.35, 1.0));
  // Sóng gió lướt trên mặt lúa.
  float wave = textureLod(uLand, vec3((q - vec2(5.2, 2.4) * uClock) / 210.0, 0.0), 3.5).a - 0.5;
  rice *= 1.0 + wave * 0.30 * (1.0 - fallen);
  // Mặt bên của ruộng: thân lúa dựng đứng, ngọn còn vàng, gốc chìm trong bóng.
  float reed = textureGrad(uLand, vec3(vec2(at.x + at.y, 0.3) / 1.6, ${layer}), vec2(ax.x + ax.y, 0.0) * 2.0, vec2(ay.x + ay.y, 0.0) * 2.0).b * 2.3;
  float down = smoothstep(half_ + 0.05, half_ - length(lean) * 0.75, crown.x);
  vec3 stalk = mix(leaf * 0.95, leaf * 0.34, down) * mix(1.0, reed, 0.8);

  o.cover = max(inside, stem);
  o.col = mix(stalk, rice, inside / max(o.cover, 0.001));
  o.slope = (rn * PLOT) * inside * mix(0.9, 0.25, clamp(px * 2.0, 0.0, 1.0)) + vec2(wave * 0.35) * inside;
  // Bờ ruộng: cỏ xanh rậm, tối lại ở phía lúa che nắng.
  o.verge = smoothstep(0.30, 0.50, field) * (1.0 - o.cover) * (1.0 - 0.34 * shadow);
  return o;
}
`;
