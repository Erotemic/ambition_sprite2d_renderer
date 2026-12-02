"""Mechanical continuity, endpoint posture and published transformation poses."""
import math

import pytest
from ambition_sprite2d_renderer.targets.characters import _mechanical_bull_assembly as assembly
from ambition_sprite2d_renderer.targets.characters import mechanical_bull_transform as t
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox


def test_geometry_throughout_transform():
    prev = None
    for i in range(1001):
        g = assembly.geometry(i / 1000)
        for h in g['hips'].values():
            assert math.dist(h.root,h.joint) == pytest.approx(assembly.HIP_LINK)
            assert math.dist(h.joint,h.tip) == pytest.approx(assembly.HIP_LINK)
        for l in (*g['legs'].values(),*g['arms'].values()):
            assert math.dist(l.link.root,l.link.joint) == pytest.approx(assembly.UPPER)
            assert math.dist(l.link.joint,l.link.tip) == pytest.approx(assembly.LOWER)
        for l in g['legs'].values():
            assert l.link.tip == pytest.approx(l.goal)
            assert l.link.tip[1] + assembly.bull.HOOF_BOTTOM <= assembly.GROUND + 1e-6
        # At least one rear foot always supports the chassis.
        assert max(l.link.tip[1] for l in g['legs'].values()) == pytest.approx(assembly.GROUND-13)
        for arm in g['arms'].values():
            ext=math.dist(arm.link.root,g['shoulder'])
            assert 15-1e-6 <= ext <= 44+1e-6
            assert 60-ext >= 16-1e-6
        assert math.dist(g['neck_root'],g['head']) == pytest.approx(assembly.NECK_LENGTH)
        assert math.dist(g['belt'].root,g['belt'].joint) == pytest.approx(assembly.BELT_LINK)
        assert math.dist(g['belt'].joint,g['belt'].tip) == pytest.approx(assembly.BELT_LINK)
        span=math.dist(g['front']((24,20)),g['rear']((-38,15)))
        assert 45 < span < 47+45  # two overlapping fixed actuator halves
        if prev:
            assert math.dist(g['origin'],prev['origin']) < 1.
            for side,l in g['arms'].items():
                assert abs(l.terminal_angle-prev['arms'][side].terminal_angle) < 2.
        prev=g
    start,end=assembly.geometry(0),assembly.geometry(1)
    assert start['head_angle']==-9 and end['head_angle']==12
    assert end['head_angle']-end['body'] >= 95  # counter-rotation, not a nose-up bull
    assert end['neck_angle'] < -80
    assert start['muzzle']==0 and end['muzzle']==1
    assert math.dist(*[v.link.root for v in end['arms'].values()]) >= 87
    assert math.dist(*[v.link.root for v in end['legs'].values()]) >= 70
    for l in start['arms'].values():
        assert l.link.tip[1]+13 == pytest.approx(assembly.GROUND)
    assert all(l.link.tip[1]+25 < assembly.GROUND-30 for l in end['arms'].values())


