import assert from "node:assert/strict";
import { test } from "node:test";
import { groupPins, pinKey, pinsOf } from "../src/components/desk3d/pins.ts";

const BOX = [109, 12.8, 109.5, 13.2];
const inc = (id, lon, lat, more = {}) => ({ incident_id: id, state: "TRIAGED", priority: "P3", location: { lon, lat, commune: "Phường Hòa Hiệp" }, ...more });
const flat = ([x, y]) => ({ x: x * 1000, y: y * 1000 });

test("only incidents with a position inside the 3D area get a pin", () => {
  const pins = pinsOf([inc("a", 109.3, 13), inc("b", 105.8, 21), inc("c", null, null)], BOX);
  assert.deepEqual(pins.map((p) => p.id), ["a"]);
});

test("a pin never shows the machine's level before the officer's own assessment", () => {
  assert.equal(pinKey(inc("a", 109.3, 13, { priority: "P1", blind_pending: true })), "none");
  assert.equal(pinKey(inc("a", 109.3, 13, { priority: "P1" })), "P1");
});

test("close pins merge under the most urgent one and keep its place", () => {
  const pins = pinsOf([inc("low", 109.3, 13), inc("top", 109.31, 13, { priority: "P1" }), inc("far", 109.45, 13)], BOX);
  const groups = groupPins(pins, flat, null);
  assert.equal(groups.length, 2);
  assert.deepEqual(groups[0], { ids: ["top", "low"], at: [109.31, 13], key: "P1", label: "Phường Hòa Hiệp", exact: false });
});

test("the selected pin always stands on its own", () => {
  const pins = pinsOf([inc("a", 109.3, 13), inc("b", 109.301, 13), inc("c", 109.302, 13)], BOX);
  const groups = groupPins(pins, flat, "b");
  assert.ok(groups.some((g) => g.ids.length === 1 && g.ids[0] === "b"));
  assert.equal(groups.flatMap((g) => g.ids).length, 3);
});

test("a pin is exact only when the incident has a precise position", () => {
  const at = { lon: 109.3, lat: 13, commune: "Phường Hòa Hiệp" };
  const [near, rough] = pinsOf([inc("a", 109.3, 13, { location: { ...at, precise: true } }), inc("b", 109.3, 13)], BOX);
  assert.deepEqual([near.exact, rough.exact], [true, false]);
});
