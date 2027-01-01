"""Policy rows read by sprite authors and publication workers."""
from __future__ import annotations

from .content_library import manifest_path as library_path, read as library


_POLICY: dict = {}


def policy() -> dict:
    """The sprite policy file, parsed once per file version (a report asks once per target)."""
    import copy
    from .yaml_io import safe_load
    path = library_path().parent / library()["producers"]["sprites"]["policy"]
    st = path.stat()
    stamp = (str(path), st.st_size, st.st_mtime_ns)
    if _POLICY.get("stamp") != stamp:
        _POLICY.update(stamp=stamp, data=safe_load(path.read_text()))
    return copy.deepcopy(_POLICY["data"])


def target_policy(name: str) -> dict:
    """The part of the sprite policy a target's render reads."""
    rules = policy()
    found = _single_target_policy(rules, name)
    if companion := rules.get("shared_part_pages", {}).get(name):
        found["shared_part_pages"] = {companion: _single_target_policy(rules, companion)}
    return found


def _single_target_policy(rules, name):
    found = {"static_prop": rules["static_props"].get(name)}
    baked = rules.get("baked_pages", {}).get(name)
    if baked:
        # A part-first sheet whose pages the game still reads (`build_sheet`).
        found["baked_pages"] = baked
    tweened = rules.get("tween_rows", {}).get(name)
    if tweened is not None:
        # The clips its part flipbook tweens (`declared_tween_rows`).
        found["tween_rows"] = list(tweened)
    return found


def shared_part_owners() -> dict[str, str]:
    """Map each companion to the form that publishes its shared pages."""
    pairs = policy().get("shared_part_pages", {})
    owners = {companion: primary for primary, companion in pairs.items()}
    if len(owners) != len(pairs) or owners.keys() & pairs.keys():
        raise ValueError("Each shared part page pair needs two distinct forms")
    return owners


def look_owners() -> dict[str, str]:
    """Map each look that is only other colours to the character that publishes it."""
    from .targets.characters._cast.swaps import RECOLOURED, looks_of
    return {look: target for target in RECOLOURED for look in looks_of(target)}


def form_owners() -> dict[str, str]:
    """Map each target that is published with another one to that one."""
    return shared_part_owners() | look_owners()


def forms_of(owners: dict[str, str]) -> dict[str, list[str]]:
    forms: dict[str, list[str]] = {}
    for form, primary in owners.items():
        forms.setdefault(primary, []).append(form)
    return forms

