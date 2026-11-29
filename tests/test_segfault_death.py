from ambition_sprite2d_renderer.targets.characters import segfault as s
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook


def test_segfault_dissolves_in_parts():
    rows=[(r,n,ms) for r,n,ms in s.ROWS if r.startswith('death')]
    book=build_rig_flipbook(s.TARGET_NAME,rows,s._render_frame,None,(104.,105.),s.FRAME_SIZE,paint=False,track_parents=s.TRACK_PARENTS)
    assert not book.baked_clips
    for suffix in ('','~mirrored'):
        frames=book.clips['death'+suffix][1]
        assert frames[0]
        assert any(d.track and d.track.startswith('fragment_') for d in frames[len(frames)//2])
        assert not frames[-1]
        assert all(not f for f in book.clips['death_idle'+suffix][1])
