/**
 * Hỏi card đồ họa một giá trị (`gl.getParameter`) là bắt CPU đứng chờ card làm xong mọi lệnh trước đó: lúc kéo bản đồ mất tới 80 ms một khung hình.
 * Hai chỗ dưới đây trả lời thay card.
 */
import type { WebGLRenderer } from "three";

type State = { pixelStorei(name: number, value: number): void };

/**
 * three.js hỏi năm thông số nạp ảnh trước mỗi lần chép ảnh lên card, trừ khi chính nó vừa đặt. `resetState` xóa trí nhớ đó mỗi khung hình,
 * nên đặt lại về mặc định của WebGL (MapLibre không đổi các thông số này). Gọi sau `resetState`, trước khi nạp ảnh.
 */
export function knowUnpack(renderer: WebGLRenderer) {
  const gl = renderer.getContext() as WebGL2RenderingContext;
  const state = renderer.state as unknown as State;
  for (const name of [gl.UNPACK_ROW_LENGTH, gl.UNPACK_IMAGE_HEIGHT, gl.UNPACK_SKIP_PIXELS, gl.UNPACK_SKIP_ROWS, gl.UNPACK_SKIP_IMAGES]) state.pixelStorei(name, 0);
}

type Ranged = Pick<WebGL2RenderingContext, "depthRange" | "getParameter" | "DEPTH_RANGE">;
const ranges = new WeakMap<Ranged, [number, number]>();
/** Dải độ sâu đang đặt. Lần đầu phải hỏi card; từ đó ghi nhớ mỗi lần ai đó đặt lại, kể cả MapLibre. */
export function depthRangeOf(gl: Ranged): [number, number] {
  const known = ranges.get(gl);
  if (known) return known;
  const [a, b] = gl.getParameter(gl.DEPTH_RANGE) as Float32Array;
  const now: [number, number] = [a, b];
  ranges.set(gl, now);
  const set = gl.depthRange;
  gl.depthRange = (near, far) => {
    [now[0], now[1]] = [near, far];
    set.call(gl, near, far);
  };
  return now;
}
