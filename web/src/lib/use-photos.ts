"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { newId } from "@/lib/new-id";
import { MAX_PHOTOS, PhotoError, preparePhoto, PROBLEM_VI, uploadPhoto } from "@/lib/photo";

/** Bấm gửi mà ảnh chưa lên xong thì chờ tối đa bấy nhiêu rồi gửi phần chữ [Mục tiêu]. */
export const PHOTO_WAIT_MS = 8000;

/** Máy chủ giữ tạm ảnh 30 phút (`store/staged.py`); ảnh tải lên lâu hơn mức này thì tải lại trước khi gửi [Mục tiêu]. */
const STALE_MS = 25 * 60 * 1000;

export interface Photo {
  key: string;
  /** Ảnh xem trước; `null` khi đang đọc tệp, hoặc ảnh có từ trước lần tải lại trang. */
  url: string | null;
  state: "dang_tai" | "da_tai" | "chua_tai_duoc";
  /** Mã máy chủ trả khi tải lên xong. */
  id: string | null;
}

interface Job {
  file: File;
  blob: Blob | null;
  id: string | null;
  /** Lúc tải lên xong. */
  at: number;
  abort: AbortController;
  running: Promise<void>;
}

/**
 * Ảnh của một bản nháp. Tải lên ngay khi chọn, trong lúc người dân còn đang gõ, nên lúc bấm gửi thường không phải chờ.
 * `collect` không bao giờ ném lỗi: ảnh nào chưa lên được thì thiếu ảnh đó.
 */
export function usePhotos() {
  const [photos, setPhotos] = useState<Photo[]>([]);
  const [note, setNote] = useState<string | null>(null);
  const jobs = useRef(new Map<string, Job>());
  const list = useRef<Photo[]>([]);

  const change = useCallback((next: (now: Photo[]) => Photo[]) => {
    list.current = next(list.current);
    setPhotos(list.current);
  }, []);

  const drop = useCallback(
    (key: string) => {
      jobs.current.get(key)?.abort.abort();
      jobs.current.delete(key);
      const url = list.current.find((p) => p.key === key)?.url;
      if (url) URL.revokeObjectURL(url);
      change((now) => now.filter((p) => p.key !== key));
    },
    [change],
  );

  const run = useCallback(
    async (key: string, job: Job) => {
      const update = (part: Partial<Photo>) => change((now) => now.map((p) => (p.key === key ? { ...p, ...part } : p)));
      const gone = () => jobs.current.get(key) !== job;
      update({ state: "dang_tai" });
      try {
        if (!job.blob) {
          job.blob = await preparePhoto(job.file);
          if (gone()) return;
          update({ url: URL.createObjectURL(job.blob) });
        }
        job.id = await uploadPhoto(job.blob, job.abort.signal);
        job.at = Date.now();
        if (gone()) return;
        if (list.current.some((p) => p.key !== key && p.id === job.id)) {
          drop(key); // chọn trùng một ảnh: máy chủ chỉ nhận một, để lại thì biên nhận đếm thiếu
          setNote("Ảnh này bạn đã chọn rồi.");
        } else update({ state: "da_tai", id: job.id });
      } catch (err) {
        if (gone()) return;
        if (err instanceof PhotoError) {
          drop(key);
          setNote(PROBLEM_VI[err.problem]);
        } else update({ state: "chua_tai_duoc" });
      }
    },
    [change, drop],
  );

  const start = useCallback(
    (key: string, file: File, blob: Blob | null) => {
      const job: Job = { file, blob, id: null, at: 0, abort: new AbortController(), running: Promise.resolve() };
      jobs.current.set(key, job);
      job.running = run(key, job);
      return job.running;
    },
    [run],
  );

  const add = useCallback(
    (files: File[]) => {
      const room = MAX_PHOTOS - list.current.length;
      setNote(files.length > room ? `Mỗi tin kèm tối đa ${MAX_PHOTOS} ảnh, chỉ lấy ${room} ảnh đầu.` : null);
      for (const file of files.slice(0, room)) {
        const key = newId();
        change((now) => [...now, { key, url: null, state: "dang_tai", id: null }]);
        void start(key, file, null);
      }
    },
    [change, start],
  );

  const retry = useCallback(
    (key: string) => {
      const job = jobs.current.get(key);
      if (job && !job.id) void start(key, job.file, job.blob);
    },
    [start],
  );

  const remove = useCallback(
    (key: string) => {
      setNote(null);
      drop(key);
    },
    [drop],
  );

  /** Bỏ ảnh khỏi form sau khi gửi, trừ ảnh `keep` giữ lại. Trả số ảnh còn lại. */
  const clear = useCallback(
    (keep: (photo: Photo) => boolean = () => false): number => {
      for (const p of list.current) if (!keep(p)) drop(p.key);
      setNote(null);
      return list.current.length;
    },
    [drop],
  );

  /** Ảnh đã tải lên trước khi trang bị tải lại: còn mã, không còn hình xem trước. */
  const restore = useCallback(
    (ids: string[]) => change(() => ids.slice(0, MAX_PHOTOS).map((id) => ({ key: id, url: null, state: "da_tai", id }))),
    [change],
  );

  /** Mã các ảnh đã lên tới máy chủ, theo thứ tự chọn. Ảnh hỏng được thử lại một lần; quá giờ chờ thì thôi, tin đi trước. */
  const collect = useCallback(async (): Promise<string[]> => {
    for (const [key, job] of [...jobs.current]) if (job.id && Date.now() - job.at > STALE_MS) void start(key, job.file, job.blob);
    for (const p of list.current) if (p.state === "chua_tai_duoc") retry(p.key);
    const waiting = [...jobs.current.values()].filter((j) => !j.id);
    if (waiting.length) {
      let timer = 0;
      const timeUp = new Promise<void>((done) => (timer = window.setTimeout(done, PHOTO_WAIT_MS)));
      await Promise.race([Promise.all(waiting.map((j) => j.running)), timeUp]);
      window.clearTimeout(timer);
      for (const j of waiting) if (!j.id) j.abort.abort(); // nhường đường truyền cho phần chữ
    }
    return list.current.flatMap((p) => p.id ?? []);
  }, [retry, start]);

  useEffect(() => {
    const live = jobs.current;
    return () => {
      for (const job of live.values()) job.abort.abort();
      for (const p of list.current) if (p.url) URL.revokeObjectURL(p.url);
    };
  }, []);

  return { photos, note, add, retry, remove, clear, restore, collect };
}
