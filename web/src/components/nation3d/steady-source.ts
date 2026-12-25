import type { Source } from "pmtiles";

const TRIES = 3;

/**
 * Thư viện PMTiles nhớ luôn lần đọc đầu tệp bị lỗi, nên mạng chớp một nhịp là cả tệp hỏng tới khi tải lại trang (núi mất vách mà
 * không báo gì). Đọc lại vài lần trước khi chịu báo lỗi. `wait`: chờ trước lần đọc lại đầu tiên (ms), lần sau gấp đôi.
 */
export function steady(source: Source, wait = 300): Source {
  return {
    getKey: () => source.getKey(),
    async getBytes(offset, length, signal, etag) {
      for (let i = 1; ; i++)
        try {
          return await source.getBytes(offset, length, signal, etag);
        } catch (e) {
          if (i === TRIES || signal?.aborted) throw e;
          if (wait) await new Promise((r) => setTimeout(r, wait * 2 ** (i - 1)));
        }
    },
  };
}
