import { API_BASE } from "@/lib/config";
import { NetworkError, requestCredentials, toApiError, type Identity } from "./client";

/** Tệp tải từ API: đọc nguyên văn để không diễn giải nội dung (JSON từng dòng không phải JSON), kèm tên máy chủ đặt. */
export interface ApiFile {
  text: string;
  filename: string | null;
  type: string;
}

export function filenameOf(disposition: string | null): string | null {
  return /filename="([^"\\/]+)"/.exec(disposition ?? "")?.[1] ?? null;
}

export async function fetchFile(path: string, identity: Identity, signal?: AbortSignal): Promise<ApiFile> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      headers: { "X-Actor-Id": identity.actorId, "X-Actor-Role": identity.role },
      credentials: await requestCredentials(),
      signal,
      cache: "no-store",
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new NetworkError();
  }
  if (!res.ok) throw await toApiError(res);
  return {
    text: await res.text(),
    filename: filenameOf(res.headers.get("content-disposition")),
    type: res.headers.get("content-type") ?? "text/plain; charset=utf-8",
  };
}

/** Lưu xuống máy người dùng. Tệp chỉ đi từ API trong máy ra ổ đĩa của máy đó, không qua dịch vụ nào. */
export function saveFile(filename: string, text: string, type: string): void {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
