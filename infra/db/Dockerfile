# PostgreSQL 17 + PostGIS 3.5 (ảnh chính thức postgis/postgis) + pgvector từ kho PGDG.
# PostGIS (GPL-2.0) chạy như MỘT DỊCH VỤ CSDL tách rời, không liên kết vào mã sản phẩm — xem ADR-0007.
FROM postgis/postgis:17-3.5
RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-17-pgvector \
 && rm -rf /var/lib/apt/lists/*
