import sys
from alice import picture
from body3 import *
from PIL import Image
a=Alice(); ims=[picture(figure(a,v),(x,-104,120,210),6.6,'#d9dbe2') for v,x in(('front',-60),('quarter',-55),('side',-55),('back',-60))]
o=Image.new('RGB',(sum(i.width for i in ims)+20,ims[0].height),'white'); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width+10
o.save(sys.argv[1])
