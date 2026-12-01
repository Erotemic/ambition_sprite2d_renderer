"""Named effect instances keep existing runtime part attachments in tweens."""
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, build_rig_flipbook, tween_draws
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws, rig_track_parents
from ambition_sprite2d_renderer.authoring.rigdoc import BoneWorld, paint_part
from ambition_sprite2d_renderer.targets.characters._creature_fx import FX_SCALE, Glyphs
from ambition_sprite2d_renderer.targets.characters._svg_fighter_effects import FxCanvas


def test_glyph_attachment_survives_other_effects_art_changes_and_disappearance(tmp_path):
    glyphs = Glyphs(1., {"glow": ((3.,3.,3.,3.), lambda c: c.ellipse((0.,0.),2.,2.,(255,220,20,255)))})
    pole = Image.new("RGBA", (4*FX_SCALE,24*FX_SCALE), (50,100,140,255))
    other_view = Image.new("RGBA", (6*FX_SCALE,24*FX_SCALE), (70,130,170,255))

    def render(row,index,count):
        canvas = FxCanvas((96,96),scale=FX_SCALE,pieces=True)
        angle = (0.,90.,135.)[index]
        if index:
            # A preceding, optional effect must not rename the attached glow.
            glyphs.place(canvas,"glow",(12.,12.),.8)
        canvas.place((pole if index==0 else other_view,(2*FX_SCALE,22*FX_SCALE)),
                     (48.,60.),angle,track="pole")
        a = math.radians(angle)
        tip = (48.+20.*math.sin(a),60.-20.*math.cos(a))
        if index<2:
            glyphs.place(canvas,"glow",tip,1.,track="pole_tip_glow")
        return canvas.finish()

    book = build_rig_flipbook("attached_fx",[("attack",3,80)],render,None,(48.,80.),(96,96),
        tween_rows=["attack"],track_parents={"pole_tip_glow":"pole"})
    paths = book.write(tmp_path)
    published = PartFlipbook.from_published(paths["ron"])
    assert published.track_parents == {"pole_tip_glow":"pole"}
    assert not published.baked_clips
    first,second,last = published.clips["attack"][1]
    assert next(d.part for d in first if d.track=="pole") != next(d.part for d in second if d.track=="pole")
    assert not any(d.track=="pole_tip_glow" for d in last)
    for index in (0,1):
        for t in (.25,.5,.75):
            draws = {d.track:d for d in tween_draws(published,"attack",index,t)}
            parent,child = draws["pole"],draws["pole_tip_glow"]
            expected = (parent.at[0]+20*math.sin(parent.rotation),parent.at[1]-20*math.cos(parent.rotation))
            assert child.at == pytest.approx(expected,abs=.002)



