"""STABILITY SETTINGS (15 Dec 2026) — things that let the box run for months without a hand on it.

Read on the box that day: the container's log had no size limit (driver json-file, no options), 42 picture sets had never
been removed, and the process held 962 MiB after 147 hours with a flat cache. These tests keep the three answers in place.
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _text(name: str) -> str:
    p = ROOT / name
    if not p.exists():                      # the image holds the adapter and scripts, not the compose file or the Dockerfile
        pytest.skip(f"{name} is not in this checkout")
    return p.read_text()


def test_the_container_log_has_a_ceiling():
    text = _text("docker-compose.yml")
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    i = lines.index("    logging:")
    assert lines[i + 1:i + 5] == ["      driver: json-file", "      options:", '        max-size: "20m"', '        max-file: "3"']
    assert "    mem_limit: 2g" in lines     # the memory ceiling of 8 Dec stays


def test_old_picture_sets_are_removed_by_the_container_that_made_them():
    sh = _text("scripts/screenshots.sh")
    assert "SCREENSHOT_SETS_KEEP:-10" in sh
    # the pictures belong to root (the browser container writes them), so the same container removes the old sets,
    # and the browser script's own exit code is what the step reports
    assert 'rc=\\$?; ls -1dt /out/*/ 2>/dev/null | tail -n +$((KEEP + 1))' in sh and 'exit \\$rc"' in sh


def test_the_allocator_setting_is_in_the_image():
    assert "MALLOC_ARENA_MAX=2" in _text("Dockerfile")


def test_health_memory_carries_pythons_own_block_count(client):
    m = client.get("/api/terminal/health").json()["adapter"]["memory"]
    assert isinstance(m["python_blocks"], int) and m["python_blocks"] > 0
    assert "python_blocks" in m["source"] or m["state"] == "NOT AVAILABLE"
