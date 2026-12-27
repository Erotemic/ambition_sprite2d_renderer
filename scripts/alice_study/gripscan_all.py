from allmoves import *
MOVES=ALL
at=M.at
for n in MOVES:
    worst=(0,0); feet=0; tail=999; apart=999
    for i in range(121):
        q,v=at(n,i/120); P=Placed(Alice(),v,q); a=P.arms[1]; d=0 if q.far_grip is None else math.dist(P.far_grip_at,far_along(a['wrist'],way(a['elbow'],a['wrist']),17)); worst=max(worst,(round(d,1),round(i/120,2)))
        tail=min(tail,P.pole_at[2]); apart=min(apart,999 if q.far_grip is None else math.dist(P.pole_at[0],P.far_grip_at))
        for J,R,g in zip(P.legs,P.rest_legs,q.stance or ()):
            if g[2]==0: A=R['ankle']; feet=max(feet,abs(max(turn((J['ankle'][0]+R[k][0]-A[0],J['ankle'][1]+P.s.floor-A[1]),J['ankle'],math.radians(J['pitch']))[1] for k in('heel','toe'))-P.s.floor))
    print(n,'worst hand gap',worst,'worst sole gap',round(feet,1),'least pole behind her hand',f'{tail/POLE:.0%}','hands closest',round(apart))
