/**
 * Hiệu ứng B của ảnh tỉnh (task T106, DESIGN.md mục 9, 10): nước gợn, mây và sương trôi bằng WebGL trên ảnh tĩnh, theo
 * mặt nạ riêng của từng ảnh (`public/photos/<mã>-fx.png`: đỏ là nước, lục là mây sương). Một canvas duy nhất phủ khung
 * bản đồ, chỉ vẽ trong vùng nước và mây của tỉnh đang xem, phần còn lại trong suốt nên ảnh SVG bên dưới (cùng điểm ảnh,
 * cùng chuyển động trôi chậm) vẫn là thứ người dùng thấy. Không đổi CSP, không thư viện.
 *
 * Gỡ được: `PHOTO_FX` trong photos.ts tắt toàn bộ; bỏ `fx` của một tỉnh trong data/photos/sources.json tắt tỉnh đó.
 * WebGL lỗi, máy yếu hay giảm chuyển động: không chạy, ảnh lùi về hiệu ứng A.
 */

import { TOKENS } from "@/design/tokens";

/** Khung một khung hình: hộp ảnh (đã tính trôi chậm) và hộp bao tỉnh, theo pixel CSS của canvas. */
export type FxFrame = { img: [number, number, number, number]; prov: [number, number, number, number] };

export type FxStart = {
  image: HTMLImageElement;
  mask: string;
  /** Đường tỉnh theo tọa độ thế giới và hộp ảnh theo tọa độ thế giới, để cắt mặt nạ theo hình tỉnh. */
  shape: string;
  box: [number, number, number, number];
  /** Màu cấp độ loang từ đáy (RGB 0..1), rỗng nếu cấp 0. */
  fade: [number, number, number] | null;
  /** Bản tối đang bật (đọc lại mỗi khung hình, vì người dùng có thể đổi sáng tối khi đang xem). */
  dark: () => boolean;
  /** Gọi mỗi khung hình: cập nhật ảnh SVG theo cùng nhịp trôi và trả về vị trí trên màn hình. */
  frame: (seconds: number) => FxFrame | null;
};

const VERT = `attribute vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`;

const FRAG = `precision mediump float;
uniform sampler2D photo; uniform sampler2D mask;
uniform vec2 res; uniform vec4 img; uniform vec4 prov; uniform float t;
uniform vec3 fadeC; uniform float fadeOn; uniform float shade;
float h(vec2 q){ return fract(sin(dot(q, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 q){ vec2 i = floor(q), f = fract(q); f = f*f*(3.-2.*f);
  return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 q){ float a = .5, s = 0.; for (int i = 0; i < 4; i++) { s += a*n(q); q *= 2.03; a *= .5; } return s; }
void main(){
  vec2 px = vec2(gl_FragCoord.x, res.y - gl_FragCoord.y);
  vec2 uv = (px - img.xy) / img.zw;
  if (uv.x < 0. || uv.y < 0. || uv.x > 1. || uv.y > 1.) discard;
  vec4 m = texture2D(mask, uv);
  float water = m.r, cloud = m.g;
  if (water + cloud < .02) discard;
  vec2 d = vec2(sin(uv.y*140. + t*1.7) + .6*sin(uv.x*60. - t*1.1 + uv.y*40.),
                cos(uv.y*110. - t*1.3) + .5*sin(uv.x*90. + t*.9)) * .0016 * water;
  vec3 c = texture2D(photo, uv + d).rgb * shade;
  float glint = smoothstep(.72, 1., sin(uv.x*220. + uv.y*80. + t*2.3) * sin(uv.y*160. - t*1.6)) * .07 * water;
  c += glint;
  float mist = fbm(uv*vec2(3., 5.) + vec2(t*.025, t*.006)) ;
  c = mix(c, vec3(1.), cloud * smoothstep(.35, .85, mist) * .32);
  vec2 pv = (px - prov.xy) / prov.zw;
  float fade = fadeOn * .92 * clamp(1. - (1. - pv.y) / .25, 0., 1.);
  c = mix(c, fadeC, fade);
  gl_FragColor = vec4(c, clamp(water + cloud, 0., 1.));
}`;

const FPS = 30;
const MAX_DPR = 1.5;

