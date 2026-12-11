"""Kiểm tra gói demo ngoại tuyến F27 bằng thư viện chuẩn."""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath

MANIFEST = "manifest.json"
REQUIRED_KINDS = {"image", "tiles", "fonts", "scenario", "config", "script"}
MODEL_KINDS = {"model", "llm_cache"}
TEXT_SUFFIXES = {".json", ".jsonl", ".txt", ".md", ".env", ".yml", ".yaml", ".csv", ".sh"}
PHONE = re.compile(r"(?<!\w)(?:(?:\+?84|0)[ .-]*[35789](?:[ .-]*\d){8}|02(?:[ .-]*\d){9})(?!\w)")
IMAGE_PIN = re.compile(r"sha256:[a-f0-9]{64}")


class BundleError(ValueError):
    """Gói không hợp lệ."""


def forbidden(path: PurePosixPath) -> bool:
    parts = [p.casefold() for p in path.parts]
    name = parts[-1]
    return (
        any(p in {"state", ".state"} for p in parts)
        or name == ".env"
        or name.startswith((".env.", "vault"))
        or name.endswith((".key", ".pem"))
        or name in {"ledger.jsonl", "ledger.sqlite3"}
    )


def bundle_files(root: Path) -> set[str]:
    files = set()
    for file in sorted(root.rglob("*")):
        relative = file.relative_to(root).as_posix()
        if file.is_symlink() or file.is_junction():
            raise BundleError(f"TỆP CẤM {relative}")
        if file.is_dir():
            continue
        if not file.is_file() or forbidden(PurePosixPath(relative)):
            raise BundleError(f"TỆP CẤM {relative}")
        files.add(relative)
    return files


def check_phone(file: Path, relative: str) -> None:
    if file.suffix.lower() in TEXT_SUFFIXES:
        with file.open(encoding="utf-8-sig") as stream:
            for number, line in enumerate(stream, 1):
                for match in PHONE.finditer(line):
                    digits = re.sub(r"\D", "", match.group())
                    if not re.fullmatch(r"0900000\d{3}", digits):
                        raise BundleError(f"SỐ ĐIỆN THOẠI {relative}:{number}")


def manifest_items(root: Path, files: set[str]) -> tuple[dict, dict[str, dict]]:
    data = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    if (
        not isinstance(data, dict)
        or type(data.get("bundle_version")) is not int
        or data["bundle_version"] != 1
    ):
        raise BundleError("manifest.json: bundle_version phải là 1")
    if (
        type(data.get("rules_only")) is not bool
        or not re.fullmatch(r"[0-9a-f]{7,40}", str(data.get("source_commit", "")))
        or not isinstance(data.get("items"), list)
    ):
        raise BundleError("manifest.json: sai rules_only, source_commit hoặc items")
    created = data.get("created_at")
    if not isinstance(created, str) or datetime.fromisoformat(created).utcoffset() is None:
        raise BundleError("manifest.json: created_at phải có múi giờ")

    items = {}
    for row in data["items"]:
        if not isinstance(row, dict) or not isinstance(row.get("path"), str):
            raise BundleError("manifest.json: mục thiếu path")
        relative = row["path"]
        path = PurePosixPath(relative)
        if (
            not path.parts
            or path.is_absolute()
            or ".." in path.parts
            or path.as_posix() != relative
            or any(c in relative for c in "\\:\r\n\0")
            or forbidden(path)
            or relative in {MANIFEST, "SHA256SUMS"}
            or relative in items
        ):
            raise BundleError(f"ĐƯỜNG DẪN KHÔNG HỢP LỆ {relative!r}")
        name = row.get("name")
        kind = row.get("kind")
        if (
            not isinstance(name, str)
            or not name
            or not isinstance(kind, str)
            or kind not in REQUIRED_KINDS | MODEL_KINDS
        ):
            raise BundleError(f"manifest.json: sai name hoặc kind cho {relative}")
        if relative not in files:
            raise BundleError(f"THIẾU {name} ({relative})")
        items[relative] = row
    return data, items


def check_bundle(root: Path) -> tuple[int, int]:
    files = bundle_files(root)
    data, items = manifest_items(root, files)
    required_kinds = REQUIRED_KINDS if data["rules_only"] else REQUIRED_KINDS | MODEL_KINDS
    required_images = {"cuunan-api.tar", "cuunan-web.tar"}
    if not data["rules_only"]:
        required_images.add("ollama.tar")
        llm = data.get("llm")
        if not isinstance(llm, dict) or any(
            not isinstance(llm.get(k), str) or not llm[k] for k in ("model", "prompt_version")
        ):
            raise BundleError("THIẾU llm.model hoặc llm.prompt_version")
    for missing in sorted(required_kinds - {row["kind"] for row in items.values()}):
        raise BundleError(f"THIẾU {missing}")
    for missing in sorted(
        required_images - {Path(p).name for p, row in items.items() if row["kind"] == "image"}
    ):
        raise BundleError(f"THIẾU {missing}")

    for relative in sorted(files):
        check_phone(root / relative, relative)
    for extra in sorted(files - set(items) - {MANIFEST, "SHA256SUMS"}):
        raise BundleError(f"TỆP NGOÀI BẢNG KÊ {extra}")

    size = 0
    for relative, row in items.items():
        file = root / relative
        kind = row["kind"]
        if kind == "image":
            pin = row.get("pinned")
            if not isinstance(pin, str) or not IMAGE_PIN.fullmatch(pin):
                raise BundleError(f"ẢNH CHƯA GHIM {row['name']}")
        if kind in {"image", "model"}:
            license_name = row.get("license")
            if not isinstance(license_name, str) or not license_name.strip():
                raise BundleError(f"THIẾU GIẤY PHÉP {relative}")
        actual_size = file.stat().st_size
        with file.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if type(row.get("bytes")) is not int or row["bytes"] != actual_size or row.get("sha256") != digest:
            raise BundleError(f"LỆCH {relative}")
        size += actual_size
        if kind == "llm_cache" and not data["rules_only"]:
            cache = json.loads(file.read_text(encoding="utf-8"))
            model = data["llm"]["model"]
            if (
                not isinstance(cache, dict)
                or not cache
                or any(not isinstance(entry, dict) or entry.get("model") != model for entry in cache.values())
            ):
                raise BundleError(f"BỘ ĐỆM SAI MÔ HÌNH {relative}")
    return len(items), size


def main() -> int:
    # Console Windows mặc định cp1252: không đổi thì in thông điệp tiếng Việt làm lệnh chết giữa chừng.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="Thư mục gói demo")
    root = parser.parse_args().bundle
    if not (root / MANIFEST).is_file():
        print(f"THIẾU {MANIFEST}")
        return 2
    try:
        count, size = check_bundle(root)
    except BundleError as exc:
        print(exc)
        return 1
    except (OSError, ValueError):
        print("Không đọc được bảng kê hoặc tệp trong gói.")
        return 1
    print(f"GÓI HỢP LỆ: {count} mục, {size / 1_000_000_000:.3f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
