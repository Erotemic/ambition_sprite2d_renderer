"""Attention Head publishes its optic and lift hardware as runtime parts."""
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.targets.characters import attention_head as head


def test_published_rig_keeps_optic_and_rotors_as_reusable_parts():
    book = build_rig_flipbook(
        head.TARGET_NAME,
        head.ROWS,
        head._render_frame,
        None,
        (48.0, 73.0),
        head.FRAME_SIZE,
        tween_rows=["idle", "walk"],
        paint=False,
        track_parents=head.TRACK_PARENTS,
    )
    book.pack()

    assert not book.baked_clips
    assert book.frame_count() == sum(count for _row, count, _duration in head.ROWS)
    assert book.realize == "parts"
    assert book.packed_texels() < book.frame_count() * head.FRAME_SIZE[0] * head.FRAME_SIZE[1]
    assert book.track_parents["eye_iris"] == "eye_socket"
    assert book.track_parents["rotor_blade_near"] == "rotor_pod_near"
    assert book.track_parents["antenna_tip"] == "antenna"
    assert set(book.tweens) == {"idle", "walk"}

    idle_tracks = {draw.track for frame in book.clips["idle"][1] for draw in frame}
    assert {"shell", "eye_socket", "eye_iris", "eye_pupil", "rotor_blade_far", "rotor_blade_near"} <= idle_tracks


def test_core_body_metrics_preserve_existing_runtime_contract():
    assert head.FRAME_SIZE == (96, 96)
    assert head.BODY_BOX[2] - head.BODY_BOX[0] == 56.0
    assert head.BODY_BOX[3] - head.BODY_BOX[1] == 49.0


def test_death_leaves_solid_broken_shell():
    n = next(n for row,n,_ in head.ROWS if row == 'death')
    frame = head._render_frame('death', n-1, n)
    assert sum(v >= 240 for v in frame.getchannel('A').getdata()) > 900
    book = build_rig_flipbook(head.TARGET_NAME, [('death',n,110)], head._render_frame,
                              None,(48.,73.),head.FRAME_SIZE,paint=False,
                              track_parents=head.TRACK_PARENTS)
    tracks={d.track for d in book.clips['death'][1][-1]}
    assert {'wreck_shell','wreck_lens','wreck_rotor_far','wreck_rotor_near'} <= tracks
    assert not any(t and t.startswith('reticle_') for t in tracks)
