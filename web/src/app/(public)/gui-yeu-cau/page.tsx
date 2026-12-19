import type { Metadata } from "next";
import { CitizenPortal } from "@/components/citizen-portal";

export const metadata: Metadata = { title: "Gửi yêu cầu cứu hộ" };

export default function CitizenPage() {
  return <CitizenPortal />;
}
