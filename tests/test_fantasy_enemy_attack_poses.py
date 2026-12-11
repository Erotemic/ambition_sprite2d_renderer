"""Anticipation and follow-through on the existing part rigs."""
import pytest
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook
from ambition_sprite2d_renderer.targets.characters import giant_rat as rat, giant_spider as spider


def capture(monkeypatch, module, anim, i, n):
    scene = module.PartScene
    original = scene.finish
    result = {}
    def finish(self, *args, **kwargs):
        result.update({draw.name: (draw.at[0] / self.s, draw.at[1] / self.s, draw.degrees, draw.scale_y)
                       for draw in self.ops})
        return original(self, *args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(scene, 'finish', finish)
        module._render_frame(anim, i, n)
    return result


def test_rat_rears_and_loads_hind_feet(monkeypatch):
    start = capture(monkeypatch, rat, 'windup', 0, 8)
    ready = capture(monkeypatch, rat, 'windup', 7, 8)
    count = next(n for name, n, _ in rat.ROWS if name == 'attack_side')
    bite = capture(monkeypatch, rat, 'attack_side', rat.BITE_PREP_FRAMES, count)
    end = capture(monkeypatch, rat, 'attack_side', count - 1, count)
    assert ready['torso'][2] < start['torso'][2] - 25
    assert ready['near_fore_paw'][1] < start['near_fore_paw'][1] - 20
    assert ready['near_hind_paw'][1] == start['near_hind_paw'][1]
    assert bite['near_fore_paw'][0] > ready['near_fore_paw'][0] + 25
    assert bite['jaw'][2] > bite['skull'][2] + 20
    assert end['near_fore_paw'][1] == start['near_fore_paw'][1]
    jump_ready = capture(monkeypatch, rat, 'jump_squat', 5, 6)
    assert jump_ready['torso'][2] == ready['torso'][2]


def test_spider_braces_and_reaches(monkeypatch):
    start = capture(monkeypatch, spider, 'windup', 0, 8)
    ready = capture(monkeypatch, spider, 'windup', 7, 8)
    name, count, ms = next(row for row in spider.ROWS if row[0] == 'attack_side')
    strike = capture(monkeypatch, spider, name, round(spider.BITE_WINDUP_S * 1000 / ms), count)
    assert ready['carapace'][0] < start['carapace'][0] - 10
    assert ready['carapace'][2] < -20
    assert ready['near_0_tarsus'][1] < start['near_0_tarsus'][1] - 30
    assert strike['near_0_tarsus'][0] > ready['near_0_tarsus'][0] + 20
    assert ready['near_3_tarsus'][1] > ready['near_0_tarsus'][1] + 30


@pytest.mark.parametrize('module,windup,active,recovery', [(rat,320,120,360),(spider,480,140,460)])
def test_attack_timing_and_parts(module,windup,active,recovery):
    rows=[row for row in module.ROWS if row[0] in ('windup','attack_side','jump_squat','jump','fall','land')]
    times={name:n*ms for name,n,ms in rows}
    assert times['windup']==windup
    assert times['attack_side']==windup+active+recovery
    events=module.ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']
    assert events[0]['t']==pytest.approx(windup/times['attack_side'])
    assert events[1]['t']==pytest.approx((windup+active)/times['attack_side'])
    x0,_,x1,y1=module.BODY_BOX
    book=build_rig_flipbook(module.TARGET_NAME,rows,module._render_frame,None,
                            ((x0+x1-1)/2,y1-1),module.FRAME_SIZE,(),paint=False)
    book.pack()
    assert not book.baked_clips
    assert book.frame_count()==sum(n for _,n,_ in rows)
    assert book.packed_texels()<book.frame_count()*module.FRAME_SIZE[0]*module.FRAME_SIZE[1]
