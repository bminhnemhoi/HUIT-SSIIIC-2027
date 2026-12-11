# PostgreSQL 17 + PostGIS 3.5 (ảnh chính thức postgis/postgis) + pgvector từ kho PGDG.
# PostGIS (GPL-2.0) chạy như MỘT DỊCH VỤ CSDL tách rời, không liên kết vào mã sản phẩm — xem ADR-0007.
FROM postgis/postgis:17-3.5@sha256:01a6a70e41e6c4467c8f55f6063555ed72db2d6662cd0d571040d42eadaeb6f6
# Ảnh gốc dựng trên Debian bullseye (hết hỗ trợ): kho PGDG đã dời bullseye-pgdg sang kho lưu trữ, nên apt.postgresql.org
# trả 404 (CI báo "does not have a Release file"). Trỏ sang apt-archive.postgresql.org, cùng khóa ký.
RUN for f in /etc/apt/sources.list.d/*pgdg* /etc/apt/sources.list; do \
      [ -f "$f" ] && sed -i 's#apt.postgresql.org/pub/repos/apt#apt-archive.postgresql.org/pub/repos/apt#g' "$f" || true; \
    done \
 && apt-get update \
 && apt-get install -y --no-install-recommends postgresql-17-pgvector \
 && rm -rf /var/lib/apt/lists/*

# Không khởi động khi thiếu mật khẩu (CUUNAN_DB_PASSWORD → POSTGRES_PASSWORD), xem require-password.sh.
# Gọi qua sh nên không phụ thuộc quyền thực thi của tệp khi checkout trên Windows.
COPY require-password.sh /usr/local/bin/require-password.sh
ENTRYPOINT ["sh", "/usr/local/bin/require-password.sh"]
# Đặt ENTRYPOINT thì CMD của ảnh gốc bị xóa: khai lại.
CMD ["postgres"]
