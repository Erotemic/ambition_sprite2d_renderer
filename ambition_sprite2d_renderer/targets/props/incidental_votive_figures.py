"""Small stone grave offerings using the Barrows' masonry painter and palette."""
from functools import partial
from math import pi, sin, cos

from ._town_kit import Canvas, scale
from .fantasy_country_props import stone_face, polygon, line, oval, crack, lichen
from .barrow_masonry import STONE, DARK_STONE, LIME, INLAY
from ._incidental_prop_art import PropArt, targets


class Carver:
    """Bevelled stone relief built from carved forms, not an articulated actor."""
    def __init__(self,name,size):
        self.c=Canvas(name,*size,ppu=1);self.size=size
        self.tag=name;self.i=0
    def face(self,pts,color=STONE,bevel=1.25):
        self.i+=1
        return stone_face(self.c,pts,color,(self.tag,self.i),bevel=bevel)
    def groove(self,pts,width=1.0,color=DARK_STONE):
        line(self.c,pts,width,color)
        line(self.c,[(x+.5,y+.6) for x,y in pts],.60,scale(LIME,1.04))
    def plinth(self,x,y,r,h):
        self.face([(x-r,y-h+3),(x-r+4,y-h),(x+r-3,y-h),(x+r,y-h+3),
                   (x+r-1,y),(x-r+1,y)],STONE,1.8)
        for u in (-.63,0,.63):
            px=x+u*r;cy=y-h*.45
            self.groove([(px,cy-3),(px+4,cy),(px,cy+3),(px-4,cy),(px,cy-3)],.9)
    def finish(self):return (self.c.image(),)


def hound():
    p=Carver('votive hound',(76,85));c=p.c
    p.plinth(38,81,28,12)
    # A seated hound in side relief; the ears, alert snout, chest and
    # folded haunch are chiseled from the same block.
    m=p.face([(16,66),(14,56),(18,46),(28,38),(37,39),(40,31),(38,14),
              (44,8),(48,19),(54,12),(58,25),(69,30),(65,36),(53,37),
              (50,45),(48,62),(53,68),(17,69)],LIME,1.7)
    p.face([(26,42),(35,40),(42,47),(41,59),(35,64),(25,65),(19,57),(20,50)],STONE,1.2)
    p.face([(41,40),(48,39),(47,63),(49,66),(40,66)],scale(LIME,.94),.85)
    p.face([(41,16),(46,22),(49,29),(44,32),(39,29)],scale(LIME,.79),.8)
    p.groove([(49,27),(54,26),(57,28)],1.3)
    oval(c,66,31,1.4,1.0,DARK_STONE)
    p.groove([(54,34),(64,34)],.75)
    p.groove([(37,36),(41,43),(50,43)],1.4)
    # An incised spiral on the folded haunch, like Barrow lozenges.
    pts=[(30+(9-i*.27)*cos(i*pi/10),53+(7-i*.21)*sin(i*pi/10)) for i in range(27)]
    p.groove(pts,1.1)
    p.groove([(20,47),(17,54),(20,60)],.85)
    crack(c,[(25,42),(27,47),(24,50)],m,width=.75)
    lichen(c,23,64,3,m,'hound')
    return p.finish()


def mourner():
    p=Carver('votive mourner',(67,108));c=p.c
    p.plinth(33.5,104,26,9)
    m=p.face([(9,94),(13,73),(16,47),(18,27),(23,13),(30,7),(38,7),(47,14),(51,27),
              (51,47),(54,69),(58,94),(48,97),(17,97)],STONE,1.6)
    p.face([(20,35),(19,23),(24,13),(32,9),(40,12),(47,20),(48,34),
            (42,43),(24,43)],LIME,1.15)
    p.face([(25,22),(31,17),(39,18),(43,25),(42,32),(36,38),(31,38),(25,32)],scale(LIME,1.09),1.0)
    p.groove([(26,26),(31,27)],.85);p.groove([(36,27),(41,26)],.85)
    p.groove([(34,25),(33,30),(35,30)],.75);p.groove([(31,34),(37,34)],.75)
    p.face([(20,43),(28,40),(33,45),(28,60),(20,65),(15,63)],scale(LIME,.94))
    p.face([(46,43),(39,40),(34,45),(39,60),(47,65),(52,63)],scale(LIME,.82))
    p.face([(29,47),(39,47),(38,51),(42,55),(40,62),(35,65),(29,62),(26,55),(30,51)],LIME,.9)
    p.groove([(30,51),(39,51)],.85);p.groove([(28,59),(40,59)],.65)
    p.face([(20,61),(27,57),(34,58),(33,62),(27,66),(21,67)],scale(LIME,1.05),.7)
    p.face([(46,61),(39,57),(34,58),(35,63),(41,66),(48,67)],LIME,.7)
    for pts in ([(24,68),(21,81),(17,91)],[(30,69),(29,90)],[(38,69),(39,90)],[(43,68),(49,91)]):p.groove(pts,1.2)
    for x in (24,34,44):p.groove([(x,88),(x+3,91),(x,94),(x-3,91),(x,88)],.75)
    crack(c,[(17,73),(22,78),(20,83),(24,87)],m,width=.85)
    return p.finish()


