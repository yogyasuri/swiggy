"""Hexagonal grid inspired by H3.

Fine cells are pointy-top hexagons in axial (q, r) coordinates. Each coarse cell
is the "flower" of seven fine cells (aperture 7, the ratio H3 uses), so parents
tile the plane exactly and a fine cell has exactly one parent.
"""
import math

ORIGIN = (12.9235, 77.6165)
EDGE = 0.34                       # km, fine cell edge length
KX = 111.320*math.cos(math.radians(ORIGIN[0])); KY = 110.574
DIRS = [(1,0),(1,-1),(0,-1),(-1,0),(-1,1),(0,1)]
S3 = math.sqrt(3)


def xy(lat, lng): return ((lng-ORIGIN[1])*KX, (lat-ORIGIN[0])*KY)
def latlng(x, y): return (ORIGIN[0]+y/KY, ORIGIN[1]+x/KX)
def center(q, r): return (EDGE*S3*(q+r/2), EDGE*1.5*r)


def cell_at(x, y):
    r = y/(1.5*EDGE); q = x/(EDGE*S3)-r/2
    s = -q-r; a, b, c = round(q), round(r), round(s)
    da, db, dc = abs(a-q), abs(b-r), abs(c-s)
    if da > db and da > dc: a = -b-c
    elif db > dc: b = -a-c
    return (a, b)


def neighbours(c): return [(c[0]+d[0], c[1]+d[1]) for d in DIRS]


def is_parent_centre(q, r): return (3*q+r) % 7 == 0 and (2*r-q) % 7 == 0


def parent(c):
    for p in [c]+neighbours(c):
        if is_parent_centre(*p): return p
    raise AssertionError("aperture-7 tiling is broken")


def children(p): return [p]+neighbours(p)
def cell_id(c, res=9): return f"SX{res}-{c[0]+50:02d}{c[1]+50:02d}"
def dist(a, b): return math.hypot(a[0]-b[0], a[1]-b[1])
