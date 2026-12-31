# Bảng phụ thuộc và giấy phép

> Sinh bằng `uv run --project backend python tools/transparency_pack.py deps`; không sửa tay. Kiểm lệch bằng lệnh `check` (F28).

- Tệp khóa Python: `backend/uv.lock`, SHA-256 `8f7f7a41d8e0f444f636608936aeb94e49d0bbbfb32454d1912635e0cc4b618c`
- Tệp khóa Node: `web/pnpm-lock.yaml`, SHA-256 `ba33e66f60ab1b821f105ff4a6930488e645155b0fbe1232744ae400c51f0df7`
- Tổng: 101 gói Python, 715 gói Node; cấm 0, cần duyệt 31, chưa xác định 5.
- Nhóm `san-pham` và `tuy-chon` bị chặn khi có giấy phép cấm (ADR-0007); `phat-trien` chỉ liệt kê.
- "chưa xác định": gói không khai mã SPDX, chỉ có nhãn mơ hồ hoặc văn bản tự do; công cụ không đoán, Vai A ánh xạ trong `docs/minh-bach/giay-phep-anh-xa.json` sau khi đọc tệp giấy phép của gói.

## Python (backend/uv.lock)

| Gói | Phiên bản | Nhóm | Trực tiếp | SPDX | Nguồn SPDX | Phân loại | Nền tảng | Lý do | Vai duyệt |
|---|---|---|---|---|---|---|---|---|---|
| aiosqlite | 0.22.1 | san-pham | không | MIT | ánh xạ | cho-phep |  |  |  |
| annotated-doc | 0.0.7 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| annotated-types | 0.8.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| anthropic | 2.18.0 | tuy-chon | có | Apache-2.0 | ánh xạ | cho-phep |  |  |  |
| anyio | 4.16.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| asn1crypto | 1.5.1 | tuy-chon | không | MIT | ánh xạ | cho-phep |  |  |  |
| certifi | 2026.11.20 | san-pham | không | MPL-2.0 | ánh xạ | can-duyet |  | gián tiếp qua httpx, requests, geopy; dùng nguyên bản, không sửa mã; MPL-2.0 chỉ đòi công bố sửa đổi của chính tệp MPL | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| charset-normalizer | 3.5.3 | san-pham | không | MIT | ánh xạ | cho-phep |  |  |  |
| click | 8.5.1 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| colorama | 0.4.6 | san-pham | không | BSD-3-Clause | ánh xạ | cho-phep | sys_platform == 'win32' |  |  |
| coverage | 7.18.0 | phat-trien | không | Apache-2.0 | ánh xạ | cho-phep |  |  |  |
| ctranslate2 | 4.9.5 | tuy-chon | không | chưa xác định | không có | chua-xac-dinh |  |  |  |
| distro | 1.9.0 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep |  |  |  |
| docstring-parser | 0.18.0 | tuy-chon | không | MIT | ánh xạ | cho-phep |  |  |  |
| elementpath | 5.1.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fastapi | 0.166.0 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| faster-whisper | 1.2.1 | tuy-chon | có | MIT | ánh xạ | cho-phep |  |  |  |
| filelock | 4.7.0 | tuy-chon | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| flatbuffers | 26.12.11 | tuy-chon | không | chưa xác định | không có | chua-xac-dinh |  |  |  |
| fsspec | 2026.9.0 | tuy-chon | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| geographiclib | 2.1 | san-pham | không | MIT | ánh xạ | cho-phep |  |  |  |
| geopy | 2.5.0 | san-pham | không | MIT | ánh xạ | cho-phep |  |  |  |
| googleapis-common-protos | 1.76.0 | tuy-chon | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| h11 | 0.16.0 | san-pham | không | MIT | ánh xạ | cho-phep |  |  |  |
| hf-xet | 1.8.2 | tuy-chon | không | chưa xác định | không có | chua-xac-dinh | platform_machine == 'AMD64' or platform_machine == 'ARM64' or platform_machine == 'aarch64' or platform_machine == 'amd64' or platform_machine == 'arm64' or platform_machine == 'x86_64' |  |  |
| httpcore | 1.0.9 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| httpcore2 | 2.18.1 | san-pham | không | BSD-3-Clause | ánh xạ | cho-phep | sys_platform != 'emscripten' |  |  |
| httptools | 0.9.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| httpx | 0.29.0 | san-pham | có | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| httpx2 | 2.18.1 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| httpx2-jsfetch | 1.0 | san-pham | không | BSD-3-Clause | ánh xạ | cho-phep | sys_platform == 'emscripten' |  |  |
| huggingface-hub | 2.9.0 | tuy-chon | không | chưa xác định | không có | chua-xac-dinh |  |  |  |
| idna | 3.21 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| iniconfig | 2.3.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| jiter | 0.19.0 | tuy-chon | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| jsonpatch | 1.48 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| jsonpointer | 3.12 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| langchain-core | 1.9.2 | san-pham | không | MIT | ánh xạ | cho-phep |  |  |  |
| langchain-protocol | 0.0.22 | san-pham | không | MIT | ánh xạ | cho-phep |  |  |  |
| langgraph | 1.3.0 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| langgraph-checkpoint | 4.3.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| langgraph-checkpoint-sqlite | 3.1.3 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| langgraph-prebuilt | 1.1.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| langgraph-sdk | 0.4.14 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| langsmith | 0.16.10 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| nodeenv | 1.12.0 | phat-trien | không | BSD-3-Clause | ánh xạ | cho-phep |  |  |  |
| numpy | 2.5.5 | san-pham | có | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | siêu dữ liệu | cho-phep |  |  |  |
| onnxruntime | 1.32.0 | tuy-chon | không | MIT | ánh xạ | cho-phep |  |  |  |
| opentelemetry-api | 1.46.1 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| opentelemetry-exporter-http-transport | 0.67b1 | tuy-chon | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| opentelemetry-exporter-otlp-common | 0.67b1 | tuy-chon | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| opentelemetry-exporter-otlp-proto-common | 1.46.1 | tuy-chon | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| opentelemetry-exporter-otlp-proto-http | 1.46.1 | tuy-chon | có | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| opentelemetry-proto | 1.46.1 | tuy-chon | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| opentelemetry-sdk | 1.46.1 | tuy-chon | có | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| opentelemetry-semantic-conventions | 0.67b1 | tuy-chon | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| orjson | 3.13.0 | san-pham | không | MPL-2.0 AND (Apache-2.0 OR MIT) | siêu dữ liệu | cho-phep |  |  |  |
| ormsgpack | 1.13.1 | san-pham | không | Apache-2.0 OR MIT | siêu dữ liệu | cho-phep |  |  |  |
| packaging | 26.4 | san-pham | không | Apache-2.0 OR BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| pandas | 3.1.2 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| pg8000 | 1.31.8 | tuy-chon | có | BSD-3-Clause | ánh xạ | cho-phep |  |  |  |
| pillow | 13.0.0 | san-pham | có | MIT-CMU | siêu dữ liệu | cho-phep |  |  |  |
| pluggy | 1.7.0 | phat-trien | không | MIT | ánh xạ | cho-phep |  |  |  |
| protobuf | 7.37.0 | tuy-chon | không | BSD-3-Clause | ánh xạ | cho-phep |  |  |  |
| pydantic | 2.14.4 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| pydantic-core | 2.50.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| pydantic-settings | 2.16.4 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| pygments | 2.21.0 | phat-trien | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| pyright | 1.1.414 | phat-trien | có | MIT | ánh xạ | cho-phep |  |  |  |
| pytest | 9.2.0 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| pytest-cov | 7.1.0 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| python-dateutil | 4.0.0 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| python-dotenv | 1.2.4 | san-pham | không | BSD-3-Clause | ánh xạ | cho-phep |  |  |  |
| pyvroom | 1.15.2 | san-pham | có | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| pyyaml | 6.0.4 | san-pham | có | MIT | ánh xạ | cho-phep |  |  |  |
| requests | 2.34.2 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep |  |  |  |
| requests-toolbelt | 1.0.0 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep |  |  |  |
| ruff | 0.17.6 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| scramp | 1.5.0 | tuy-chon | không | MIT-0 | siêu dữ liệu | cho-phep |  |  |  |
| shapely | 2.2.0 | san-pham | có | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| sniffio | 1.3.1 | san-pham | không | MIT OR Apache-2.0 | ánh xạ | cho-phep |  |  |  |
| sqlite-vec | 0.1.9 | san-pham | không | MIT OR Apache-2.0 | ánh xạ | cho-phep |  |  |  |
| sse-starlette | 3.7.1 | san-pham | có | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| starlette | 1.10.0 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| tenacity | 9.2.1 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| tokenizers | 0.23.3 | tuy-chon | không | chưa xác định | không có | chua-xac-dinh |  |  |  |
| tqdm | 4.70.1 | san-pham | không | MPL-2.0 AND MIT | ánh xạ | can-duyet |  | gián tiếp qua vietnamadminunits; dùng nguyên bản, không sửa mã | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| truststore | 0.10.5 | san-pham | không | MIT | ánh xạ | cho-phep | sys_platform != 'emscripten' |  |  |
| typing-extensions | 4.16.0 | san-pham | không | PSF-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| typing-inspection | 0.4.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| tzdata | 2026.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep |  |  |  |
| urllib3 | 2.8.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| uuid-utils | 0.20.0 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| uvicorn | 0.56.0 | san-pham | có | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| uvloop | 0.24.0 | san-pham | không | MIT OR Apache-2.0 | ánh xạ | cho-phep | platform_python_implementation != 'PyPy' and sys_platform != 'cygwin' and sys_platform != 'win32' |  |  |
| vietnamadminunits | 1.0.4 | san-pham | có | MIT | ánh xạ | cho-phep |  |  |  |
| watchfiles | 1.3.0 | san-pham | không | MIT | ánh xạ | cho-phep |  |  |  |
| websockets | 17.4 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| xmlschema | 4.3.2 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| xxhash | 4.1.0 | san-pham | không | BSD-2-Clause | ánh xạ | cho-phep |  |  |  |
| zstandard | 0.26.0 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |

