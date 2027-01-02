/**
 * Mã chống gửi trùng do trình duyệt tạo. `crypto.randomUUID` chỉ có ở địa chỉ bảo mật (https hoặc localhost), nên điện
 * thoại vào web bằng `http://` qua Wi-Fi không có hàm đó; `getRandomValues` thì ở đâu cũng có.
 */
export function newId(source: Pick<Crypto, "getRandomValues"> & Partial<Pick<Crypto, "randomUUID">> = crypto): string {
  if (source.randomUUID) return source.randomUUID();
  const b = source.getRandomValues(new Uint8Array(16));
  b[6] = (b[6]! & 0x0f) | 0x40; // phiên bản 4
  b[8] = (b[8]! & 0x3f) | 0x80;
  const hex = Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join("-");
}
