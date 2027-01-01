import type { Metadata } from "next";
import { CitizenFonts } from "@/components/citizen-fonts";
import { CitizenPortal } from "@/components/citizen-portal";
import { PublicProviders } from "@/components/public-providers";

export const metadata: Metadata = { title: "Gửi yêu cầu cứu hộ" };

/**
 * Phần chạy trên trình duyệt nằm hết ở trang này, không ở layout: mỗi tầng là một nhóm tệp mã riêng, và trình duyệt chỉ
 * tải sáu tệp một lượt. Quá mười hai tệp là thêm một lượt chờ mạng, khoảng 0,3 giây trên 3G (AC-F05-19).
 */
export default function CitizenPage() {
  return (
    <PublicProviders>
      <CitizenFonts />
      <CitizenPortal />
    </PublicProviders>
  );
}
