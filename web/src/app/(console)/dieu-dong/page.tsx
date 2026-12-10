import type { Metadata } from "next";
import { DispatchView } from "@/components/console/dispatch-view";

export const metadata: Metadata = { title: "Điều động" };

export default function DispatchPage() {
  return <DispatchView />;
}