export function createPhotoFx(canvas: HTMLCanvasElement) {
  let gl: WebGLRenderingContext | null = null;
  let prog: WebGLProgram | null = null;
  let texPhoto: WebGLTexture | null = null;
  let texMask: WebGLTexture | null = null;
  let raf = 0;
  let run: FxStart | null = null;
  let tok = 0;
  let last = 0;
  let t0 = 0;
  let visible = true;
  let broken = false;
  const u: Record<string, WebGLUniformLocation | null> = {};

  function init(): boolean {
    if (gl) return true;
    if (broken) return false;
    gl = canvas.getContext('webgl', { premultipliedAlpha: false, antialias: false, powerPreference: 'low-power' });
    if (!gl) return fail();
    const sh = (type: number, src: string) => {
      const s = gl!.createShader(type)!;
      gl!.shaderSource(s, src);
      gl!.compileShader(s);
      return gl!.getShaderParameter(s, gl!.COMPILE_STATUS) ? s : null;
    };
    const vs = sh(gl.VERTEX_SHADER, VERT);
    const fs = sh(gl.FRAGMENT_SHADER, FRAG);
    if (!vs || !fs) return fail();
    prog = gl.createProgram()!;
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return fail();
    gl.useProgram(prog);
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'p');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    for (const k of ['photo', 'mask', 'res', 'img', 'prov', 't', 'fadeC', 'fadeOn', 'shade']) u[k] = gl.getUniformLocation(prog, k);
    gl.uniform1i(u.photo!, 0);
    gl.uniform1i(u.mask!, 1);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    canvas.addEventListener('webglcontextlost', onLost);
    return true;
  }
  function fail(): false {
    broken = true;
    gl = null;
    return false;
  }
  function onLost(e: Event) {
    e.preventDefault();
    stop();
    broken = true;
    gl = null;
  }

  function texture(unit: number, src: TexImageSource, old: WebGLTexture | null) {
    const g = gl!;
    if (old) g.deleteTexture(old);
    const tex = g.createTexture()!;
    g.activeTexture(unit);
    g.bindTexture(g.TEXTURE_2D, tex);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.LINEAR);
    g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, src);
    return tex;
  }

  /** Mặt nạ của ảnh nhân với hình tỉnh (co vào 1,2% bề ngang để mép gợn không chạm nét biên). */
  function buildMask(maskImg: HTMLImageElement, shape: string, box: [number, number, number, number]) {
    const w = maskImg.naturalWidth;
    const h = maskImg.naturalHeight;
    const c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    const x = c.getContext('2d')!;
    const kx = w / (box[2] - box[0]);
    const ky = h / (box[3] - box[1]);
    x.setTransform(kx, 0, 0, ky, -box[0] * kx, -box[1] * ky);
    const path = new Path2D(shape);
    x.fillStyle = TOKENS.dark['vnmap-mask-white'];
    x.fill(path);
    x.globalCompositeOperation = 'destination-out';
    x.lineWidth = (0.024 * w) / kx;
    x.lineJoin = 'round';
    x.stroke(path);
    x.globalCompositeOperation = 'source-in';
    x.setTransform(1, 0, 0, 1, 0, 0);
    x.drawImage(maskImg, 0, 0);
    return c;
  }

  function frame(now: number) {
    raf = requestAnimationFrame(frame);
    if (!run || !gl || !visible || document.hidden) return;
    if (now - last < 1000 / FPS - 2) return;
    last = now;
    const f = run.frame((now - t0) / 1000);
    if (!f) return;
    const dpr = Math.min(MAX_DPR, window.devicePixelRatio || 1);
    const cw = Math.round(canvas.clientWidth * dpr);
    const ch = Math.round(canvas.clientHeight * dpr);
    if (canvas.width !== cw || canvas.height !== ch) {
      canvas.width = cw;
      canvas.height = ch;
    }
    gl.viewport(0, 0, cw, ch);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform2f(u.res!, cw, ch);
    gl.uniform4f(u.img!, f.img[0] * dpr, f.img[1] * dpr, f.img[2] * dpr, f.img[3] * dpr);
    gl.uniform4f(u.prov!, f.prov[0] * dpr, f.prov[1] * dpr, f.prov[2] * dpr, f.prov[3] * dpr);
    gl.uniform1f(u.t!, (now - t0) / 1000);
    gl.uniform1f(u.shade!, run.dark() ? 0.88 : 1);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  const io = new IntersectionObserver(([e]) => (visible = !!e?.isIntersecting));
  io.observe(canvas);

  /** Bắt đầu cho một tỉnh. Trả về false nếu không chạy được (khi đó dùng hiệu ứng A). */
  async function start(opts: FxStart): Promise<boolean> {
    const my = ++tok;
    if (!init()) return false;
    const maskImg = new Image();
    maskImg.src = opts.mask;
    try {
      await maskImg.decode();
    } catch {
      return false;
    }
    if (my !== tok || !gl) return false;
    texPhoto = texture(gl.TEXTURE0, opts.image, texPhoto);
    texMask = texture(gl.TEXTURE1, buildMask(maskImg, opts.shape, opts.box), texMask);
    gl.uniform3f(u.fadeC!, ...(opts.fade ?? [0, 0, 0]));
    gl.uniform1f(u.fadeOn!, opts.fade ? 1 : 0);
    run = opts;
    t0 = performance.now();
    last = 0;
    canvas.classList.add('on');
    if (!raf) raf = requestAnimationFrame(frame);
    return true;
  }

  function stop() {
    tok++;
    run = null;
    cancelAnimationFrame(raf);
    raf = 0;
    canvas.classList.remove('on');
    if (gl) {
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
    }
  }

  return {
    start,
    stop,
    running: () => !!run,
    destroy() {
      stop();
      io.disconnect();
      canvas.removeEventListener('webglcontextlost', onLost);
    },
  };
}

/** Máy đủ khỏe để chạy hiệu ứng B: không giảm chuyển động, có nhiều nhân và RAM. */
export function canRunFx(): boolean {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return false;
  const nav = navigator as Navigator & { deviceMemory?: number };
  if ((nav.hardwareConcurrency ?? 4) <= 2) return false;
  if (nav.deviceMemory !== undefined && nav.deviceMemory < 2) return false;
  return true;
}
