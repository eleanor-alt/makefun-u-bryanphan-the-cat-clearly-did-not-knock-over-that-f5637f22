#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Dependency-free, deterministic 1024x1024 PNG. Drawn at 2x and box-downsampled
for anti-aliasing. Scene: an orange tabby sits bolt upright beside a freshly
tipped coffee mug, eyes averted, one coffee-stained paw raised in protest,
while a trail of coffee paw-prints leads straight back to the cat.
"""
import math, os, struct, zlib

S = 2            # supersample factor
W = H = 1024 * S
px = bytearray(W * H * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

# palette
WALL   = C("f3e2c7"); WALL2 = C("ecd3ac"); FLOOR = C("b5794a"); FLOOR2 = C("a0683c")
WOOD   = C("8a5a34"); DARK  = C("3a2a20"); INK   = C("2b211c")
CAT    = C("f29a3c"); CATD  = C("d97a24"); CREAM = C("fff3e0"); PINK = C("f2a0a0")
COFFEE = C("4a2a16"); COFFEE2 = C("6b3f20"); MUG = C("2e7f86"); MUGD = C("1f5c62")
RED    = C("c94f42"); WHITE = C("ffffff"); GOLD = C("f6c453"); SKY = C("bfe3ea")
GREEN  = C("7fae5a")

def put(x, y, col):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i+3] = bytes(col)

def rect(x0, y0, x1, y1, col):
    x0, y0, x1, y1 = int(x0*S), int(y0*S), int(x1*S), int(y1*S)
    row = bytes(col) * max(0, x1 - x0)
    for y in range(max(0, y0), min(H, y1)):
        i = (y * W + max(0, x0)) * 3
        px[i:i+len(row)] = row

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    cx, cy, rx, ry = cx*S, cy*S, rx*S, ry*S
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry)
    for y in range(int(cy-ext), int(cy+ext)+1):
        if not (0 <= y < H): continue
        for x in range(int(cx-ext), int(cx+ext)+1):
            if not (0 <= x < W): continue
            dx, dy = x-cx, y-cy
            u = (dx*cr + dy*sr) / rx
            v = (-dx*sr + dy*cr) / ry
            if u*u + v*v <= 1.0:
                i = (y*W + x) * 3
                px[i:i+3] = bytes(col)

def poly(pts, col):
    pts = [(x*S, y*S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys))+1)):
        nodes = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            a, b = max(0, int(a)), min(W, int(b))
            if b > a:
                i = (y*W + a) * 3
                px[i:i+(b-a)*3] = bytes(col) * (b-a)

def line(x1, y1, x2, y2, wdt, col):
    steps = max(2, int(math.hypot(x2-x1, y2-y1) * S))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2-x1)*t, y1 + (y2-y1)*t, wdt/2, wdt/2, col)

def curve(pts, wdt, col):
    # Catmull-Rom through pts
    p = [pts[0]] + list(pts) + [pts[-1]]
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(41):
            t = i / 40; t2, t3 = t*t, t*t*t
            x = 0.5*((2*b[0]) + (-a[0]+c[0])*t + (2*a[0]-5*b[0]+4*c[0]-d[0])*t2 + (-a[0]+3*b[0]-3*c[0]+d[0])*t3)
            y = 0.5*((2*b[1]) + (-a[1]+c[1])*t + (2*a[1]-5*b[1]+4*c[1]-d[1])*t2 + (-a[1]+3*b[1]-3*c[1]+d[1])*t3)
            ellipse(x, y, wdt/2, wdt/2, col)

def ring(cx, cy, rx, ry, wdt, col, rot=0.0, a0=0.0, a1=2*math.pi):
    steps = max(24, int(max(rx, ry) * S * abs(a1-a0)))
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(steps + 1):
        a = a0 + (a1-a0) * i / steps
        ex, ey = rx*math.cos(a), ry*math.sin(a)
        ellipse(cx + ex*cr - ey*sr, cy + ex*sr + ey*cr, wdt/2, wdt/2, col)

# tiny 5x7 font (only glyphs we need)
FONT = {
 'A':"01110 10001 10001 11111 10001 10001 10001",'C':"01110 10001 10000 10000 10000 10001 01110",
 'D':"11100 10010 10001 10001 10001 10010 11100",'E':"11111 10000 10000 11110 10000 10000 11111",
 'G':"01110 10001 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
 'I':"01110 00100 00100 00100 00100 00100 01110",'K':"10001 10010 10100 11000 10100 10010 10001",
 'L':"10000 10000 10000 10000 10000 10000 11111",'M':"10001 11011 10101 10101 10001 10001 10001",
 'N':"10001 11001 10101 10011 10001 10001 10001",'O':"01110 10001 10001 10001 10001 10001 01110",
 'R':"11110 10001 10001 11110 10100 10010 10001",'S':"01111 10000 10000 01110 00001 00001 11110",
 'T':"11111 00100 00100 00100 00100 00100 00100",'W':"10001 10001 10001 10101 10101 10101 01010",
 ' ': "00000 00000 00000 00000 00000 00000 00000",'.':"00000 00000 00000 00000 00000 01100 01100",
 '!': "00100 00100 00100 00100 00100 00000 00100",'?':"01110 10001 00001 00110 00100 00000 00100",
}
def text(s, cx, cy, scale, col):
    w = len(s) * 6 * scale - scale
    x = cx - w/2
    for ch in s:
        rows = FONT[ch].split()
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == '1':
                    rect(x + c*scale, cy + r*scale, x + (c+1)*scale, cy + (r+1)*scale, col)
        x += 6 * scale

def paw(cx, cy, s, col, rot=0.0):
    ellipse(cx, cy, 13*s, 10*s, col, rot)
    for dx, dy in ((-15,-9), (-5,-14), (5,-14), (15,-9)):
        cr, sr = math.cos(rot), math.sin(rot)
        ellipse(cx + (dx*cr-dy*sr)*s, cy + (dx*sr+dy*cr)*s, 5*s, 6.5*s, col, rot)

# ---------------- scene ----------------
rect(0, 0, 1024, 1024, WALL)
# wallpaper dots
for yy in range(40, 660, 72):
    for xx in range(36 + (yy//72 % 2)*36, 1024, 72):
        ellipse(xx, yy, 4, 4, WALL2)
# window with daylight, top-left
rect(56, 56, 330, 372, WHITE); rect(72, 72, 314, 356, SKY)
ellipse(140, 140, 34, 34, GOLD)
for cx, cy, r in ((238,150,30),(272,142,24),(206,146,22)):
    ellipse(cx, cy, r, r*0.55, WHITE)
rect(186, 72, 200, 356, WHITE); rect(72, 206, 314, 220, WHITE)
rect(44, 372, 342, 392, WOOD)
# plant on sill
poly([(92,372),(146,372),(136,332),(102,332)], RED)
for dx, dy in ((-16,-34),(0,-46),(16,-34),(-8,-24),(10,-22)):
    ellipse(119+dx, 332+dy, 9, 18, GREEN, dx*0.02)
# crooked picture frame (also "not the cat's fault"), top-right
poly([(706,84),(948,58),(968,238),(726,264)], WOOD)
poly([(724,102),(930,80),(946,222),(740,244)], C("fdf6e3"))
ellipse(834, 150, 44, 30, SKY); poly([(768,222),(834,138),(902,222)], GREEN)
ellipse(892, 118, 16, 16, GOLD)
# wall clock showing "just now"
ellipse(560, 150, 62, 62, WHITE); ring(560, 150, 62, 62, 10, DARK)
for a in range(12):
    ang = a * math.pi/6
    ellipse(560+50*math.sin(ang), 150-50*math.cos(ang), 3.5, 3.5, DARK)
line(560, 150, 560, 108, 7, DARK); line(560, 150, 596, 164, 7, DARK); ellipse(560,150,7,7,RED)

# table / countertop
rect(0, 668, 1024, 1024, FLOOR)
rect(0, 668, 1024, 688, C("c98d5a"))
for yy in (748, 828, 908, 982):
    rect(0, yy, 1024, yy+5, FLOOR2)
for xx, yy in ((180,748),(620,828),(330,908),(820,748),(90,982),(720,982)):
    rect(xx, yy, xx+5, yy+80, FLOOR2)

# soft shadows
ellipse(392, 902, 238, 42, C("9a6538"))
ellipse(790, 902, 205, 36, C("9a6538"))

# ---------------- coffee spill (under mug, over table) ----------------
# main puddle flowing toward viewer
poly([(742,806),(872,790),(958,838),(940,902),(838,938),(720,916),(668,862),(692,818)], COFFEE)
ellipse(812, 862, 148, 58, COFFEE)
ellipse(812, 856, 128, 46, COFFEE2)
ellipse(760, 842, 52, 16, C("8a5a34"))           # glossy highlight
# drip trail + splashes
for cx, cy, r in ((668,884,16),(628,906,11),(972,806,13),(986,856,9),(700,796,10),(912,768,8)):
    ellipse(cx, cy, r, r*0.55, COFFEE)
for cx, cy in ((640,842),(978,760),(716,752)):
    ellipse(cx, cy, 6, 9, COFFEE)
# incriminating coffee paw-prints leading from spill back to the cat
paw(612, 936, 0.85, COFFEE, -0.5)
paw(528, 928, 0.9, COFFEE, -0.35)
paw(452, 940, 0.9, COFFEE, -0.2)

# ---------------- the cat (sitting bolt upright, deeply innocent) ----------------
# tail curling around the front, tip pointing accusingly at the mug
curve([(238,806),(196,884),(300,934),(452,928),(566,892),(632,846)], 46, CAT)
curve([(238,806),(196,884),(300,934),(452,928),(566,892),(632,846)], 46, CAT)
for t in (0.55, 0.72, 0.88):
    pass
ring(632, 846, 26, 22, 15, CATD, 0.4, -0.6, 2.2)   # tail-tip stripe
ellipse(646, 838, 24, 19, CREAM, 0.4)              # cream tail tip

# haunches + body
ellipse(392, 800, 196, 128, CAT)
ellipse(392, 648, 158, 196, CAT)
ellipse(392, 700, 96, 140, CREAM)                  # chest bib
# body stripes
for yy, xx in ((560,268),(626,252),(694,258)):
    curve([(xx,yy),(xx+44,yy+16),(xx+70,yy+8)], 13, CATD)
    curve([(784-xx,yy),(740-xx,yy+16),(714-xx,yy+8)], 13, CATD)
# back paws
ellipse(262, 898, 62, 30, CAT); ellipse(522, 898, 62, 30, CAT)
for xx in (240, 264, 500, 524):
    line(xx, 884, xx, 906, 5, CATD)
# front legs, planted primly together
poly([(330,742),(374,742),(378,884),(326,884)], CAT)
poly([(410,742),(454,742),(458,884),(406,884)], CAT)
ellipse(352, 892, 34, 20, CREAM); ellipse(432, 892, 34, 20, CREAM)
for xx in (340, 356, 420, 436):
    line(xx, 882, xx, 900, 4, CATD)
line(330,760,328,880,5,CATD); line(456,760,458,880,5,CATD)
# one paw raised in protest — with coffee on it
curve([(500,640),(574,606),(612,548)], 52, CAT)
ellipse(618, 528, 40, 46, CAT, -0.3)
ellipse(618, 536, 27, 32, CREAM, -0.3)
for dx, dy in ((-18,-26),(0,-32),(18,-26)):
    ellipse(618+dx, 528+dy, 11, 14, CREAM)
ellipse(630, 548, 15, 11, COFFEE, -0.4)            # the stain
ellipse(606, 522, 7, 9, COFFEE)
line(640, 560, 648, 592, 7, COFFEE)                # a drip, mid-fall
ellipse(650, 604, 7, 10, COFFEE)

# head
poly([(272,330),(300,196),(392,288)], CAT)         # left ear
poly([(512,330),(484,196),(392,288)], CAT)         # right ear
poly([(294,312),(310,232),(362,288)], PINK)
poly([(490,312),(474,232),(422,288)], PINK)
ellipse(392, 402, 168, 148, CAT)
# forehead stripes
for dx in (-52, 0, 52):
    curve([(392+dx,268),(392+dx*1.1,306),(392+dx,338)], 12, CATD)
for sx in (-1, 1):
    curve([(392+sx*150,392),(392+sx*118,404),(392+sx*96,398)], 11, CATD)
    curve([(392+sx*146,452),(392+sx*116,458),(392+sx*98,450)], 11, CATD)
# muzzle
ellipse(392, 486, 88, 58, CREAM)
# raised, blameless brows
curve([(286,338),(322,320),(358,336)], 9, CATD)
curve([(426,336),(462,320),(498,338)], 9, CATD)
# enormous innocent eyes, gazing up and AWAY from the mug (to the left)
for cx in (322, 462):
    ellipse(cx, 402, 46, 56, WHITE)
    ellipse(cx-20, 380, 25, 32, C("3f7a3a"))       # iris, averted
    ellipse(cx-23, 380, 12, 20, INK)               # pupil
    ellipse(cx-30, 366, 8, 8, WHITE)               # sparkle
    ellipse(cx-12, 392, 4.5, 4.5, WHITE)
    ring(cx, 402, 46, 56, 6, INK, 0, math.pi*0.95, math.pi*2.05)  # upper lid line
# nose + whistling-innocently mouth
poly([(374,466),(410,466),(392,486)], PINK)
ring(392, 500, 13, 13, 6, INK)                     # little "o" whistle mouth
# whiskers, swept back
for sx in (-1, 1):
    for dy, tilt in ((-16,-26),(2,-4),(20,18)):
        line(392+sx*66, 478+dy, 392+sx*196, 478+dy+tilt, 5, C("8a6a4a"))
# blush of pure innocence
ellipse(278, 478, 30, 16, C("f6b48a")); ellipse(506, 478, 30, 16, C("f6b48a"))
# halo, slightly tilted (it has earned it)
ring(392, 196, 92, 24, 13, GOLD, -0.07)

# ---------------- the mug, freshly knocked over ----------------
# body lying on its side, mouth facing viewer-left toward the spill
poly([(800,700),(952,724),(940,846),(788,822)], MUG)
poly([(800,700),(952,724),(948,762),(796,738)], MUGD)
ellipse(794, 761, 34, 62, MUGD, 0.06)              # open mouth rim
ellipse(792, 761, 24, 50, COFFEE, 0.06)            # coffee still inside
ellipse(786, 738, 9, 20, COFFEE2, 0.06)
ellipse(946, 785, 20, 60, MUGD, 0.06)              # base
# handle, up in the air
ring(876, 682, 42, 34, 18, MUG, -0.15, math.pi*0.95, math.pi*2.05)
ring(876, 682, 42, 34, 7, MUGD, -0.15, math.pi*1.55, math.pi*2.0)
# label on the mug
poly([(826,758),(918,772),(914,822),(822,808)], CREAM)
text("NOT ME", 882, 786, 3.0, RED)
# coffee pouring from the mouth into the puddle
curve([(778,792),(744,820),(736,852)], 20, COFFEE)
ellipse(736, 862, 22, 12, COFFEE)
# motion arcs: it JUST fell
for r in (86, 118):
    ring(880, 760, r, r*0.8, 7, C("c9a06a"), 0, -1.15, -0.35)
# steam wisps from the spill
for cx in (760, 848):
    curve([(cx,742),(cx-16,700),(cx+14,660),(cx-6,622)], 8, C("d8c8b0"))

# ---------------- caption banner ----------------
rect(0, 952, 1024, 1024, INK)
rect(0, 952, 1024, 958, GOLD)
text("IT WAS LIKE THAT WHEN I GOT HERE.", 512, 974, 4.7, CREAM)

# ---------------- downsample + PNG ----------------
out = bytearray(1024 * 1024 * 3)
for y in range(1024):
    r0 = (2*y) * W * 3; r1 = (2*y+1) * W * 3; o = y * 1024 * 3
    for x in range(1024):
        a = r0 + 6*x; b = r1 + 6*x
        out[o]   = (px[a]   + px[a+3] + px[b]   + px[b+3] + 2) >> 2
        out[o+1] = (px[a+1] + px[a+4] + px[b+1] + px[b+4] + 2) >> 2
        out[o+2] = (px[a+2] + px[a+5] + px[b+2] + px[b+5] + 2) >> 2
        o += 3

raw = b"".join(b"\x00" + bytes(out[y*3072:(y+1)*3072]) for y in range(1024))
def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))
assert len(png) <= 1048576, len(png)

dest = os.environ.get("ENTRY_OUT", "/output/entry.png")
try:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(png)
except OSError:
    os.makedirs("output", exist_ok=True)
    with open("output/entry.png", "wb") as f:
        f.write(png)
print("wrote", dest, len(png), "bytes, 1024x1024")
