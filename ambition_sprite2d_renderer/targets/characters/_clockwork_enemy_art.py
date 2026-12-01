"""Metadata for clockwork enemies."""

def actor(target,name,dimension,traits,description,gameplay,mass='Medium'):
    return {
        'actor': {'character_id':target,'display_name':name},
        'body': {'body_plan':'Biped','body_kind':'Standard','mass_class':mass,'locomotion_hint':'Walk','traits':['enemy',dimension,*traits]},
        'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
        'tags':['enemy',dimension,*traits],
        'authoring_description':description,'gameplay_description':gameplay,
        'animation_bindings': {'default':{'animation':'idle','events':[]},'locomotion.walk':{'animation':'walk','events':[]},'combat.hurt':{'animation':'hit','events':[]},'combat.death':{'animation':'death','events':[]}},
    }
