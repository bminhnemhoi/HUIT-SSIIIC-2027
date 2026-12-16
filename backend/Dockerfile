# syntax=docker/dockerfile:1.7@sha256:a57df69d0ea827fb7266491f2813635de6f17269be881f696fbfdf2d83dda33e
# Ảnh API cho demo/thí điểm. Ngữ cảnh build là GỐC repo (cần data/): xem infra/docker-compose.yml.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime

COPY --from=ghcr.io/astral-sh/uv:0.10@sha256:72ab0aeb448090480ccabb99fb5f52b0dc3c71923bffb5e2e26517a1c27b7fec /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8

WORKDIR /app
# Cài phụ thuộc trước (lớp cache), mã nguồn sau
COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project
COPY backend/src ./src
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev

# Dữ liệu demo TỔNG HỢP (kịch bản phát lại, lớp tham chiếu, bộ đệm LLM nếu đã làm nóng). Thuộc root, chỉ đọc.
COPY data /data

# Người dùng app chỉ ghi vào /state (checkpoint, nhật ký, bộ đệm LLM); compose gắn vùng lưu api-state vào đây nên kết
# quả mô hình còn sau khi tạo lại container. Bộ đệm làm nóng trong /data/cache là HẠT chỉ đọc (F27 AC-F27-05): nạp
# trước, kết quả mới ghi vào /state/cache. Không ghi được bộ đệm thì tin vẫn được nhận, chỉ có một cảnh báo.
RUN useradd --system --uid 10001 --home /app app \
 && mkdir -p /state/cache \
 && chown -R app /state
USER app
ENV PATH="/app/.venv/bin:$PATH" \
    CUUNAN_DATA_DIR=/data \
    CUUNAN_STATE_DIR=/state \
    CUUNAN_LLM_CACHE_PATH=/state/cache/llm_cache.json \
    CUUNAN_LLM_CACHE_SEED_PATH=/data/cache/llm_cache.json

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --retries=5 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').status == 200 else 1)"
CMD ["uvicorn", "cuunan.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
