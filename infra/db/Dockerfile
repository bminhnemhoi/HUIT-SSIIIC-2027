# PostgreSQL 17 + PostGIS 3.5 (ảnh chính thức postgis/postgis) + pgvector từ kho PGDG.
# PostGIS (GPL-2.0) chạy như MỘT DỊCH VỤ CSDL tách rời, không liên kết vào mã sản phẩm — xem ADR-0007.
FROM postgis/postgis:17-3.5
RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-17-pgvector \
 && rm -rf /var/lib/apt/lists/*

# Không khởi động khi thiếu mật khẩu (CUUNAN_DB_PASSWORD → POSTGRES_PASSWORD), xem require-password.sh.
# Gọi qua sh nên không phụ thuộc quyền thực thi của tệp khi checkout trên Windows.
COPY require-password.sh /usr/local/bin/require-password.sh
ENTRYPOINT ["sh", "/usr/local/bin/require-password.sh"]
# Đặt ENTRYPOINT thì CMD của ảnh gốc bị xóa: khai lại.
CMD ["postgres"]