## Node (web/pnpm-lock.yaml)

| Gói | Phiên bản | Nhóm | Trực tiếp | SPDX | Nguồn SPDX | Phân loại | Nền tảng | Lý do | Vai duyệt |
|---|---|---|---|---|---|---|---|---|---|
| @alloc/quick-lru | 5.3.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/code-frame | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/compat-data | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/core | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/generator | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-annotate-as-pure | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-compilation-targets | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-create-class-features-plugin | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-globals | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-member-expression-to-functions | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-module-imports | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-module-transforms | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-optimise-call-expression | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-plugin-utils | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-replace-supers | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-skip-transparent-expression-wrappers | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-string-parser | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-validator-identifier | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helper-validator-option | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/helpers | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/parser | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/plugin-syntax-jsx | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/plugin-syntax-typescript | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/plugin-transform-modules-commonjs | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/plugin-transform-typescript | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/preset-typescript | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/template | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/traverse | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @babel/types | 7.29.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @cacheable/memory | 2.2.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @cacheable/utils | 2.5.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @dimforge/rapier3d-compat | 0.12.0 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @dotenvx/dotenvx | 1.75.1 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| @dotenvx/primitives | 0.8.0 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| @emnapi/runtime | 1.11.3 | san-pham | không | MIT | ánh xạ | cho-phep |  |  |  |
| @eslint-community/eslint-utils | 4.10.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @eslint-community/eslint-utils | 4.9.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @eslint-community/regexpp | 4.12.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @eslint/config-array | 0.23.7 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @eslint/config-helpers | 0.7.0 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @eslint/core | 1.2.1 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @eslint/object-schema | 3.0.5 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @eslint/plugin-kit | 0.7.3 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @floating-ui/core | 1.8.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @floating-ui/dom | 1.8.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @floating-ui/react-dom | 2.1.9 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @floating-ui/utils | 0.2.12 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @fontsource/be-vietnam-pro | 5.3.1 | san-pham | có | OFL-1.1 | siêu dữ liệu | cho-phep |  |  |  |
| @gsap/react | 2.1.2 | san-pham | có | LicenseRef-GSAP-Standard-No-Charge | ánh xạ | can-duyet |  | hoạt ảnh giao diện, dùng nguyên bản; Kairos không phải công cụ dựng hoạt ảnh nên không thuộc trường hợp cấm; rủi ro: điều khoản có thể đổi hay bị thu hồi, nên giữ được giao diện khi gỡ GSAP | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @humanfs/core | 0.19.2 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @humanfs/node | 0.16.8 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @humanfs/types | 0.15.0 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @humanwhocodes/module-importer | 1.0.1 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @humanwhocodes/retry | 0.4.3 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @img/colour | 1.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @img/sharp-darwin-arm64 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: arm64; os: darwin |  |  |
| @img/sharp-darwin-x64 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: x64; os: darwin |  |  |
| @img/sharp-freebsd-wasm32 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | os: freebsd |  |  |
| @img/sharp-libvips-darwin-arm64 | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: arm64; os: darwin | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-libvips-darwin-x64 | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: x64; os: darwin | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-libvips-linux-arm | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: arm; os: linux; libc: glibc | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-libvips-linux-arm64 | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: arm64; os: linux; libc: glibc | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-libvips-linux-ppc64 | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: ppc64; os: linux; libc: glibc | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-libvips-linux-riscv64 | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: riscv64; os: linux; libc: glibc | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-libvips-linux-s390x | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: s390x; os: linux; libc: glibc | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-libvips-linux-x64 | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: x64; os: linux; libc: glibc | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-libvips-linuxmusl-arm64 | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: arm64; os: linux; libc: musl | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-libvips-linuxmusl-x64 | 1.3.5 | san-pham | không | LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: x64; os: linux; libc: musl | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-linux-arm | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: arm; os: linux; libc: glibc |  |  |
| @img/sharp-linux-arm64 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: glibc |  |  |
| @img/sharp-linux-ppc64 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: ppc64; os: linux; libc: glibc |  |  |
| @img/sharp-linux-riscv64 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: riscv64; os: linux; libc: glibc |  |  |
| @img/sharp-linux-s390x | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: s390x; os: linux; libc: glibc |  |  |
| @img/sharp-linux-x64 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: x64; os: linux; libc: glibc |  |  |
| @img/sharp-linuxmusl-arm64 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: musl |  |  |
| @img/sharp-linuxmusl-x64 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: x64; os: linux; libc: musl |  |  |
| @img/sharp-wasm32 | 0.35.6 | san-pham | không | Apache-2.0 AND LGPL-3.0-or-later AND MIT | ánh xạ | can-duyet |  | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-webcontainers-wasm32 | 0.35.6 | san-pham | không | Apache-2.0 | ánh xạ | cho-phep | cpu: wasm32 |  |  |
| @img/sharp-win32-arm64 | 0.35.6 | san-pham | không | Apache-2.0 AND LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: arm64; os: win32 | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-win32-ia32 | 0.35.6 | san-pham | không | Apache-2.0 AND LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: ia32; os: win32 | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @img/sharp-win32-x64 | 0.35.6 | san-pham | không | Apache-2.0 AND LGPL-3.0-or-later | ánh xạ | can-duyet | cpu: x64; os: win32 | libvips dựng sẵn thành thư viện dùng chung, nạp động qua sharp, không sửa; giữ tệp giấy phép và cho phép thay thư viện theo LGPL-3.0; sharp là phụ thuộc tùy chọn của next, chỉ nạp khi tối ưu ảnh; ngày 23/12/2026 web không dùng next/image (0 tệp) nên sharp không chạy | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| @isaacs/nonrecursive-glob-match | 1.1.0 | san-pham | không | BlueOak-1.0.0 | siêu dữ liệu | cho-phep |  |  |  |
| @jridgewell/gen-mapping | 0.3.13 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @jridgewell/remapping | 2.3.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @jridgewell/resolve-uri | 3.1.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @jridgewell/sourcemap-codec | 1.6.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @jridgewell/trace-mapping | 0.3.31 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @keyv/bigmap | 1.3.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @keyv/serialize | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @mapbox/jsonlint-lines-primitives | 2.0.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @mapbox/point-geometry | 1.1.0 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| @mapbox/tiny-sdf | 2.3.0 | san-pham | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| @mapbox/unitbezier | 1.0.0 | san-pham | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| @mapbox/vector-tile | 3.0.0 | san-pham | có | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| @maplibre/geojson-vt | 7.0.1 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| @maplibre/maplibre-gl-style-spec | 27.1.0 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| @maplibre/mlt | 1.4.0 | san-pham | không | (MIT OR Apache-2.0) | siêu dữ liệu | cho-phep |  |  |  |
| @maplibre/vt-pbf | 4.3.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @modelcontextprotocol/core | 2.5.0 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @modelcontextprotocol/server | 2.5.0 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @next/env | 16.5.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @next/eslint-plugin-next | 16.5.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @next/safe-image-optimization | 0.0.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @next/safe-image-optimization-darwin-arm64 | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: darwin |  |  |
| @next/safe-image-optimization-darwin-x64 | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: x64; os: darwin |  |  |
| @next/safe-image-optimization-freebsd-wasm | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | os: freebsd |  |  |
| @next/safe-image-optimization-linux-arm64-gnu | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: glibc |  |  |
| @next/safe-image-optimization-linux-arm64-musl | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: musl |  |  |
| @next/safe-image-optimization-linux-riscv64-gnu | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: riscv64; os: linux; libc: glibc |  |  |
| @next/safe-image-optimization-linux-x64-gnu | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: x64; os: linux; libc: glibc |  |  |
| @next/safe-image-optimization-linux-x64-musl | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: x64; os: linux; libc: musl |  |  |
| @next/safe-image-optimization-webcontainers-wasm | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: wasm32 |  |  |
| @next/safe-image-optimization-win32-arm64-msvc | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: win32 |  |  |
| @next/safe-image-optimization-win32-x64-msvc | 0.0.5 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: x64; os: win32 |  |  |
| @next/swc-darwin-arm64 | 16.5.1 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: darwin |  |  |
| @next/swc-darwin-x64 | 16.5.1 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: x64; os: darwin |  |  |
| @next/swc-linux-arm64-gnu | 16.5.1 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: glibc |  |  |
| @next/swc-linux-arm64-musl | 16.5.1 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: musl |  |  |
| @next/swc-linux-x64-gnu | 16.5.1 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: x64; os: linux; libc: glibc |  |  |
| @next/swc-linux-x64-musl | 16.5.1 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: x64; os: linux; libc: musl |  |  |
| @next/swc-win32-arm64-msvc | 16.5.1 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: win32 |  |  |
| @next/swc-win32-x64-msvc | 16.5.1 | san-pham | không | MIT | ánh xạ | cho-phep | cpu: x64; os: win32 |  |  |
| @nodelib/fs.scandir | 2.1.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @nodelib/fs.stat | 2.0.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @nodelib/fs.walk | 1.2.8 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @nolyfill/is-core-module | 1.0.39 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @opentelemetry/api | 1.9.1 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @playwright/test | 1.65.2 | san-pham | có | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @protomaps/basemaps | 5.7.2 | san-pham | có | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-accessible-icon | 1.2.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-accordion | 1.3.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-alert-dialog | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-arrow | 1.1.20 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-aspect-ratio | 1.2.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-avatar | 1.3.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-checkbox | 1.4.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-collapsible | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-collection | 1.2.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-compose-refs | 1.1.7 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-context | 1.3.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-context-menu | 2.4.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-dialog | 1.3.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-direction | 1.2.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-dismissable-layer | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-dropdown-menu | 2.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-focus-guards | 1.2.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-focus-scope | 1.3.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-form | 0.3.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-hover-card | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-id | 1.1.6 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-label | 2.1.20 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-menu | 2.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-menubar | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-navigation-menu | 1.4.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-one-time-password-field | 0.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-password-toggle-field | 0.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-popover | 1.3.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-popper | 1.4.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-portal | 1.2.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-presence | 1.1.13 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-primitive | 2.2.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-progress | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-radio-group | 1.5.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-roving-focus | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-scroll-area | 1.4.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-select | 2.4.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-separator | 1.2.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-slider | 1.6.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-slot | 1.5.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-switch | 1.4.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-tabs | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-toast | 1.3.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-toggle | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-toggle-group | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-toolbar | 1.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-tooltip | 1.4.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-use-callback-ref | 1.1.7 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-use-controllable-state | 1.3.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-use-effect-event | 0.0.7 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-use-escape-keydown | 1.1.8 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-use-is-hydrated | 0.1.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-use-layout-effect | 1.1.6 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-use-previous | 1.1.6 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-use-size | 1.1.7 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/react-visually-hidden | 1.2.16 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @radix-ui/utils | 0.0.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @redocly/ajv | 8.11.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @redocly/config | 0.22.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @redocly/openapi-core | 1.34.25 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @rtsao/scc | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @sec-ant/readable-stream | 0.4.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @shadcn/registry | 0.3.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @sindresorhus/merge-streams | 4.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @swc/helpers | 0.5.24 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| @tailwindcss/node | 4.3.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @tailwindcss/oxide | 4.3.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @tailwindcss/oxide-android-arm64 | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: android |  |  |
| @tailwindcss/oxide-darwin-arm64 | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: darwin |  |  |
| @tailwindcss/oxide-darwin-x64 | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: darwin |  |  |
| @tailwindcss/oxide-freebsd-x64 | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: freebsd |  |  |
| @tailwindcss/oxide-linux-arm-gnueabihf | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm; os: linux |  |  |
| @tailwindcss/oxide-linux-arm64-gnu | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: glibc |  |  |
| @tailwindcss/oxide-linux-arm64-musl | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: musl |  |  |
| @tailwindcss/oxide-linux-x64-gnu | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: linux; libc: glibc |  |  |
| @tailwindcss/oxide-linux-x64-musl | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: linux; libc: musl |  |  |
| @tailwindcss/oxide-wasm32-wasi | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: wasm32 |  |  |
| @tailwindcss/oxide-win32-arm64-msvc | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: win32 |  |  |
| @tailwindcss/oxide-win32-x64-msvc | 4.3.3 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: win32 |  |  |
| @tailwindcss/turbopack | 4.3.3 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @tanstack/query-core | 5.108.7 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @tanstack/react-query | 5.108.7 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @tanstack/react-virtual | 3.15.3 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @tanstack/virtual-core | 3.22.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @ts-morph/common | 0.29.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @tweenjs/tween.js | 23.1.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/esrecurse | 4.3.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/estree | 1.0.11 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/geojson | 7946.0.16 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/json-schema | 7.0.15 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/json5 | 0.0.29 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/node | 20.19.43 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/react | 19.3.3 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/react-dom | 19.3.0 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/stats.js | 0.17.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/three | 0.187.0 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/validate-npm-package-name | 4.0.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @types/webxr | 0.5.24 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/eslint-plugin | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/parser | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/project-service | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/scope-manager | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/tsconfig-utils | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/type-utils | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/types | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/typescript-estree | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/utils | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @typescript-eslint/visitor-keys | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| @unrs/resolver-binding-android-arm-eabi | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm; os: android |  |  |
| @unrs/resolver-binding-android-arm64 | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: android |  |  |
| @unrs/resolver-binding-darwin-arm64 | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: darwin |  |  |
| @unrs/resolver-binding-darwin-x64 | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: darwin |  |  |
| @unrs/resolver-binding-freebsd-x64 | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: freebsd |  |  |
| @unrs/resolver-binding-linux-arm-gnueabihf | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm; os: linux |  |  |
| @unrs/resolver-binding-linux-arm-musleabihf | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm; os: linux |  |  |
| @unrs/resolver-binding-linux-arm64-gnu | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: glibc |  |  |
| @unrs/resolver-binding-linux-arm64-musl | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: linux; libc: musl |  |  |
| @unrs/resolver-binding-linux-loong64-gnu | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: loong64; os: linux; libc: glibc |  |  |
| @unrs/resolver-binding-linux-loong64-musl | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: loong64; os: linux; libc: musl |  |  |
| @unrs/resolver-binding-linux-ppc64-gnu | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: ppc64; os: linux; libc: glibc |  |  |
| @unrs/resolver-binding-linux-riscv64-gnu | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: riscv64; os: linux; libc: glibc |  |  |
| @unrs/resolver-binding-linux-riscv64-musl | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: riscv64; os: linux; libc: musl |  |  |
| @unrs/resolver-binding-linux-s390x-gnu | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: s390x; os: linux; libc: glibc |  |  |
| @unrs/resolver-binding-linux-x64-gnu | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: linux; libc: glibc |  |  |
| @unrs/resolver-binding-linux-x64-musl | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: linux; libc: musl |  |  |
| @unrs/resolver-binding-openharmony-arm64 | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: openharmony |  |  |
| @unrs/resolver-binding-win32-arm64-msvc | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: arm64; os: win32 |  |  |
| @unrs/resolver-binding-win32-ia32-msvc | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: ia32; os: win32 |  |  |
| @unrs/resolver-binding-win32-x64-msvc | 1.13.0 | phat-trien | không | MIT | ánh xạ | cho-phep | cpu: x64; os: win32 |  |  |
| acorn | 8.19.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| acorn-jsx | 5.3.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| agent-base | 7.1.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ajv | 6.15.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ajv | 8.20.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ajv-formats | 2.1.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ansi-colors | 4.1.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ansi-regex | 5.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ansi-regex | 6.6.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| argparse | 2.0.1 | phat-trien | không | Python-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| aria-query | 5.3.2 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| array-buffer-byte-length | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| array-includes | 3.2.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| array.prototype.findlast | 1.2.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| array.prototype.findlastindex | 1.2.6 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| array.prototype.flat | 1.3.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| array.prototype.flatmap | 1.3.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| array.prototype.tosorted | 1.1.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| arraybuffer.prototype.slice | 1.0.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ast-types | 0.16.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ast-types-flow | 0.0.8 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| async-function | 1.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| atomically | 1.7.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| available-typed-arrays | 1.0.7 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| axe-core | 4.14.1 | phat-trien | không | MPL-2.0 | siêu dữ liệu | can-duyet |  |  |  |
| axobject-query | 4.1.0 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| balanced-match | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| balanced-match | 4.0.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| baseline-browser-mapping | 2.11.43 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| bidi-js | 1.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| brace-expansion | 1.1.22 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| brace-expansion | 2.1.8 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| brace-expansion | 5.1.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| braces | 3.0.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| browserslist | 4.29.6 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| bundle-name | 4.1.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| cacheable | 2.5.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| call-bind | 1.0.9 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| call-bind-apply-helpers | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| call-bound | 1.0.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| caniuse-lite | 1.0.30001832 | san-pham | không | CC-BY-4.0 | siêu dữ liệu | cho-phep |  |  |  |
| chalk | 5.6.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| change-case | 5.4.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| class-variance-authority | 0.7.1 | san-pham | có | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| cli-cursor | 5.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| cli-spinners | 2.9.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| client-only | 0.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| clsx | 2.1.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| cn | 0.2.6 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| cn | 0.5.2 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| code-block-writer | 13.0.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| colorette | 1.4.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| commander | 11.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| commander | 14.0.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| concat-map | 0.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| conf | 10.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| convert-source-map | 2.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| cross-spawn | 7.1.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| csstype | 3.2.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| culori | 4.0.2 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| damerau-levenshtein | 1.0.8 | phat-trien | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| data-view-buffer | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| data-view-byte-length | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| data-view-byte-offset | 1.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| debounce-fn | 4.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| debug | 3.2.7 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| debug | 4.4.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| dedent | 1.7.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| deep-is | 0.1.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| deepmerge | 4.3.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| default-browser | 5.5.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| default-browser-id | 5.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| define-data-property | 1.1.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| define-lazy-prop | 2.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| define-lazy-prop | 3.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| define-properties | 1.2.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| detect-libc | 2.1.2 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| detect-node-es | 1.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| diff | 8.0.4 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| doctrine | 2.1.0 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| dot-prop | 6.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| dotenv | 17.4.2 | san-pham | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| dunder-proto | 1.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| earcut | 3.2.4 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| electron-to-chromium | 1.5.502 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| emoji-regex | 10.6.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| emoji-regex | 9.2.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| enhanced-resolve | 5.27.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| enquirer | 2.4.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| env-paths | 2.2.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| es-abstract | 1.24.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| es-abstract-get | 1.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| es-define-property | 1.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| es-errors | 1.3.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| es-iterator-helpers | 1.4.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| es-object-atoms | 1.1.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| es-set-tostringtag | 2.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| es-shim-unscopables | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| es-to-primitive | 1.3.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| escalade | 3.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| escape-string-regexp | 4.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| eslint | 10.16.0 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| eslint-config-next | 16.5.1 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| eslint-import-resolver-node | 0.3.10 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| eslint-import-resolver-typescript | 3.10.1 | phat-trien | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| eslint-module-utils | 2.14.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| eslint-plugin-import | 2.32.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| eslint-plugin-jsx-a11y | 6.10.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| eslint-plugin-react | 7.37.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| eslint-plugin-react-hooks | 7.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| eslint-scope | 9.1.2 | phat-trien | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| eslint-visitor-keys | 3.4.3 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| eslint-visitor-keys | 5.0.1 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| espree | 11.2.0 | phat-trien | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| esprima | 4.0.1 | san-pham | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| esquery | 1.7.0 | phat-trien | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| esrecurse | 4.3.0 | phat-trien | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| estraverse | 5.3.0 | phat-trien | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| esutils | 2.0.3 | phat-trien | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| execa | 5.1.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| execa | 9.6.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fast-deep-equal | 3.1.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fast-glob | 3.3.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fast-glob | 3.3.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fast-json-stable-stringify | 2.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fast-levenshtein | 2.0.6 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fast-uri | 3.1.9 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| fastq | 1.20.3 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| fdir | 6.5.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fflate | 0.8.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| figures | 6.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| file-entry-cache | 11.1.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fill-range | 7.1.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| find-up | 3.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| find-up | 5.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| flat-cache | 6.1.23 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| flatted | 3.6.1 | phat-trien | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| for-each | 0.3.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fs-extra | 11.4.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| function-bind | 1.1.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| function.prototype.name | 1.2.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| functions-have-names | 1.2.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| fuzzysort | 3.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| generator-function | 2.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| gensync | 1.0.0-beta.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| get-east-asian-width | 1.7.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| get-intrinsic | 1.3.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| get-nonce | 1.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| get-own-enumerable-keys | 1.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| get-proto | 1.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| get-stream | 6.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| get-stream | 9.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| get-symbol-description | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| get-tsconfig | 4.14.7 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| gl-matrix | 3.4.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| glob-parent | 5.1.2 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| glob-parent | 6.0.2 | phat-trien | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| globals | 16.4.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| globalthis | 1.0.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| gopd | 1.2.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| graceful-fs | 4.2.12 | san-pham | không | BlueOak-1.0.0 | siêu dữ liệu | cho-phep |  |  |  |
| gsap | 3.15.1 | san-pham | có | LicenseRef-GSAP-Standard-No-Charge | ánh xạ | can-duyet |  | hoạt ảnh giao diện, dùng nguyên bản; Kairos không phải công cụ dựng hoạt ảnh nên không thuộc trường hợp cấm; rủi ro: điều khoản có thể đổi hay bị thu hồi, nên giữ được giao diện khi gỡ GSAP | Vai A (duyệt đề xuất của Claude qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép) |
| has-bigints | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| has-property-descriptors | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| has-proto | 1.2.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| has-symbols | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| has-tostringtag | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| hashery | 1.5.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| hasown | 2.0.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| hermes-estree | 0.25.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| hermes-parser | 0.25.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| hookified | 1.15.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| hookified | 2.2.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| https-proxy-agent | 7.0.6 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| human-signals | 2.1.0 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| human-signals | 8.0.1 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| ignore | 5.3.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ignore | 7.0.17 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| imurmurhash | 0.1.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| index-to-position | 1.2.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| internal-slot | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ip-address | 10.7.7 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-array-buffer | 3.0.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-async-function | 2.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-bigint | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-boolean-object | 1.2.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-bun-module | 2.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-callable | 1.2.7 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-core-module | 2.18.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-data-view | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-date-object | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-docker | 2.2.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-docker | 3.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-document.all | 1.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-extglob | 2.1.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-finalizationregistry | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-generator-function | 1.1.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-glob | 4.0.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-in-ssh | 1.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-inside-container | 1.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-interactive | 2.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-map | 2.0.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-negative-zero | 2.0.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-number | 7.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-number-object | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-obj | 2.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-obj | 3.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-plain-obj | 4.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-regex | 1.2.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-regexp | 3.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-set | 2.0.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-shared-array-buffer | 1.0.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-stream | 2.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-stream | 4.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-string | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-symbol | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-typed-array | 1.1.15 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-unicode-supported | 1.3.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-unicode-supported | 2.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-weakmap | 2.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-weakref | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-weakset | 2.0.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-wsl | 2.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| is-wsl | 3.1.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| isarray | 2.0.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| isexe | 2.0.0 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| isexe | 3.1.5 | san-pham | không | BlueOak-1.0.0 | siêu dữ liệu | cho-phep |  |  |  |
| iterator.prototype | 1.1.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| jiti | 2.7.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| js-levenshtein | 1.1.6 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| js-tokens | 4.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| js-yaml | 4.3.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| jsesc | 3.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| json-schema-traverse | 0.4.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| json-schema-traverse | 1.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| json-schema-typed | 7.0.3 | san-pham | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| json-stable-stringify-without-jsonify | 1.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| json-stringify-pretty-compact | 4.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| json5 | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| json5 | 2.2.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| jsonfile | 6.2.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| jsx-ast-utils | 3.3.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| kdbush | 4.1.0 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| keyv | 5.6.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| kleur | 3.0.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| kleur | 4.1.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| language-subtag-registry | 0.3.23 | phat-trien | không | CC0-1.0 | siêu dữ liệu | cho-phep |  |  |  |
| language-tags | 1.0.9 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| levn | 0.4.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| lightningcss | 1.32.0 | phat-trien | không | MPL-2.0 | siêu dữ liệu | can-duyet |  |  |  |
| lightningcss-android-arm64 | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: arm64; os: android |  |  |
| lightningcss-darwin-arm64 | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: arm64; os: darwin |  |  |
| lightningcss-darwin-x64 | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: x64; os: darwin |  |  |
| lightningcss-freebsd-x64 | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: x64; os: freebsd |  |  |
| lightningcss-linux-arm-gnueabihf | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: arm; os: linux |  |  |
| lightningcss-linux-arm64-gnu | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: arm64; os: linux; libc: glibc |  |  |
| lightningcss-linux-arm64-musl | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: arm64; os: linux; libc: musl |  |  |
| lightningcss-linux-x64-gnu | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: x64; os: linux; libc: glibc |  |  |
| lightningcss-linux-x64-musl | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: x64; os: linux; libc: musl |  |  |
| lightningcss-win32-arm64-msvc | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: arm64; os: win32 |  |  |
| lightningcss-win32-x64-msvc | 1.32.0 | phat-trien | không | MPL-2.0 | ánh xạ | can-duyet | cpu: x64; os: win32 |  |  |
| locate-path | 3.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| locate-path | 6.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| log-symbols | 6.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| loose-envify | 1.4.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| lru-cache | 5.1.1 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| lucide-react | 1.89.0 | san-pham | có | ISC | siêu dữ liệu | cho-phep |  |  |  |
| magic-string | 0.30.21 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| maplibre-gl | 6.21.0 | san-pham | có | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| math-intrinsics | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| merge-stream | 2.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| merge2 | 1.4.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| meshoptimizer | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| micromatch | 4.0.8 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| mimic-fn | 2.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| mimic-fn | 3.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| mimic-function | 5.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| minimatch | 11.0.11 | san-pham | không | BlueOak-1.0.0 | siêu dữ liệu | cho-phep |  |  |  |
| minimatch | 3.1.5 | phat-trien | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| minimatch | 5.1.9 | phat-trien | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| minimist | 1.2.8 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ms | 2.1.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| murmurhash-js | 1.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| nanoid | 3.3.20 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| napi-postinstall | 0.3.8 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| natural-compare | 1.4.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| next | 16.5.1 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| node-exports-info | 1.6.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| node-releases | 2.0.67 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| npm-run-path | 4.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| npm-run-path | 6.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| object-assign | 4.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| object-inspect | 1.14.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| object-keys | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| object-treeify | 1.1.33 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| object.assign | 4.1.7 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| object.entries | 1.1.9 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| object.fromentries | 2.0.8 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| object.groupby | 1.0.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| object.values | 1.2.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| onetime | 5.1.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| onetime | 7.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| open | 11.0.4 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| open | 8.4.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| openapi-typescript | 7.13.0 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| optionator | 0.9.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ora | 8.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| own-keys | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| p-limit | 2.3.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| p-limit | 3.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| p-locate | 3.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| p-locate | 5.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| p-try | 2.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| parse-json | 8.3.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| parse-ms | 4.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| path-browserify | 1.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| path-exists | 3.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| path-exists | 4.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| path-key | 3.1.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| path-key | 4.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| path-parse | 1.0.7 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| pbf | 5.2.1 | san-pham | có | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| picocolors | 1.1.1 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| picomatch | 2.3.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| picomatch | 4.0.7 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| pkg-up | 3.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| playwright | 1.65.2 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| playwright-core | 1.65.2 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| pluralize | 8.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| pmtiles | 4.5.0 | san-pham | có | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| possible-typed-array-names | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| postcss | 8.5.23 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| postcss-selector-parser | 7.2.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| potpack | 2.1.0 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| powershell-utils | 0.2.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| prelude-ls | 1.2.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| pretty-ms | 9.3.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| prompts | 2.4.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| prop-types | 15.8.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| protocol-buffers-schema | 3.6.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| punycode | 2.3.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| qified | 0.10.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| queue-microtask | 1.2.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| quickselect | 3.0.0 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| radix-ui | 1.8.4 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| react | 19.3.1 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| react-dom | 19.3.1 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| react-is | 16.13.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| react-remove-scroll | 2.7.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| react-remove-scroll-bar | 2.3.8 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| react-style-singleton | 2.2.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| recast | 0.23.21 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| reflect.getprototypeof | 1.0.10 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| regexp.prototype.flags | 1.5.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| require-from-string | 2.0.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| resolve | 2.0.0-next.7 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| resolve-pkg-maps | 1.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| restore-cursor | 5.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| reusify | 1.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| run-applescript | 7.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| run-parallel | 1.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| safe-array-concat | 1.1.4 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| safe-push-apply | 1.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| safe-regex-test | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| scheduler | 0.28.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| semver | 6.3.2 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| semver | 7.8.6 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| set-function-length | 1.2.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| set-function-name | 2.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| set-proto | 1.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| shadcn | 4.24.1 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| sharp | 0.35.6 | san-pham | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| shebang-command | 2.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| shebang-regex | 3.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| side-channel | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| side-channel-list | 1.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| side-channel-map | 1.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| side-channel-weakmap | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| signal-exit | 3.0.7 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| signal-exit | 4.1.0 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| sisteransi | 1.0.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| smart-buffer | 4.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| socks | 2.8.11 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| sonner | 2.0.8 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| source-map | 0.6.1 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| source-map-js | 1.3.0 | san-pham | không | BSD-3-Clause | siêu dữ liệu | cho-phep |  |  |  |
| stable-hash | 0.0.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| stdin-discarder | 0.2.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| stop-iteration-iterator | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| string-width | 7.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| string.prototype.includes | 2.0.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| string.prototype.matchall | 4.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| string.prototype.repeat | 1.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| string.prototype.trim | 1.2.11 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| string.prototype.trimend | 1.0.10 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| string.prototype.trimstart | 1.0.8 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| stringify-object | 5.0.0 | san-pham | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| strip-ansi | 6.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| strip-ansi | 7.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| strip-bom | 3.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| strip-final-newline | 2.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| strip-final-newline | 4.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| styled-jsx | 5.1.6 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| supports-color | 10.2.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| supports-preserve-symlinks-flag | 1.0.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| systeminformation | 5.33.32 | san-pham | không | MIT | ánh xạ | cho-phep | os: darwin, linux, win32, freebsd, openbsd, netbsd, sunos, android |  |  |
| tailwindcss | 4.3.3 | phat-trien | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| tapable | 2.3.6 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| three | 0.187.0 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| tiny-invariant | 1.3.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| tinyglobby | 0.2.17 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| tinyqueue | 3.0.0 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| to-regex-range | 5.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ts-api-utils | 2.5.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| ts-morph | 28.0.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| tsconfig-paths | 3.15.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| tsconfig-paths | 4.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| tslib | 2.9.1 | san-pham | không | 0BSD | siêu dữ liệu | cho-phep |  |  |  |
| tw-animate-css | 1.4.0 | san-pham | có | MIT | siêu dữ liệu | cho-phep |  |  |  |
| type-check | 0.4.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| type-fest | 4.41.0 | san-pham | không | (MIT OR CC0-1.0) | siêu dữ liệu | cho-phep |  |  |  |
| typed-array-buffer | 1.0.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| typed-array-byte-length | 1.0.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| typed-array-byte-offset | 1.0.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| typed-array-length | 1.0.8 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| typescript | 5.9.3 | phat-trien | có | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| typescript-eslint | 8.75.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| unbox-primitive | 1.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| undici | 7.30.5 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| undici-types | 6.21.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| unicorn-magic | 0.3.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| universalify | 2.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| unrs-resolver | 1.13.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| update-browserslist-db | 1.4.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| uri-js | 4.4.1 | phat-trien | không | BSD-2-Clause | siêu dữ liệu | cho-phep |  |  |  |
| uri-js-replace | 1.0.3 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| use-callback-ref | 1.3.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| use-sidecar | 1.1.3 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| util-deprecate | 1.0.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| validate-npm-package-name | 7.0.2 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| which | 2.0.2 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| which | 4.0.0 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| which-boxed-primitive | 1.1.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| which-builtin-type | 1.2.1 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| which-collection | 1.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| which-typed-array | 1.1.24 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| word-wrap | 1.2.5 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| wsl-utils | 1.0.1 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| yallist | 3.1.1 | san-pham | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| yaml-ast-parser | 0.0.43 | phat-trien | không | Apache-2.0 | siêu dữ liệu | cho-phep |  |  |  |
| yargs-parser | 21.1.1 | phat-trien | không | ISC | siêu dữ liệu | cho-phep |  |  |  |
| yocto-queue | 0.1.0 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| yocto-spinner | 1.2.2 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| yoctocolors | 2.2.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| zod | 4.6.7 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| zod-validation-error | 4.0.2 | phat-trien | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
| zustand | 5.1.0 | san-pham | không | MIT | siêu dữ liệu | cho-phep |  |  |  |
