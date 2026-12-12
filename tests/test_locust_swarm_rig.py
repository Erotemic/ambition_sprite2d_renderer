"""Check the locust formation, deterministic tracks and part publication."""
import math

import pytest
import numpy as np
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import (
    PartFlipbook, recorded_paint, tween_draws, REALIZE_MAX_DRAWS,
)
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.authoring.flock import FlockSettings, steering, sample_loop
from ambition_sprite2d_renderer.targets.characters import locust_swarm as m
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K


def test_clip_contract_and_formation():
    original = {row: n*ms for row,n,ms in K.ENEMY_ROWS}
    original['brain_windup'] = original.pop('windup')
    assert {row: n*ms for row,n,ms in m.ROWS} == {
        row: ms*(3 if row in ('idle','walk') else 1)
        for row,ms in original.items()
    }
    idle = m.formation('idle',0.)
    windup = m.formation('brain_windup',0.)
    charge = m.formation('attack_side',.43)
    assert windup.rx < idle.rx
    assert charge.rx > idle.rx and charge.ry < windup.ry
    assert charge.x > windup.x and charge.jet == pytest.approx(1.)
    assert m.formation('death',1.).fade == 0.
    # No hollow center or single mill; enough insects also occupy the
    # outer volume. Check motion, not just one flattering canonical frame.
    for row in ('idle', 'walk'):
        track = m.flight_track(row)
        p = track[:,:,:2]
        radius = np.linalg.norm(p / m.FLOCK.radii[:2], axis=-1)
        assert np.mean(radius < .35) > .12
        assert np.mean(radius > .70) > .10
        v = np.roll(p, -1, axis=0) - p
        angular = p[:,:,0]*v[:,:,1] - p[:,:,1]*v[:,:,0]
        scale = np.linalg.norm(p, axis=-1)*np.linalg.norm(v, axis=-1)
        assert np.mean(np.abs(np.mean(angular/np.maximum(scale,1.e-8), axis=1))) < .24
        assert np.linalg.norm(np.roll(track,-1,axis=0)-track,axis=-1)[-1].max()*m.FLOCK.hz < 110.
        assert np.median(np.linalg.norm(track[len(track)//3]-track[0],axis=-1)) > 12.


def test_neighbor_steering():
    # Isolated insects have no local steering; a close neighbor repels,
    # a more distant one attracts and aligns. No assigned home locations.
    p = np.array([[0.,0.,0.],[5.,0.,0.],[100.,0.,0.]])
    v = np.array([[0.,0.,0.],[0.,20.,0.],[0.,0.,0.]])
    force = steering(p,v,FlockSettings())
    assert force[0,0] < 0 and force[0,1] > 0
    assert np.allclose(force[2],0.)
    p[1,0] = 20.
    assert steering(p,v,FlockSettings())[0,0] > 0
    track=m.flight_track('idle')
    p0,v0=sample_loop(track,0.)
    p1,v1=sample_loop(track,1.)
    assert np.array_equal(p0,p1) and np.array_equal(v0,v1)


def test_periodic_flight_and_landing():
    for anim in m.LOOPS:
        for bug in m.BUGS:
            a,b = (m.insect_pose(bug,anim,t,m.formation(anim,t)) for t in (0.,1.))
            assert a.at == pytest.approx(b.at)
            assert math.remainder(a.heading-b.heading,360.) == pytest.approx(0.,abs=1e-7)
            assert a.flap == pytest.approx(b.flap)
    for bug in m.BUGS:
        a,b = (m.insect_pose(bug,'death',t,m.formation('death',t)) for t in (.9,1.))
        assert a.landed and b.landed
        assert a.at == pytest.approx(b.at)
        assert math.remainder(a.heading-b.heading,360.) == pytest.approx(0.,abs=1e-7)
        assert a.flap == pytest.approx(b.flap)


def test_tracks_and_authored_frame_bounds():
    with recorded_paint(paint=False) as record:
        frame = m._render_frame('idle',0,12)
    ops = {op.name:op for op in record.ops_for(frame)}
    expected = {f'locust_{b.index:02d}' for b in m.BUGS} | {f'locust_{b.index:02d}_wings' for b in m.BUGS if b.near}
    assert set(ops) == expected
    assert len(ops) == m.COUNT + m.NEAR_COUNT <= REALIZE_MAX_DRAWS
    for bug in m.BUGS:
        name = f'locust_{bug.index:02d}'
        assert name in ops
        if bug.near:
            assert ops[name+'_wings'].parent == name
        else:
            assert name+'_wings' not in ops
    for row,n,_ in m.ROWS:
        for i in range(n):
            frame=m._render_frame(row,i,n)
            box=visible_bbox(frame)
            if row=='death' and i==n-1:
                assert box is None
            else:
                assert box is not None, (row,i)
                assert min(box[0],box[1],frame.width-box[2],frame.height-box[3])>=2,(row,i,box)


def test_runtime_publication(tmp_path):
    m.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'locust_swarm_parts.ron')
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={name for name,_,_ in m.ROWS}
    assert max(len(draws) for _,frames in book.clips.values() for draws in frames)<=REALIZE_MAX_DRAWS
    for row in m.TWEENS:
        for i in range(len(book.clips[row][1])):
            draws=tween_draws(book,row,i,.5)
            for flip in (False,True):
                im=Image.new('RGBA',book.frame_size)
                book.draw_frame(im,row,i,book.feet,draws=draws,flip=flip)
                box=visible_bbox(im)
                assert box and min(box[0],box[1],im.width-box[2],im.height-box[3])>=2,(row,i,flip,box)
