import sys
from fightsheet import *
L=[('fight_walk','jab','attack_side','attack_up'),('attack_down','smash_forward','smash_up','smash_down'),('dash_attack','air_neutral','air_forward','air_back'),('air_up','air_down','one_time_pad','key_exchange'),('elliptic_curve','hash_collision','collision_dive','taunt')]
if __name__=='__main__':
    F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',13); N=16; n=[x for r in L for x in r]
    with Pool(6) as p: r=p.map(cell,[(m,i/(N-1)) for m in n for i in range(N)],chunksize=8)
    w,h=r[0].size; out=[]
    for i in range(N):
        o=Image.new('RGB',(w*4,h*5)); d=ImageDraw.Draw(o)
        for k,m in enumerate(n): o.paste(r[k*N+i],(k%4*w,k//4*h)); d.text((k%4*w+5,k//4*h+4),m,font=F,fill='white')
        out.append(o)
    out[0].save(sys.argv[1],save_all=True,append_images=out[1:],duration=65,loop=0); print(out[0].size)
