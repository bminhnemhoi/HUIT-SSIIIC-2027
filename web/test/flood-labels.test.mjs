import assert from "node:assert/strict";
import { test } from "node:test";
import { placeFloodLabels } from "../src/components/map/flood-labels.ts";

const view = { x0: 0, y0: 0, x1: 800, y1: 600 };
const zone = { id: 0, code: "a", box: { x0: 380, y0: 280, x1: 420, y1: 320 }, w: 90 };

test("nhãn ngập tránh biểu tượng, tránh nhau, và bỏ khi hết chỗ", () => {
  const [free] = placeFloodLabels([zone], [], view);
  assert.ok(free.y < 280);
  // Có đội nằm phía trên thì nhãn xuống dưới.
  const [down] = placeFloodLabels([zone], [{ x0: 390, y0: 250, x1: 420, y1: 278 }], view);
  assert.ok(down.y > 320);
  const two = placeFloodLabels([zone, { ...zone, id: 1 }], [], view);
  assert.equal(two.length, 2);
  assert.notDeepEqual([two[0].x, two[0].y], [two[1].x, two[1].y]);
  assert.equal(placeFloodLabels([zone], [view], view).length, 0);
  assert.equal(placeFloodLabels([{ ...zone, box: { x0: 900, y0: 0, x1: 950, y1: 50 } }], [], view).length, 0);
});
