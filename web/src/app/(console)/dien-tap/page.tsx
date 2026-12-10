import type { Metadata } from "next";
import { ReplayView } from "@/components/console/replay-view";

export const metadata: Metadata = { title: "Diễn tập" };

export default function ReplayPage() {
  return <ReplayView />;
}
