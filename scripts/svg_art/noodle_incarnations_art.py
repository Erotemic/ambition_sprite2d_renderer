#!/usr/bin/env python3
"""Ghost and Zeus Noodle. Reuse Son's woven anatomy for the elder deity.

All coordinates are frame-space. Every animated strand, cloth panel and effect
has a named rig part. The ghost is not a recolored humanoid or a baked image.
"""
from __future__ import annotations

import math
import random
import xml.etree.ElementTree as ET
from pathlib import Path

import svgkit as S
import son_of_noodle_art as A
from _cel_profile_kit import cel, tone

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'ambition_sprite2d_renderer/data/characters'
NS = 'http://www.w3.org/2000/svg'
INKS = 'http://www.inkscape.org/namespaces/inkscape'
ET.register_namespace('', NS)
ET.register_namespace('inkscape', INKS)
GOLD = '#f1c96d'
WHITE = '#fff4d9'
BLUE = '#304e98'
GHOST_SIZE = (760, 700)
GHOST_CX, GHOST_GROUND = 380, 640


def fragment(text):
    return ET.fromstring(f'<g xmlns="{NS}">{text}</g>')


def add_group(layer, records, name, bone, z, art, pivot, channel=None, default=0):
    pid = name.replace('_', '-')
    g = fragment(''.join(art))
    g.attrib.update({'id': pid, f'{{{INKS}}}groupmode':'layer',
                     f'{{{INKS}}}label':name.replace('_',' ').title(),
                     'data-rig-part':name, 'data-rig-bone':bone, 'data-rig-z':str(z)})
    if channel and not default:
        g.attrib.update(style='display:none', **{'data-rig-editor-visibility':'editor-only'})
    layer.append(g)
    p = {'name':name,'bone':bone,'z':z,'kind':'sprite','include':[pid],
         'pivot':[round(v,6) for v in pivot],'rest_angle':0.0}
    if channel: p.update(opacity_channel=channel,opacity_default=default)
    records.append(p)


def stroke(points, color, width, alpha=1):
    return S.path(S.smooth(points,closed=False,tension=.83),'none',color,width,
                  extra=f' opacity="{alpha:.3f}"')


def bolt(points, width=4, *, gold=False):
    """Angular lightning, with a soft outer sheath and hot narrow core."""
    p='M'+' L'.join(f'{x:.2f},{y:.2f}' for x,y in points)
    color='#f6ad37' if gold else '#438df7'
    mid='#ffe29a' if gold else '#a6e5ff'
    return [S.path(p,'none',color,width*4,extra=' opacity="0.13"'),
            S.path(p,'none',color,width*1.9,extra=' opacity="0.55"'),
            S.path(p,'none',mid,width),S.path(p,'none','#fffdf0',width*.39)]


def ribbon(points, widths, color, shade, light, *, alpha=1., ink=None):
    """A tapering ribbon with curved edges and an interior light plane."""
    def outline(mult, offset):
        l=[];r=[]
        for i,(x,y) in enumerate(points):
            a=points[max(i-1,0)];b=points[min(i+1,len(points)-1)]
            dx,dy=b[0]-a[0],b[1]-a[1]; n=math.hypot(dx,dy) or 1
            nx,ny=-dy/n,dx/n; w=widths[i]
            l.append((x+nx*w*(offset+mult),y+ny*w*(offset+mult)))
            r.append((x+nx*w*(offset-mult),y+ny*w*(offset-mult)))
        return S.smooth(l+r[::-1],tension=.76)
    d=outline(1,0)
    return [f'<g opacity="{alpha:.3f}">',S.path(d,shade,ink,.9 if ink else None),
            S.path(outline(.76,-.1),color),S.path(outline(.25,-.43),light),'</g>']


