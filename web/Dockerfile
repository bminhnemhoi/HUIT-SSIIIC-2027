# syntax=docker/dockerfile:1@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# Bàn điều hành xã [Tên dự án] — Next.js "standalone", chạy bằng người dùng không phải root ở cổng 3000.
#
#   docker build -t ban-truc-web --build-arg NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000 .
#   docker run --rm -p 127.0.0.1:3000:3000 \
#     -v "$PWD/public/tiles:/app/public/tiles:ro" \
#     -v "$PWD/public/basemaps-assets:/app/public/basemaps-assets:ro" ban-truc-web
#
# NEXT_PUBLIC_API_BASE được nhúng vào mã trình duyệt lúc build: đó là địa chỉ API mà TRÌNH DUYỆT
# của người trực gọi tới (không phải địa chỉ nội bộ giữa các container).
# Nền bản đồ (.pmtiles) và phông/sprite cho nhãn không nằm trong image (.dockerignore); gắn hai thư mục
# public/tiles và public/basemaps-assets khi chạy (infra/docker-compose.yml đã gắn sẵn, chỉ đọc).

ARG NODE_IMAGE=node:24-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8

FROM ${NODE_IMAGE} AS base
ENV PNPM_HOME=/pnpm \
    PATH=/pnpm:$PATH \
    COREPACK_ENABLE_DOWNLOAD_PROMPT=0 \
    NEXT_TELEMETRY_DISABLED=1
RUN corepack enable
WORKDIR /app

FROM base AS deps
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN --mount=type=cache,id=pnpm-store,target=/pnpm/store \
    pnpm install --frozen-lockfile --store-dir=/pnpm/store

FROM base AS build
ARG NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000
ENV NEXT_PUBLIC_API_BASE=${NEXT_PUBLIC_API_BASE}
# Tên sản phẩm trên giao diện; để trống thì hiện chỗ giữ tên (src/lib/product-name.ts).
ARG NEXT_PUBLIC_TEN_SAN_PHAM=
ENV NEXT_PUBLIC_TEN_SAN_PHAM=${NEXT_PUBLIC_TEN_SAN_PHAM}
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# `pnpm build` chép worker MapLibre vào public/vendor rồi chạy `next build` (output: standalone).
RUN pnpm build

FROM ${NODE_IMAGE} AS runner
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0
WORKDIR /app
COPY --from=build --chown=node:node /app/public ./public
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
USER node
EXPOSE 3000
CMD ["node", "server.js"]
