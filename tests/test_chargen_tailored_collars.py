"""Raised collar construction and physical facing relief on native garments."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen import wear, rig
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import NECK_UPPER_Z, zmap_for
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.suit import frock_opening, jacket_opening
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.experiments.galwah_chargen.__main__ import character_spec
from ambition_sprite2d_renderer.experiments.galwah_chargen.coat import dress,WORN
from ambition_sprite2d_renderer.experiments.hylbert_chargen.__main__ import character_spec as hylbert
from ambition_sprite2d_renderer.experiments.neil_chargen.__main__ import character_spec as neil
from ambition_sprite2d_renderer.experiments.mallory_mesh.mallory_chargen import character_spec as mallory


@pytest.mark.parametrize('make_spec,opening,rise',[(character_spec,frock_opening,.135),
    (hylbert,jacket_opening,.052),(neil,jacket_opening,.052),
    (mallory,lambda f,s:wear.opening_edge(f,s,16.,28.),.105)])
def test_stand_has_clearance_and_exact_sewn_root(make_spec,opening,rise):
    f=build(make_spec()); ctx=make_ctx(f,VIEWS[0],Canvas(1.,(0.,0.)))
    shell=outer_shell(ctx); edge=opening(f,shell)
    collar,margin,rim,gap=wear.standing_collar_surface(f,shell,edge,rise=rise)
    assert collar.top < f.y_nb < collar.bottom
    assert collar.section(collar.bottom)==shell.section(collar.bottom)
    assert gap(collar.bottom)==pytest.approx(edge(collar.bottom))
    lip=collar.section(collar.top); neck=f.neck.section(collar.top)
    assert all(getattr(lip,a)>getattr(neck,a) for a in ('rx','rzf','rzb'))
    for i in range(31):
        y=collar.top+(collar.bottom-collar.top)*i/30
        assert margin(0.,y)<0.  # open throat, never a solid neck ring
        assert all(math.isfinite(v) for v in collar.point(gap(y),y))
    assert rim(180.)>rim(80.)


@pytest.mark.parametrize('view',VIEWS,ids=lambda v:v.key)
def test_frock_collar_has_two_depth_layers_and_follows_coat_visibility(view):
    f=build(character_spec());ctx=make_ctx(f,view,Canvas(1.,(0.,0.)))
    parts=wear.outer_parts(ctx,zmap_for(view,ctx.plan['tucked']))
    names={p.name:p for p in parts}
    front=names['torso__outer_collar'];back=names['torso__outer_collar_lining']
    assert back.z<zmap_for(view,ctx.plan['tucked'])['neck']<NECK_UPPER_Z<front.z
    assert front.bone==back.bone=='torso'
    assert front.feature==back.feature=='outer:coat'
    assert front.els and back.els
    assert front.depth_layer==back.depth_layer=='fixed'
    for coatless in (False,True):
        actual={p.name:p for p in dress(ctx,parts,coatless=coatless)}
        for name in (front.name,back.name):
            assert actual[name].opacity==WORN
            assert actual[name].opacity_default==int(not coatless)
            assert not any(n.startswith(name+'__sweep') for n in actual)
    # The collar is not rebuilt or shifted as the lower coat swings aside.
    swept={p.name:p for p in wear.outer_parts(ctx,zmap_for(view,ctx.plan['tucked']),frock_sweep=1.)}
    for name in (front.name,back.name):
        assert swept[name].els==names[name].els


def test_lapel_relief_is_local_and_tapers_to_the_edge():
    f=build(character_spec());ctx=make_ctx(f,VIEWS[0],Canvas(1.,(0.,0.)))
    shell=outer_shell(ctx);edge=frock_opening(f,shell)
    top,bottom=f.y_nb,f.y_chest+.16*f.T
    width=lambda y: 4.*f.k*max(0.,1.-(y-top)/(bottom-top))
    folded=wear.lapel_fold_surface(f,shell,edge,width,top,bottom)
    y=(top+bottom)/2; lo,hi=edge(y),edge(y,width(y))
    a=lo+.20*(hi-lo)
    assert folded.section(y)==shell.section(y)
    assert math.dist(folded.point(a,y),shell.point(a,y))>.3*f.k
    for a,y in ((0.,y),(hi,y),(180.,y),(a,bottom),(a,top-f.k)):
        assert folded.point(a,y)==pytest.approx(shell.point(a,y),abs=1e-8)
