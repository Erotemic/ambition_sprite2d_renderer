"""Neil's kneel, tactile grass loop and grounded sweep on the native rig."""
from dataclasses import replace

from ...chargen.ability_parts import ground_part, visible
from ...chargen.ground_contact import kneeling_pose, reach_world
from ...chargen.motion import Clip
from ...targets.characters import neil_ongras_turfson as old

GROUND_CLIPS=('kneel','touch_grass','grass_sweep','kneel_end')
GROUND_SEAMS=(('kneel',0.,'idle',0.),('kneel',1.,'touch_grass',0.),
              ('grass_sweep',0.,'touch_grass',0.),('grass_sweep',1.,'touch_grass',0.),
              ('kneel_end',0.,'touch_grass',0.),('kneel_end',1.,'idle',0.))


def grass_center(fig):
    return (fig.joints['right_shoulder'][0]-.105*fig.H,fig.sole_y,.325*fig.H)


def ground_clips(k,rest):
    r,l='right','left'; f=k.fig
    x,y,z=grass_center(f)
    # Plant the front foot, lower the trailing knee, brace the other arm
    # against the raised thigh, and reach to the tuft with the right hand.
    contact=kneeling_pose(k,lean=63.,side=-12.,head=(-18.,8.),face='look_down',
                rh=k.hand(r,.16,.92,.18,pole=(.86,.28,-.28)),
                lh=k.hand(l,.48,.69,.13,pole=(.62,.42,-.54)),
                relaxed_left=1.,relaxed_right=0.,open_right=1.,
                geometric_arm_depth=1.,projected_trunk=1.)
    def stroke(dx=0.,dz=0.,height=.15,*,effect='grass_still',face='happy',vis='rest',lean=None):
        p=replace(contact,lean=contact.lean if lean is None else lean,
                  face=k.pose(face=face,vis=vis).face)
        p=reach_world(p,r,(x+dx*k.H,y-height*k.H,z+dz*k.H))
        return visible(p,**{effect:1.})
    low=stroke(face='look_down'); near=stroke(dx=.028,dz=-.020,effect='grass_bent',lean=61.)
    far=stroke(dx=-.024,dz=.017,effect='grass_bent_other',lean=64.)
    gleam=visible(stroke(dx=-.012,dz=.004),grass_glint=1.)
    # Move the rear foot before dropping the knee, then plant the front foot.
    prep=k.pose(root=(.015,-.035,0.),lean=13.,head=(2.,0.),face='look_down',
                rf=k.foot(r,.30,lift=.09,out=.04),lf=k.foot(l,-.20,lift=.04,out=.05,toe=12.),
                rh=k.hand(r,.24,.75,.17),lh=k.hand(l,.22,.81,.13),
                relaxed_left=1.,relaxed_right=1.,geometric_arm_depth=1.)
    descent=replace(contact,root=tuple(v*.65 for v in contact.root),lean=40.,
                    extra={**contact.extra,'open_right':0.,'relaxed_right':1.,'projected_trunk':.65})
    kneel=[(0.,rest),(.24,prep),(.55,descent),(.82,low),(1.,low)]
    # Sweep sideways along the planted patch, then return to the kneeling loop.
    wind=stroke(dx=.075,dz=-.055,height=.19,face='determined',lean=55.)
    sweep=stroke(dx=-.067,dz=.052,height=.17,effect='grass_spray',face='determined',vis='a',lean=66.)
    follow=stroke(dx=-.085,dz=.06,height=.20,effect='grass_spray_end',face='happy',lean=57.)
    return {
        'kneel':Clip('kneel',16,55,False,kneel,'front_3q','social'),
        'touch_grass':Clip('touch_grass',18,55,True,[(0.,low),(.20,near),(.44,gleam),(.70,far),(.86,low),(1.,low)],'front_3q','social'),
        'grass_sweep':Clip('grass_sweep',16,48,False,[(0.,low),(.27,wind),(.52,sweep),(.70,follow),(.89,low),(1.,low)],'front_3q','social'),
        'kneel_end':Clip('kneel_end',16,55,False,[(1.-t,p) for t,p in reversed(kneel)],'front_3q','social'),
    }


def ground_art(ctx,zmap):
    f=ctx.fig; x,y,z=grass_center(f)
    # The root of the tuft stays in world space. Its blade poses are discrete
    # vector drawings; no screen-space shadow or ground ellipse is baked in.
    def tuft(lean=0.,n=5):
        def recipe(k):
            def paint(d):
                for i in range(n):
                    a=(i-(n-1)/2)*2.3; h=10.+(i*7%3)*2.5
                    b=a+lean+(i-(n-1)/2)*1.4
                    k.poly(d,[(a-1.2,0.),(a+1.2,0.),(b+1.,-h*.62),(b,-h)],old.GRASS,old.GRASS_DARK,.7)
                    k.line(d,[(a,0.),(b,-h*.72)],old.GRASS_DARK,.45)
            return k.piece(('grass',lean,n),paint)
        return recipe
    parts=[ground_part(ctx,name,tuft(lean),at=(x,y,z),z=75.) for name,lean in
           (('grass_still',0.),('grass_bent',3.5),('grass_bent_other',-3.5))]
    def glint(k):
        def paint(d):
            for dx,dy,r in ((0.,0.,2.3),(5.,-4.,1.4)):
                k.poly(d,[(dx,dy-r),(dx+r*.24,dy-r*.24),(dx+r,dy),(dx+r*.24,dy+r*.24),
                    (dx,dy+r),(dx-r*.24,dy+r*.24),(dx-r,dy),(dx-r*.24,dy-r*.24)],old.STAR)
        return k.piece(('grass glint',),paint)
    parts.append(ground_part(ctx,'grass_glint',glint,at=(x,y-.10*f.H,z),z=80.))
    # Three blade clusters travel away from the fixed patch during the sweep.
    # Draw them as stage-positioned alternatives, not as a moving held prop.
    for name,dist,height in (('grass_spray',.045,.035),('grass_spray_end',.095,.07)):
        # One part per phase contains multiple clusters; their different world
        # positions are baked into the vector art for this view.
        def clusters(k,dist=dist,height=height):
            def paint(d):
                for i in range(3):
                    q=ctx.view.project((x-dist*f.H*(i+1),y-height*f.H*(i+1),z+dist*f.H*(i+1)))
                    p=ctx.view.project((x,y,z)); s=f.hh/25.4
                    dx,dy=(q[0]-p[0])/s,(q[1]-p[1])/s
                    for j in range(3):
                        a=dx+(j-1)*2.; b=dy-(5.+j*2.)
                        k.poly(d,[(a-1.,dy),(a+1.,dy),(a+3.,b)],old.GRASS,old.GRASS_DARK,.7)
            return k.piece(('spray',dist,height),paint)
        parts.append(ground_part(ctx,name,clusters,at=(x,y,z),z=78.))
    return parts
