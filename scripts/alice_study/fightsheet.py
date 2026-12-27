import sys
from allmoves import *
from PIL import ImageDraw, ImageFont
def cell(a):
    n,t=a; q,v=M.at(n,t); P=Placed(Alice(),v,q); return picture(f'<g transform="translate({Q0-P.crotch[0]} 0)">{figure(mood(ALL[n][1]),v,q)}</g>',(-330,-330,900,790),.31)
if __name__=='__main__':
    names=list(ALL); T=lambda n:(lambda h:(h[0]*.6,h[0],(h[0]+h[1])/2,h[1],min(1,h[1]+(1-h[1])*.45)))(HIT.get(n,(.25,.75)))
    with Pool(6) as p: r=p.map(cell,[(n,t) for n in names for t in T(n)],chunksize=6)
    w,h=r[0].size; per=16; f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',14)
    for s in range(0,len(names),per):
        k=names[s:s+per]; o=Image.new('RGB',(2*(5*w//1+8),(len(k)+1)//2*(h+18)),(30,32,40)); d=ImageDraw.Draw(o)
        for i,n in enumerate(k):
            x,y=i%2*(5*w+8),i//2*(h+18); d.text((x+4,y+1),n,font=f,fill='white'); [o.paste(r[(s+i)*5+j],(x+j*w,y+18)) for j in range(5)]
        o.save(f'{sys.argv[1]}{s//per}.png'); print(o.size)
