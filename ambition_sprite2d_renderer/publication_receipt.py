"""Machine results for one sprite or scenery publication."""
from contextlib import redirect_stdout
import json
import subprocess
import sys


class BuildReceipt:
    def __init__(self, producer, requested, mode):
        self.producer = producer
        self.requested = list(dict.fromkeys(requested))
        self.mode = mode
        self.units = {}
        self.include(self.requested)
        self.store = None
        self.selection = None

    def include(self, units):
        for unit in units:
            self.units.setdefault(unit, {"outcome": "not_run", "accepted_bundle": None})

    def record(self, unit, outcome, *, bundle=None, reused=None, error=None, owner=None):
        row = self.units[unit]
        row.update(outcome=outcome, accepted_bundle=bundle)
        if reused is not None:
            row["reused_bundle"] = reused
        if error is not None:
            row["error"] = str(error)
        if owner is not None:
            row["owner"] = owner

    def selected(self, before, after, *, cut="publish"):
        """Store calls this with the selections at its publication cut."""
        self.selection = {"cut": cut, "before": before["generation"], "after": after["generation"]}
        for unit, row in self.units.items():
            row["selected_before"] = before["bundles"].get(unit)
            row["selected_after"] = after["bundles"].get(unit)

    def describe(self, error):
        bundles = {}
        for row in self.units.values():
            for field in ("accepted_bundle", "reused_bundle", "selected_before", "selected_after"):
                key = row.get(field)
                if key and key not in bundles:
                    try:
                        bundles[key] = {"recipe": self.store.bundle(key)["recipe"]}
                    except (OSError, ValueError) as unavailable:
                        bundles[key] = {"error": str(unavailable)}
        return {"schema": 1, "producer": self.producer, "requested": self.requested,
                "mode": self.mode, "selection": self.selection, "units": self.units,
                "bundles": bundles, "error": str(error) if error is not None else None}

    def run(self, build):
        error = None
        try:
            with redirect_stdout(sys.stderr):
                build(self)
        except (ValueError, OSError, subprocess.CalledProcessError) as caught:
            print(f"{self.producer} publication: {caught}", file=sys.stderr)
            error = caught
        print(json.dumps(self.describe(error), sort_keys=True))
        return int(error is not None)
