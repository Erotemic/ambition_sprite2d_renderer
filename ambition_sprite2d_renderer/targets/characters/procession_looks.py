"""The Museum of Superseded Things fighter costumes."""

from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

from ...authoring.rigdoc import RigDocument
from ...museum.procession.costumes import fit
from . import alice_v2, bob


def dress_bob(style, directory):
    @cache
    def fitted(doc):
        view = doc.source_path.name.split(".")[0].removeprefix("bob_")
        return fit(doc, style, view, directory)

    def view_doc(row, left=False):
        return fitted(bob._view(row, left))

    return view_doc


def dress_alice(style, directory, rigs):
    paths = {}
    for view, path in rigs.items():
        doc = fit(RigDocument.load(path), style, view, directory)
        doc.save(doc.source_path)
        paths[view] = doc.source_path
    return paths


def entry(target, style, label):
    base = alice_v2 if style.startswith("alice_") else bob
    actor = {
        "character_id": "npc_" + target,
        "display_name": f"{base.ACTOR_METADATA['actor']['display_name']} ({label})",
    }

    def build_views(directory, **selection):
        rigs = alice_v2.build(directory / "base", **selection)
        return dress_alice(style, directory, rigs)

    def publish(render, out_dir, **opts):
        if base is alice_v2:
            return render(out_dir, target=target, build_views=build_views, **opts)
        with TemporaryDirectory() as tmp:
            return render(out_dir, target=target, view_doc=dress_bob(style, Path(tmp)), **opts)

    def sheet(out_dir, **opts):
        return publish(base.render, out_dir, actor=actor)

    def portraits(out_dir, **opts):
        return publish(base.render_portraits, out_dir)

    return {
        "render": sheet,
        "render_portraits": portraits,
        "actor_metadata": dict(base.ACTOR_METADATA, actor=actor),
    }


# The catalog sorts these ids to show each fighter in historical order.
LOOKS = {
    "alice_01_puppet": ("alice_puppet", "Jointed Puppet"),
    "bob_01_puppet": ("bob_puppet", "Jointed Puppet"),
    "alice_02_tailored": ("alice_tailored", "Long Coat"),
    "bob_02_tailored": ("bob_tailored", "Tool Belt"),
    "alice_03_satchel": ("alice_satchel", "Satchel"),
    "bob_03_satchel": ("bob_satchel", "Satchel"),
    "alice_04_white": ("alice_white", "White Coat"),
    "bob_04_wrench": ("bob_wrench", "First Wrench"),
}
TARGETS = {key: entry(key, *look) for key, look in LOOKS.items()}
