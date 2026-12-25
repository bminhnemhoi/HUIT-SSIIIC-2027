import type { Metadata } from "next";
import { ProvinceView } from "@/components/atlas/province-view";

export const metadata: Metadata = { title: "Trung tâm tỉnh (mô phỏng)" };

export default function ProvincePage() {
  return <ProvinceView />;
}
