import type { Page } from "@playwright/test";

/**
 * Tệp thử của F05, F20, F21, tạo ngay lúc chạy: ảnh là hình màu có chữ, âm thanh là một nốt nhạc. Không dùng ảnh hay giọng
 * người thật.
 */
export interface UploadFile {
  name: string;
  mimeType: string;
  buffer: Buffer;
}

/** Ảnh JPEG vẽ bằng canvas. `noisy` thêm hạt ngẫu nhiên để tệp nặng như ảnh máy điện thoại chụp. */
export async function photo(
  page: Page,
  label: string,
  { width = 640, height = 480, hue = 210, noisy = false }: { width?: number; height?: number; hue?: number; noisy?: boolean } = {},
): Promise<UploadFile> {
  const base64 = await page.evaluate(
    ([text, w, h, color, grain]) => {
      const canvas = document.createElement("canvas");
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext("2d")!;
      ctx.fillStyle = `hsl(${color} 45% 45%)`;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 24; i++) {
        ctx.fillStyle = `hsl(${(color + i * 37) % 360} 60% ${30 + (i % 5) * 10}%)`;
        ctx.fillRect((i * w * 0.17) % w, (i * h * 0.23) % h, w * 0.2, h * 0.15);
      }
      if (grain) {
        const data = ctx.getImageData(0, 0, w, h);
        for (let i = 0; i < data.data.length; i += 4) data.data[i] ^= Math.floor(Math.random() * 64);
        ctx.putImageData(data, 0, 0);
      }
      ctx.fillStyle = "white";
      ctx.fillRect(0, h * 0.4, w, h * 0.2);
      ctx.fillStyle = "black";
      ctx.textAlign = "center";
      ctx.font = `bold ${Math.round(h * 0.08)}px sans-serif`;
      ctx.fillText(text, w / 2, h * 0.53, w * 0.95);
      return canvas.toDataURL("image/jpeg", 0.95).split(",")[1];
    },
    [label, width, height, hue, noisy] as const,
  );
  return { name: `${label}.jpg`, mimeType: "image/jpeg", buffer: Buffer.from(base64, "base64") };
}

/** Chèn EXIF có giờ chụp (và chiều ảnh, tọa độ nơi chụp) vào một ảnh JPEG, như máy điện thoại ghi. */
export function withCaptureTime(file: UploadFile, taken: Date, orientation = 1, place?: { lat: number; lon: number }): UploadFile {
  const two = (n: number) => String(n).padStart(2, "0");
  const stamp = `${taken.getFullYear()}:${two(taken.getMonth() + 1)}:${two(taken.getDate())} ${two(taken.getHours())}:${two(taken.getMinutes())}:${two(taken.getSeconds())}\0`;
  const count = place ? 3 : 2;
  const exifAt = 8 + 2 + 12 * count + 4;
  const stampAt = exifAt + 2 + 12 + 4;
  const gpsAt = stampAt + 20;
  const degreesAt = gpsAt + 2 + 12 * 4 + 4;
  const tiff = Buffer.alloc(place ? degreesAt + 48 : gpsAt);
  tiff.write("II*\0", 0, "latin1");
  tiff.writeUInt32LE(8, 4);
  const entry = (at: number, tag: number, type: number, n: number, value: number) => {
    tiff.writeUInt16LE(tag, at);
    tiff.writeUInt16LE(type, at + 2);
    tiff.writeUInt32LE(n, at + 4);
    tiff.writeUInt32LE(value, at + 8);
  };
  tiff.writeUInt16LE(count, 8);
  entry(10, 0x0112, 3, 1, orientation);
  entry(22, 0x8769, 4, 1, exifAt);
  tiff.writeUInt16LE(1, exifAt);
  entry(exifAt + 2, 0x9003, 2, 20, stampAt); // DateTimeOriginal
  tiff.write(stamp, stampAt, "latin1");
  if (place) {
    entry(34, 0x8825, 4, 1, gpsAt);
    tiff.writeUInt16LE(4, gpsAt);
    entry(gpsAt + 2, 1, 2, 2, "N".charCodeAt(0));
    entry(gpsAt + 14, 2, 5, 3, degreesAt);
    entry(gpsAt + 26, 3, 2, 2, "E".charCodeAt(0));
    entry(gpsAt + 38, 4, 5, 3, degreesAt + 24);
    [place.lat, place.lon].forEach((degrees, i) => {
      // Độ thập phân ghi ở phần "độ"; phút và giây bằng 0
      [Math.round(degrees * 1e6), 1e6, 0, 1, 0, 1].forEach((n, j) => tiff.writeUInt32LE(n, degreesAt + i * 24 + j * 4));
    });
  }
  const body = Buffer.concat([Buffer.from("Exif\0\0", "latin1"), tiff]);
  const head = Buffer.from([0xff, 0xd8, 0xff, 0xe1, (body.length + 2) >> 8, (body.length + 2) & 255]);
  return { ...file, buffer: Buffer.concat([head, body, file.buffer.subarray(2)]) };
}

/** Tệp WAV một nốt nhạc dài `seconds` giây (8 kHz, 16 bit). */
export function tone(seconds: number, note = 1): UploadFile {
  const rate = 8000;
  const n = rate * seconds;
  const wav = Buffer.alloc(44 + n * 2);
  wav.write("RIFF", 0, "latin1");
  wav.writeUInt32LE(36 + n * 2, 4);
  wav.write("WAVEfmt ", 8, "latin1");
  wav.writeUInt32LE(16, 16);
  wav.writeUInt16LE(1, 20);
  wav.writeUInt16LE(1, 22);
  wav.writeUInt32LE(rate, 24);
  wav.writeUInt32LE(rate * 2, 28);
  wav.writeUInt16LE(2, 32);
  wav.writeUInt16LE(16, 34);
  wav.write("data", 36, "latin1");
  wav.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) wav.writeInt16LE(Math.round(8000 * Math.sin((2 * Math.PI * (200 + 10 * note) * i) / rate)), 44 + i * 2);
  return { name: `ghi-am-${seconds}-giay.wav`, mimeType: "audio/wav", buffer: wav };
}
