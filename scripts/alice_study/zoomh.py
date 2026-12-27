
import sys
from alice import picture
from body3 import *
from PIL import Image
a=Alice(); ims=[picture(figure(a,v),(x,120,w,110),5.2,'#d9dbe2') for v,x,w in(('front',-100,200),('quarter',-80,175),('side',-50,100),('back',-100,200))]
o=Image.new('RGB',(sum(i.width for i in ims)+30,ims[0].height),'white'); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width+10
o.save(sys.argv[1])
