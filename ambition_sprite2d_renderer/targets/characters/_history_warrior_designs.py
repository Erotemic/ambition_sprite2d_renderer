"""Proportions, costume materials and distinct equipment choreography."""
from ._history_humanoid_rig import Design, Material as M, Proportions as P, Stance as S, Gait

CLAY=M('#ad795c','#dbac85','#78523e')
CLAY_ARMOR=M('#93634b','#c49a78','#634638')
SKIN=M('#d5a078','#f0c49a','#a76d50')
SKIN_PALE=M('#e1ac84','#f6cfa6','#b37b5a')
SKIN_TAN=M('#bb8059','#dda77c','#8e543e')
LEATHER=M('#79503a','#a77b52','#4c352d')
DARK_BOOT=M('#51403a','#806759','#362e2d')
RED=M('#a73d37','#d1674f','#712e32')
BLUE=M('#41648a','#7895b0','#2d415f')
BRONZE=M('#bd8b42','#f0cb74','#805128')

# Each figure's body box excludes handheld props, head ornament and effects.
# Proportions use a common design space rather than a common skin of one body.
DESIGNS={
 'terracotta_warrior': Design('terracotta_warrior',P(37,38,29,29,51,18,10,13,40,16,15,8.4,9.1,75,19),
    CLAY,CLAY_ARMOR,CLAY,CLAY,Gait(26,.74,6,'smoothstep_sine'),104,2,
    S((22,-23,-20),(22,6,-15),-90,0,0,6),
    S((25,-4,-30),(22,5,-18),-78,1,1,8),
    S((-2,-8,-93),(0,0,-82),-135,-9,4,13),
    S((42,-8,-21),(36,0,-20),45,14,7,14),
    (900,200,1100),25,'ji','none',(174,99,226,289),two_handed=True,windup_motion=(450,200),strike_arc=(18.,0.,-9.)),
 'vandal': Design('vandal',P(31,31,26,24,42,23,13,18,39,19,18,10.1,10.1,65,18),
    SKIN_PALE,M('#63884c','#92b26d','#415f3b'),M('#ab8055','#d1a474','#76513d'),LEATHER,
    Gait(35,.61,12,'smoothstep_sine'),67,6,
    S((27,-19,-27),(26,25,-18),-72,1,0,6),
    S((26,-20,-46),(27,25,-23),-80,6,2,9),
    S((-19,-25,-52),(27,25,-20),-139,-10,6,12),
    S((46,-22,-24),(20,25,-20),-6,17,6,13),
    (300,100,350),25,'brush','pot',(168,117,232,289),rest_cant=-.22,windup_motion=(120,100)),
 'hoplite': Design('hoplite',P(36,36,29,27,50,18,9,12.5,39,15,15,7.3,8,72,17),
    SKIN,BRONZE,RED,LEATHER,Gait(27,.68,7,'smoothstep_sine'),89,2,
    S((26,-21,-12),(22,23,-28),-90,0,0,5),
    S((8,-23,-39),(30,25,-43),-7,4,4,10),
    S((-22,-23,-40),(30,25,-43),-7,-5,6,12),
    S((48,-23,-40),(37,23,-36),-7,12,5,14),
    (600,150,600),25,'spear','aspis',(173,92,227,289),cape=RED,windup_motion=(250,150)),
 'desert_bandit': Design('desert_bandit',P(35,34,27,26,47,15,9,10.5,36,15,15,6.7,8.4,68,17),
    SKIN_TAN,M('#be8a4d','#e4ba77','#895b39'),M('#d5bc8b','#eedbb3','#a48b65'),DARK_BOOT,
    Gait(45,.52,16,'smoothstep_sine'),54,13,
    S((28,-17,-21),(11,20,-18),-72,4,0,6),
    S((31,-18,-42),(15,19,-35),-50,10,5,10),
    S((-24,-18,-24),(28,22,-32),-163,-11,12,14),
    S((47,-19,-30),(-7,22,-32),5,20,6,15),
    (300,120,350),22,'sword','none',(179,126,221,289),windup_motion=(120,110)),
 'viking_raider': Design('viking_raider',P(34,33,29,28,48,23,12,18,40,18,17,10.1,10.2,70,19),
    SKIN_PALE,BLUE,M('#90694c','#b98b63','#654a37'),DARK_BOOT,
    Gait(36,.64,11,'smoothstep_sine'),77,5,
    S((9,-21,-30),(20,25,-19),-128,0,0,7),
    S((32,-20,-38),(33,25,-32),-46,5,3,11),
    S((-13,-21,-69),(34,25,-37),-145,-9,6,12),
    S((45,-22,-26),(24,26,-30),26,16,7,15),
    (450,150,500),25,'axe','round_shield',(169,114,231,289),cape=RED,rest_cant=-.40,windup_motion=(200,150)),
}
