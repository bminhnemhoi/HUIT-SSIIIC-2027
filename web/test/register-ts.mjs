// Cho phép kiểm thử đơn vị (node --test) nạp thẳng mã TypeScript thuần trong src/ mà không cần thêm phụ thuộc:
// Node tự bỏ chú thích kiểu; móc này chỉ dịch bí danh "@/…" và đường dẫn tương đối không có đuôi
// sang tệp .ts, giống cách Next.js phân giải. Không dùng cho .tsx (Node không đọc được JSX).
import { statSync } from "node:fs";
import { registerHooks } from "node:module";
import { fileURLToPath } from "node:url";

const SRC = new URL("../src/", import.meta.url);

function isFile(url) {
  try {
    return statSync(fileURLToPath(url)).isFile();
  } catch {
    return false;
  }
}

function withTsExtension(url) {
  if (isFile(url)) return url;
  return [`${url}.ts`, `${url}/index.ts`].find(isFile) ?? url;
}

function rewrite(specifier, parentURL) {
  if (specifier.startsWith("@/")) return withTsExtension(new URL(specifier.slice(2), SRC).href);
  if ((specifier.startsWith("./") || specifier.startsWith("../")) && parentURL?.startsWith("file:")) {
    // Chỉ đổi khi phải thêm đuôi .ts. Đường dẫn đã trỏ đúng tệp thì để nguyên: require() của gói CommonJS trong
    // node_modules không nhận URL file:.
    const url = new URL(specifier, parentURL).href;
    const ts = withTsExtension(url);
    return ts === url ? specifier : ts;
  }
  return specifier;
}

registerHooks({
  resolve(specifier, context, nextResolve) {
    const result = nextResolve(rewrite(specifier, context.parentURL), context);
    // Mã trong src/ là ES module (Next.js đóng gói); báo sẵn để Node không phải đoán rồi in cảnh báo.
    return result.url.endsWith(".ts") ? { ...result, format: "module-typescript" } : result;
  },
});
