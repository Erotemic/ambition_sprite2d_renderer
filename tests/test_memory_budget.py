"""Large allocations leave enough memory for other work."""

import sys

import pytest

from ambition_sprite2d_renderer.core import memory_budget as mb


@pytest.fixture(autouse=True)
def isolate_cgroup(tmp_path, monkeypatch):
    monkeypatch.setattr(mb, "_CGROUP_MEMBERSHIP", tmp_path / "missing")


@pytest.fixture
def meminfo(tmp_path, monkeypatch):
    def set_available(gib):
        path = tmp_path / "meminfo"
        path.write_text(f"MemTotal: 18000000 kB\nMemAvailable: {int(gib * (1 << 20))} kB\n", encoding="ascii")
        monkeypatch.setattr(mb, "_MEMINFO", str(path))

    monkeypatch.setattr(mb, "RESERVE_BYTES", 1 << 30)
    if sys.platform == "linux":
        monkeypatch.setattr(mb, "_ALLOCATION_LOCK", tmp_path / "pages.lock")
    return set_available


def test_a_page_that_fits_passes(meminfo):
    meminfo(8.0)
    with mb.reserve_images([(15040, 11968)], "giant page"):
        pass


def test_a_page_that_would_leave_too_little_names_itself(meminfo):
    meminfo(1.5)
    with pytest.raises(mb.OutOfImageMemory, match=r"giant page \(15040x11968 RGBA\)"):
        with mb.reserve_images([(15040, 11968)], "giant page"):
            pass


def test_pages_made_together_are_counted_together(meminfo):
    meminfo(3.0)
    with mb.reserve_images([(15040, 11968)] * 2, "layers"):
        pass
    with pytest.raises(mb.OutOfImageMemory, match="4 RGBA page"):
        with mb.reserve_images([(15040, 11968)] * 4, "layers"):
            pass


def test_small_images_and_unknown_memory_are_not_checked(tmp_path, monkeypatch):
    monkeypatch.setattr(mb, "_MEMINFO", str(tmp_path / "missing"))
    if sys.platform == "linux":
        monkeypatch.setattr(mb, "_ALLOCATION_LOCK", tmp_path / "pages.lock")
    with mb.reserve_images([(15040, 11968)], "anything"):
        pass
    assert mb.available_bytes() is None
    monkeypatch.setattr(mb, "available_bytes", lambda: 0)
    with mb.reserve_images([(256, 256)], "a frame"):
        pass


def test_a_shared_cgroup_limit_accounts_for_other_workers(tmp_path, monkeypatch, meminfo):
    meminfo(8.0)
    group_root = tmp_path / "cgroup"
    parent = group_root / "publish"
    child = parent / "worker"
    child.mkdir(parents=True)
    membership = tmp_path / "membership"
    membership.write_text("0::/publish/worker\n", encoding="utf8")
    monkeypatch.setattr(mb, "_CGROUP_MEMBERSHIP", membership)
    monkeypatch.setattr(mb, "_CGROUP_ROOT", group_root)

    mib = 1 << 20
    (parent / "memory.max").write_text(str(512 * mib))
    (parent / "memory.current").write_text(str(480 * mib))
    (child / "memory.max").write_text("max")
    with pytest.raises(mb.OutOfImageMemory, match="atlas page.*within the Linux memory group"):
        with mb.reserve_images([(4096, 4096)], "atlas page"):
            pass

    (parent / "memory.current").write_text(str(400 * mib))
    with mb.reserve_images([(4096, 4096)], "atlas page"):
        pass


@pytest.mark.skipif(sys.platform != "linux", reason="Uses the Linux allocation lock")
def test_other_open_file_descriptions_wait_for_large_page_initialization(meminfo):
    import fcntl

    meminfo(8.0)
    with mb._ALLOCATION_LOCK.open("a") as other_process:
        with mb.reserve_images([(4096, 4096)], "atlas page"):
            with pytest.raises(BlockingIOError):
                fcntl.flock(other_process, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(other_process, fcntl.LOCK_EX | fcntl.LOCK_NB)
