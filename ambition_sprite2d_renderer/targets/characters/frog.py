"""An original storybook-inspired anthropomorphic frog."""
from . import _person_rig as R
from ._amphibian_friends import FROG, make_person, metadata

TARGET_NAME = 'frog'
DISPLAY_NAME = TARGET_NAME.capitalize()
X = make_person(FROG)
ACTOR_METADATA = metadata(FROG, X)
ROWS = X.rows
_render_frame = X.render_frame
render, main, render_canonical = R.entry_points(X, ACTOR_METADATA, DISPLAY_NAME)
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}

def render_portraits(out_dir, **opts):
    del opts
    return X.portraits(out_dir, {
        'default': ('idle', tuple(range(8)), 150, True),
        'portrait': ('idle', (0,), 0, False),
        'talking': ('talk', tuple(range(8)), 115, True),
    }, still='portrait', view_width=62.)


if __name__ == '__main__':
    raise SystemExit(main())
