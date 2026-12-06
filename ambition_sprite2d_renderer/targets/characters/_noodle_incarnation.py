"""Publish one multiview part atlas for each new Noodle incarnation."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_hierarchy import rig_track_parents
from ...authoring.rigdoc import RigDocument
from ...authoring.sheet_build import build_sheet, write_canonical

AXIAL = {'idle_front':'front', 'idle_side':'side',
         'idle_back_three_quarter':'back_three_quarter', 'idle_back':'back'}


class Incarnation:
    def __init__(self, name, *, display_name, description, primary, locomotion,
                 body_bbox, feet, portrait, tags):
        self.name=name
        self.rig_dir=Path(__file__).with_name('rigged')/name
        self.art_dir=Path(__file__).resolve().parents[2]/'data/characters'/name
        self.doc=lru_cache(maxsize=8)(self._load)
        d=self.doc('three_quarter'); self.frame_size=(d.frame['width'],d.frame['height'])
        base=d.rows()+[(n,*self.doc(v).rows()[0][1:]) for n,v in AXIAL.items()]
        self.mirror_of={n+'~mirrored':n for n,_,_ in base}
        self.rows=base+[(n+'~mirrored',count,ms) for n,count,ms in base]
        self.body_bbox=body_bbox;self.feet=feet
        w,h=self.frame_size
        self.metadata={
            'actor':{'character_id':'npc_'+name,'display_name':display_name},
            'visual':{'default_pose':'idle','canonical_source':f'ambition_sprite2d_renderer/data/characters/{name}/three_quarter.svg',
                      'portrait':{'face_guide':{'center':{'x':portrait[0],'y':portrait[1]},'size':{'width':portrait[2],'height':portrait[3]},'source_size':{'width':w,'height':h}}}},
            'tags':['boss','noodle','deity','multipart','svg_rigged',*tags],
            'authoring_description':description,
            'animation_bindings':{k:{'animation':v,'events':[]} for k,v in {
                'default':'idle','locomotion.walk':locomotion,'locomotion.run':locomotion,
                'action.melee.primary':primary,'damage.hit':'hurt','lifecycle.death':'death'}.items()},
        }

    def _load(self,view):
        return RigDocument.load(self.rig_dir/f'{view}.rig.json')

    def source(self,row):
        base=row.removesuffix('~mirrored'); view=AXIAL.get(base,'three_quarter')
        if base!=row and view not in ('front','back'):view='left_'+view
        return self.doc(view),'idle' if base in AXIAL else base

    def render_frame(self,row,index,count):
        d,clip=self.source(row);return d.render_frame(clip,index,count)

    def body_metrics(self,w,h):
        x,y,bw,bh=self.body_bbox;fx,fy=self.feet
        return {'body_pixel_bbox':{'x':x,'y':y,'w':bw,'h':bh},
                'feet_pixel':{'x':float(fx),'y':float(fy)},
                'feet_anchor_norm':{'x':round(fx/w-.5,6),'y':round(.5-fy/h,6)}}

    def render_canonical(self,out_dir,**opts):
        return write_canonical(self.name,self.rows,self.render_frame,Path(out_dir),frame_size=self.frame_size)

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        docs=[self.doc(p.stem.removesuffix('.rig')).data for p in sorted(self.rig_dir.glob('*.rig.json'))]
        parents=rig_track_parents(docs)
        tracks=sorted({p['name'] for d in docs for p in d['parts']})
        tween=[n for n,_,_ in self.rows if n.removesuffix('~mirrored') in {'idle','walk','glide',*AXIAL}]
        looping={n:self.source(n)[0].clips[self.source(n)[1]]['loop'] for n,_,_ in self.rows}
        transforms={}
        mirror={n:base for n,base in self.mirror_of.items() if n in looping and base in looping}
        outputs=build_sheet(target=self.name,rows=self.rows,render_fn=self.render_frame,out_dir=out_dir,
                frame_size=self.frame_size,auto_crop=False,trim=False,parts=True,
                frame_transform_out=transforms,actor_metadata=self.metadata,
                body_metrics_fn=self.body_metrics,mirror_of=mirror,tween_rows=tween,
                pose_tracks=tracks,track_parents=parents,row_looping=looping)
        products=publish_rig_flipbook(self.name,self.rows,self.render_frame,outputs,transforms,out_dir,
                tween_rows=tween,track_parents=parents,require_parts=True)
        return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','canonical','canonical_transparent','preview') if outputs.get(k)]+list(products.values())

    def target(self):
        return {self.name:{'render':self.render,'render_canonical':self.render_canonical,
                'actor_metadata':self.metadata,'data':[*sorted(self.rig_dir.glob('*.rig.json')),*sorted(self.art_dir.glob('*.svg'))]}}
