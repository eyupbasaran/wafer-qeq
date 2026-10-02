"""Frozen fixture definitions in nm, e, and kJ/mol."""
import math
BOX=[4.0,4.0,6.0]
ALPHA=3.0
CUT=1.5
MESH=[96,96,144]
E_CHARGE=1.602176634e-19
AVOGADRO=6.02214076e23
VOLT=E_CHARGE*AVOGADRO/1000
EPSILON0=1e-6*8.8541878128e-12/(E_CHARGE*E_CHARGE*AVOGADRO)
COULOMB=1/(4*math.pi*EPSILON0)
KBOND=450*4.184*100
R0=.09572
KANGLE=55*4.184
THETA0=104.52*math.pi/180
PAIRS=[(32,33),(32,34),(33,34)]
def fixture(charged=False,polarity=1,gauge=0):
    positions=[[x,y,z] for z in [1.0,5.0] for x in [.5,1.5,2.5,3.5] for y in [.5,1.5,2.5,3.5]]+[[1.8,1.7,3.0],[1.907,1.703,3.0],[1.777,1.793,3.0]]
    fixed=[0.0]*32+[polarity*(-.834+(.5 if charged else 0)),polarity*.417,polarity*.417]
    widths=[.04]*16+[.08]*16+[0.0]*3
    potentials=[polarity*(gauge-1)*VOLT]*16+[polarity*(gauge+1)*VOLT]*16
    return positions,fixed,widths,potentials
