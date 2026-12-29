"""Tree-first root contacts, authored yaw views and species-aware parts."""
from dataclasses import replace
import pytest
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.targets.characters import treant as t
from ambition_sprite2d_renderer.targets.characters._imp_parts import reflect


def test_roots_peel_and_replant_while_attack_roots_stay_planted():
    def identity(p): return p
    s=t.SPECIES['oak']
    idle=t.root_points('side',s,t.Pose(),identity)
    assert len(idle)==5
    for q in (t.anticipation(.8), t.Pose(swing=1), t.Pose(follow=1)):
        moving=t.root_points('side',s,q,identity)
        assert [r[-1] for r in idle.values()]==[r[-1] for r in moving.values()]
    lifted=set()
    for i in range(16):
        points=t.root_points('side',s,t.pose('walk',i,16),identity)
        supporting=[name for name,(_,_,p) in points.items() if p[1]==idle[name][-1][1]]
        assert len(supporting)>=3
        lifted.update(set(points)-set(supporting))
    assert lifted==set(idle)


def test_species_change_structure_not_just_color():
    styles=list(t.SPECIES.values())
    assert len({tuple(t.crown_layout('side',s)) for s in styles})==len(styles)
    assert len({t.root_points('side',s,t.Pose(),lambda p:p)['near_front'][-1] for s in styles})>=3
    assert t.SPECIES['dead_snag'].leaf_density==0
    assert t.SPECIES['pine'].habit=='conifer'
    assert t.SPECIES['willow'].habit=='weeping'
    assert t.trunk_point((40,-110),styles[0])!=t.trunk_point((40,-110),styles[1])
    custom=replace(styles[0],root_spread=1.2,leaf_density=.4)
    assert t.root_points('side',custom,t.Pose(),lambda p:p)['near_front'][-1][0]>111
    with pytest.raises(ValueError):replace(styles[0],leaf_density=2)


def test_turnaround_and_variant_bounds():
    for s in t.SPECIES:
        frames=[t._render_frame('turnaround',i,5,s) for i in range(5)]
        assert len({f.tobytes() for f in frames})==5
        assert frames[0].tobytes()==reflect(frames[4],t.BODY_BOX).tobytes()
        assert frames[1].tobytes()==reflect(frames[3],t.BODY_BOX).tobytes()
        for f in frames+[t._render_frame('uproot',30,t.UPROOT_COUNT,s),t._render_frame('attack_side',24,50,s),t._render_frame('death',19,20,s)]:
            x,y,r,b=f.getchannel('A').getbbox()
            assert min(x,y,f.width-r,f.height-b)>2,(s,(x,y,r,b))


def test_part_first_roots_and_boughs():
    rows=[('walk',4,85),('turnaround',5,64),('attack_side',8,40)]
    x0,_,x1,y1=t.BODY_BOX
    book=build_rig_flipbook(t.TARGET_NAME,rows,t._render_frame,None,
                            ((x0+x1-1)/2,y1-1),t.FRAME_SIZE,(),paint=False,
                            track_parents=t.TRACK_PARENTS)
    assert not book.baked_clips
    assert book.track_parents['root_near_front_tip']=='root_near_front_base'
    assert book.track_parents['near_bough_tip']=='near_bough_base'
    _,walk=book.clips['walk']
    parts=[d for f in walk for d in f if d.track=='root_near_front_tip']
    assert len(parts)==4 and len({d.part for d in parts})==1
    assert len({d.rotation for d in parts})>1
    book.pack()
    assert book.packed_texels()<book.frame_count()*t.FRAME_SIZE[0]*t.FRAME_SIZE[1]