def test_identical_assembly_rasters_and_reversible_endpoints():
    # Parts keep their geometry when a locked run uses one raster.
    grouped = {'far_palm', 'near_palm'}
    merged = {f'{side}_{track}' for side in ('near','far')
              for track in ('thumb','digit_0','digit_1','digit_tip_0','digit_tip_1')}
    for face in (1,-1):
        baseline=None; placements=None; samples={}
        for i in range(assembly.BODY_FRAMES):
            im,record,ops=assembly.frame_at(i/(assembly.BODY_FRAMES-1),face,inspect=True,pack_folded=True)
            current={d.name:(id(d.image),d.pivot,d.scale_y) for d in ops}
            assert len(current)==len(ops)
            if placements is None: placements=set(record)
            assert set(record)==placements
            assert set(current) == (placements - assembly.FOLDED_INTERNAL - merged if i == 0 else placements)
            if i == 0: folded = current
            if i == 1:
                baseline = current
                assert all(folded[name]==baseline[name] for name in set(folded)-grouped)
                assert all(folded[name]!=baseline[name] for name in grouped)
            if i > 0: assert current==baseline
            box=visible_bbox(im)
            assert box and 0<box[0]<box[2]<im.width and 0<box[1]<box[3]<im.height
            assert box[3] <= assembly.GROUND+6
            if i in (0,assembly.BODY_FRAMES//2,assembly.BODY_FRAMES-1):samples[i]=(im,record)
        start=samples[0][1];end=samples[assembly.BODY_FRAMES-1][1]
        assert abs(end['horn_near'][1]-start['horn_near'][1]) > 70
        assert 'near_digit_0' in baseline and 'near_digit_tip_0' in baseline and 'near_thumb' in baseline
        assert math.dist(end['saddle_seat'][0],start['saddle_seat'][0]) > 10
        assert abs(end['saddle_seat'][1]-start['saddle_seat'][1]) >= 80
        suffix='' if face==1 else '~mirrored'
        for i,(im,_) in samples.items():
            assert im.tobytes()==t.render_frame('revert'+suffix,assembly.BODY_FRAMES-1-i,assembly.BODY_FRAMES).tobytes()
        assert samples[0][0].tobytes()==t.render_frame('idle'+suffix,0,1).tobytes()
        assert samples[assembly.BODY_FRAMES-1][0].tobytes()==t.render_frame('robot_idle'+suffix,0,1).tobytes()


def test_transform_publication(tmp_path, monkeypatch):
    # The exhaustive source-frame test covers the full 49-frame sequence.
    # Keep the publication smoke test small; a full sheet is built by the CLI.
    rows=[(r,7 if r in ('transform','revert') else n,ms) for r,n,ms in t.BASE_ROWS]
    monkeypatch.setattr(t,'BASE_ROWS',rows)
    monkeypatch.setattr(t,'ROWS',rows+[(r+'~mirrored',n,ms) for r,n,ms in rows])
    t.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'mechanical_bull_transform_parts.ron')
    assert fb.realize=='parts' and not fb.baked_clips
    assert set(fb.clips)=={r for r,_,_ in t.ROWS}
    for row,n,ms in t.ROWS:
        dt,frames=fb.clips[row]
        assert dt==pytest.approx(ms/1000.) and len(frames)==n
        for i in (0,n//2,n-1):
            im=fb.recompose(row,i);box=visible_bbox(im)
            assert box and 0<box[0]<box[2]<im.width and 0<box[1]<box[3]<im.height
    start_box=visible_bbox(fb.recompose('idle',0));end_box=visible_bbox(fb.recompose('robot_idle',0))
    assert end_box[1]<start_box[1]-50
    names={name for d in fb.clips['robot_idle'][1][0] for name in d.track.split('+')}
    assert {'head','muzzle','horn_near','saddle','near_upper_arm','near_thigh','near_digit_0'}<=names

    assert fb.track_parents["head"] == "neck"
    assert fb.track_parents["jaw"] == "muzzle"
    for side in ("near", "far"):
        assert fb.track_parents[f"{side}_palm"] == f"{side}_forearm"
        assert fb.track_parents[f"{side}_digit_tip_0"] == f"{side}_digit_0"
    for row in ("transform", "transform~mirrored"):
        frames = fb.clips[row][1]
        for previous, following in zip(frames, frames[1:]):
            draws = {draw.track: draw for draw in blend_draws(previous, following, .5, fb.track_parents)}
            assert math.dist(draws["head"].at, draws["neck"].at) == pytest.approx(assembly.NECK_LENGTH, abs=.5)
            for side in ("near", "far"):
                point = lambda part: draws[f"{side}_{part}"].at
                assert math.dist(point("palm"), point("forearm")) == pytest.approx(assembly.LOWER, abs=.5)
                assert math.dist(point("digit_tip_0"), point("digit_0")) == pytest.approx(11., abs=.5)
