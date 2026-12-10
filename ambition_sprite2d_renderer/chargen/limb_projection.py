"""Opt-in projected FK for native chargen part rigs.

The 3D targets and bend poles are the authority. Encode their projection with
ordinary bone angles, local attachment offsets and axial part squash. No new
runtime channel semantics. The output is an authored FK clip, NOT a contact-IK
controller. In particular, don't use this authoring path for item grips,
transform pins or stage turns until those contracts have been integrated.
"""
from __future__ import annotations

from copy import deepcopy
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from .geometry import add3, sub3, scale3, norm3
from .depth import BodyDepthFrame, DepthSorter
from .pose3d import ViewSolver, Foot, SIDES, _rot2, _angle, _wrap
from .drape import (PANEL_BONES, SKIRT_BONE, cloth_channels, skirt_channels,
                    skirt_shape_channels)
from .mantle import mantle_channels
from ..authoring.rigdoc import RigDocument

MODES = ('legacy', 'direct', 'readable')
# These are preview authoring clips, not an implicit policy for combat.
PREVIEW_CLIPS = frozenset(('idle', 'walk', 'run', 'talk', 'interact', 'think',
                          'crouch', 'jump'))


def _add(a,b): return (a[0]+b[0],a[1]+b[1])
def _sub(a,b): return (a[0]-b[0],a[1]-b[1])
def _mul(a,k): return (a[0]*k,a[1]*k)


def solve3(a, b, l1, l2, pole, previous=None):
    """Clamp the *endpoint* as well as solving the middle. Both lengths hold."""
    delta = sub3(b, a)
    distance = math.dist(a, b)
    axis = norm3(delta) if distance > 1e-9 else (0., 1., 0.)
    # The joint and endpoint use the same clamped distance. In particular,
    # a completely folded or unreachable target must not produce a phantom
    # lower-segment length. Pick an orthogonal pole even at the axial limit.
    eps = min(l1, l2) * 1e-6
    reach = max(abs(l1-l2)+eps, min(l1+l2-eps, distance))
    end = add3(a, scale3(axis, reach))
    def perpendicular(v):
        return sub3(v, scale3(axis, sum(x*y for x,y in zip(v,axis))))
    p = perpendicular(norm3(pole))
    if previous is not None:
        p = add3(p, scale3(perpendicular(previous), max(0., 1.-math.hypot(*p))*2.))
    if math.hypot(*p) < 1e-8:
        ref = tuple(float(i == min(range(3), key=lambda k: abs(axis[k]))) for i in range(3))
        p = perpendicular(ref)
    along = (l1*l1-l2*l2+reach*reach)/(2*reach)
    height = math.sqrt(max(0., l1*l1-along*along))
    return add3(add3(a, scale3(axis, along)), scale3(norm3(p), height)), end


def readable_joint(root, middle, end, lengths, *, hint=(0.,1.)):
    """Only correct nearly end-on segments, never restore full screen reach.

    The requested endpoint stays put. The displacement of the middle is at
    most 8% of the shorter rest segment. Direct mode makes no correction.
    """
    budget=.08*min(lengths)
    def score(q):
        return min(math.dist(root,q)/lengths[0], math.dist(q,end)/lengths[1], .085)
    current=score(middle)
    if current>=.085:return middle
    options=[middle]
    # Try the original segment, its perpendicular, and a fallback. Prefer
    # the smallest correction that meets the modest visibility target.
    v=_sub(middle,root)
    if math.hypot(*v)<1e-7:v=hint
    angle=_angle(v)
    for frac in (.25,.5,.75,1.):
        for turn in (0.,90.,-90.,180.,45.,-45.,135.,-135.):
            offset=_rot2((budget*frac,0.),angle+turn)
            options.append(_add(middle,offset))
    return max(options,key=lambda q:(round(score(q),8),-math.dist(q,middle)))


