import { MAP_COLORS } from "./geo";

/** Chấm mẫu trong chú giải: cùng viền trắng và viền mực ngoài như trên bản đồ. */
function Dot({ color, ring }: { color: string; ring?: string }) {
  const inner = ring ? 2.5 : 1.5;
  return (
    <span
      className="inline-block size-3 shrink-0 rounded-full"
      style={{
        background: color,
        boxShadow: `0 0 0 ${inner}px ${ring ?? "#fff"}, 0 0 0 ${inner + 1.25}px ${MAP_COLORS.ink}`,
      }}
      aria-hidden
    />
  );
}

function P1Tag() {
  return (
    <span
      className="inline-grid h-3.5 shrink-0 place-items-center rounded-[3px] px-1 text-[0.5625rem] leading-none font-bold text-white"
      style={{ background: MAP_COLORS.P1 }}
      aria-hidden
    >
      P1
    </span>
  );
}

export function MapLegend() {
  return (
    <div className="absolute bottom-8 left-3 rounded-md border border-rule bg-panel/95 px-2.5 py-2 text-xs text-ink shadow-[0_1px_3px_rgb(0_0_0/0.12)]">
      <p className="mb-1 font-semibold">Chú giải</p>
      <ul className="grid grid-cols-2 gap-x-4 gap-y-1">
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P1} />
          <P1Tag /> P1 · gắn nhãn chữ
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.CHO_NGUOI_DUYET} /> Chờ người duyệt
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P2} /> P2
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P3} /> P3
        </li>
        <li className="flex items-center gap-1.5">
          <Dot color={MAP_COLORS.P3} ring={MAP_COLORS.primary} /> Đã giao đội
        </li>
        <li className="flex items-center gap-1.5">
          <span className="inline-block size-3 shrink-0 border-2 border-white bg-ink outline-1 outline-ink" aria-hidden />
          Đội cứu hộ (tổng hợp)
        </li>
        <li className="col-span-2 flex items-center gap-1.5">
          <span
            className="inline-grid size-[1.125rem] shrink-0 place-items-center rounded-full border-[3px] bg-white text-[0.625rem] leading-none font-bold text-ink"
            style={{ borderColor: MAP_COLORS.P2, boxShadow: `0 0 0 1px ${MAP_COLORS.ink}` }}
            aria-hidden
          >
            9
          </span>
          Nhóm: số sự vụ, vòng màu theo mức cao nhất. Bấm để phóng to hoặc xem danh sách
        </li>
        <li className="col-span-2 flex items-center gap-1.5">
          <span className="inline-block size-3.5 shrink-0 rounded-full border-[1.5px] border-dashed border-ink-soft" aria-hidden />
          Vòng nét đứt = vùng người cần cứu có thể đang ở (sai số vị trí; to cỡ xã khi tin chỉ nêu xã)
        </li>
        <li className="col-span-2 flex items-center gap-1.5">
          <span
            className="inline-block h-3 w-4 shrink-0 border"
            style={{ background: "rgb(59 124 184 / 0.25)", borderColor: MAP_COLORS.floodLine }}
            aria-hidden
          />
          Vùng ngập · dữ liệu tổng hợp, không phải ranh ngập thật
        </li>
        <li className="col-span-2 text-ink-soft">Cỡ chấm theo số người đã biết</li>
      </ul>
    </div>
  );
}
