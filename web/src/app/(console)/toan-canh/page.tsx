import type { Metadata } from "next";
import { Province3DView } from "@/components/province3d/province-3d-view";

export const metadata: Metadata = { title: "Toàn cảnh 3D Đông Hòa" };

export default function Province3DPage() {
  return <Province3DView />;
}
