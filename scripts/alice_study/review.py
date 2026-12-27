import sys
from PIL import ImageDraw,ImageFont
from poses import *
f=lambda n,b=True: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
a=A.Alice(); mood=lambda n,a=a: replace(a,face=replace(a.face,**A.FACES[n])); base=mood('amused')
top=[('Standing',base,'stand',0,{}),('Walk',base,'walk',.25,dict(letter=False)),('Attack',mood('determined'),'attack_side',.5,dict(letter=False,box=(113,165,140,128)))]
def part(n,**k): return replace(base,**{n:replace(getattr(base,n),**k)})
head=dict(box=(136,179,46,46),scale=6.6); body=dict(box=(117,176,86,113),scale=3.55)
knobs=[('as she is',base,head),('eye_open 9 to 13',part('face',eye_open=13),head),('smile to -2',part('face',smile=-2,smirk=0),head),('hair length -1 to 22',part('hair',length=22),head),
       ('as she is',base,body),('waist, hip, thigh +25%',part('body',waist=6.3,hip=8.8,thigh=5.7,knee=4.1),body),('coat length 25 to 36',part('coat',length=36),body),('coat flare 7 to 13',part('coat',flare=13),body)]
W=1830; o=Image.new('RGB',(W,46+640+40+304+40+402+190),(48,52,66)); d=ImageDraw.Draw(o); x=10
for t,q,c,s,k in top: im=shot(q,c,s,**k); o.paste(im,(x,46)); d.text((x+4,8),t,font=f(26),fill='white'); x+=im.width+5
for r,y in((0,726),(4,1070)):
    x=10
    for t,q,k in knobs[r:r+4]:
        im=shot(q,'stand',**k); o.paste(im,(x+75,y)); d.text((x+75,y-28),t,font=f(20),fill='white'); x+=455
y=1482; now=Image.open('now_big.png').convert('RGB').crop((10,10,420,890)); x=20
d.text((20,y+4),'Match size: now',font=f(20),fill='white'); im=now.resize((round(now.width*120/now.height),120),Image.LANCZOS); o.paste(im,(230,y+20))
d.text((420,y+4),'new',font=f(20),fill='white')
for i,(t,q,c,s,k) in enumerate(top): im=shot(q,c,s,**k); im=im.resize((round(im.width*140/im.height),140),Image.LANCZOS); o.paste(im,(480+i*170,y+20))
o.save(sys.argv[1])
