"""Limb-bound chaos material: compression, release and residual energy.

The actor's existing IK and mirror art carry these parts; no changes to the
hit volumes, move clocks, physical sockets or the detached contact effects.
The geometry is local to each hand, boot and distal limb, in screen cm of
its own rest-pose view. Malice has torn red/black filaments; Heart of Gold
has coherent gold-white cores with crimson envelopes. Only opacity is keyed
here: true independently advected particles belong to runtime presentation.
"""
from __future__ import annotations

import math
import numpy as np

from ...chargen.draw import grip_point
from ...chargen.drawkit import Part, SIDES
from ...chargen.svgout import El
from ._mallory_power_fx import _filament, _taper, _line

TAU = math.tau


def _axis(a, b):
    v = np.asarray(b, float)-np.asarray(a, float)
    length = float(np.linalg.norm(v))
    return v/max(length, 1.e-6) if length > .1 else np.array([0., 1.])


class Local:
    def __init__(self, ctx, look, center, direction, radius):
        self.ctx, self.look = ctx, look
        self.c = np.asarray(center, float)
        self.u = np.asarray(direction, float)
        self.v = np.array([-self.u[1], self.u[0]])
        self.r = radius

    def pt(self, x, y):
        return tuple(self.c+self.r*(x*self.u+y*self.v))

    def ribbon(self, dst, coords, widths, strength=1., *, dark=False):
        """Layer broad tinted pressure, the body, and a hot tapered core."""
        pts = [self.pt(x,y) for x,y in coords]
        w = self.r*np.asarray(widths)
        lk=self.look
        _taper(self.ctx,dst,pts,w*1.95,lk.halo,.22*strength)
        _taper(self.ctx,dst,pts,w,lk.flame,.83*strength)
        if dark and not lk.gold:
            _taper(self.ctx,dst,pts,w*.72,lk.shadow,.78*strength)
        _taper(self.ctx,dst,pts,w*(.39 if dark else .47),lk.bright,.94*strength)
        _taper(self.ctx,dst,pts,w*.13,lk.core,.96*strength)

    def oval(self,dst,x,y,rx,ry,col,alpha):
        pts=[self.pt(x+rx*math.cos(t),y+ry*math.sin(t)) for t in np.linspace(0,TAU,40,endpoint=False)]
        dst.append(El(self.ctx.cv.smooth_d(pts),fill=col,opacity=alpha))

    def ray(self,dst,angle,inner,outer,width,alpha):
        p = self.ctx.new()
        u=np.array([math.cos(angle),math.sin(angle)])
        v=np.array([-u[1],u[0]])
        coords=[inner*u,(inner+.30*(outer-inner))*u+width*v,outer*u,(inner+.30*(outer-inner))*u-width*v]
        p.flat([[self.pt(*c) for c in coords]],self.look.flame,opacity=alpha*.88)
        p.flat([[self.pt(*c) for c in [inner*u,(inner+.3*(outer-inner))*u+.39*width*v,outer*u,(inner+.3*(outer-inner))*u-.39*width*v]]],self.look.core,opacity=alpha)
        dst.extend(p.els)


def _charge(local, phase):
    """Inward-curving hooks around a compact energy core, in two pulse phases."""
    lk=local.look;dst=[]
    for j in range(3):
        local.oval(dst,0.,0.,.86-j*.16,.68-j*.11,lk.halo if j==0 else lk.flame,(.11,.17,.22)[j])
    t=np.linspace(0.,1.,37)
    for j in range(3 if not lk.gold else 2):
        a=TAU*j/(3 if not lk.gold else 2)+phase*.55
        # The thickening head is the compressed energy nearest the palm.
        ang=a+(1.42 if lk.gold else 1.75)*math.pi*t
        r=(1.15-.67*t)*(1+(.035 if lk.gold else .11)*np.sin(12*t+j*2))
        coords=list(zip(r*np.cos(ang),.80*r*np.sin(ang)))
        widths=.008+.085*np.sin(np.pi*t)**.67
        local.ribbon(dst,coords,widths,.92,dark=True)
    local.oval(dst,0,0,.27,.20,lk.bright,.86)
    local.oval(dst,0,0,.14,.105,lk.core,.95)
    # Pinpricks spiralling inward rather than a permanent circular logo.
    for j in range(5):
        a=2.399*j+phase*.8
        r=.92+.18*math.sin(j*3.1)
        local.oval(dst,r*math.cos(a),r*.8*math.sin(a),.045,.035,lk.bright,.84)
    return dst


