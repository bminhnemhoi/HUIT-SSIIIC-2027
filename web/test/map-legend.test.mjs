// Chú giải bản đồ thu gọn được: mặc định thu gọn khi khung bản đồ thấp hơn khoảng 640 px (laptop 1366×768), mở khi
// đủ cao; lựa chọn của người trực được nhớ trong phiên (sessionStorage) và thắng mặc định. Chú giải luôn nằm trên dòng
// ghi công (ODbL/Protomaps/OpenStreetMap, ghi chú vùng ngập tổng hợp) để dòng đó không bị che. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import {
  LEGEND_OPEN_MIN_HEIGHT_PX,
  LEGEND_STORAGE_KEY,
  createLegendChoiceStore,
  legendBottomPx,
  legendOpen,
  readLegendChoice,
  writeLegendChoice,
} from "@/components/map/legend-state";

function memoryStorage(initial = {}) {
  const data = new Map(Object.entries(initial));
  return {
    data,
    getItem: (k) => (data.has(k) ? data.get(k) : null),
    setItem: (k, v) => data.set(k, String(v)),
  };
}
const broken = {
  getItem() {
    throw new Error("SecurityError");
  },
  setItem() {
    throw new Error("QuotaExceededError");
  },
};

describe("mặc định theo chiều cao khung bản đồ", () => {
  test("ngưỡng khoảng 640 px", () => {
    assert.equal(LEGEND_OPEN_MIN_HEIGHT_PX, 640);
  });

  test("khung thấp (laptop 1366×768) thì thu gọn, đủ cao thì mở", () => {
    assert.equal(legendOpen(null, 560), false);
    assert.equal(legendOpen(null, 639), false);
    assert.equal(legendOpen(null, 640), true);
    assert.equal(legendOpen(null, 900), true);
  });

  test("chưa đo được khung (chưa dựng xong, đang ẩn) thì thu gọn, không che bản đồ", () => {
    assert.equal(legendOpen(null, null), false);
    assert.equal(legendOpen(null, 0), false);
  });

  test("lựa chọn của người trực thắng mặc định", () => {
    assert.equal(legendOpen(true, 500), true);
    assert.equal(legendOpen(false, 900), false);
  });
});

describe("nhớ lựa chọn trong phiên", () => {
  test("đọc lại đúng lựa chọn đã ghi", () => {
    const s = memoryStorage();
    writeLegendChoice(s, true);
    assert.equal(readLegendChoice(s), true);
    writeLegendChoice(s, false);
    assert.equal(readLegendChoice(s), false);
    assert.ok(s.data.has(LEGEND_STORAGE_KEY));
  });

  test("chưa chọn, giá trị lạ, không có kho hoặc kho lỗi thì coi là chưa chọn", () => {
    assert.equal(readLegendChoice(memoryStorage()), null);
    assert.equal(readLegendChoice(memoryStorage({ [LEGEND_STORAGE_KEY]: "maybe" })), null);
    assert.equal(readLegendChoice(null), null);
    assert.equal(readLegendChoice(broken), null);
  });

  test("ghi vào kho lỗi (chế độ riêng tư) không ném lỗi", () => {
    assert.doesNotThrow(() => writeLegendChoice(broken, true));
    assert.doesNotThrow(() => writeLegendChoice(null, true));
  });
});

describe("kho lựa chọn cho React", () => {
  test("chỉ đọc kho một lần, ghi thì báo cho người nghe", () => {
    const s = memoryStorage({ [LEGEND_STORAGE_KEY]: "0" });
    let reads = 0;
    const store = createLegendChoiceStore(() => {
      reads += 1;
      return s;
    });
    assert.equal(store.get(), false);
    assert.equal(store.get(), false);
    assert.equal(reads, 1);

    let calls = 0;
    const stop = store.subscribe(() => (calls += 1));
    store.set(true);
    assert.equal(store.get(), true);
    assert.equal(readLegendChoice(s), true);
    assert.equal(calls, 1);
    stop();
    store.set(false);
    assert.equal(calls, 1);
  });

  test("không có sessionStorage thì vẫn nhớ trong bộ nhớ, nút vẫn bấm được", () => {
    const store = createLegendChoiceStore(() => broken);
    assert.equal(store.get(), null);
    store.set(true);
    assert.equal(store.get(), true);
  });
});

describe("chú giải nằm trên dòng ghi công", () => {
  test("ghi công một dòng thì giữ khoảng cách cũ 32 px", () => {
    assert.equal(legendBottomPx(null), 32);
    assert.equal(legendBottomPx(20), 32);
  });

  test("ghi công xuống dòng (khung hẹp) thì chú giải lên theo", () => {
    assert.equal(legendBottomPx(40), 48);
    assert.equal(legendBottomPx(60), 68);
  });
});
