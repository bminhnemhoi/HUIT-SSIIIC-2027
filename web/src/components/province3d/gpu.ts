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
