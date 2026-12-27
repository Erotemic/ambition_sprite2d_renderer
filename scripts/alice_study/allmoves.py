"""All her fighting moves. Each: (time, pose), then her face. ``HIT`` is the part of the move in which the game's hit is active
(``_alice_v2_contacts.py``): the tip lands in it."""
from moves import *
import moves as M
def retime(name, *times):
    """The same key poses at other times."""
    k,f=M.MOVES[name]; assert len(k)==len(times),(name,len(k)); return [(t,p) for t,(_,p) in zip(times,k)],f
def air(rear, angle, behind, grip, near=(62,118,20), far=(104,150,40), lean=4, head=0, hips=(0,-30), tails=0, shrug=0, elbow=1):
    """Off the floor. A leg is (thigh, shin, foot): 90 hangs down, 0 is forward."""
    return replace(staff(rear,angle,behind,grip,hips=hips,lean=lean,head=head,tails=tails,shrug=shrug,elbow=elbow),stance=None,grounded=False,legs=(near,far))
HANG=air((-26,-46),-14,124,108)
G=GUARD; B0,F0=(-96,0,0),(86,0,0)
RAISE=staff((-70,-238),-26,124,90,hips=(-26,32),lean=-4,head=3,shrug=30,elbow=-1)      # both hands over her head
COIL=staff((-74,-240),-30,124,88,hips=(-34,42),lean=-7,head=4,shrug=30,elbow=-1)
UPLOAD=staff((-10,-58),34,124,86,hips=(-24,96),lean=18,head=-10)
SWEEPLOAD=staff((-50,-84),-34,124,100,hips=(-30,70),lean=-4)
def stepping(i):
    """Guard, on the move: the feet go one after the other and never cross."""
    a=i*2*math.pi; lift=lambda s: max(0,s)*12; c_=math.cos(a); s_=math.sin(a); return replace(G,root=(-3+3*s_,46-4*abs(s_)),stance=((-92+16*c_,0,lift(-s_)),(90-16*c_,0,lift(s_))))