def _contact(local, heavy):
    """A directional compression wedge and spreading, tearing release."""
    dst=[];lk=local.look
    local.oval(dst,.24,0.,1.02,.67,lk.halo,.23)
    local.oval(dst,.22,0.,.71,.47,lk.flame,.34)
    # Main attack line, opening toward the distal end of the hand/boot.
    for j in range(3):
        t=np.linspace(0,1,33)
        x=-1.18+2.5*t
        y=(j-1)*(.18+.55*np.sin(np.pi*t))
        y+=((.045 if lk.gold else .15)*np.sin(13*t+j*2.4))*np.sin(np.pi*t)
        w=(.015+.19*np.sin(np.pi*t)**.78)*(1-.17*j)
        local.ribbon(dst,list(zip(x,y)),w,1.-.12*j,dark=True)
    # Small almost-white impact center; the limb remains readable around it.
    local.oval(dst,.32,0.,.35,.22,lk.bright,.91)
    local.oval(dst,.39,0.,.20,.10,lk.core,.97)
    for j in range(8 if heavy else 5):
        a=(j-(3.5 if heavy else 2.))*(.37 if heavy else .43)
        if not lk.gold:a+=.09*math.sin(j*3.2)
        local.ray(dst,a,.38,1.65+.24*math.sin(j*2.9),.073 if heavy else .05,.9)
    if heavy:
        # Two broad opening lobes, recognizably related to the attractor,
        # not a radial star enlarged from the jab.
        t=np.linspace(0,1,49)
        for s in (-1.,1.):
            ang=(-.80+1.62*t)*math.pi
            x=.04+1.35*np.cos(ang)
            y=s*(.44+.87*np.sin(ang))
            w=.012+.10*np.sin(np.pi*t)**.58
            local.ribbon(dst,list(zip(x,y)),w,.90,dark=True)
    return dst


def _residue(local):
    """Torn wakes extend back toward the joint after the core has dissipated."""
    dst=[];lk=local.look;t=np.linspace(0,1,32)
    for j in range(3):
        x=-1.9+2.3*t
        y=(j-1)*(.25+.29*np.sin(np.pi*t))
        y+= (.055 if lk.gold else .21)*np.sin(10*t+j*1.8)*np.sin(np.pi*t)
        w=.008+.065*np.sin(np.pi*t)**.88
        local.ribbon(dst,list(zip(x,y)),w,.82-.12*j,dark=True)
    for j in range(5):
        a=2.399*j
        x=-.55+.64*math.cos(a);y=.75*math.sin(a)
        local.oval(dst,x,y,.045,.026,lk.bright,.75)
    return dst


def _sheath(ctx,look,a,b,r):
    """Flowing close to the distal forearm or boot shaft, not around the torso."""
    local=Local(ctx,look,b,_axis(a,b),r);dst=[];t=np.linspace(0.,1.,41)
    for j in (-1,1):
        x=-2.45+2.88*t
        y=j*(.43+.21*np.sin(np.pi*t))
        y+=(.10 if look.gold else .23)*np.sin(12*t+j*2)*np.sin(np.pi*t)
        w=.008+.14*np.sin(np.pi*t)**.66
        local.ribbon(dst,list(zip(x,y)),w,.90,dark=True)
    # A short, hot band on the cuff/shin serves as authored rim illumination.
    ang=np.linspace(.10*math.pi,.94*math.pi,31)
    pts=[local.pt(-.28+.22*math.sin(a),.53*math.cos(a)) for a in ang]
    _filament(ctx,dst,pts,look,width=.75,alpha=.92)
    return dst


def parts(ctx,zmap,look):
    """All layers have distinct, initially hidden opacity channels.

    Use the anatomical hand/foot and the existing limb depth groups. Never
    place the far limb's energy on a fixed foreground plane across the face.
    """
    out=[];f=ctx.fig;H=f.H
    for depth,side,_ in SIDES:
        j=f.joints
        for kind,bone,lower,center,direction,prox,dist in (
            ('h',f'{depth}_arm_hand',f'{depth}_arm_l',ctx.p(grip_point(f,side)),
             _axis(ctx.p(j[f'{side}_wrist']),ctx.p(j[f'{side}_handtip'])),ctx.p(j[f'{side}_elbow']),ctx.p(j[f'{side}_wrist'])),
            ('f',f'{depth}_leg_foot',f'{depth}_leg_l',tuple(.55*np.array(ctx.p(j[f'{side}_ankle']))+.45*np.array(ctx.p(j[f'{side}_toe']))),
             _axis(ctx.p(j[f'{side}_ankle']),ctx.p(j[f'{side}_toe'])),ctx.p(j[f'{side}_knee']),ctx.p(j[f'{side}_ankle'])),
        ):
            limb=side[0]+kind
            stem=f'{look.key}_strike_{limb}'
            radius=H*(.047 if kind=='h' else .056)*(1.10 if look.gold else 1.)
            loc=Local(ctx,look,center,direction,radius)
            big=Local(ctx,look,center,direction,radius*1.54)
            # Layer names preserve the previous contact-opacity contract.
            def add(suffix,art,bind=bone,z=2.1):
                name=stem+suffix
                out.append(Part(name,bind,zmap[bind]+z,art,'Chaos limb '+(suffix.strip('_') or 'contact'),name+'_vis',0,feature=look.feature))
            add('_charge_a',_charge(loc,0))
            add('_charge_b',_charge(loc,1))
            add('',_contact(loc,False))
            add('_heavy',_contact(big,True))
            add('_residue',_residue(loc))
            add('_sheath',_sheath(ctx,look,prox,dist,H*(.040 if kind=='h' else .055)),lower,2.4)
    return out
