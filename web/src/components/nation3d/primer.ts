import { BufferAttribute, type BufferGeometry } from "three";

/** Khối mồi để biên dịch sớm. three.js chọn chương trình theo việc khối có vị trí, pháp tuyến hay không, nên phải khai đúng như khối thật. */
export const primer = <G extends BufferGeometry>(g: G, normal: boolean): G => {
  for (const name of normal ? ["position", "normal"] : ["position"]) g.setAttribute(name, new BufferAttribute(new Float32Array(9), 3));
  return g;
};