ALL=dict(
    fight_idle=(M.MOVES['guard'][0],'determined'),
    fight_walk=([(i/8,stepping(i/8)) for i in range(9)],'determined'),
    block=([(0,staff((40,-44),-80,124,86,hips=(-8,52),lean=2)),(.5,staff((39,-43),-80,124,86,hips=(-9,55),lean=3)),(1,staff((40,-44),-80,124,86,hips=(-8,52),lean=2))],'determined'),
    jab=retime('jab',0,.15,.29,.46,1),
    attack_side=retime('step_thrust',0,.12,.2,.26,.32,.5,.72,1),
    attack_up=retime('rising_sweep',0,.24,.38,.5,.66,1),
    attack_down=retime('low_thrust',0,.24,.38,.54,.78,1),
    smash_forward=retime('overhead_smash',0,.07,.14,.22,.31,.36,.42,.62,.82,1),
    # up from the floor with both arms, to a push over her head
    smash_up=([(0,G),(.18,UPLOAD),(.3,UPLOAD),(.4,staff((-34,-140),-36,124,90,hips=(0,34),lean=0,head=-8,elbow=-.6,shrug=10)),(.48,replace(RAISE,rear_hand=(-68,-250),pole=(-32,124),root=(0,8),stance=((-84,18,0),(74,8,0)),head=-8,lean=-2)),(.62,replace(RAISE,rear_hand=(-69,-248),pole=(-30,124),root=(-2,12),head=-8,lean=-3)),(1,G)],'angry'),
    # a low sweep in front, then the butt end behind her
    smash_down=([(0,G),(.2,SWEEPLOAD),(.3,SWEEPLOAD),(.38,staff((20,-50),19,124,84,hips=(14,102),front=(120,0,0),lean=24,head=-10,tails=14)),(.48,staff((18,-50),20,124,84,hips=(12,104),front=(120,0,0),lean=24,head=-10,tails=8)),
        (.58,staff((-66,-58),-20,206,92,hips=(-40,96),front=(104,0,0),lean=-6,head=2,tails=-14)),(.68,staff((-64,-58),-19,204,92,hips=(-38,94),front=(104,0,0),lean=-5,tails=-6)),(1,G)],'angry'),
    dash_attack=([(0,staff((-40,-54),-8,124,112,hips=(-6,40),lean=14)),(.16,staff((-44,-60),-6,124,112,hips=(10,46),front=(120,-10,22),lean=16,tails=18)),
        (.28,side(staff((96,-96),0,124,76,hips=(78,72),back=(-104,14,0),front=(176,0,0),lean=24,head=-10,tails=26))),(.52,side(staff((98,-94),1,124,76,hips=(84,78),back=(-104,14,0),front=(176,0,0),lean=24,head=-10,tails=18))),(.76,staff((-8,-56),-6,124,104,hips=(24,54),front=(116,0,0),lean=12)),(1,G)],'determined'),
    # ---- in the air
    # a one-handed twirl of the staff, out in front of her
    air_neutral=([(0,HANG)]+[(.08+.84*i/8,replace(air((66,-88),-14-360*i/8,220,66,near=(50,128,30),far=(78,150,40),lean=6),far_grip=None,arms=(None,(128,158)),hands=('grasp','loose'))) for i in range(9)]+[(1,replace(HANG,pole=(-374,124)))],'determined'),
    air_forward=([(0,HANG),(.13,air((-58,-226),-44,124,88,near=(40,120,10),far=(98,140,30),lean=-10,shrug=26,elbow=-1)),(.24,air((26,-92),2,124,84,near=(120,150,60),far=(44,100,0),lean=18,head=-8,tails=18)),(.5,air((22,-74),26,124,84,near=(124,160,70),far=(52,110,10),lean=24,head=-10,tails=10)),(.76,air((-10,-60),2,124,98,lean=12)),(1,HANG)],'angry'),
    # the butt end drives out behind her
    air_back=([(0,HANG),(.16,air((8,-92),-22,124,84,near=(44,110,10),lean=10)),(.27,air((-92,-96),-8,250,96,near=(38,70,0),far=(54,120,20),lean=-12,head=6,tails=-16)),(.5,air((-90,-94),-7,248,96,near=(42,76,0),far=(58,124,20),lean=-12,head=6,tails=-8)),(.76,air((-44,-60),-12,160,104)),(1,HANG)],'angry'),
    air_up=([(0,HANG),(.1,air((-10,-64),16,124,88,near=(40,130,20),far=(66,150,40),lean=12)),(.23,air((-68,-232),-36,124,86,near=(78,110,30),far=(108,130,50),lean=-6,head=-10,shrug=28,elbow=-1)),(.47,air((-70,-230),-58,124,78,near=(84,112,30),far=(112,134,50),lean=-10,head=-10,shrug=28,elbow=-1)),(.72,air((-40,-130),-36,124,92,elbow=-.4)),(1,HANG)],'angry'),
    air_down=([(0,HANG),(.12,air((-14,-150),20,124,78,near=(30,120,10),far=(46,130,20),lean=-4,shrug=8)),(.27,air((26,-104),66,124,70,near=(24,112,0),far=(120,168,60),lean=14,head=8,tails=16)),(.46,air((28,-98),68,124,70,near=(28,118,0),far=(124,170,60),lean=16,head=8,tails=22)),(.7,air((6,-56),30,124,88)),(1,HANG)],'angry'),
    # ---- specials
    one_time_pad=([(0,G),(.1,staff((-22,-110),-40,124,96,hips=(-10,40),lean=0)),(.2,COIL),(.24,replace(COIL,root=(-36,48))),(.29,staff((34,-78),9,124,84,hips=(70,84),back=(-96,10,0),front=(172,0,0),lean=26,head=-8,tails=28)),(.46,staff((30,-58),22,124,84,hips=(68,96),back=(-96,10,0),front=(172,0,0),lean=30,head=-12,tails=12)),(.7,staff((6,-54),6,124,96,hips=(34,62),front=(128,0,0),lean=14)),(1,G)],'angry'),
    key_exchange=([(0,G),(.1,staff((-54,-54),-6,124,116,hips=(-34,62),lean=-6)),(.2,side(staff((104,-97),-1,124,74,hips=(104,82),back=(-90,16,0),front=(200,0,0),lean=24,head=-10,tails=30))),(.5,side(staff((106,-96),0,124,74,hips=(106,84),back=(-90,16,0),front=(200,0,0),lean=24,head=-10,tails=26))),(.74,staff((-6,-56),-8,124,104,hips=(30,52),front=(124,0,0),lean=8)),(1,G)],'determined'),
    elliptic_curve=([(0,G),(.08,UPLOAD),(.14,UPLOAD),(.2,replace(UPLOAD,root=(-10,40),lean=6)),(.24,air((-24,-130),-40,124,88,elbow=-.4,near=(70,130,20),far=(110,150,50),lean=2,hips=(0,-20))),(.44,air((-70,-240),-50,124,84,near=(82,104,40),far=(100,122,60),lean=-6,head=-10,shrug=30,elbow=-1,tails=-14)),(1,air((-70,-238),-52,124,82,near=(84,106,40),far=(100,122,60),lean=-6,head=-10,shrug=30,elbow=-1,tails=-10))],'determined'),
    # a pin in front, a pin behind, then the launcher
    hash_collision=([(0,G),(.15,staff((-10,-128),-20,124,92,hips=(-8,42),lean=0)),(.23,staff((24,-58),24,124,82,hips=(18,86),front=(110,0,0),lean=20,head=-8)),(.275,staff((22,-58),24,124,82,hips=(16,86),front=(110,0,0),lean=20,head=-8)),
        (.33,staff((-60,-68),-26,220,92,hips=(-30,84),front=(96,0,0),lean=-4)),(.365,staff((-60,-68),-26,220,92,hips=(-30,86),front=(96,0,0),lean=-4)),(.42,staff((4,-88),-20,124,88,hips=(0,50),lean=0)),(.5,staff((14,-146),-72,124,74,hips=(20,20),back=(-96,14,0),lean=-8,head=-6,tails=-12)),(.64,staff((12,-150),-84,124,72,hips=(18,22),back=(-96,14,0),lean=-9,head=-7)),(1,G)],'angry'),
    collision_dive=([(0,HANG),(.18,air((-20,-160),10,124,80,near=(36,126,10),far=(60,140,30),lean=-6,shrug=10)),(.33,air((44,-60),52,124,76,near=(118,140,60),far=(136,150,70),lean=34,head=-14,tails=26)),(1,air((46,-58),52,124,76,near=(120,140,60),far=(138,150,70),lean=36,head=-14,tails=30))],'angry'),
    taunt=([(0,G),(.25,staff((-14,-110),-58,124,88,hips=(-6,26),lean=0)),(.45,staff((48,-46),-86,190,72,hips=(-4,6),back=(-40,0,0),front=(46,0,0),lean=-2,head=2)),(.8,staff((48,-46),-86,190,72,hips=(-4,8),back=(-40,0,0),front=(46,0,0),lean=-2,head=4)),(1,G)],'amused'),
)
for n,p in (('smash_charge',COIL),('smash_charge_forward',COIL),('smash_charge_up',UPLOAD),('smash_charge_down',SWEEPLOAD)): ALL[n]=([(0,replace(p,root=(p.root[0],p.root[1]-5))),(.5,p),(1,replace(p,root=(p.root[0],p.root[1]+3)))],'determined')
HIT=dict(jab=(2/7,3/7),attack_side=(.25,.5),attack_up=(7/18,10/18),attack_down=(3/8,.5),smash_forward=(.4,.5),smash_up=(.4,.6),smash_down=(4/11,7/11),dash_attack=(.3,.5),air_forward=(.23,.5),air_back=(.25,.5),air_up=(.07/.32,.15/.32),air_down=(.11/.4,.18/.4),one_time_pad=(3/11,5/11),key_exchange=(.2,.5),elliptic_curve=(2/9,4/9),hash_collision=(.266/.656,.356/.656),collision_dive=(1/3,1))
M.MOVES=ALL
