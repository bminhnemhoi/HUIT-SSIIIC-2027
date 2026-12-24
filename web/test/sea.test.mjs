import assert from "node:assert/strict";
import { test } from "node:test";
import { RIPPLE_SPAN, rippleSlopes } from "../src/components/nation3d/sea-ripple.ts";
import { parentOf, seaGrid, within } from "../src/components/nation3d/sea-tiles.ts";

test("ô nước tìm đúng chỗ của mình trong ô số liệu cha", () => {
  assert.deepEqual(parentOf(15, 26223, 14870, 13), [13, 6555, 3717]);
  assert.deepEqual(within(15, 26223, 14870, 13), [0.75, 0.5, 0.25]);
  assert.deepEqual(within(9, 401, 230, 9), [0, 0, 1]);
});

test("vân đáy rạn nối liền giữa hai ô kề nhau và giữa hai mức phóng", () => {
  const [x, , size] = seaGrid(13, 6578, 3737);
  assert.equal(seaGrid(13, 6579, 3737)[0], (x + size) % 4096);
  assert.deepEqual(seaGrid(14, 6578 * 2, 3737 * 2).slice(0, 2), seaGrid(13, 6578, 3737).slice(0, 2));
});

test("tấm sóng ghép liền bốn phía, không nghiêng về bên nào, và lần nào tính cũng như nhau", () => {
  const n = 128;
  const a = rippleSlopes(n);
  assert.deepEqual(a, rippleSlopes(n));
  const at = (x, y) => a[(((y + n) % n) * n + ((x + n) % n)) * 2] - 128;
  let [sum, sq, seam, inner] = [0, 0, 0, 0];
  for (let y = 0; y < n; y++) {
    seam += Math.abs(at(0, y) - at(-1, y));
    inner += Math.abs(at(64, y) - at(63, y));
    for (let x = 0; x < n; x++) {
      sum += at(x, y);
      sq += at(x, y) ** 2;
    }
  }
  assert.ok(Math.abs(sum / n / n) < 1, `trung bình ${sum / n / n}`);
  assert.ok(Math.sqrt(sq / n / n) > 0.6 * (127 / RIPPLE_SPAN));
  assert.ok(seam < inner * 1.6, `mép ${seam}, giữa ${inner}`);
});
