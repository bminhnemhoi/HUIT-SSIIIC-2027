import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { attachTestHook, E2E_MAP_KEY } from "../src/lib/test-hook.ts";

describe("attachTestHook (F12 T002)", () => {
  it("tắt thì không có móc", () => {
    const win = {};
    const detach = attachTestHook(win, E2E_MAP_KEY, { id: 1 }, false);
    assert.equal(E2E_MAP_KEY in win, false);
    detach();
    assert.equal(E2E_MAP_KEY in win, false);
  });

  it("bật thì gắn đúng đối tượng và gỡ khi hủy", () => {
    const win = {};
    const map = { id: 1 };
    const detach = attachTestHook(win, E2E_MAP_KEY, map, true);
    assert.equal(win[E2E_MAP_KEY], map);
    detach();
    assert.equal(E2E_MAP_KEY in win, false);
  });

  it("không gỡ nhầm bản đồ dựng lại sau", () => {
    const win = {};
    const first = { id: 1 };
    const second = { id: 2 };
    const detachFirst = attachTestHook(win, E2E_MAP_KEY, first, true);
    attachTestHook(win, E2E_MAP_KEY, second, true);
    detachFirst();
    assert.equal(win[E2E_MAP_KEY], second);
  });

  it("tên móc đúng như tasks.md của F12", () => {
    assert.equal(E2E_MAP_KEY, "__cuunanMap");
  });
});