class ProjectedSolver(ViewSolver):
    """One view's native pose channels plus a projected FK limb solution."""
    def __init__(self, fig, view, doc, px_per_cm, *, mode='readable'):
        if mode not in ('direct','readable'):raise ValueError(mode)
        super().__init__(fig,view,doc,px_per_cm)
        self.mode=mode
        # The legacy probe remains available for common pose/face channels;
        # this second probe evaluates exactly the FK rig that we publish.
        fk=deepcopy(self._probe.data)
        fk['ik_chains']=[];fk['ik_legs']=[]
        self.fk=RigDocument(fk)
        self.sk=self.fk.build_skeleton()
        self.fk_rest,_=self.fk.solve('rest',0.)
        self.projected_depth=DepthSorter(doc,view,fig.k)
        self.reset()

    def reset(self):
        super().reset()
        self._projected_previous={}
        self.diagnostics={}
        if hasattr(self,'projected_depth'):self.projected_depth.reset()

    def _project_delta(self,a,b):
        return _mul(_sub(self.view.project(b),self.view.project(a)),self.px)

    def _angle_continuous(self,key,vector,fallback):
        prev=self._projected_previous.get(key,fallback)
        angle=prev if math.hypot(*vector)<1e-6 else _angle(vector)
        angle=prev+_wrap(angle-prev)
        self._projected_previous[key]=angle
        return angle

    def _encode(self,out,body_world,chain,middle,end,*,pitch=None,wrist=0.):
        up,lo=chain['upper'],chain['lower']
        tip=chain.get('end',chain.get('foot'))
        root=body_world[up].origin
        lengths=(self.bone_len[up],self.bone_len[lo])
        direct=middle
        if self.mode=='readable':
            middle=readable_joint(root,middle,end,lengths)
        # Per-bone art is authored along local image Y in prepare_art().
        a=self._angle_continuous((up,'angle'),_sub(middle,root),self.fk_rest[up].angle)
        b=self._angle_continuous((lo,'angle'),_sub(end,middle),self.fk_rest[lo].angle)
        parent=self.sk.bones[up].parent
        out[up]=a-body_world[parent].angle-self.sk.bones[up].rest_angle
        out[lo]=b-a-self.sk.bones[lo].rest_angle
        for child,delta,angle in ((lo,_sub(middle,root),a),(tip,_sub(end,middle),b)):
            off=_sub(_rot2(delta,-angle),self.sk.bones[child].offset)
            out[f'bone.{child}.x'],out[f'bone.{child}.y']=off
        # A tiny positive raster scale at the exact end-on singularity is
        # only an art floor. It does not change the projected joint positions.
        out[f'bone.{up}.scale_y']=max(.015,math.dist(root,middle)/lengths[0])
        out[f'bone.{lo}.scale_y']=max(.015,math.dist(middle,end)/lengths[1])
        relative = wrist if pitch is None else pitch-b-self.sk.bones[tip].rest_angle
        prev = self._projected_previous.get((tip,'relative'),0.)
        out[tip] = prev + _wrap(relative-prev)
        self._projected_previous[(tip,'relative')] = out[tip]
        self.diagnostics[up]=(root,direct,end,middle)

    def solve(self,pose,*,stage=False,rest_legs=False,defer_cloth=False):
        if stage or any(h.item is not None or h.two_hand for h in pose.hands.values()):
            raise ValueError('projected FK preview does not yet support stage turns or item IK')
        # Keep native body/head/face/hand-shape authoring. Discard the old
        # fixed-length 2D IK targets and depth decisions, not the motions.
        out=super().solve(pose,stage=False,defer_cloth=True)
        for key in tuple(out):
            if key.startswith(('near_hand_','far_hand_','near_foot_','far_foot_')) and key.endswith(('_x','_y','_bend','_lift','_pitch','_wrist','_item','_two')):
                del out[key]
            elif key.startswith('depth_group.'):
                del out[key]
        body=self.body_channels(pose)
        world,_=self.fk.solve('rest',0.,sampled_channels=body)
        df=BodyDepthFrame(self.fig,pose,self.view); j=self.fig.joints
        samples={}
        for depth,side in SIDES:
            hand=pose.hands.get(side) or self.rest.rest_hand(side)
            chain=self.chains.get(f'{depth}_hand')
            if chain:
                up,lo=chain['upper'],chain['lower'];s=j[f'{side}_shoulder']
                if side not in pose.hands:
                    e,w=j[f'{side}_elbow'],j[f'{side}_wrist']
                else:
                    e,w=solve3(s,add3(s,hand.at),self.rest.ua[side],self.rest.fa[side],hand.pole,self._projected_previous.get((up,'pole')))
                    self._projected_previous[(up,'pole')]=norm3(sub3(e,s))
                sw=world[up].origin
                E=_add(sw,self._project_delta(df.trunk_point(s),df.trunk_point(e)))
                W=_add(sw,self._project_delta(df.trunk_point(s),df.trunk_point(w)))
                self._encode(out,world,chain,E,W,wrist=hand.wrist)
                from .draw import grip_point
                g=add3(w,scale3(norm3(sub3(w,e)),math.dist(j[f'{side}_wrist'],grip_point(self.fig,side))))
                samples[up]=df.arm(s,e);samples[lo]=df.arm(e,w);samples[f'{depth}_grip']=df.arm(w,g)
            leg=self.legs.get(f'{depth}_foot')
            if not leg:continue
            foot=pose.feet.get(side) or Foot();up,lo=leg['upper'],leg['lower']
            h0=j[f'{side}_hip'];a0=j[f'{side}_ankle'];h=df.pelvis_point(h0)
            if foot.body:
                a=df.pelvis_point(add3(h0,foot.at))
                pole=sub3(df.pelvis_point(add3(h0,foot.pole)),h)
            else:
                a=add3(a0,foot.at);pole=foot.pole
                # Preserve the planted ankle in the native screen frame.
                # The 2D trunk and pelvis representation is approximate;
                # lift its small projection discrepancy back into 3D before
                # solving, rather than moving the knee sideways afterward.
                ax,ay=self.to_frame(self.view.project(a))
                want=(float(self.frame['center_x'])+ax,float(self.frame['ground_y'])+ay)
                actual=_add(world[up].origin,self._project_delta(h,a))
                dx,dy=_mul(_sub(want,actual),1/self.px)
                a=add3(a,(dx*self.view.c,dy,dx*self.view.s))
            k,a=solve3(h,a,self.rest.th[side],self.rest.sh[side],pole)
            hip=world[up].origin
            K=_add(hip,self._project_delta(h,k));A=_add(hip,self._project_delta(h,a))
            toe_rest=sub3(j[f'{side}_toe'],a0);r=math.radians(-foot.toe)
            toe=(toe_rest[0],toe_rest[1]*math.cos(r)-toe_rest[2]*math.sin(r),toe_rest[1]*math.sin(r)+toe_rest[2]*math.cos(r))
            if foot.body:toe=sub3(df.pelvis_point(add3(h0,toe)),h)
            toe2=self._project_delta((0.,0.,0.),toe)
            pitch=_angle(toe2) if math.hypot(*toe2)>.2 else float(leg['rest_pitch'])
            self._encode(out,world,leg,K,A,pitch=pitch)
            samples[up]=df.leg(h,k,body=False);samples[lo]=df.leg(k,a,body=False)
            samples[f'{depth}_leg_foot']=df.leg(a,add3(a,toe),body=False)
        out.update(self.projected_depth.resolve(samples))
        if not defer_cloth:self.finish_projected_cloth(out)
        return out

    def finish_projected_cloth(self,channels):
        world,_=self.fk.solve('rest',0.,sampled_channels=channels)
        if all(b in world for b in PANEL_BONES):
            channels.update(cloth_channels(world,self.fk_rest,self.view,px_per_cm=self.px))
        if SKIRT_BONE in world:
            channels.update(skirt_channels(world,self.fk_rest,px_per_cm=self.px))
            if self.skirt_profiles:
                channels.update(skirt_shape_channels(world,self.fk_rest,self.fig,self.skirt_profiles,channels,px_per_cm=self.px))
        channels.update(mantle_channels(world,self.fk_rest))


