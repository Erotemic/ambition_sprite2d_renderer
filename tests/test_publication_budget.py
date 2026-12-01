"""A publication keeps the memory limits of its own and other active runs."""

from subprocess import CompletedProcess

import pytest

from ambition_sprite2d_renderer import publication_budget as budget


@pytest.fixture
def systemd_groups(tmp_path, monkeypatch):
    membership = tmp_path / "membership"
    root = tmp_path / "cgroup"
    manager = root / "user.slice" / "user@1000.service"
    current = root / "user.slice" / "session-3.scope"
    publication = manager / "app.slice" / budget._SCOPE
    publication.mkdir(parents=True)
    current.mkdir(parents=True)
    membership.write_text(f"0::/{current.relative_to(root)}\n")
    monkeypatch.setattr(budget.sys, "platform", "linux")
    monkeypatch.setattr(budget, "_CGROUP_MEMBERSHIP", membership)
    monkeypatch.setattr(budget, "_CGROUP_ROOT", root)
    monkeypatch.setenv(budget._LIMIT_ENV, "1500")

    def command(*args):
        if args[0] == "systemctl":
            return CompletedProcess(args, 0, f"/{manager.relative_to(root)}\n", "")
        pytest.fail("A conflicting memory limit must stop the build before moving it")

    monkeypatch.setattr(budget, "_command", command)
    return current, publication


def test_a_run_keeps_the_memory_limit_of_its_current_group(systemd_groups):
    current, _ = systemd_groups
    (current / "memory.max").write_text(str(2000 << 20))
    with pytest.raises(ValueError, match="cannot move this run out of its memory group session-3.scope"):
        budget.enter_budget()


def test_a_run_keeps_the_memory_limit_of_active_publications(systemd_groups):
    _, publication = systemd_groups
    (publication / "memory.max").write_text(str(2000 << 20))
    with pytest.raises(ValueError, match="publication scope is 2000 MiB.*requests 1500 MiB"):
        budget.enter_budget()