def rice_ribbon(points, widths, color, shade, light, *, alpha=1., ink=None):
    """Flat rice noodle with two curved sides and straight transverse cuts.

    Widths are projected half-widths, not radii. Narrow sections suggest
    twists of the flat noodle. Both ends keep a finite width; the distal
    edge is a straight cut, not a spline that rounds to a tip.
    """
    normals=[]
    for i,(x,y) in enumerate(points):
        a=points[max(i-1,0)]; b=points[min(i+1,len(points)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; n=math.hypot(dx,dy) or 1
        normals.append((-dy/n,dx/n))

    def edges(lo, hi):
        def side(k):
            return [(x+nx*w*k,y+ny*w*k)
                    for (x,y),(nx,ny),w in zip(points,normals,widths)]
        return side(lo),side(hi)

    def shape(lo, hi):
        left,right=edges(lo,hi)
        # Curve along each side only. Join with an explicit straight line
        # across the free end. Closing the path makes the root cut straight.
        a=S.smooth(left,closed=False,tension=.78)
        b=S.smooth(right[::-1],closed=False,tension=.78)
        return a+' L'+b[1:]+' Z'

    outer=shape(-1,1)
    # A broad luminous face and a restrained edge highlight emphasize the
    # sheet-like section, instead of a round noodle's central specular stripe.
    return [f'<g opacity="{alpha:.3f}">',
            S.path(outer,shade,ink,.9 if ink else None,
                   extra=' data-noodle-section="flat-rice"'),
            S.path(shape(-.88,.65),color),
            S.path(shape(-.88,-.66),light,extra=' opacity="0.77"'),
            '</g>']


def pale_noodle(points,w,shade=1.):
    return A.noodle(points,w,tone('#dfcba3',shade))


# Zeus retains the muscles, hands, feet, robe attachments and joint positions of
# the preceding incarnation. Only the garment palette and divine head/FX are
# replaced; the input is the authored Son SVG, not a flattened sprite.
CLOTH_PALETTE = {
    '#81242f':'#263e76','#421724':'#162747','#c34448':'#536eb0',
    '#4e1928':'#1b2c58','#a83b42':'#3c589b', '#a42c34':'#2e4b86',
    '#571d2b':'#19294d','#d4544b':'#5b78bc','#742330':'#223760',
    '#e46e56':'#7998d0','#aa4436':'#34558d','#bda18a':'#a4aecb',
    '#fff0d4':'#f2f1e8','#fffaf1':'#fffffa','#fffaf0':'#fffffa',
    '#c4a891':'#a8b5d0','#fffaf2':'#fffefa','#d4b69a':'#c0cce0',
    '#4b2518':'#30313e','#752024':'#23365e',
}


def zeus_art(view, base_svg, base_rig):
    """Build an elder thunder-god head, crown and FX over the shared body."""
    root=ET.parse(base_svg).getroot(); layer=root[0]
    root.set('data-character-design','Zeus Noodle'); layer.set('id','zeus-noodle-'+view)
    J,parents,dims,p,rear,co,si=A.layout(A.VIEWS[view]); hx,hy=J['head']
    # Drop the son's meatballs and stalk eyes; Zeus has an elderly classical
    # face shaped from pasta, with white noodly hair and beard.
    remove={'halo','radiance','head','face_tendrils','mouth','mouth_roar'}
    for side in ('right','left'):
        remove.update(side+'_'+s for s in ('stalk','eye','eye_angry','tendril','aureole','shoulder_meatball','cast_radiance'))
    for g in list(layer):
        n=g.get('data-rig-part')
        if n in remove: layer.remove(g); continue
        if n in {'cape','waist_sash','skirt_left','skirt_right','shoulder_drape'}:
            for e in g.iter():
                for key in ('fill','stroke'):
                    c=e.get(key)
                    if c in CLOTH_PALETTE:e.set(key,CLOTH_PALETTE[c])
    records=[q for q in base_rig['parts'] if q['name'] not in remove]
    # All custom SVG primitives are in the same frame coordinates.
    S.configure(ink='#5b4733',ow=1.1,colors={})
    def add(n,b,z,art,ch=None,default=0): add_group(layer,records,n,b,z,art,J[b],ch,default)
    # Crown of storm light, behind the head. No solar spikes identical to Son.
    x,y=J['halo']; y-=4
    rx=132+12*abs(co);ry=93
    ring=[S.ellipse(x,y,rx,ry,'none','#2554a0',8),S.ellipse(x,y,rx,ry,'none','#72bafa',4),
          S.ellipse(x,y,rx,ry,'none','#fff6d4',1.7)]
    for j in range(12):
        a=math.tau*j/12; px=x+rx*math.cos(a); py=y+ry*math.sin(a)
        ring.append(S.ellipse(px,py,3.2,3.2,GOLD,'#94703c',1))
    add('halo','halo',0,ring)
    # Forking arcs remain separated from the body and palms.
    storm=[]; rnd=random.Random(923)
    for j in range(7):
        a=math.tau*j/7+.25; b=(x+(rx+6)*math.cos(a),y+(ry+6)*math.sin(a))
        end=(x+(rx+65)*math.cos(a+.22),y+(ry+35)*math.sin(a+.22))
        # Stay above the ground and inside the source canvas.
        end=(end[0],max(18,end[1]))
        pts=[b]
        for k in range(1,5):
            f=k/5;pts.append((b[0]+(end[0]-b[0])*f+rnd.uniform(-11,11),max(15,b[1]+(end[1]-b[1])*f+rnd.uniform(-8,8))))
        pts.append(end);storm+=bolt(pts,3.4)
        storm+=bolt([pts[2],(pts[2][0]+14*math.sin(a),pts[2][1]-13*math.cos(a)),(pts[2][0]+31*math.sin(a),max(12,pts[2][1]-24*math.cos(a)))],1.6)
    add('storm_crown','radiance',-1,storm,'divine_radiance',0)
    # Branching storm filaments outline the shoulders and torso, without
    # hiding the active limbs or implying a baked hitbox.
    field=[]
    for sg in (-1,1):
        pts=[(A.CX+sg*95,213),(A.CX+sg*171,184),(A.CX+sg*155,239),
             (A.CX+sg*219,273),(A.CX+sg*197,310),(A.CX+sg*244,352),
             (A.CX+sg*198,409),(A.CX+sg*226,461)]
        field+=bolt(pts,3.4)
        field+=bolt([pts[3],(A.CX+sg*249,248),(A.CX+sg*282,264)],2.1)
        field+=bolt([pts[5],(A.CX+sg*280,345),(A.CX+sg*299,378)],1.9)
    add('storm_field','torso',-3,field,'divine_radiance',0)
    # Wind-blown ivory noodle locks. The tendril bones already belong to head;
    # their original animation can drive the locks without adding a new rig.
    hr=math.hypot(47*co,42*si)
    for side,(sg,near,k) in dims.items():
        sign=sg*(1 if co>=0 else -1)
        if abs(co)<.3:sign=-1 if near>0 else 1
        hair=[]; ox=hx+sign*hr*.55
        for i in range(7):
            # Sweep outward from the hairline with alternating lengths and
            # curling tips. No closed parallel hoops around the shoulders.
            reach=(89,119,91,144,122,99,76)[i]
            rise=(80,56,40,57,12,-15,-37)[i]
            pts=[(ox,hy-65+i*7),(hx+sign*(hr+14+i*2),hy-72+i*10),
                 (hx+sign*(hr+reach*.57),hy-rise-16),
                 (hx+sign*(hr+reach*.90),hy-rise+5),
                 (hx+sign*(hr+reach),hy-rise+29),
                 (hx+sign*(hr+reach*.83),hy-rise+46+4*math.sin(i))]
            hair+=pale_noodle(pts,12.8-i*.65,.90 if near<0 else 1.06)
        add(side+'_storm_hair',side+'_tendril',10,hair)
        wr=J[side+'_hand'];el=J[side+'_arm_l']; heading=math.atan2(wr[1]-el[1],wr[0]-el[0]);
        ux,uy=math.cos(heading),math.sin(heading); nx,ny=-uy,ux
        def at(a,b):return (wr[0]+a*ux+b*nx,wr[1]+a*uy+b*ny)
        # A bolt runs across the grip and projects beyond the hand. It is
        # visual only. The wrist owns the entire effect through every pose.
        z=69 if near>=0 else 15
        # A gold spear of lightning is visible even at gameplay scale.
        # The surrounding branches use cooler electricity for contrast.
        silhouette=[at(18,-5),at(46,-30),at(45,-5),at(86,-31),at(76,-4),
                    at(150,-19),at(99,24),at(102,4),at(57,30),at(62,8),at(18,9)]
        art=[S.path(S.poly(silhouette),'#f9b744','#d2802c',3,extra=' opacity="0.72"'),
             S.path(S.poly([at(20,0),at(40,-18),at(36,4),at(80,-20),at(67,7),at(132,-13),
                         at(91,14),at(95,-1),at(59,19),at(62,4),at(20,6)]),'#fff1b0')]
        art+=bolt([at(18,0),at(44,-19),at(63,10),at(88,-19),at(111,9),at(144,-11)],3.5,gold=True)
        art+=bolt([at(49,-12),at(57,-36),at(76,-49)],2.5)
        art+=bolt([at(86,-14),at(101,27),at(128,38)],2.2)
        add(side+'_thunderbolt',side+'_hand',z,art,'cast_'+side,0)
        # Bracers make the elder silhouette distinct without hiding the
        # pasta hands. They rotate with the same forearm as the muscle.
        q=A.along(el,wr); l=math.dist(el,wr); r=28*k
        sil=[q(l-27,-r),q(l-7,-r*.89),q(l-4,r*.89),q(l-27,r)]
        add(side+'_bracer',side+'_arm_l',54 if near>=0 else 6,
            cel(S.smooth(sil,tension=.55),'#b57d2c','#70451e','#ffdf87',[
              S.line([q(l-22,-r),q(l-22,r)],'#ffebae',3),S.line([q(l-10,-r*.87),q(l-10,r*.87)],'#e3b053',2.6)],width=1.8))
    # Hair mass, projected face, beard and laurel all share the head pivot.
    fx=hx+si*10;fy=hy-20
    if rear: fx=hx-si*12
    half=math.hypot(47*co,38*si)
    skull=[(hx-half*.82,fy-44),(hx-half*.95,fy-13),(hx-half*.84,fy+21),
           (hx-half*.47,fy+52),(hx,fy+60),(hx+half*.62,fy+51),(hx+half*.88,fy+11),
           (hx+half*.92,fy-32),(hx+half*.40,fy-57),(hx-half*.4,fy-57)]
    if not rear and abs(si)>.3:
        # The nose and brow project toward the viewer's facing direction.
        sg=1 if si>0 else -1
        skull=[(x+sg*(12 if (x-hx)*sg>half*.35 and fy-14<y<fy+24 else 0),y) for x,y in skull]
    art=cel(S.smooth(skull,tension=.77),'#dfa86b','#a36e42','#f6d29a',s=(5,-4),l=(3,-3),width=2.1)
    # The face is built from broad warm pasta planes, rather than exposed
    # round meatball eyes. The noodle beard overlaps its lower jaw.
    if not rear:
        spread=half*.56; ex=fx; ey=fy-7
        normal=[]; wrath=[]
        for side in (-1,1):
            k=1 if side*si<=0 else max(.28,1-.57*abs(si))
            xx=ex+side*spread; rx=14.8*k
            if abs(co)<.26 and side*si>0:continue
            # Both states share the projected eye socket, but the angry
            # lids narrow, the brows press down and the iris lights up.
            for angry,face in ((False,normal),(True,wrath)):
                brow_drop=4 if angry else 0
                inner=-side
                lid=[(xx-rx,ey+brow_drop*.4),(xx-rx*.45,ey-5+brow_drop),
                     (xx+rx*.55,ey-4+brow_drop),(xx+rx,ey+1+brow_drop*.25),(xx,ey+5)]
                face += [S.path(S.smooth(lid,tension=.48),'#fff8dd' if not angry else '#d2eeff','#67402b',1.7),
                     S.ellipse(xx+si*rx*.24,ey+.3,4.0*k,4.4,'#9d6a29' if not angry else '#7cceff'),
                     S.ellipse(xx+si*rx*.24,ey+.3,1.8*k,3.4,'#342518' if not angry else '#ffffff'),
                     S.ellipse(xx+si*rx*.24-1,ey-1.5,1.,1.2,'#fff'),
                     S.line([(xx-rx,ey-9+brow_drop),(xx,ey-12+brow_drop),(xx+rx,ey-8+brow_drop)],'#936239',2.8)]
                face+=pale_noodle([(xx-rx-2,ey-10+brow_drop*(.7 if inner>0 else 0)),
                         (xx-rx*.15,ey-13+brow_drop*.55),(xx+rx+2,ey-7+brow_drop*(.7 if inner<0 else 0))],7.2,1.13)
                if angry:
                    face.append(S.line([(xx-rx*.6,ey+1),(xx+rx*.7,ey+1)],'#e6f8ff',1.3))
        add('eyes','head',63,normal,'eye_normal',1)
        add('eyes_wrath','head',63,wrath,'eye_angry',0)
        nose=[(fx-8,fy-13),(fx-7,fy+1),(fx-14+si*8,fy+11),(fx+si*13,fy+17),(fx+11+si*6,fy+10),(fx+7,fy-6)]
        art+=cel(S.smooth(nose,tension=.59),'#e6b477','#b67e47','#fce0a7',s=(2,-2),l=(2,-2),width=1.5)
        art+=[S.line([(fx-10,fy+14),(fx-4,fy+15)],'#7a4b31',1.8),S.line([(fx+5,fy+15),(fx+10,fy+13)],'#7a4b31',1.8)]
        # Distinct neutral and speaking mouths, below the moustache.
        mouth_y=fy+28
        add('mouth','head',64,[S.line([(fx-19,mouth_y),(fx,mouth_y+1),(fx+19,mouth_y-1)],'#55342a',4)],'mouth_closed',1)
        add('mouth_roar','head',64,[S.path(S.smooth([(fx-23,mouth_y-5),(fx,mouth_y-9),(fx+23,mouth_y-5),(fx+15,mouth_y+13),(fx,mouth_y+18),(fx-16,mouth_y+12)]),'#543032','#51342b',1.5),
             S.ellipse(fx,mouth_y+12,11,4,'#c17a69')],'mouth_open',0)
    add('head','head',62,art)
    # Swept locks and the flowing beard are curves of individual pale strands.
    crown=[]
    # Sweep the crown upward and back. Its lower hairline is above the
    # brows in every projection; never terminate locks on top of the eyes.
    for i in range(9):
        u=(i-4)/4; dx=u*half
        sign=1 if u>=0 else -1
        pts=[(hx+dx*.97,fy-34-7*(1-abs(u))),
             (hx+dx*.83+si*5,fy-57-5*(1-abs(u))),
             (hx+dx*.32-si*12,fy-71+2*abs(u)),
             (hx+dx*.02-si*22,fy-68-5*math.sin(i*.7))]
        crown+=pale_noodle(pts,11.5+3*(1-abs(u)),.96+.15*(1-abs(u)))
    # Temple locks frame the eye region at the sides, not over it.
    for sg in (-1,1):
        for i in range(2):
            pts=[(hx+sg*(half*.76+i*8),fy-44),(hx+sg*(half*1.10+i*8),fy-22),
                 (hx+sg*(half*1.15+i*8),fy+3),(hx+sg*(half*1.12+i*7),fy+16)]
            crown+=pale_noodle(pts,10-i,1.03-i*.07)
    add('hair_crown','head',67,crown)
    beard=[]
    if rear:
        for i in range(12):
            u=(i-5.5)/5.5
            beard+=pale_noodle([(hx+u*half*.9,fy-15),(hx+u*half*1.18,fy+26),
                (hx+u*half*.75+8*math.sin(i),fy+66),(hx+u*half*.78,fy+102-16*abs(u))],13.3,.93+.08*(1-abs(u)))
        add('beard','head',65,beard)
    else:
        # Split the beard around the actual mouth so speaking stays legible.
        for i in range(13):
            u=(i-6)/6; off=u*half
            start=(fx+off,fy+34+8*(1-abs(u)))
            beard+=pale_noodle([start,(fx+off*1.12+5*math.sin(i),fy+60),(fx+off*.78+12*math.sin(i*.85+.3),fy+91),
                     (fx+off*.61+si*10+11*math.cos(i*1.8),fy+125-29*abs(u)+5*math.sin(i*2))],13.2-3*abs(u),.96+.12*(1-abs(u)))
        add('beard','head',65,beard)
        moustache=[]
        for sg in (-1,1):
            for i in range(3):
                moustache+=pale_noodle([(fx+sg*5,fy+17+i*4),(fx+sg*(18+i*2),fy+20+i*4),
                     (fx+sg*(33+i*3),fy+24+i*5),(fx+sg*(43+i*2),fy+15+i*6)],9.3-i*1.2,1.12-i*.045)
        add('moustache','head',68,moustache)
    # Curved golden laurel leaves rather than a metal helmet.
    laurel=[]
    for sg in (-1,1):
        pts=[(hx+sg*half*.25,fy-40),(hx+sg*half*.75,fy-39),(hx+sg*half*1.16,fy-29)]
        laurel.append(S.line(pts,'#b67d31',3))
        for i in range(5):
            q=i/4;xx=hx+sg*half*(.27+.82*q);yy=fy-42+12*q*q
            laurel.append(S.path(S.smooth([(xx,yy),(xx+sg*3,yy-13),(xx+sg*13,yy-17),(xx+sg*10,yy-5)],tension=.68),GOLD,'#986026',1.1))
            laurel.append(S.line([(xx+sg*2,yy-2),(xx+sg*10,yy-13)],'#fff3b8',1.2))
    add('laurel','head',71,laurel)
    # Namespace clip identifiers in new art to avoid collisions with the source
    # SVG's already generated clipping geometry.
    new_groups={p['include'][0] for p in records if p['name'] not in {q['name'] for q in base_rig['parts'] if q['name'] not in remove}}
    for g in layer:
        if g.get('id') not in new_groups: continue
        for e in g.iter():
            if e.tag.endswith('clipPath') and e.get('id'):e.set('id','zeus-'+e.get('id'))
            v=e.get('clip-path')
            if v and v.startswith('url(#'):e.set('clip-path','url(#zeus-'+v[5:])
    layer[:]=sorted(layer,key=lambda g:float(g.get('data-rig-z','0')))
    return ET.tostring(root,encoding='unicode',xml_declaration=True)+'\n',records


def ghost_art(view):
    yaw=A.VIEWS[view]; co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw));rear=co<-.25
    cx=GHOST_CX; hx=cx+si*16; hy=218
    J={'root':(cx,390),'head':(hx,hy),'halo':(hx,126),'aura':(hx,200)}
    parents={'root':None,'head':'root','halo':'head','aura':'root'};records=[]
    S.configure(ink='#807da5',ow=1,colors={})
    def part(n,b,z,art,ch=None,default=0):
        pid=n.replace('_','-');extra=''
        if ch and not default:extra=' style="display:none" data-rig-editor-visibility="editor-only"'
        S.part(pid,n.replace('_',' ').title(),n,b,z,art,extra)
        p={'name':n,'bone':b,'z':z,'kind':'sprite','include':[pid],'pivot':list(J[b]),'rest_angle':0.}
        if ch:p.update(opacity_channel=ch,opacity_default=default)
        records.append(p)
    # Radiance and broken glints, not an opaque fog disk.
    art=[]
    for i in range(16):
        a=math.tau*i/16; x=hx+135*math.cos(a);y=hy+109*math.sin(a)
        r=5+3*(i%3)
        art += [S.path(S.poly([(x,y-r*1.5),(x+r*.36,y-r*.28),(x+r,y),(x+r*.33,y+r*.27),(x,y+r*1.5),(x-r*.33,y+r*.27),(x-r,y),(x-r*.36,y-r*.28)]),'#fff4d0',extra=' opacity="0.78"')]
    for j in range(3):
        pts=[(hx+149*math.cos(a),hy+127*math.sin(a)) for a in [j*math.tau/3+k*.098 for k in range(16)]]
        art += [stroke(pts,'#c8b9fa',12,.13),stroke(pts,'#fff0c7',2.2,.72)]
    part('aura','aura',-5,art,'aura_power',0)
    # The spiritual pulse is an open, elliptical shock ring. It lives on its
    # own channel; it is not permanently part of the ghost's body.
    pulse=[]
    for j in range(4):
        pts=[(hx+210*math.cos(a),hy+125+83*math.sin(a))
             for a in [j*math.pi/2+.10+k*.11 for k in range(12)]]
        pulse += [stroke(pts,'#c8b2f7',22,.16),stroke(pts,'#f9d89e',6,.55),stroke(pts,'#fffbea',2.5,.92)]
    part('spirit_ring','aura',-4,pulse,'pulse_power',0)
    # Halo is an ellipse in the horizontal plane, shaped to float above head.
    x,y=J['halo']; halo=[]
    for w,c,alpha in [(17,'#f5cd86',.15),(8,'#e8b86c',.55),(4,'#ffdfa1',.96),(1.7,'#fffaf1',1.)]:
        halo.append(S.path(S.smooth([(x+111*math.cos(a),y+28*math.sin(a)) for a in [math.tau*k/48 for k in range(48)]],closed=True),'none',c,w,extra=f' opacity="{alpha}"'))
    part('halo','halo',1,halo)
    # Long individual noodle ribbons, each rooted under the head. Back strands
    # are cooler and softer, front ones have a warm luminous central stripe.
    for i in range(18):
        u=(i%9-4)/4; front=i>=9; index=i%9
        base=(hx+u*(60 if front else 66),hy+28+13*(1-abs(u)))
        J[f'strand_{i:02}']=base;parents[f'strand_{i:02}']='head'
        sign=1 if u>=0 else -1
        length=260+86*(1-abs(u))+26*math.sin(i*2.17)
        # Far outer strands sweep sideways in elegant hooks. Central tendrils
        # hang down, and all end at distinct heights.
        width=8+5*(1-abs(u))+2*math.sin(i*2.4)
        x0,y0=base; drift=si*26+(18 if front else -13)*math.sin(i)
        reach=(116+24*math.sin(i*1.7))*u
        phase=i*.74
        pts=[base,(x0+reach*.34+drift*.25,y0+length*.20),
             (x0+reach*.72+30*math.sin(phase),y0+length*.43),
             (x0+reach+44*math.sin(phase+.65)+drift,y0+length*.68),
             (x0+reach*.78+49*math.sin(phase+1.85)+drift*1.5,y0+length*.90),
             (x0+reach*.54+64*math.sin(phase+2.75)+drift*1.8,y0+length)]
        # The free end is almost full width. A narrower middle segment
        # suggests a twist, while the last segment opens into a flat cut.
        twist=.50+.20*(.5+.5*math.sin(i*1.41))
        art=rice_ribbon(pts,[width*.76,width,width*.92,width*twist,width*.82,width*.86],
                   '#ece9ff' if not front else '#fff3d8','#a69acb' if not front else '#bcaed4',
                   '#fffef4',alpha=.50 if not front else .86,ink='#9b8eb9')
        part(f'strand_{i:02}',f'strand_{i:02}',5+i if not front else 32+index,art)
    # A few free outer streamers provide that recognizable FSM silhouette.
    for side,sg in [('left',-1),('right',1)]:
        for j in range(3):
            name=f'{side}_curl_{j}';base=(hx+sg*65,hy-8+j*26);J[name]=base;parents[name]='head'
            r=(143,189,165)[j]; y=hy-53+73*j+sg*(7+5*j)
            pts=[base,(hx+sg*(98+j*5),hy-18+j*28),(hx+sg*r*.84,y),
                 (hx+sg*r,y-13),(hx+sg*(r+23),y+3),(hx+sg*(r+19),y+26),(hx+sg*(r-1),y+39),(hx+sg*(r-20),y+27),(hx+sg*(r-13),y+13)]
            # Keep the hook open: the last turns retain a finite ribbon
            # width but are narrower where the noodle turns edge-on.
            art=rice_ribbon(pts,[8.5,11,10,8,6.3,5.3,5.8,6.6,7.0],'#fff1db','#b8acd8','#fffef3',alpha=.86 if sg*si<=0 else .62,ink='#a598c2')
            part(name,name,20+j,art)
    # Broad, softly luminous forehead and upper body. It is translucent,
    # with inner tapered pasta fibers, not a white solid bedsheet.
    half=math.hypot(83*co,70*si)
    sil=[(hx-half*.84,hy+12),(hx-half*.89,hy-43),(hx-half*.56,hy-85),(hx,hy-101),
         (hx+half*.62,hy-81),(hx+half*.98,hy-39),(hx+half*.88,hy+13),
         (hx+half*.77,hy+69),(hx+half*.49,hy+111),(hx,hy+132),(hx-half*.51,hy+109),(hx-half*.76,hy+67)]
    d=S.smooth(sil,tension=.83)
    art=['<g opacity="0.88">',S.path(d,'#e8e0f5','#b1a2d4',2.0),
         S.path(S.smooth([(hx-half*.80,hy-22),(hx-half*.47,hy-76),(hx-8,hy-94),(hx+half*.29,hy-74),(hx+half*.10,hy-44),(hx-half*.36,hy+11),(hx-half*.61,hy+71)]),'#fff5de',extra=' opacity="0.68"'),
         S.path(S.smooth([(hx+half*.88,hy-24),(hx+half*.84,hy+22),(hx+half*.59,hy+80),(hx+half*.12,hy+119),(hx-half*.14,hy+117),(hx+half*.35,hy+63),(hx+half*.49,hy-10)]),'#a89bc8',extra=' opacity="0.47"'),'</g>']
    part('mantle','head',29,art)
    # Forehead strands tuck into the crown and arc down the sides, leaving the
    # eye area clean and calm. Rear view has no ghost face.
    for i in range(7):
        u=(i-3)/3;sg=1 if u>=0 else -1; xx=hx+u*half*.7
        pts=[(hx+u*half*.3,hy-93),(xx,hy-77),(hx+u*half*.99,hy-44),
             (hx+u*half*1.07,hy+8),(hx+u*half*.95,hy+63)]
        if not rear and abs(u)<.56:pts=pts[:3]
        art=ribbon(pts,[6.5,10,9,6,2][:len(pts)],'#fff5e3','#c4b7da','#fffef5',alpha=.83)
        part(f'crown_{i}', 'head',30,art)
    if not rear:
        ex=hx+si*18; ey=hy-23; sep=33*max(.48,abs(co))
        normal=[]; blink=[]; concerned=[]
        for sg in (-1,1):
            if abs(co)<.25 and sg*si>0:continue
            k=1 if sg*si<=0 else .76
            x=ex+sg*sep
            normal += [S.ellipse(x,ey,12*k,25*k,'#625a80','#554c73',1.3,rot=sg*3),
                       S.ellipse(x-3*k,ey-9*k,3*k,6*k,'#c3bbdc')]
            blink += [S.line([(x-10*k,ey+4),(x,ey+7),(x+10*k,ey+4)],'#625a80',4)]
            concerned += [S.ellipse(x,ey+2,11*k,21*k,'#625a80',rot=sg*12),
                          S.line([(x-11*k,ey-23),(x+8*k,ey-27 if sg<0 else ey-18)],'#9b8fb7',3.5)]
        part('eyes','head',48,normal,'eyes_open',1);part('eyes_blink','head',48,blink,'eyes_blink',0)
        part('eyes_concerned','head',48,concerned,'eyes_concerned',0)
        # Ghost speaks softly rather than roaring; use a small oval for speech.
        part('mouth','head',49,[S.line([(ex-10,hy+21),(ex,hy+24),(ex+10,hy+21)],'#8f83aa',2.3)],'mouth_closed',1)
        part('mouth_open','head',49,[S.ellipse(ex,hy+23,8,10,'#85779f'),S.ellipse(ex,hy+27,4,3,'#d9b9d0')],'mouth_open',0)
    # Separate orbiting motes can appear during a manifestation/dispersal.
    for j in range(4):
        a=j*math.tau/4;px=hx+173*math.cos(a+.4);py=hy+112*math.sin(a+.4)
        name=f'mote_{j}';J[name]=(hx,hy);parents[name]='aura'
        art=[S.ellipse(px,py,7,7,'#fff6dc','#c1a9e7',2),S.ellipse(px,py,2.7,2.7,'#fff')]
        part(name,name,55,art,'motes',0)
    text=S.document(size=GHOST_SIZE,design='Holy Ghost Noodle',layer_id='ghost-noodle-'+view,label=view,
                    comment=['<!-- Generated by scripts/svg_art/noodle_incarnations_art.py. -->'],joints=S.joints_layer(J))
    return text,J,parents,records
