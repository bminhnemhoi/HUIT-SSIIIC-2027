import { getWeatherNow } from "@/components/vnmap/weather-now";

// Thời tiết lúc này cho trang Toàn quốc khi không phát lại kịch bản (Open-Meteo, bộ đệm phía máy chủ).
// Mất mạng thì trả mảng rỗng; trang tự dùng số lưu sẵn của ngày lũ và ghi nhãn `cached`.
export const dynamic = "force-dynamic";

export async function GET() {
  return Response.json(await getWeatherNow());
}
