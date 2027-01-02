"""Opt-in projected FK for native chargen part rigs.

The 3D targets and bend poles are the authority. Encode their projection with
ordinary bone angles, local attachment offsets and axial part squash. No new
runtime channel semantics. The output is an authored FK clip, NOT a contact-IK
controller. In particular, don't use this authoring path for item grips,
transform pins or stage turns until those contracts have been integrated.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from .geometry import add3, sub3, scale3, norm3, smoothstep
from .depth import BodyDepthFrame, DepthSorter
from .ground_contact import fit_contact_ray
from .pose3d import ViewSolver, Foot, SIDES, _rot2, _angle, _wrap, solve_reachable3 as solve3
from .drape import (sewn_open_coat, PANEL_BONES, SKIRT_BONE, cloth_channels, skirt_channels,
                    skirt_shape_channels, seated_channels, SEATED_VIS)
from .mantle import mantle_channels
from ..authoring.rigdoc import RigDocument, sample_channel_spec

MODES = ('legacy', 'direct', 'readable')
# These are preview authoring clips, not an implicit policy for combat.
PREVIEW_CLIPS = frozenset(('idle', 'walk', 'run', 'talk', 'interact', 'think',
                          'crouch', 'jump', 'hood_lower', 'hood_raise'))
#: What a blow does to a body. Any target may ask for these by name.
REACTION_CLIPS = frozenset(('hit_high', 'hit_low', 'hit_air', 'launch_up', 'launch_horizontal', 'launch_down',
                            'tumble', 'prone_face_up', 'prone_face_down', 'getup'))


def _add(a,b): return (a[0]+b[0],a[1]+b[1])
def _sub(a,b): return (a[0]-b[0],a[1]-b[1])
def _mul(a,k): return (a[0]*k,a[1]*k)



def _unit2(v, fallback=(0., 1.)):
    length = math.hypot(*v)
    return _mul(v, 1./length) if length > 1e-9 else fallback


def readable_joint(root, middle, end, lengths, *, hint=(0., 1.), lower_hint=(0., -1.)):
    """Release only the end-on joint. The endpoint does not move.

    Use a smooth weight, not a search over discrete correction directions.
    Near zero, use the preceding visible direction. Farther from zero, use
    the projected segment. The sum of the two corrections cannot exceed
    eight percent of the shorter segment.
    """
    budget = .08 * min(lengths)
    corrections = []
    for point, length, fallback in ((root, lengths[0], hint),
                                    (end, lengths[1], lower_hint)):
        v = _sub(middle, point)
        ratio = math.hypot(*v) / length
        weight = 1. - smoothstep(0., .085, ratio)
        if weight <= 0.:
            continue
        # The direction is not defined at the centre. Use the last reliable
        # direction there and blend toward the measured direction outside it.
        f = smoothstep(.015, .06, ratio)
        d = _unit2(v, fallback)
        bias = _add(_mul(_unit2(fallback), 1.-f), _mul(d, f))
        corrections.append((bias, weight))
    total = max(1., sum(w for _, w in corrections))
    delta = (0., 0.)
    for direction, weight in corrections:
        delta = _add(delta, _mul(direction, budget*weight/total))
    return _add(middle, delta)


def stable_axis_angle(vector, previous, rest_length, *, readable=True):
    """Keep the visible art stable when the projected axis is too short.

    Only the art axis can differ from the measured direction. Joint offsets
    still use the measured points. Full-length segments keep exact angles.
    """
    length = math.hypot(*vector)
    if length <= 1e-9:
        return previous
    turn = _wrap(_angle(vector)-previous)
    if readable:
        turn *= smoothstep(.025, .13, length/max(rest_length, 1e-9))
    return previous + turn


MIN_HAND_SCALE = .36


def hand_scale(projected_length, rest_projected_length):
    """Preserve palm width; shorten its length for a forward reach."""
    return max(MIN_HAND_SCALE, min(1.20, projected_length/max(rest_projected_length, 1e-9)))


class ProjectedSolver(ViewSolver):
    """One view's native pose channels plus a projected FK limb solution."""
    supports_hand_direction = True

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
        self.projected_depth=DepthSorter(doc,view,fig.k,readable_arms=mode == "readable")
        self.reset()

    def reset(self, depth=True):
        super().reset(depth)
        self._projected_previous={}
        self.diagnostics={}
        if depth and hasattr(self,'projected_depth'):self.projected_depth.reset()

    def _project_delta(self,a,b):
        return _mul(_sub(self.view.project(b),self.view.project(a)),self.px)

    def _angle_continuous(self, key, vector, fallback, length, *, exact=False):
        prev = self._projected_previous.get(key, fallback)
        angle = stable_axis_angle(vector, prev, length, readable=self.mode == 'readable' and not exact)
        self._projected_previous[key] = angle
        return angle

    def _encode(self,out,body_world,chain,middle,end,*,pitch=None,wrist=0.,palm=None,explicit_axis=False):
        up,lo=chain['upper'],chain['lower']
        tip=chain.get('end',chain.get('foot'))
        root=body_world[up].origin
        lengths=(self.bone_len[up],self.bone_len[lo])
        direct=middle
        if self.mode=='readable' and not explicit_axis:
            u = self._projected_previous.get((up,'angle'),self.fk_rest[up].angle)
            l = self._projected_previous.get((lo,'angle'),self.fk_rest[lo].angle)
            middle=readable_joint(root,middle,end,lengths,
                                  hint=_rot2((1.,0.),u),lower_hint=_rot2((-1.,0.),l))
        a=self._angle_continuous((up,'angle'),_sub(middle,root),self.fk_rest[up].angle,lengths[0],exact=explicit_axis)
        b=self._angle_continuous((lo,'angle'),_sub(end,middle),self.fk_rest[lo].angle,lengths[1],exact=explicit_axis)
        parent=self.sk.bones[up].parent
        out[up]=a-body_world[parent].angle-self.sk.bones[up].rest_angle
        out[lo]=b-a-self.sk.bones[lo].rest_angle
        for child,delta,angle in ((lo,_sub(middle,root),a),(tip,_sub(end,middle),b)):
            off=_sub(_rot2(delta,-angle),self.sk.bones[child].offset)
            out[f'bone.{child}.x'],out[f'bone.{child}.y']=off
        out[f'bone.{up}.scale_y']=max(.015,math.dist(root,middle)/lengths[0])
        out[f'bone.{lo}.scale_y']=max(.015,math.dist(middle,end)/lengths[1])
        if palm is not None:
            # The empty hand follows the real 3D forearm, not the artificial
            # middle-point readability correction. Keep the authored wrist
            # bend and rest hand-to-forearm angle. Grip offsets use the same
            # local longitudinal scale as the wrist-pivoted hand raster.
            actual, rest_length = palm
            rest_offset=self.fk_rest[tip].angle-self.fk_rest[lo].angle
            if explicit_axis:
                # A constrained hand is projected from its actual 3D axis,
                # not the forearm plus a screen-space twist. Do not lengthen
                # an end-on hand for readability: that would move its tip.
                direction=self._angle_continuous((tip,'axis'),actual,self.fk_rest[tip].angle,
                                                 rest_length,exact=True)
                pitch=direction
                sy=max(.015,math.hypot(*actual)/rest_length)
            else:
                direction=self._angle_continuous((tip,'axis'),actual,self.fk_rest[lo].angle,rest_length)
                pitch=direction+rest_offset+wrist
                sy=hand_scale(math.hypot(*actual),rest_length)
            out[f'bone.{tip}.scale_y']=sy
            grip=tip.removesuffix('_arm_hand')+'_grip'
            if grip in self.sk.bones:
                gx,gy=self.sk.bones[grip].offset
                out[f'bone.{grip}.x']=gx*(sy-1.)
                out[f'bone.{grip}.y']=0.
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
        legacy_pose=pose
        if pose.world_hands or 'projected_trunk' in pose.extra:
            legacy_pose=replace(pose,world_hands={},extra={k:v for k,v in pose.extra.items()
                                                         if k!='projected_trunk'})
        out=super().solve(legacy_pose,stage=False,defer_cloth=True)
        for key in tuple(out):
            if key.startswith(('near_hand_','far_hand_','near_foot_','far_foot_')) and key.endswith(('_x','_y','_bend','_lift','_pitch','_wrist','_item','_two')):
                del out[key]
            elif key.startswith('depth_group.'):
                del out[key]
        body=self.body_channels(pose)
        df=BodyDepthFrame(self.fig,pose,self.view); j=self.fig.joints
        weight=pose.extra.get('projected_trunk',0.)
        if not 0. <= weight <= 1.:
            raise ValueError('projected trunk weight must be between zero and one')
        if weight:
            # Deep reaches need the projected spine length, not a rigid
            # upright torso merely rotated by a fraction of its 3D lean.
            # This opt-in squash preserves torso width; translate the direct
            # child joints by the same local affine transform as the art.
            a=self._project_delta(j['waist'],j['neck'])
            b=self._project_delta(df.trunk_point(j['waist']),df.trunk_point(j['neck']))
            ratio=max(.25,min(1.2,math.hypot(*b)/max(1.e-9,math.hypot(*a))))
            desired=_wrap(_angle(b)-_angle(a)-body['pelvis'])
            body['torso']+=weight*_wrap(desired-body['torso'])
            sy=1.+weight*(ratio-1.)
            body['bone.torso.scale_y']=sy
            for name,bone in self.sk.bones.items():
                if bone.parent=='torso':
                    body[f'bone.{name}.y']=bone.offset[1]*(sy-1.)
            out.update(body)
        world,_=self.fk.solve('rest',0.,sampled_channels=body)
        samples={}
        for depth,side in SIDES:
            hand=pose.hands.get(side) or self.rest.rest_hand(side)
            chain=self.chains.get(f'{depth}_hand')
            if chain:
                up,lo=chain['upper'],chain['lower'];s=j[f'{side}_shoulder']
                goal=pose.world_hands.get(side)
                if goal is not None and goal.weight>0.:
                    # Correct for the 2D trunk approximation, just as the
                    # planted ankle does below. Then solve with real lengths.
                    gx,gy=self.to_frame(self.view.project(goal.at))
                    want=(float(self.frame['center_x'])+gx,float(self.frame['ground_y'])+gy)
                    actual=_add(world[up].origin,self._project_delta(df.trunk_point(s),goal.at))
                    dx,dy=_mul(_sub(want,actual),1/self.px)
                    corrected=add3(goal.at,(dx*self.view.c,dy,dx*self.view.s))
                    corrected=fit_contact_ray(self.view,df.trunk_point(s),corrected,
                                              (self.rest.ua[side]+self.rest.fa[side])*.999)
                    target=df.trunk_local(corrected)
                    at=add3(scale3(hand.at,1.-goal.weight),scale3(sub3(target,s),goal.weight))
                    hand=replace(hand,at=at)
                if side not in pose.hands and goal is None:
                    e,w=j[f'{side}_elbow'],j[f'{side}_wrist']
                else:
                    e,w=solve3(s,add3(s,hand.at),self.rest.ua[side],self.rest.fa[side],hand.pole,
                               None if hand.direction is not None else self._projected_previous.get((up,'pole')))
                    self._projected_previous[(up,'pole')]=norm3(sub3(e,s))
                sw=world[up].origin
                E=_add(sw,self._project_delta(df.trunk_point(s),df.trunk_point(e)))
                W=_add(sw,self._project_delta(df.trunk_point(s),df.trunk_point(w)))
                axis=norm3(hand.direction) if hand.direction is not None else norm3(sub3(w,e))
                if hand.direction is not None:
                    length=math.dist(j[f'{side}_wrist'],j[f'{side}_handtip'])
                    tip=add3(w,scale3(axis,length))
                    palm=(self._project_delta(df.trunk_point(w),df.trunk_point(tip)),
                          self.bone_len[chain['end']])
                else:
                    palm=(_sub(W,E),self.bone_len[lo])
                self._encode(out,world,chain,E,W,wrist=hand.wrist,palm=palm,
                             explicit_axis=hand.direction is not None)
                from .draw import grip_point
                g=add3(w,scale3(axis,math.dist(j[f'{side}_wrist'],grip_point(self.fig,side))))
                samples[up]=df.arm(s,e);samples[lo]=df.arm(e,w,cape="under_mantle" in self.projected_depth.bounds);samples[f'{depth}_grip']=df.arm(w,g)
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
            pitch=self._angle_continuous((leg['foot'],'pitch'),toe2,
                                         float(leg['rest_pitch']),
                                         math.hypot(*self._project_delta((0.,0.,0.),toe_rest)))
            self._encode(out,world,leg,K,A,pitch=pitch)
            samples[up]=df.leg(h,k,body=False);samples[lo]=df.leg(k,a,body=False)
            samples[f'{depth}_leg_foot']=df.leg(a,add3(a,toe),body=False)
        # Stage art uses a conventional auxiliary bone; cancel pelvis motion
        # and rotation in its local channels so the patch stays planted.
        if 'stage_ground' in self.sk.bones:
            name='stage_ground';bone=self.sk.bones[name]
            parent=world[bone.parent];rest=self.fk_rest[name]
            offset=_sub(_rot2(_sub(rest.origin,parent.origin),-parent.angle),bone.offset)
            out[f'bone.{name}.x'],out[f'bone.{name}.y']=offset
            out[name]=rest.angle-parent.angle-bone.rest_angle
        out.update(self.projected_depth.resolve(samples, geometric_arms=
                                              pose.extra.get('geometric_arm_depth',0.)>=.5,
                                              clear_face=pose.extra.get('clear_face',0.)>=.5))
        out.pop('geometric_arm_depth',None);out.pop('clear_face',None)
        if not defer_cloth:self.finish_projected_cloth(out)
        return out

    def finish_projected_cloth(self,channels):
        world,_=self.fk.solve('rest',0.,sampled_channels=channels)
        if all(b in world for b in PANEL_BONES):
            channels.update(cloth_channels(world,self.fk_rest,self.view,px_per_cm=self.px,
                                           open_front=self.fig.spec.outfit.outer_drape == "open_hanging",
                                           joined_waist=sewn_open_coat(self.fig.spec.outfit)))
        if self.fig.spec.family == 'toon' and SEATED_VIS[0] in self.opacity_channels:
            channels.update(seated_channels(world, self.fk_rest))
        if SKIRT_BONE in world:
            channels.update(skirt_channels(world,self.fk_rest,px_per_cm=self.px, soft=self.fig.spec.outfit.bottom_cut == "soft_flared"))
            if self.skirt_profiles:
                channels.update(skirt_shape_channels(world,self.fk_rest,self.fig,self.skirt_profiles,channels,px_per_cm=self.px))
        channels.update(mantle_channels(world,self.fk_rest))
        if 'ponytail' in world:
            from .drape import trailing_hair_angle
            channels['ponytail'] = trailing_hair_angle(world, self.fk_rest, self.view,
                                                       px_per_cm=self.px)