def compile_clips(fig,view,doc,names=None,*,mode='readable',library=None):
    """Compile selected ordinary native poses; do not silently strip IK from combat."""
    from .motion import build_library,pose_at,_default_of
    from .rig import PX_PER_CM
    library=build_library(fig) if library is None else library
    names=[name for name in library if name in PREVIEW_CLIPS] if names is None else list(names)
    if not set(names)<=PREVIEW_CLIPS:raise ValueError('unsupported projected preview clip: '+str(set(names)-PREVIEW_CLIPS))
    solver=ProjectedSolver(fig,view,doc,PX_PER_CM,mode=mode)
    result={}
    for name in names:
        clip=library[name]
        if clip.turn or clip.contacts:
            # Contacts in these ordinary locomotion clips are metadata, but
            # stage turns must retain their own projection policy.
            if clip.turn:raise ValueError('stage turn not supported')
        n = clip.frames
        duration = n * clip.ms
        ms = clip.ms
        angle_keys = {b['name'] for b in doc['bones']}
        def sample(n):
            solver.reset()
            den = n if clip.loop else max(1,n-1)
            times = [i/den for i in range(n)]
            return times, [solver.solve(pose_at(clip,t,solver.rest)) for t in times]
        times, frames = sample(n)
        def largest_step(fs):
            pairs = list(zip(fs,fs[1:]))
            if clip.loop:pairs.append((fs[-1],fs[0]))
            return max((abs(_wrap(b.get(k,0.)-a.get(k,0.)))
                        for a,b in pairs for k in angle_keys),default=0.)
        if mode == 'readable':
            # The near-axis projection of a bent limb can turn rapidly.
            # Sample the actual 3D motion more often, rather than widening
            # the gesture or holding the elbow on the wrong side.
            for _ in range(2):
                if largest_step(frames) <= 105. or n*2 > duration/16:break
                finer_times, finer_frames = sample(n*2)
                if largest_step(finer_frames) >= largest_step(frames):break
                n *= 2; ms = round(duration/n)
                times,frames = finer_times,finer_frames
        tracks={}
        for key in sorted(set().union(*frames)):
            default=_default_of(key) if key.endswith('_vis') else 0.
            vals=[float(f.get(key,default)) for f in frames]
            if key in angle_keys:
                for i in range(1,len(vals)):
                    vals[i] = vals[i-1] + _wrap(vals[i]-vals[i-1])
            if max(vals)-min(vals)<1e-7:tracks[key]={'const':vals[0]}
            else:
                discrete=key.endswith('_vis') or key.startswith('depth_group.')
                # The actual runtime interpolation between authored poses is
                # intentionally linear here; no extra independent easing of
                # offsets and rotations that would break the joint path.
                tracks[key]={'keys':[[t,v,'hold' if discrete else 'linear'] for t,v in zip(times,vals)]}
                if clip.loop and key in angle_keys:
                    # A 360-degree winding is equivalent at t=1, but
                    # interpolating back to the numeric first angle spins
                    # the long way. Close the seam on the nearest branch.
                    tracks[key]['keys'].append([1., vals[-1]+_wrap(vals[0]-vals[-1]),'linear'])
        result[name]={'loop':clip.loop,'frames':n,'duration_ms':ms,'channels':tracks}
        if clip.contacts:result[name]['contact_cues']=[cue.to_dict() for cue in clip.contacts]
    return result


