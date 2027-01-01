import type { Metadata } from "next";
import { DataRequestsView } from "@/components/console/data-requests-view";

export const metadata: Metadata = { title: "Phản ánh về dữ liệu cá nhân" };

export default function DataRequestsPage() {
  return <DataRequestsView />;
}
