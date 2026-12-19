"""F27 T040: chạy lệnh kiểm tra trên các gói ngoại tuyến tổng hợp."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

CHECKER = Path(__file__).resolve().parents[2] / "tools" / "check_offline_bundle.py"
DIGEST = "sha256:" + "a" * 64


def run_check(root):
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(CHECKER), str(root)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def make_bundle(root, *, rules_only=False, cache_model="qwen3:1.7b", image_pin=DIGEST):
    items = []

    def add(kind, path, content, **metadata):
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        blob = content.encode("utf-8")
        file.write_bytes(blob)
        items.append(
            {
                "kind": kind,
                "name": file.stem,
                "path": path,
                "bytes": len(blob),
                "sha256": hashlib.sha256(blob).hexdigest(),
                **metadata,
            }
        )

    add("image", "images/cuunan-api.tar", "api", pinned=DIGEST, license="PSF-2.0")
    add("image", "images/cuunan-web.tar", "web", pinned=image_pin, license="MIT")
    add("tiles", "tiles/vn-dak-lak.pmtiles", "tiles")
    add("fonts", "tiles/basemaps-assets/fonts/map.pbf", "fonts")
    add("scenario", "scenario/replay.jsonl", '{"text":"0900000123"}')
    add("config", "infra/demo.env", "CUUNAN_MODE=OFFLINE")
    add("script", "infra/start.sh", "#!/usr/bin/env bash")
    manifest = {
        "bundle_version": 1,
        "created_at": "2026-12-11T08:00:00Z",
        "source_commit": "abc1234",
        "rules_only": rules_only,
        "items": items,
    }
    if not rules_only:
        add("image", "images/ollama.tar", "ollama", pinned=DIGEST, license="MIT")
        add("model", "models/ollama-models.tar", "model", license="Apache-2.0")
        add("llm_cache", "cache/llm_cache.json", json.dumps({"key": {"model": cache_model}}))
        manifest["llm"] = {"model": "qwen3:1.7b", "prompt_version": "demo"}
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_complete_bundle_passes(tmp_path):
    make_bundle(tmp_path)
    result = run_check(tmp_path)
    assert result.returncode == 0, result.stdout
    assert "GÓI HỢP LỆ" in result.stdout


def test_missing_item_is_named(tmp_path):
    make_bundle(tmp_path)
    (tmp_path / "tiles/vn-dak-lak.pmtiles").unlink()
    result = run_check(tmp_path)
    assert result.returncode == 1
    assert "THIẾU vn-dak-lak" in result.stdout


def test_hash_mismatch_is_named(tmp_path):
    make_bundle(tmp_path)
    (tmp_path / "images/cuunan-web.tar").write_bytes(b"wEb")
    result = run_check(tmp_path)
    assert result.returncode == 1
    assert "LỆCH images/cuunan-web.tar" in result.stdout


@pytest.mark.parametrize("pin", ["cuunan-web:latest", "cuunan-web:abc1234"])
def test_image_tag_without_digest_rejected(tmp_path, pin):
    make_bundle(tmp_path, image_pin=pin)
    result = run_check(tmp_path)
    assert result.returncode == 1
    assert "ẢNH CHƯA GHIM cuunan-web" in result.stdout


@pytest.mark.parametrize("kind", ["image", "model"])
def test_image_and_model_license_required(tmp_path, kind):
    make_bundle(tmp_path)
    manifest_file = tmp_path / "manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    item = next(item for item in manifest["items"] if item["kind"] == kind)
    del item["license"]
    manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
    result = run_check(tmp_path)
    assert result.returncode == 1
    assert f"THIẾU GIẤY PHÉP {item['path']}" in result.stdout


@pytest.mark.parametrize("path", [".env", "infra/demo.key", "ledger.jsonl", "state/example.txt"])
def test_secret_and_state_files_rejected(tmp_path, path):
    make_bundle(tmp_path)
    bad = tmp_path / path
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_bytes(b"synthetic demo fixture")
    result = run_check(tmp_path)
    assert result.returncode == 1
    assert f"TỆP CẤM {path}" in result.stdout


def test_real_looking_phone_rejected(tmp_path):
    make_bundle(tmp_path)
    (tmp_path / "scenario/not-listed.txt").write_text("0900 001 234", encoding="utf-8")
    result = run_check(tmp_path)
    assert result.returncode == 1
    assert "SỐ ĐIỆN THOẠI scenario/not-listed.txt:1" in result.stdout
    assert "0900 001 234" not in result.stdout


def test_cache_model_mismatch_rejected(tmp_path):
    make_bundle(tmp_path, cache_model="another-model")
    result = run_check(tmp_path)
    assert result.returncode == 1
    assert "BỘ ĐỆM SAI MÔ HÌNH" in result.stdout


def test_rules_only_bundle_passes(tmp_path):
    make_bundle(tmp_path, rules_only=True)
    result = run_check(tmp_path)
    assert result.returncode == 0, result.stdout
