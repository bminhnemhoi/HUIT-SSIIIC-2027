import type { Metadata } from "next";
import { NationalMap } from "@/components/vnmap/national-map";

export const metadata: Metadata = { title: "Toàn quốc (mô phỏng)" };

export default function NationalPage() {
  return <NationalMap />;
}
