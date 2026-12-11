import type { Metadata } from "next";
import { AtlasView } from "@/components/atlas/atlas-view";

export const metadata: Metadata = { title: "Atlas cả nước (mô phỏng)" };

export default function AtlasPage() {
  return <AtlasView />;
}
