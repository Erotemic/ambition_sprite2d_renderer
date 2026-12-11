"""Guard species inheritance, ground contacts and runtime publication."""
from dataclasses import replace
import math

from PIL import Image, ImageColor
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import cave_bear, asian_black_bear
from ambition_sprite2d_renderer.targets.characters import _ursid_family as U
from ambition_sprite2d_renderer.targets.characters import _rat_parts, _quadruped_contours, _art_cast_kit as K

BEARS = [cave_bear.ART, asian_black_bear.ART]


def test_lineage_and_contract():
    assert U.limb_segment is _rat_parts.limb_segment
    assert U.articulated is _quadruped_contours.articulated
    for mod in (cave_bear, asian_black_bear):
        authored = {'attack_side', 'windup'} if mod is cave_bear else set()
        assert [row for row in mod.ROWS[:-1] if row[0] not in authored] == [
            row for row in K.ENEMY_ROWS if row[0] not in authored
        ]
        assert mod.ACTOR_METADATA['body'] == mod.BASE_METADATA['body']
        assert mod.ACTOR_METADATA['tags'] == mod.BASE_METADATA['tags']


@pytest.mark.parametrize('art',BEARS,ids=lambda a:a.TARGET_NAME)
def test_geometry(art):
    for row,n,_ in art.ROWS:
        for i in range(n):
            p=art.pose(row,i,n)
            for spec in art.leg_specs('side'):
                root,joint,ankle,foot,_,target=art.leg_geometry(p,spec)
                a,b=art.leg_lengths(spec,'side')
                assert math.dist(root,joint)==pytest.approx(a)
                assert math.dist(joint,ankle)==pytest.approx(b)
                assert foot==pytest.approx(target,abs=.1),(row,i,spec[0])
    for view in ('quarter','front'):
        p=U.Pose((U.CENTER,art.rest[1]))
        for spec in art.leg_specs(view):
            root,joint,ankle,foot,_,target=art.leg_geometry(p,spec,view)
            a,b=art.leg_lengths(spec,view)
            assert math.dist(root,joint)==pytest.approx(a)
            assert math.dist(joint,ankle)==pytest.approx(b)
            assert foot==pytest.approx(target,abs=.1)


@pytest.mark.parametrize('art',BEARS,ids=lambda a:a.TARGET_NAME)
def test_walk_contacts(art):
    for i in range(128):
        p=art.pose('walk',i,128)
        supports=0
        for spec in art.leg_specs('side'):
            name,_,x,depth,fore,near=spec
            dx,lift=art.s.gait.foot_offset(p.phase,U.PHASES[name])
            _,_,_,foot,_,target=art.leg_geometry(p,spec)
            assert foot==pytest.approx((art.rest[0]+x+dx,U.GROUND-7+depth-lift),abs=.1)
            supports+=lift<1e-8
        assert supports>=2


def test_species_art_features_are_visible():
    # The chest V must not disappear behind the ruff or the near foreleg.
    # Check the natural bear in all authored viewing directions.
    moon=asian_black_bear.ART
    cream=(*ImageColor.getrgb(moon.s.coat.chest),255)
    for row,i,n in [('idle',0,6),('turnaround',1,5),('turnaround',2,5),('turnaround',3,5)]:
        im=moon.render_frame(row,i,n)
        assert sum(count for count,px in im.getcolors(im.width*im.height) if px==cream)>=100,(row,i)
    # The two species differ in proportion, rather than just coat color.
    cave=cave_bear.ART
    assert cave.s.shoulder/cave.s.span>moon.s.shoulder/moon.s.span
    assert cave.s.ear<cave.s.head and moon.s.ear/moon.s.head>cave.s.ear/cave.s.head
    assert cave.side_head_point(41,0)[0]>moon.side_head_point(41,0)[0]
    tip=(*ImageColor.getrgb(cave.s.coat.mantle_tip),255)
    im=cave.render_frame('idle',0,6)
    assert sum(count for count,px in im.getcolors(im.width*im.height) if px==tip)>=15


