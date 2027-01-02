import type { Metadata } from "next";
import { CheckInView } from "@/components/console/checkin-view";

export const metadata: Metadata = { title: "Điểm danh an toàn" };

export default function CheckInPage() {
  return <CheckInView />;
}
