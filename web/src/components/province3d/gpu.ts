/**
 * Máy không có card đồ họa thì trình duyệt vẽ WebGL bằng CPU. Phải biết điều đó trước khi tạo bản đồ: đổi cỡ khung vẽ sau
 * khi đã dựng là quá muộn, vì những khung đầu ở độ nét đầy đủ mới là phần nặng nhất.
 */
export function drawsOnCpu(): boolean {
  const gl = document.createElement("canvas").getContext("webgl2");
  if (!gl) return false;
  const info = gl.getExtension("WEBGL_debug_renderer_info");
  const name = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
  gl.getExtension("WEBGL_lose_context")?.loseContext();
  return /swiftshader|llvmpipe|basic render|software/i.test(name);
}

/** Số điểm ảnh tối đa mỗi khung: bằng màn 1920x1080 vẽ dày 1,5 lần, mức đã đo giữ được 60 khung/giây trên RTX 4060. */
export const PIXEL_BUDGET = 2880 * 1620;

/**
 * Khử răng cưa: vẽ dày hơn màn hình khoảng 1,4 lần mỗi chiều rồi thu lại, cộng với MSAA của khung vẽ.
 * Màn to (2880x1800) vẽ dày như vậy là gấp đôi số điểm ảnh, nên phần dư bị cắt theo `PIXEL_BUDGET`, không dưới 1.
 */
export const sharpRatio = (width = window.innerWidth, height = window.innerHeight, dpr = window.devicePixelRatio) =>
  Math.min(Math.max(dpr * 1.35, 1.5), 2.1, Math.max(Math.sqrt(PIXEL_BUDGET / (width * height)), 1));