def test_distinct_attacks():
    a,b=BEARS
    pa=a.pose('attack_side',5,U.MAUL_FRAMES);pb=b.pose('attack_side',5,U.SWIPE_FRAMES)
    assert pa.near_reach<0 and pa.far_reach<0
    assert pb.near_reach<-180 and pb.far_reach>0
    assert a.pose('attack_side',U.MAUL_CONTACT.stop-1,U.MAUL_FRAMES).near_reach is None
    assert b.pose('attack_side',U.SWIPE_CONTACT.start,U.SWIPE_FRAMES).near_reach>0


@pytest.mark.parametrize('art',BEARS,ids=lambda a:a.TARGET_NAME)
def test_frame_bounds(art):
    for row,n,_ in art.ROWS:
        for i in range(n):
            image=art.render_frame(row,i,n)
            box=visible_bbox(image)
            if box is None:
                assert row=='death' and i==n-1
            else:
                assert min(box[0],box[1],image.width-box[2],image.height-box[3])>=3,(row,i,box)
                assert box[3]<=U.GROUND+5,(row,i,box)


def test_additional_profile_without_species_dispatch():
    # This is a test fixture, not a registered target or a definitive polar
    # bear reconstruction. Change shape, coat, ears, stance and gait together.
    coat=replace(U.CAVE.coat,base='#dfd9c5',light='#f4eee0',shade='#b4ac9d',far='#aaa495',far_light='#c4bfaf')
    spec=replace(U.CAVE,name='test_ursid_variant',coat=coat,span=105,head=29,
                 forehead=29,muzzle=42,shoulder=35,ear=8,ruff=.7,leg=1.0,
                 gait=U.Gait(20,.78,5,swing='cosine'))
    metadata={**cave_bear.BASE_METADATA,'actor':{'character_id':spec.name,'display_name':'Test Ursid'}}
    art=U.UrsidArt(spec,metadata)
    for row,n,_ in art.ROWS:
        for i in range(n):
            p=art.pose(row,i,n)
            for leg in art.leg_specs('side'):
                *_,foot,_,target=art.leg_geometry(p,leg)
                assert foot==pytest.approx(target,abs=.15)
    for row,i,n in [('idle',0,6),('turnaround',2,5),('turnaround',3,5),('attack_side',0,U.MAUL_FRAMES)]:
        im=art.render_frame(row,i,n);box=visible_bbox(im)
        assert box and min(box[0],box[1],im.width-box[2],im.height-box[3])>=3


@pytest.mark.parametrize('art',BEARS,ids=lambda a:a.TARGET_NAME)
def test_publication(art,tmp_path):
    art.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/(art.TARGET_NAME+'_parts.ron'))
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={row for row,_,_ in art.ROWS}
    assert book.track_parents['jaw']=='head'
    for row in art.TWEENS:
        frames=book.clips[row][1];n=len(frames)
        for i in range(n if row in K.LOOPS else n-1):
            if row=='death' and i==n-2:
                continue
            a,b=frames[i],frames[(i+1)%n]
            draws=blend_draws(a,b,.5,book.track_parents)
            tracks={d.track:d for d in draws}
            for name,_,_,_,fore,_ in art.leg_specs('side'):
                lengths=art.s.fore_lengths if fore else art.s.hind_lengths
                for parent,child,length in [('upper','lower',lengths[0]),('lower','wrist',lengths[1])]:
                    assert math.dist(tracks[name+'_'+parent].at,tracks[name+'_'+child].at)==pytest.approx(length,abs=.6)
            for flip in (False,True):
                canvas=Image.new('RGBA',book.frame_size)
                book.draw_frame(canvas,row,i,book.feet,flip=flip,draws=draws)
                box=visible_bbox(canvas)
                if box:assert min(box[0],box[1],canvas.width-box[2],canvas.height-box[3])>=2,(row,i,flip,box)
