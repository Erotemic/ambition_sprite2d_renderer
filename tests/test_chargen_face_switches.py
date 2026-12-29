"""Complete face drawings must never fade out during an expression swap."""
import itertools

from ambition_sprite2d_renderer.authoring.rigdoc import sample_channel_spec
from ambition_sprite2d_renderer.chargen import face
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.motion import build_library, solve_clip, pose_at
from ambition_sprite2d_renderer.chargen.pose3d import RestFrame, ViewSolver
from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document, PX_PER_CM
from ambition_sprite2d_renderer.targets.characters.townsfolk import SPECS, load


def assert_opaque_face(state):
    for prefix in ('face_mouth__','face_eyes__','face_brows__'):
        values = [state.get(n, face.face_channel_default(n))
                  for n in face.all_face_channel_names() if n.startswith(prefix)]
        assert set(values) <= {0., 1.}
        assert sum(values) == 1.


def test_all_face_and_viseme_swaps_keep_one_opaque_feature():
    poses = [face.face_channels(e,v) for e in face.FACES for v in face.VISEMES]
    for a,b in itertools.product(poses, repeat=2):
        for phase in (0.,.25,.49,.5,.75,1.):
            assert_opaque_face(face.blend_face_channels(a,b,phase))


def test_dennis_death_and_dialogue_keep_the_bill_opaque(tmp_path):
    spec, game = load(SPECS.parent/'lineage_variants'/'dennis_finch_first.chargen.yaml')
    assert spec.face.expression_profile == 'dennis'
    assert face.expression_palette('dennis')['happy'].smile > face.EMOTIONS['happy'].smile
    view=VIEW_BY_KEY['side']
    fig,drawn=draw_views(spec,[view])
    doc=view_document(spec,fig,drawn[0],tmp_path/'dennis.svg',tmp_path)
    solver=ViewSolver(fig,view,doc,PX_PER_CM)
    lib=build_library(fig,game['grip'])
    for name in ('death','death_idle','talk','hurt','fight_idle','jab_2','item_swing'):
        clip=lib[name]
        # Both the continuous authored pose and its generated rig channels
        # must satisfy the invariant (including exact key boundaries).
        for i in range(101):
            assert_opaque_face(pose_at(clip,i/100,RestFrame(fig)).face)
        solved=solve_clip(clip,solver)
        phases={i/100 for i in range(101)} | {i/max(1,solved['frames']-int(not solved['loop'])) for i in range(solved['frames'])}
        for phase in phases:
            state={k:sample_channel_spec(v,phase,solved['loop']) for k,v in solved['channels'].items() if face.is_face_swap_channel(k)}
            assert_opaque_face(state)
        if name == 'death':
            state={k:sample_channel_spec(v,1.,False) for k,v in solved['channels'].items()}
            assert state.get(face.mouth_part('neutral')+'_vis',1.) == 1.
            assert state.get(face.mouth_part('pained')+'_vis',0.) == 0.
            assert state['face_blink_vis'] == 1.
