import type { Metadata } from "next";
import { ProvinceView } from "@/components/atlas/province-view";

export const metadata: Metadata = { title: "Tổng quan theo xã" };

export default function ProvincePage() {
  return <ProvinceView />;
}