def test_rig_hierarchy_keeps_carried_parts_and_variants_on_the_body(tmp_path):
    """Derive the actual bone chain through virtual joints and hidden hands.

    Canonical track names survive view/raster changes and destination-basis
    clip blends; an open/closed hand is never another part's required parent.
    """
    parts = [
        {"kind":"sprite","name":"body","bone":"body"},
        {"kind":"sprite","name":"coat","bone":"body","feature":"coat"},
        {"kind":"sprite","name":"forearm","bone":"forearm"},
        {"kind":"sprite","name":"hand","bone":"grip","opacity_channel":"closed"},
        {"kind":"sprite","name":"open_hand","bone":"grip","opacity_channel":"open"},
        {"kind":"sprite","name":"pole","bone":"grip","opacity_channel":"prop"},
    ]
    data = {"features":{"coat":True},"parts":parts,"bones":[
        {"name":"body","parent":None},{"name":"forearm","parent":"body"},
        {"name":"wrist","parent":"forearm"},{"name":"grip","parent":"wrist"}]}
    graph = rig_track_parents([data,data]) | {"tip_glow":"pole"}
    assert graph == {"coat":"body","forearm":"body","hand":"forearm",
                     "open_hand":"forearm","pole":"forearm","tip_glow":"pole"}
    glyphs = Glyphs(1., {"glow": ((3.,3.,3.,3.), lambda c: c.ellipse((0.,0.),2.,2.,(255,220,20,255)))})
    sprites = {
        "body":(Image.new("RGBA",(12*FX_SCALE,16*FX_SCALE),"navy"),(6*FX_SCALE,14*FX_SCALE)),
        "coat":(Image.new("RGBA",(8*FX_SCALE,12*FX_SCALE),"teal"),(4*FX_SCALE,10*FX_SCALE)),
        "forearm":(Image.new("RGBA",(4*FX_SCALE,24*FX_SCALE),"teal"),(2*FX_SCALE,22*FX_SCALE)),
        "hand":(Image.new("RGBA",(6*FX_SCALE,6*FX_SCALE),"tan"),(3*FX_SCALE,3*FX_SCALE)),
        "open_hand":(Image.new("RGBA",(8*FX_SCALE,6*FX_SCALE),"tan"),(4*FX_SCALE,3*FX_SCALE)),
        "pole":(Image.new("RGBA",(4*FX_SCALE,24*FX_SCALE),"gold"),(2*FX_SCALE,22*FX_SCALE)),
    }

    def render(row,index,count):
        canvas = FxCanvas((192,192),scale=FX_SCALE,pieces=True)
        angle = (0.,90.,180.)[index]
        a = math.radians(angle)
        def offset(origin,x,y):
            return origin[0]+x*math.cos(a)-y*math.sin(a),origin[1]+x*math.sin(a)+y*math.cos(a)
        origin = (96.+index*2.,100.)
        elbow = offset(origin,6.,-10.)
        grip = offset(elbow,0.,-20.)
        world = {"body":BoneWorld(origin,angle,0.),"forearm":BoneWorld(elbow,angle,20.),
                 "grip":BoneWorld(grip,angle,0.)}
        params = {"closed":float(index<2),"open":float(index==2),"prop":1.}
        for part in parts:
            sprite = sprites[part["name"]]
            if index and part["name"] == "body":
                # The next view has another raster; the parent graph must
                # compose every dependent transform, not only the tool.
                sprite=(Image.new("RGBA",(14*FX_SCALE,16*FX_SCALE),"navy"),(7*FX_SCALE,14*FX_SCALE))
            paint_part(canvas.image,canvas.draw,part,world,FX_SCALE,params,{},sprite=sprite)
        if index < 2:
            glyphs.place(canvas,"glow",offset(grip,0.,-20.),1.,track="tip_glow")
        return canvas.finish()

    book = build_rig_flipbook("rig_attachments",[("attack",3,80)],render,None,(96.,160.),(192,192),
        tween_rows=["attack"],track_parents=graph)
    published = PartFlipbook.from_published(book.write(tmp_path)["ron"])
    # The coat can share the body raster. Keep the hand, pole and glow frames.
    for track in ("forearm", "hand", "open_hand", "pole", "tip_glow"):
        assert published.track_parents[track] == graph[track]
    assert not published.baked_clips
    frames = published.clips["attack"][1]
    for index in (0,1):
        for t in (.25,.5,.75):
            draws = {d.track:d for d in tween_draws(published,"attack",index,t)}
            hand,pole,glow = draws["hand"],draws["pole"],draws["tip_glow"]
            assert pole.at == pytest.approx(hand.at,abs=.002)
            expected = (pole.at[0]+20*math.sin(pole.rotation),pole.at[1]-20*math.cos(pole.rotation))
            assert glow.at == pytest.approx(expected,abs=.002)
            blended = {d.track:d for d in blend_draws(frames[index],frames[index+1],t,published.track_parents)}
            hand_name = "hand" if index == 0 else "open_hand"
            assert blended["pole"].at == pytest.approx(blended[hand_name].at,abs=.002)


def test_rig_hierarchy_rejects_incompatible_view_ownership():
    a={"bones":[{"name":"root","parent":None},{"name":"tip","parent":"root"}],
       "parts":[{"name":"tool","bone":"tip","kind":"sprite"}]}
    b={"bones":a["bones"],"parts":[{"name":"tool","bone":"root","kind":"sprite"}]}
    with pytest.raises(ValueError,match="owner of sprite"):
        rig_track_parents([a,b])
