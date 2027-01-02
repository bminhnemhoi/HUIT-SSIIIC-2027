"use client";

/**
 * Bản đồ 3D của Bàn trực và Điều động, gồm hai cảnh: Đông Hòa (có mực nước từng nhà) và cả nước. Mỗi lúc chỉ dựng một cảnh
 * vì hai cảnh cùng lúc ngốn hết bộ nhớ; ảnh của cảnh cũ nằm đè lên rồi mờ dần khi cảnh mới sẵn sàng.
 */
import type { Map as MLMap } from "maplibre-gl";
import { useCallback, useEffect, useRef, useState } from "react";
import { place } from "@/components/province3d/places";
import { cn } from "@/lib/utils";
import { NationScene } from "./nation-scene";
import { WardScene } from "./ward-scene";
import type { SceneProps } from "./marks";
import { pickScene, type DeskScene } from "./scene-pick";

const FADE_MS = 350;
/** Chờ cảnh mới vẽ đủ nhà và ảnh nền; mạng chậm thì vẫn cho người trực làm việc sau chừng này. */
const SETTLE_MS = 2500;

/** Ảnh khung hình hiện tại. Phải chép ngay trong lúc vẽ: sau đó WebGL xóa bộ đệm. */
function snap(map: MLMap): Promise<string | null> {
  return new Promise((done) => {
    const timer = window.setTimeout(() => done(null), 400);
    map.once("render", () => {
      window.clearTimeout(timer);
      const src = map.getCanvas();
      const c = document.createElement("canvas");
      c.width = Math.round(src.width / 2);
      c.height = Math.round(src.height / 2);
      c.getContext("2d")?.drawImage(src, 0, 0, c.width, c.height);
      done(c.toDataURL("image/jpeg", 0.75));
    });
    map.triggerRepaint();
  });
}

export function DeskMap3D(props: Omit<SceneProps, "onSwitch" | "onStage" | "onFail"> & { onFail: () => void }) {
  const { incidents, selectedId, routes, refocus, onFail } = props;
  const selected = incidents.find((i) => i.incident_id === selectedId) ?? null;
  const at = selected ? place(selected) : null;
  const [scene, setScene] = useState<DeskScene>(() => pickScene("ward", at, routes));
  const [old, setOld] = useState<{ src: string; leaving: boolean } | null>(null);
  const mapRef = useRef<MLMap | null>(null);
  const busy = useRef(false);
  const timer = useRef(0);

  const go = useCallback(async (next: DeskScene) => {
    if (busy.current) return;
    busy.current = true;
    const src = mapRef.current ? await snap(mapRef.current) : null;
    busy.current = false;
    window.clearTimeout(timer.current);
    setOld(src ? { src, leaving: false } : null);
    setScene(next);
  }, []);
  const onStage = useCallback((map: MLMap | null) => {
    mapRef.current = map;
    if (!map) return;
    let gone = false;
    const leave = () => {
      if (gone) return;
      gone = true;
      window.clearTimeout(timer.current);
      setOld((o) => o && { ...o, leaving: true });
      timer.current = window.setTimeout(() => setOld(null), FADE_MS);
    };
    map.once("idle", leave);
    timer.current = window.setTimeout(leave, SETTLE_MS);
  }, []);
  useEffect(() => () => window.clearTimeout(timer.current), []);

  // Chỉ xét lại khi người trực chọn việc khác (hoặc bấm lại đúng việc đó), không kéo ngược khi họ tự bấm đổi cảnh.
  const want = pickScene(scene, at, routes);
  const wantRef = useRef({ want, scene });
  useEffect(() => {
    wantRef.current = { want, scene };
  });
  const key = `${selectedId}/${at?.join() ?? ""}/${refocus}/${at ? "" : (routes?.map((r) => r.id).join() ?? "")}`;
  useEffect(() => {
    const w = wantRef.current;
    if (w.want !== w.scene) void go(w.want);
  }, [key, go]);

  const toNation = useCallback(() => void go("nation"), [go]);
  const toWard = useCallback(() => void go("ward"), [go]);
  return (
    <div className="relative size-full overflow-hidden">
      {scene === "ward" ? <WardScene {...props} onFail={onFail} onSwitch={toNation} onStage={onStage} /> : <NationScene {...props} onFail={onFail} onSwitch={toWard} onStage={onStage} />}
      {old && (
        <div className={cn("pointer-events-none absolute inset-0 z-10 transition-opacity ease-out", old.leaving && "opacity-0")} style={{ transitionDuration: `${FADE_MS}ms` }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={old.src} alt="" className="size-full" />
          <p role="status" className="absolute inset-x-0 top-14 mx-auto w-fit rounded-control border border-rule bg-panel px-3 py-2 text-ui-sm font-medium text-ink shadow-float">
            {scene === "ward" ? "Đang mở Đông Hòa" : "Đang mở bản đồ cả nước"}
          </p>
        </div>
      )}
    </div>
  );
}