def _anchor_pose_endpoint(clip, phase, reference, reference_phase, bones):
    """Resolve a declared pose seam against the reference clip's FK sample.

    Readability and depth history are clip-local. Identical 3D poses can
    therefore produce different 2D articulation at a handoff. The caller
    explicitly declares the seam; copy only spatial channels at that endpoint,
    preserving the authored motion, timing, face, hand shapes and effects.
    """
    channels, source = clip['channels'], reference['channels']
    for key in sorted(channels.keys() | source.keys()):
        if key not in bones and not key.startswith(('bone.', 'depth_group.')):
            continue
        default=1. if key.endswith(('.scale_x','.scale_y')) else 0.
        track=channels.get(key,{'const':default})
        value=sample_channel_spec(source.get(key,{'const':default}),reference_phase,reference['loop'])
        previous=sample_channel_spec(track,phase,False)
        if key in bones:
            value=previous+_wrap(value-previous)
        if abs(value-previous)<1e-10:
            continue
        interp='hold' if key.startswith('depth_group.') else 'linear'
        if 'const' in track:
            # A constant spatial channel becomes local to the endpoint, not
            # a ramp across the entire animation.
            n=clip['frames'];den=max(1,n-1)
            times=sorted({0.,1.,1./den if phase==0. else 1.-1./den})
            keys=[[t,float(track['const']),interp] for t in times]
        else:
            keys=[list(k) for k in track['keys']]
        i=0 if phase==0. else -1
        if keys[i][0]!=phase:
            raise ValueError('pose seam requires a sampled endpoint')
        keys[i][1]=value
        channels[key]={'keys':keys}


