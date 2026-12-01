"""Round preview recipes for the side-view cast."""

from importlib import import_module


def round_preview(package: str, character: str):
    """Load the round recipe when the caller reads `ROUND`."""
    def get_attribute(name: str):
        if name == "ROUND":
            return import_module(f"{package}._round_looks.{character}").ROUND
        raise AttributeError(f"module {package + '.' + character!r} has no attribute {name!r}")

    return get_attribute
