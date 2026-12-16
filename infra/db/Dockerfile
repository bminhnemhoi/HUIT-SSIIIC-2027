# PostgreSQL 17 + pgvector (ảnh chính thức pgvector/pgvector, Debian bookworm) + PostGIS 3 từ kho PGDG.
# PostGIS (GPL-2.0) chạy như MỘT DỊCH VỤ CSDL tách rời, không liên kết vào mã sản phẩm — xem ADR-0007.
# Trước đây dựng từ postgis/postgis:17-3.5 (Debian bullseye): kho PGDG cho bullseye đã ngừng (apt trả 404), nên bước
# apt-get update hỏng và ảnh không dựng được nữa (phát hiện 11/12/2026 khi chạy kiểm thử kho thí điểm, F02 T044).
FROM pgvector/pgvector:pg17@sha256:5b07d56d9dff59b4dcfa6bb385f1870c9c4a2f30389bab4444e8d361e0739061
RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-17-postgis-3 \
 && rm -rf /var/lib/apt/lists/*

# Không khởi động khi thiếu mật khẩu (CUUNAN_DB_PASSWORD → POSTGRES_PASSWORD), xem require-password.sh.
# Gọi qua sh nên không phụ thuộc quyền thực thi của tệp khi checkout trên Windows.
COPY require-password.sh /usr/local/bin/require-password.sh
ENTRYPOINT ["sh", "/usr/local/bin/require-password.sh"]
# Đặt ENTRYPOINT thì CMD của ảnh gốc bị xóa: khai lại.
CMD ["postgres"]