def compile_clips(fig,view,doc,names=None,*,mode='readable',library=None,authored_clips=(),seams=()):
    """Compile ordinary poses and explicitly opted-in authored empty-hand clips.

    A target may name its own clips, but must not opt out of the item IK or
    stage-turn restrictions. Never silently compile arbitrary combat clips.
    Optional seams are (clip, endpoint, reference, reference_endpoint) tuples
    linking identical authored poses. A reference is compiled on demand but
    is not implicitly included in the published clip set.
    """
    from .motion import build_library,pose_at,_default_of,with_rest_hands
    from .rig import PX_PER_CM
    library=build_library(fig) if library is None else library
    allowed=PREVIEW_CLIPS | frozenset(authored_clips)
    names=[name for name in library if name in allowed] if names is None else list(names)
    requested=tuple(names)
    active_seams=[s for s in seams if s[0] in requested]
    seen=set()
    for name,phase,reference,reference_phase in active_seams:
        if phase not in (0.,1.) or reference_phase not in (0.,1.) or (name,phase) in seen:
            raise ValueError('invalid or duplicate pose seam endpoint')
        if name==reference or reference not in library or name not in library:
            raise ValueError('pose seam requires a distinct known reference clip')
        if library[name].loop:
            raise ValueError('pose seam target must be a non-looping clip')
        a,b=library[name],library[reference]
        ref_phase=0. if b.loop and reference_phase==1. else reference_phase
        ka,kb=a.keys[0 if phase==0. else -1],b.keys[0 if ref_phase==0. else -1]
        if ka[0]!=phase or kb[0]!=ref_phase or ka[1]!=kb[1]:
            raise ValueError('pose seam endpoints must have the same authored pose')
        seen.add((name,phase))
        if reference not in names:names.append(reference)
    if any(reference in {s[0] for s in active_seams} for _,_,reference,_ in active_seams):
        raise ValueError('pose seam references must be independent of seam targets')
    allowed|=REACTION_CLIPS
    if not set(names)<=allowed:raise ValueError('unsupported projected preview clip: '+str(set(names)-allowed))
    if not set(names)<=library.keys():raise ValueError('unknown authored clip: '+str(set(names)-library.keys()))
    solver=ProjectedSolver(fig,view,doc,PX_PER_CM,mode=mode)
    result={}
    for name in names:
        clip=library[name]
        if any(h.item is not None or h.two_hand for _,p in clip.keys for h in p.hands.values()):
            raise ValueError('projected FK preview does not yet support item IK')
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
            poses = [with_rest_hands(clip,pose_at(clip,t,solver.rest),fig) for t in times]
            if clip.loop:
                # Seed depth hysteresis and near-axis directions from a full
                # preceding cycle, not the unrelated rest-pose paint order.
                for pose in poses:
                    solver.solve(pose,defer_cloth=True)
            return times, [solver.solve(pose) for pose in poses]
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
        opacity_defaults={p['opacity_channel']: float(p.get('opacity_default', 1.))
                          for p in doc.get('parts',()) if p.get('opacity_channel') and p.get('opacity_default') is not None}
        for key in sorted(set().union(*frames)):
            default=1. if key.endswith(('.scale_y','.scale_x')) else (opacity_defaults.get(key,_default_of(key)) if key.endswith('_vis') else 0.)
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
        from .ability_parts import visibility_tracks
        tracks.update(visibility_tracks(clip))
        result[name]={'loop':clip.loop,'frames':n,'duration_ms':ms,'channels':tracks}
        if clip.contacts:result[name]['contact_cues']=[cue.to_dict() for cue in clip.contacts]
        if clip.facing_cycle:
            from .combat_turn import publish_facing_cycle
            result[name]['publish_facing_cycle']=publish_facing_cycle(clip)
    bones={b['name'] for b in doc['bones']}
    for name,phase,reference,reference_phase in active_seams:
        _anchor_pose_endpoint(result[name],phase,result[reference],reference_phase,bones)
    return {name:result[name] for name in requested}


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
        # Resolve the same rest skeleton used to author the parts. The hand
        # binding's old pivot is a grip point in SVG reference pixels; the
        # wrist is the correct origin for axial compression.
        probe=RigDocument(doc)
        rest,_=probe.solve('rest',0.)
        ref_scale=float(doc['svg_source']['scale'])
        for part in doc['parts']:
            bone=part['bone']
            # Optional wardrobe and fitted-mesh variants share the same
            # hand art alignment; the final name is the base hand shape.
            is_hand=bone.endswith('_grip') and part['name'].rsplit('__',1)[-1] in (
                bone.removesuffix('_grip')+'_hand',
                bone.removesuffix('_grip')+'_hand_open',
                bone.removesuffix('_grip')+'_hand_relaxed',
                bone.removesuffix('_grip')+'_hand_point')
            if is_hand:
                wrist=bone.removesuffix('_grip')+'_arm_hand'
                delta=_mul(_sub(rest[wrist].origin,rest[bone].origin),1./ref_scale)
                part['pivot']=list(_add(part['pivot'],delta))
                part['rest_angle']=rest[wrist].angle
                part['bone']=wrist
            if is_hand or bone.endswith(('_arm_u','_arm_l','_leg_u','_leg_l')):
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
