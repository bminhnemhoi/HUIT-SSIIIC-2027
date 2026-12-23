import type { Metadata } from "next";
import { NationView } from "@/components/nation3d/nation-view";

export const metadata: Metadata = { title: "Bản đồ 3D cả nước" };

export default function NationPage() {
  return <NationView />;
}
