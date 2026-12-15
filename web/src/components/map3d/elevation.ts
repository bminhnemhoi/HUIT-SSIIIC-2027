/** Độ cao theo vị trí (mét, hệ cục bộ gốc tại điểm nhấn), hoặc một số cho vùng phẳng. */
export type Elevation = number | ((x: number, z: number) => number);

export const at = (e: Elevation, x: number, z: number): number => (typeof e === "number" ? e : e(x, z));
