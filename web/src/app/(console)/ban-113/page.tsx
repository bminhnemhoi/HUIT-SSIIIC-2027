import type { Metadata } from "next";
import { Desk113View } from "@/components/console/desk-113-view";

export const metadata: Metadata = { title: "Bàn 113 (mô phỏng)" };

export default function Desk113Page() {
  return <Desk113View />;
}
