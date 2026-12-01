"""Metadata and sheet rules for Magical characters."""

def metadata(target,name,kind,plan,mass,locomotion,traits,description,enemy=False):
    tags=['magical',*traits]+(['enemy'] if enemy else ['fighter'])
    return {'actor':{'character_id':target,'display_name':name},'body':{'body_plan':plan,'body_kind':kind,'mass_class':mass,'traits':traits,'locomotion_hint':locomotion},'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},'tags':tags,'authoring_description':description,'animation_bindings':{'default':{'animation':'idle','events':[]},'locomotion.walk':{'animation':'walk','events':[]},'combat.hurt':{'animation':'hit','events':[]},'combat.death':{'animation':'death','events':[]}}}


def publish(target,rows,render,frame_size,actor,box,out_dir,grounded=False):
    from pathlib import Path
    from ...authoring.sheet_build import build_sheet
    from ...core.measure import body_metrics_for_box
    outputs=build_sheet(target=target,rows=rows,render_fn=render,out_dir=Path(out_dir),frame_size=frame_size,auto_crop=False,trim=True,actor_metadata=actor,body_metrics_fn=lambda w,h:body_metrics_for_box(box,w,h),animation_key_map={name:name for name,_,_ in rows},sits_on_ground=grounded)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')]
