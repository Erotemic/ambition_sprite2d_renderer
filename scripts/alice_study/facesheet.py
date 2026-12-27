import sys
from alice import picture
from body3 import *
from PIL import Image,ImageDraw,ImageFont
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22); k=4.11; S=3.3
def head(e,v,s=S): return picture(figure(replace(Alice(),face=replace(F.Face(),**F.EXPRESSIONS[e])),v),(dict(front=-60,quarter=-56,side=-60)[v],-106,122,134),s,'#d3d5da')
from dataclasses import replace
if __name__=='__main__':
    r=Image.open('ref_b.png').convert('RGB'); W,H=round(122*S),round(134*S); o=Image.new('RGB',(W*3+20,H*2+10),'white')
    for i,(v,cx) in enumerate((('front',367),('quarter',985-1.5*0),('side',1628-8*k))):
        x=dict(front=-60,quarter=-56,side=-60)[v]; dx=dict(front=0,quarter=1.5,side=0)[v]
        o.paste(r.crop((round(cx+(x-dx)*k),round(431-106*k),round(cx+(x-dx+122)*k),round(431+28*k))).resize((W,H),Image.LANCZOS),(i*(W+10),0)); o.paste(head('calm',v),(i*(W+10),H+10))
    o.save(sys.argv[1])
    n=list(F.EXPRESSIONS); s=2.4; w,h=round(122*s),round(134*s); o=Image.new('RGB',(5*(w+8),4*(h+34)),(48,52,66)); d=ImageDraw.Draw(o)
    for i,e in enumerate(n):
        for q,v in enumerate(('quarter','side')): x,y=i%5*(w+8),(i//5*2+q)*(h+34); o.paste(head(e,v,s),(x,y+30)); d.text((x+4,y+2),e if not q else '',font=font,fill='white')
    o.save(sys.argv[2])