def guardian():
    p=Carver('votive guardian',(88,89));c=p.c
    p.plinth(44,85,35,11)
    m=p.face([(13,73),(12,58),(16,42),(12,31),(17,21),(23,19),(24,12),(34,12),(34,7),
             (54,7),(54,12),(64,12),(66,20),(73,21),(77,32),(73,42),(77,59),(74,73)],STONE,1.8)
    p.face([(22,25),(25,17),(39,15),(44,21),(49,15),(64,17),(67,25),(66,43),
            (57,48),(31,48),(23,42)],LIME,1.4)
    for side in (-1,1):
        xx=44+side*11
        p.face([(xx-8,29),(xx-6,24),(xx+4,24),(xx+8,29),(xx+5,34),(xx-5,34)],scale(LIME,1.10),1.)
        p.groove([(xx-4,30),(xx,31),(xx+4,30)],1.4)
        x=44+side*23
        p.face([(x-8,49),(x+6,47),(x+9,57),(x+9,69),(x-8,71),(x-12,66)],scale(STONE,1.14),1.25)
        for j in (-4,0,4):p.groove([(x+j,60),(x+j,65)],.75)
    p.face([(41,30),(47,30),(50,36),(44,39),(38,36)],scale(LIME,1.10),.8)
    p.face([(31,40),(57,40),(56,45),(32,45)],DARK_STONE,.5)
    for x in (34,40,48,54):p.face([(x-1.5,40),(x+1.5,40),(x+1,43),(x-1,43)],LIME,.45)
    p.face([(29,49),(59,49),(61,69),(55,74),(33,74),(27,69)],STONE,1.4)
    p.groove([(32,51),(44,60),(56,51)],1.2)
    p.face([(44,58),(49,63),(44,68),(39,63)],LIME,.8)
    p.groove([(41,63),(44,60),(47,63)],.75)
    crack(c,[(63,17),(60,22),(63,25)],m,width=.85)
    lichen(c,16,57,3.5,m,'guardian')
    return p.finish()


def carved_head():
    p=Carver('votive head',(73,68));c=p.c
    m=p.face([(9,59),(7,41),(11,24),(20,13),(29,7),(44,6),(57,13),(63,24),(65,39),
              (62,53),(56,62),(46,64),(19,64)],STONE,2.)
    p.face([(17,29),(21,17),(31,13),(45,13),(55,20),(57,40),(50,55),(37,61),(24,55),(17,40)],LIME,1.3)
    for x in (24,48):p.groove([(x-6,30),(x,28),(x+6,30)],1.5)
    p.face([(34,28),(40,28),(42,40),(37,44),(31,40)],scale(LIME,1.12),1.)
    p.groove([(28,49),(36,47),(44,49)],1.4)
    for x in (15,58):
        oval(c,x,43,5.5,7.5,DARK_STONE);oval(c,x,42,4.0,6.0,LIME);oval(c,x,42,1.8,3.0,STONE)
    for x in (23,31,39,47):p.groove([(x,13),(x+1,18)],.8)
    crack(c,[(40,7),(35,16),(40,25),(34,32),(30,40),(31,47),(24,55),(22,63)],m,width=1.15)
    lichen(c,13,56,3,m,'head')
    return p.finish()


def stele():
    p=Carver('votive stele',(76,96));c=p.c
    m=p.face([(8,90),(10,64),(15,45),(12,32),(24,13),(37,7),(51,14),(59,12),
              (65,24),(63,43),(69,60),(65,91),(52,92),(17,92)],STONE,2.4)
    p.face([(20,29),(29,15),(39,13),(53,20),(57,40),(60,65),(57,85),(19,85),(20,62)],scale(STONE,1.11),1.0)
    # Incised lozenges and a stylized figure with raised arms, not a real
    # culture-specific script or a gameplay marker.
    p.groove([(38,24),(47,33),(38,42),(29,33),(38,24)],1.5)
    for a in range(0,8):
        q=a*pi/4
        p.groove([(38+12*cos(q),33+12*sin(q)),(38+15*cos(q),33+15*sin(q))],.85)
    oval(c,38,52,3,3,DARK_STONE);oval(c,38,52,2,2,LIME)
    p.groove([(38,56),(38,71),(30,79)],1.6);p.groove([(38,71),(47,79)],1.6)
    p.groove([(27,52),(29,60),(38,63),(47,60),(50,51)],1.6)
    for x in (22,54):p.groove([(x-4,78),(x,74),(x+4,78)],.85)
    crack(c,[(19,30),(24,38),(21,47),(26,50)],m,width=.85)
    lichen(c,14,78,4,m,'stele')
    return p.finish()


ART={
 'incidental_votive_hound': PropArt((76,85),hound,'stone'),
 'incidental_votive_mourner': PropArt((67,108),mourner,'stone'),
 'incidental_votive_guardian': PropArt((88,89),guardian,'stone'),
 'incidental_votive_head': PropArt((73,68),carved_head,'stone'),
 'incidental_votive_stele': PropArt((76,96),stele,'stone'),
}
TARGETS=targets(ART)
