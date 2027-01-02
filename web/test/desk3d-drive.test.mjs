import assert from "node:assert/strict";
import { test } from "node:test";

const { withDrives, pointAlong, DRIVE_PACE } = await import("../src/components/desk3d/drive.ts");

const route = (id, team, more = {}) => ({ id, team, from: [109, 13], to: [109.1, 13], on: true, focus: false, approved: true, ...more });
const order = (incident_id, team_id, eta_minutes) => ({ incident_id, team_id, eta_minutes });

test("a team only drives to its earliest stop, at the stated pace", () => {
  const plan = { assignments: [order("b", "t1", 30), order("a", "t1", 10)], support_assignments: [order("a", "t2", 12)] };
  const out = withDrives(plan, [route("a", "t1"), route("b", "t1"), route("a", "t2")], 5);
  assert.deepEqual(out.map((r) => r.drive), [{ startedAt: 5, ms: 600_000 / DRIVE_PACE }, undefined, { startedAt: 5, ms: 720_000 / DRIVE_PACE }]);
});

test("no drive without an approval seen here, across a closure, or on an outdated route", () => {
  const plan = { assignments: [order("a", "t1", 10)] };
  assert.equal(withDrives(plan, [route("a", "t1")], undefined)[0].drive, undefined);
  assert.equal(withDrives(plan, [route("a", "t1", { crosses: true })], 5)[0].drive, undefined);
  assert.equal(withDrives(plan, [route("a", "t1", { outdated: true })], 5)[0].drive, undefined);
});

test("the simulated mark follows the drawn path and stops at its end", () => {
  const r = { from: [0, 0], to: [2, 2], path: [[0, 0], [2, 0], [2, 2]] };
  assert.deepEqual(pointAlong(r, 0), [0, 0]);
  assert.ok(Math.hypot(pointAlong(r, 0.5)[0] - 2, pointAlong(r, 0.5)[1]) < 1e-3);
  assert.deepEqual(pointAlong(r, 3), [2, 2]);
});
