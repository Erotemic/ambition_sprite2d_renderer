"""Where the background shows through Bob: each area that is closed in by him.  holes.py [out.png]"""
import io, sys, numpy as np, resvg_py
from PIL import Image, ImageDraw
from bob import *
def shot(n, s=2):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-200 -230 400 920" width="{400*s}" height="{920*s}"><g stroke-linejoin="round" stroke-linecap="round">{figure(n)}</g></svg>'
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg,width=400*s)))).convert('RGBA')
def holes(n, s=2):
    a=np.asarray(shot(n,s))[...,3]<128; m=Image.fromarray((a*255).astype('uint8')); ImageDraw.floodfill(m,(0,0),0); out=[]
    while m.getbbox():
        x=np.asarray(m); y0,x0=np.argwhere(x>0)[0]; c_=m.copy(); ImageDraw.floodfill(c_,(int(x0),int(y0)),0); d=np.asarray(m).astype(int)-np.asarray(c_); q=np.argwhere(d>0); out.append((len(q)//s**2,tuple((q[:,::-1].mean(0)/s-[200,230]).round().astype(int).tolist()))); m=c_
    return sorted(out,reverse=True)
if __name__=='__main__':
    for n in VIEWS: print(n,[h for h in holes(n) if h[0]>=3])
    print('size', {n:(len(figure(n))//1024, figure(n).count('<path')+figure(n).count('<ellipse')) for n in VIEWS},'KB, shapes')
    if len(sys.argv)>1:
        o=Image.new('RGB',(1600*2//2,900),(255,0,255)); 
        for k,n in enumerate(('quarter','side')): im=shot(n,2); b=Image.new('RGBA',im.size,(255,0,255,255)); b.alpha_composite(im); o.paste(b.convert('RGB').crop((0,0 if n=='side' else 780,800,900 if n=='side' else 1680)),(k*800,0))
        o.save(sys.argv[1])