def prepare_art(svg_path,rig_paths,*,mode):
    """Make rig-only vertically aligned limb art; retain the editable rest SVG.

    The renderer squashes sprite Y before rotating the part. Align the rest
    segment to image Y first, so scaling preserves its perpendicular width.
    All pivots, attachment bones and individual part identities survive.
    """
    svg_path=Path(svg_path);root=ET.parse(svg_path)
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    ET.register_namespace('inkscape','http://www.inkscape.org/namespaces/inkscape')
    nodes={n.get('id'):n for n in root.iter() if n.get('id')}
    companion=svg_path.with_name(svg_path.stem+'.projected.svg')
    for path in rig_paths.values():
        path=Path(path);doc=json.loads(path.read_text());view=doc['chargen']['view']
        # Source origin is the SVG cell offset, not the rig frame origin.
        cell=nodes['view-'+view];ox,oy=map(float,cell.get('data-rig-pixel-origin','0 0').split())
        for part in doc['parts']:
            if part['bone'].endswith(('_arm_u','_arm_l','_leg_u','_leg_l')):
                node=nodes[view+'-'+part['name']];x,y=part['pivot'];angle=90.-float(part['rest_angle'])
                old=node.get('transform','')
                node.set('transform',f'rotate({angle:.9f} {x+ox:.9f} {y+oy:.9f}) '+old)
                part['rest_angle']=90.
        doc['ik_chains']=[];doc['ik_legs']=[]
        doc['svg_source']['path']=str(companion.relative_to(path.parent))
        doc['chargen']['limb_projection']=mode
        path.write_text(json.dumps(doc,indent=1)+'\n')
    root.write(companion,encoding='utf-8',xml_declaration=True)
    return companion
