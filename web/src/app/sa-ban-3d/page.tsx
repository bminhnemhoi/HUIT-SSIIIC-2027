import "maplibre-gl/dist/maplibre-gl.css";
import "../(console)/map.css";
import "@/components/app-fonts";
import { notFound } from "next/navigation";
import { SaBanPreview } from "@/components/map3d/sa-ban-preview";

export const metadata = { title: "Sa bàn 3D (xem thử)" };

/** Trang xem thử sa bàn 3D cho người phát triển; bản dựng production trả 404 nên không lộ ra bản demo. */
export default function SaBanPreviewPage() {
  if (process.env.NODE_ENV === "production") notFound();
  return <SaBanPreview />;
}
