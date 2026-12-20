import os, math, zlib, struct, binascii

SS = 2
OW = 1024
W = H = OW * SS
buf = bytearray(W * H * 3)

INK      = (52, 38, 40)
WALL     = (44, 96, 104)
WALL_D   = (32, 76, 84)
NIGHT    = (26, 36, 74)
MOON     = (250, 236, 176)
WOOD     = (166, 110, 66)
WOOD_D   = (124, 78, 44)
CREAM    = (246, 232, 206)
CREAM_D  = (206, 182, 148)
SAGE     = (110, 150, 128)
SAGE_D   = (84, 120, 100)
TILE     = (222, 232, 224)
GROUT    = (186, 200, 194)
GOLD     = (226, 164, 92)
GOLD_D   = (192, 132, 66)
DOGCREAM = (253, 238, 214)
EAR      = (160, 102, 58)
NAVY     = (52, 66, 112)
NAVY_D   = (38, 50, 88)
BADGE    = (250, 202, 82)
RED      = (206, 72, 72)
GREY     = (150, 152, 160)
GREY_L   = (200, 202, 208)
MASK     = (58, 56, 66)
COOKIE   = (212, 152, 86)
COOKIE_D = (162, 106, 56)
MILK     = (250, 248, 240)
SACK     = (198, 164, 110)
SACK_D   = (166, 132, 84)
PINK     = (242, 160, 170)
TONGUE   = (232, 118, 140)
CHEESE   = (250, 206, 96)
CHEESE_D = (222, 168, 62)
DONUT    = (232, 178, 140)
ICING    = (236, 140, 160)
GLASS    = (200, 226, 226)
GLASS_D  = (168, 202, 204)
LEAF     = (86, 148, 92)
APPLE    = (214, 74, 68)
WHITE    = (252, 250, 246)
YELLOW   = (250, 224, 120)


def mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def s(v):
    return int(round(v * SS))


def fill(c):
    buf[:] = bytes(c) * (W * H)


def _span(y, a, b, c):
    a = max(0, a); b = min(W, b)
    if b > a:
        i = (y * W + a) * 3
        buf[i:i + (b - a) * 3] = bytes(c) * (b - a)


def rect(x0, y0, x1, y1, c):
    X0, X1 = sorted((s(x0), s(x1)))
    Y0, Y1 = sorted((s(y0), s(y1)))
    for y in range(max(0, Y0), min(H, Y1)):
        _span(y, X0, X1, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    X0, Y0, X1, Y1, R = s(x0), s(y0), s(x1), s(y1), s(r)
    if R <= 0:
        rect(x0, y0, x1, y1, c); return
    for y in range(max(0, Y0), min(H, Y1)):
        if y < Y0 + R:
            dy = Y0 + R - y
        elif y > Y1 - R:
            dy = y - (Y1 - R)
        else:
            dy = 0
        if dy:
            dx = math.sqrt(max(0.0, R * R - dy * dy))
            a, b = X0 + R - dx, X1 - R + dx
        else:
            a, b = X0, X1
        _span(y, int(a), int(b), c)


def ell_ss(cx, cy, rx, ry, c):
    if rx <= 0 or ry <= 0:
        return
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        dy = (y + 0.5 - cy) / ry
        if dy * dy >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        _span(y, int(cx - dx), int(cx + dx) + 1, c)


def ellipse(cx, cy, rx, ry, c):
    ell_ss(s(cx), s(cy), s(rx), s(ry), c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def tline(x0, y0, x1, y1, w, c):
    X0, Y0, X1, Y1 = s(x0), s(y0), s(x1), s(y1)
    R = s(w) / 2.0
    n = int(max(abs(X1 - X0), abs(Y1 - Y0))) + 1
    for i in range(n + 1):
        t = i / n
        ell_ss(X0 + (X1 - X0) * t, Y0 + (Y1 - Y0) * t, R, R, c)


def poly(pts, c):
    P = [(s(x), s(y)) for x, y in pts]
    ymin = max(0, min(p[1] for p in P))
    ymax = min(H, max(p[1] for p in P))
    n = len(P)
    for y in range(ymin, ymax):
        xs = []
        for i in range(n):
            ax, ay = P[i]
            bx, by = P[(i + 1) % n]
            if (ay <= y < by) or (by <= y < ay):
                xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            _span(y, int(xs[j]), int(xs[j + 1]) + 1, c)


def eoutline(cx, cy, rx, ry, w, c, n=None):
    CX, CY, RX, RY = s(cx), s(cy), s(rx), s(ry)
    R = s(w) / 2.0
    if n is None:
        n = max(28, int((RX + RY) * 0.7))
    for i in range(n):
        a = 2 * math.pi * i / n
        ell_ss(CX + math.cos(a) * RX, CY + math.sin(a) * RY, R, R, c)


def arc(cx, cy, rx, ry, w, c, a0, a1, n=None):
    CX, CY, RX, RY = s(cx), s(cy), s(rx), s(ry)
    R = s(w) / 2.0
    if n is None:
        n = max(20, int((RX + RY) * abs(a1 - a0) / (2 * math.pi) * 0.8))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        ell_ss(CX + math.cos(a) * RX, CY + math.sin(a) * RY, R, R, c)


# ---------------------------------------------------------------- background
def background():
    fill(WALL)

    # warm wood floor
    rect(0, 858, 1024, 1024, WOOD)
    rect(0, 858, 1024, 872, WOOD_D)
    for y in (912, 966, 1014):
        rect(0, y, 1024, y + 5, WOOD_D)
    for x, y in ((90, 872), (300, 872), (520, 872), (740, 872), (940, 872),
                 (180, 917), (420, 917), (660, 917), (900, 917),
                 (60, 971), (340, 971), (620, 971), (880, 971)):
        rect(x, y, x + 5, y + 40, WOOD_D)

    # round window, upper left
    circle(110, 132, 92, INK)
    circle(110, 132, 82, NIGHT)
    circle(84, 108, 32, MOON)
    circle(104, 96, 29, NIGHT)
    for sx, sy, sr in ((156, 98, 5), (162, 150, 4), (128, 186, 4)):
        circle(sx, sy, sr, MOON)
        tline(sx - sr - 5, sy, sx + sr + 5, sy, 2, MOON)
        tline(sx, sy - sr - 5, sx, sy + sr + 5, 2, MOON)
    eoutline(110, 132, 78, 78, 4, mix(NIGHT, WHITE, 0.22))
    rect(22, 129, 198, 135, INK)
    rect(107, 44, 113, 220, INK)

    # lamp glow on the wall
    poly([(824, 176), (896, 176), (1010, 566), (596, 566)], mix(WALL, YELLOW, 0.34))
    poly([(700, 340), (1000, 340), (1010, 566), (640, 566)], mix(WALL, YELLOW, 0.30))

    # backsplash tiles behind the counter
    rect(378, 378, 1012, 562, TILE)
    for x in range(378, 1012, 62):
        rect(x, 378, x + 4, 562, GROUT)
    for y in range(378, 562, 62):
        rect(378, y, 1012, y + 4, GROUT)
    rect(378, 372, 1012, 382, INK)

    # pendant lamp, upper right
    tline(860, 0, 860, 112, 7, INK)
    poly([(798, 108), (922, 108), (890, 172), (830, 172)], YELLOW)
    poly([(798, 108), (922, 108), (890, 172), (830, 172)], INK)
    poly([(806, 116), (914, 116), (886, 164), (834, 164)], YELLOW)
    circle(860, 180, 16, INK)
    circle(860, 180, 11, mix(YELLOW, WHITE, 0.5))

    # wall clock, hands near midnight, only dots
    circle(656, 152, 50, INK)
    circle(656, 152, 41, WHITE)
    for dx, dy in ((0, -30), (30, 0), (0, 30), (-30, 0)):
        circle(656 + dx, 152 + dy, 4, INK)
    tline(656, 152, 640, 126, 6, INK)
    tline(656, 152, 657, 122, 4, INK)
    circle(656, 152, 5, INK)

    # security camera, top corner, aimed at the wall
    rect(906, 26, 928, 62, INK)
    rounded_rect(918, 44, 1000, 100, 14, GREY_L)
    rounded_rect(918, 44, 1000, 100, 14, INK)
    rounded_rect(924, 50, 994, 94, 11, GREY_L)
    rounded_rect(922, 46, 950, 80, 10, INK)
    rounded_rect(926, 50, 946, 76, 8, NAVY)
    circle(978, 82, 6, RED)


# ------------------------------------------------------- counter and cabinets
def counter():
    # cabinet carcass
    rect(392, 604, 1000, 890, INK)
    rect(400, 612, 992, 884, SAGE)
    rect(400, 612, 992, 632, SAGE_D)

    # open compartment with shelves and plain jars
    rect(640, 630, 962, 862, (58, 50, 48))
    for sy in (706, 790):
        rect(644, sy, 958, sy + 12, SAGE_D)
        rect(644, sy, 958, sy + 3, INK)
    jars = [(672, 646, 34, 54, RED), (722, 646, 30, 54, YELLOW),
            (770, 646, 32, 54, LEAF), (818, 646, 28, 54, ICING),
            (672, 730, 32, 54, CHEESE), (722, 730, 34, 54, NAVY),
            (776, 730, 30, 54, APPLE), (826, 730, 32, 54, GREY_L)]
    for jx, jy, jw, jh, jc in jars:
        rounded_rect(jx - jw // 2 - 3, jy - 3, jx + jw // 2 + 3, jy + jh + 3, 10, INK)
        rounded_rect(jx - jw // 2, jy, jx + jw // 2, jy + jh, 8, jc)
        rect(jx - jw // 2 - 2, jy - 10, jx + jw // 2 + 2, jy + 4, INK)
        rect(jx - jw // 2 + 1, jy - 7, jx + jw // 2 - 1, jy + 2, mix(jc, WHITE, 0.3))
        rect(jx - jw // 2 + 6, jy + 8, jx - jw // 2 + 13, jy + jh - 8, mix(jc, WHITE, 0.45))

    # door swung open toward the viewer
    poly([(962, 630), (1002, 602), (1002, 890), (962, 862)], INK)
    poly([(966, 638), (996, 614), (996, 880), (966, 856)], SAGE)
    rounded_rect(970, 660, 992, 840, 8, SAGE_D)
    circle(982, 748, 8, BADGE)

    # closed door
    rounded_rect(416, 628, 634, 866, 14, INK)
    rounded_rect(424, 636, 626, 858, 10, SAGE)
    rounded_rect(438, 650, 612, 844, 8, SAGE_D)
    circle(598, 748, 9, INK)
    circle(598, 748, 6, BADGE)

    # countertop slab
    rect(370, 548, 1014, 614, INK)
    rect(378, 556, 1006, 598, CREAM)
    rect(378, 598, 1006, 606, CREAM_D)
    rect(378, 556, 1006, 562, mix(CREAM, WHITE, 0.6))


def counter_props():
    # cheese wedge
    poly([(452, 556), (510, 556), (510, 532)], INK)
    poly([(457, 552), (503, 552), (503, 535)], CHEESE)
    circle(480, 546, 5, CHEESE_D)
    circle(494, 545, 4, CHEESE_D)

    # snack bags, plain bright shapes
    for bx, by, bw, bh, bc in ((516, 486, 40, 54, ICING), (548, 494, 38, 48, YELLOW)):
        rect(bx - 2, by - 2, bx + bw + 2, by + bh + 2, INK)
        rounded_rect(bx, by, bx + bw, by + bh, 8, bc)
        rect(bx, by - 10, bx + bw, by + 2, INK)
        rect(bx + 3, by - 6, bx + bw - 3, by - 1, mix(bc, WHITE, 0.35))
        ellipse(bx + bw // 2, by + bh // 2, bw // 3, bh // 4, mix(bc, WHITE, 0.4))

    # tipped glass cookie jar
    ellipse(646, 522, 70, 60, INK)
    ellipse(646, 522, 63, 53, GLASS)
    ellipse(646, 512, 52, 34, mix(GLASS, WHITE, 0.45))
    ellipse(716, 522, 18, 54, INK)
    ellipse(716, 522, 12, 48, GLASS_D)
    ellipse(640, 536, 44, 18, mix(GLASS_D, WHITE, 0.25))
    # lid rolling away
    circle(768, 552, 24, INK)
    circle(768, 552, 18, mix(GLASS_D, WHITE, 0.35))
    circle(768, 552, 8, GLASS_D)
    arc(768, 552, 30, 30, 3, INK, -0.9, 0.6)
    arc(768, 552, 30, 30, 3, INK, 2.2, 3.6)

    # spilling cookies
    for cx, cy, cr in ((700, 486, 16), (700, 528, 14), (676, 552, 15),
                       (726, 512, 13), (712, 560, 12)):
        circle(cx, cy, cr + 3, INK)
        circle(cx, cy, cr, COOKIE)
        circle(cx - cr // 3, cy - cr // 3, 4, COOKIE_D)
        circle(cx + cr // 3, cy + cr // 4, 3, COOKIE_D)

    # toaster
    rounded_rect(886, 462, 962, 558, 16, INK)
    rounded_rect(892, 468, 956, 556, 12, GREY_L)
    rect(908, 466, 940, 480, INK)
    rect(912, 470, 936, 478, (120, 120, 130))
    circle(918, 504, 6, RED)
    rect(872, 512, 890, 524, INK)
    rect(876, 514, 888, 522, GREY)
    circle(888, 546, 8, INK)
    circle(888, 546, 5, GREY_L)

    # fruit bowl, far right
    ellipse(966, 522, 38, 26, INK)
    ellipse(966, 522, 32, 20, (196, 200, 206))
    circle(946, 500, 20, INK)
    circle(946, 500, 15, APPLE)
    circle(982, 504, 18, INK)
    circle(982, 504, 13, APPLE)
    circle(966, 488, 17, INK)
    circle(966, 488, 12, (230, 150, 70))
    ellipse(966, 540, 40, 18, INK)
    ellipse(966, 534, 40, 18, (176, 182, 190))


# ------------------------------------------------------------------ the dog
def star(cx, cy, r, c, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        a = rot + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.46
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    poly(pts, c)


def bone(cx, cy, w, h, c):
    circle(cx - w, cy - h, h, c)
    circle(cx - w, cy + h, h, c)
    circle(cx + w, cy - h, h, c)
    circle(cx + w, cy + h, h, c)
    rect(cx - w, cy - h, cx + w, cy + h, c)


def dog_body():
    # wagging tail with motion arcs
    tline(150, 700, 92, 596, 92, INK)
    tline(92, 596, 48, 486, 84, INK)
    tline(150, 700, 92, 596, 78, GOLD)
    tline(92, 596, 48, 486, 70, GOLD)
    ellipse(42, 452, 56, 50, INK)
    ellipse(42, 452, 49, 43, GOLD)
    ellipse(52, 470, 26, 20, DOGCREAM)
    for rr in (58, 72, 86):
        arc(62, 462, rr, rr, 5, INK, 2.3, 4.2)

    # hind legs and paws
    rounded_rect(160, 770, 244, 906, 34, INK)
    rounded_rect(166, 776, 238, 900, 30, GOLD)
    rounded_rect(268, 770, 352, 906, 34, INK)
    rounded_rect(274, 776, 346, 900, 30, GOLD)
    for px in (200, 310):
        ellipse(px, 896, 52, 30, INK)
        ellipse(px, 892, 45, 24, DOGCREAM)
        for i, dx in enumerate((-24, -6, 12, 28)):
            ellipse(px + dx, 884 - (0 if i % 2 else 4), 10, 9, INK)
            ellipse(px + dx, 884 - (0 if i % 2 else 4), 6, 5, PINK)

    # big body
    rounded_rect(110, 366, 410, 836, 148, INK)
    rounded_rect(118, 374, 402, 828, 142, GOLD)
    ellipse(300, 640, 86, 152, DOGCREAM)
    ellipse(300, 640, 76, 142, mix(DOGCREAM, WHITE, 0.4))

    # navy vest, open at the belly
    poly([(132, 462), (214, 448), (208, 704), (146, 690)], INK)
    poly([(140, 470), (206, 458), (201, 696), (154, 683)], NAVY)
    poly([(336, 462), (404, 486), (396, 700), (342, 686)], INK)
    poly([(343, 471), (397, 492), (389, 692), (349, 680)], NAVY)
    rect(150, 560, 198, 566, NAVY_D)
    rect(350, 566, 392, 572, NAVY_D)

    # collar and bone tag
    ellipse(272, 440, 112, 34, INK)
    ellipse(272, 440, 104, 27, RED)
    ellipse(272, 430, 96, 12, mix(RED, WHITE, 0.3))
    bone(272, 496, 20, 12, INK)
    bone(272, 496, 15, 8, CREAM)

    # badge on the vest
    star(176, 546, 30, INK)
    star(176, 546, 23, BADGE)
    circle(176, 546, 6, CHEESE_D)

    # arm of the waving paw
    tline(150, 560, 172, 448, 50, INK)
    tline(150, 560, 172, 448, 38, GOLD)

    # arm holding the ladder steady
    tline(372, 520, 452, 640, 46, INK)
    tline(372, 520, 452, 640, 34, GOLD)
    ellipse(470, 660, 44, 38, INK)
    ellipse(470, 660, 36, 30, DOGCREAM)
    for dx, dy in ((-16, -8), (0, -14), (16, -6)):
        ellipse(470 + dx, 650 + dy, 9, 8, INK)
        ellipse(470 + dx, 650 + dy, 5, 4, PINK)


def ladder():
    rails = ((436, 902, 516, 570), (506, 902, 562, 570))
    for x0, y0, x1, y1 in rails:
        tline(x0, y0, x1, y1, 18, INK)
        tline(x0, y0, x1, y1, 11, (206, 158, 104))
    for t in (0.3, 0.55, 0.8):
        lx = 436 + 80 * t
        rx = 506 + 56 * t
        yy = 902 - 332 * t
        tline(lx, yy, rx, yy, 16, INK)
        tline(lx, yy, rx, yy, 10, (206, 158, 104))
    # the paw stays clamped on the rail
    ellipse(470, 660, 44, 38, INK)
    ellipse(470, 660, 36, 30, DOGCREAM)
    for dx, dy in ((-16, -8), (0, -14), (16, -6)):
        ellipse(470 + dx, 650 + dy, 9, 8, INK)
        ellipse(470 + dx, 650 + dy, 5, 4, PINK)


def dog_head():
    # floppy ears
    ellipse(150, 302, 48, 82, INK)
    ellipse(150, 302, 40, 74, EAR)
    ellipse(390, 296, 46, 80, INK)
    ellipse(390, 296, 38, 72, EAR)

    # head
    circle(272, 300, 126, INK)
    circle(272, 300, 118, GOLD)
    ellipse(240, 250, 46, 30, mix(GOLD, WHITE, 0.25))

    # muzzle
    ellipse(288, 356, 84, 62, INK)
    ellipse(288, 356, 76, 55, DOGCREAM)
    ellipse(288, 322, 31, 23, INK)
    ellipse(280, 314, 12, 8, mix(INK, WHITE, 0.45))

    # dopey open grin
    ellipse(294, 380, 68, 40, INK)
    rounded_rect(250, 342, 340, 356, 5, WHITE)
    ellipse(332, 402, 30, 34, INK)
    ellipse(332, 400, 24, 28, TONGUE)
    ellipse(332, 392, 11, 15, mix(TONGUE, WHITE, 0.3))
    tline(332, 382, 332, 418, 3, mix(TONGUE, INK, 0.25))

    # half-closed blissful eyes
    for cx, cy in ((222, 280), (322, 274)):
        ellipse(cx, cy, 31, 27, INK)
        ellipse(cx, cy, 25, 21, WHITE)
        circle(cx + 5, cy + 7, 10, INK)
        circle(cx + 8, cy + 4, 4, WHITE)
        arc(cx, cy + 2, 25, 21, 9, INK, math.pi, 2 * math.pi)
        arc(cx, cy - 44, 27, 13, 7, INK, math.pi * 1.12, math.pi * 1.88)

    # rosy cheeks
    ellipse(188, 334, 32, 23, mix(GOLD, PINK, 0.6))
    ellipse(368, 328, 29, 21, mix(GOLD, PINK, 0.6))

    # too-small guard cap, tilted
    ellipse(252, 176, 80, 48, INK)
    ellipse(252, 176, 72, 41, NAVY)
    ellipse(262, 200, 78, 16, NAVY_D)
    ellipse(280, 210, 94, 24, INK)
    ellipse(280, 208, 86, 18, NAVY_D)
    rect(180, 186, 330, 196, NAVY_D)
    star(246, 170, 19, BADGE)

    # big enthusiastic thumbs-up paw, in front of everything
    ellipse(172, 420, 48, 43, INK)
    ellipse(172, 420, 39, 34, DOGCREAM)
    for dx, dy in ((-22, -6), (-8, -18), (8, -18), (22, -6)):
        ellipse(172 + dx, 406 + dy, 12, 11, INK)
        ellipse(172 + dx, 406 + dy, 7, 6, PINK)
    ellipse(154, 444, 17, 12, INK)
    ellipse(154, 444, 11, 7, PINK)


def floor_details():
    # spilled milk
    ellipse(248, 920, 128, 26, INK)
    ellipse(248, 920, 120, 19, MILK)
    ellipse(196, 912, 30, 12, MILK)
    ellipse(300, 930, 34, 11, MILK)

    # muddy paw prints leading from the dog door
    for px, py, ang in ((44, 1000, 0.2), (104, 976, 0.35), (168, 952, 0.5),
                        (238, 936, 0.6), (306, 918, 0.7), (368, 900, 0.8)):
        ellipse(px, py, 17, 13, WOOD_D)
        for i in range(4):
            a = -1.4 + i * 0.6 + ang * 0.2
            circle(px + math.cos(a) * 18, py + math.sin(a) * 13 - 4, 5, WOOD_D)

    # donut rolling away
    arc(880, 940, 76, 46, 5, INK, -0.4, 0.9)
    arc(880, 940, 96, 60, 5, INK, -0.3, 0.8)
    circle(944, 946, 38, INK)
    circle(944, 946, 31, DONUT)
    ellipse(944, 936, 31, 22, ICING)
    circle(944, 946, 13, WOOD)
    for dx, dy in ((-14, -8), (6, -14), (18, 2)):
        rect(944 + dx, 936 + dy, 944 + dx + 9, 936 + dy + 3, YELLOW)
        rect(944 + dx + 3, 936 + dy - 3, 944 + dx + 6, 936 + dy + 6, LEAF)


# ------------------------------------------------------------- the raccoon
def _perp_bands(path, w, c, ts):
    for t in ts:
        i = min(len(path) - 2, int(t * (len(path) - 1)))
        f = t * (len(path) - 1) - i
        ax, ay = path[i]
        bx, by = path[i + 1]
        px = ax + (bx - ax) * f
        py = ay + (by - ay) * f
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n * w, dx / n * w
        tline(px - nx, py - ny, px + nx, py + ny, 15, c)


def raccoon():
    path = [(788, 540), (822, 514), (844, 480), (848, 442), (834, 406), (810, 382)]
    for i in range(len(path) - 1):
        tline(path[i][0], path[i][1], path[i + 1][0], path[i + 1][1], 60, INK)
    for i in range(len(path) - 1):
        tline(path[i][0], path[i][1], path[i + 1][0], path[i + 1][1], 46, GREY)
    _perp_bands(path, 22, MASK, (0.12, 0.34, 0.56, 0.78, 0.96))

    # feet
    for fx, fy in ((724, 556), (778, 548)):
        ellipse(fx, fy, 22, 14, INK)
        ellipse(fx, fy - 2, 16, 9, GREY_L)

    # body
    ellipse(752, 512, 50, 60, INK)
    ellipse(752, 512, 42, 52, GREY)
    ellipse(752, 524, 26, 34, GREY_L)

    # cookies in each paw
    for px, py in ((700, 480), (804, 484)):
        circle(px - 6, py - 14, 17, INK)
        circle(px - 6, py - 14, 13, COOKIE)
        circle(px - 11, py - 19, 3, COOKIE_D)
        circle(px - 1, py - 12, 3, COOKIE_D)
        ellipse(px, py, 18, 15, INK)
        ellipse(px, py, 12, 9, GREY_L)
        for i in range(3):
            circle(px - 6 + i * 6, py - 2, 3, GREY)

    # head
    poly([(706, 372), (694, 316), (740, 348)], INK)
    poly([(710, 368), (702, 328), (734, 350)], GREY)
    poly([(798, 372), (810, 316), (764, 348)], INK)
    poly([(794, 368), (802, 328), (770, 350)], GREY)
    circle(752, 402, 58, INK)
    circle(752, 402, 50, GREY)
    ellipse(752, 402, 53, 22, MASK)
    ellipse(724, 398, 20, 16, MASK)
    ellipse(780, 398, 20, 16, MASK)
    for ex in (728, 776):
        arc(ex, 400, 15, 11, 5, GREY_L, math.pi, 2 * math.pi)
        arc(ex, 388, 16, 8, 4, GREY_L, math.pi * 1.1, math.pi * 1.9)
    ellipse(752, 432, 30, 22, INK)
    ellipse(752, 432, 25, 18, GREY_L)
    ellipse(716, 442, 28, 24, INK)
    ellipse(716, 442, 22, 18, GREY_L)
    ellipse(788, 442, 28, 24, INK)
    ellipse(788, 442, 22, 18, GREY_L)
    arc(716, 442, 12, 10, 3, mix(GREY_L, INK, 0.25), 0.4, 2.4)
    arc(788, 442, 12, 10, 3, mix(GREY_L, INK, 0.25), 0.7, 2.7)
    ellipse(752, 424, 10, 8, INK)
    ellipse(748, 421, 4, 3, mix(INK, WHITE, 0.5))
    arc(752, 436, 22, 12, 5, INK, 0.25, math.pi - 0.25)

    # cookie balanced on the head
    circle(752, 328, 23, INK)
    circle(752, 328, 18, COOKIE)
    circle(744, 321, 5, COOKIE_D)
    circle(759, 333, 4, COOKIE_D)
    circle(756, 319, 3, COOKIE_D)

    # bulging loot sack
    ellipse(852, 514, 42, 48, INK)
    ellipse(852, 514, 34, 40, SACK)
    ellipse(866, 532, 14, 12, SACK_D)
    rect(834, 460, 870, 490, INK)
    rect(838, 464, 866, 486, SACK)
    rounded_rect(830, 474, 874, 488, 6, SACK_D)
    circle(842, 452, 16, INK)
    circle(842, 452, 12, COOKIE)
    circle(866, 456, 15, INK)
    circle(866, 456, 11, COOKIE)
    circle(858, 432, 17, INK)
    circle(858, 432, 13, DONUT)
    ellipse(858, 426, 13, 9, ICING)
    circle(858, 432, 5, SACK)
    poly([(830, 428), (852, 428), (852, 412)], INK)
    poly([(834, 424), (848, 424), (848, 415)], CHEESE)
    circle(842, 420, 3, CHEESE_D)


def flying_snacks():
    for cx, cy, cr, a0, a1 in ((600, 372, 15, 2.4, 3.9), (648, 336, 17, 2.5, 4.0),
                              (692, 300, 14, 2.6, 4.1), (742, 262, 16, 2.5, 4.0),
                              (786, 236, 15, 2.6, 4.1), (828, 264, 17, 2.4, 3.9)):
        arc(cx, cy, cr + 20, cr + 16, 4, INK, a0, a1)
        arc(cx, cy, cr + 30, cr + 24, 4, INK, a0 + 0.15, a1 - 0.15)
        circle(cx, cy, cr + 3, INK)
        circle(cx, cy, cr, COOKIE)
        circle(cx - 5, cy - 4, 4, COOKIE_D)
        circle(cx + 5, cy + 3, 3, COOKIE_D)
    for cx, cy in ((560, 430), (578, 300), (700, 250), (628, 250)):
        circle(cx, cy, 5, COOKIE_D)
        circle(cx + 14, cy + 10, 4, COOKIE)
    # crumbs on counter and floor
    for cx, cy, cr in ((520, 566, 4), (556, 572, 3), (430, 570, 4), (196, 946, 4),
                      (330, 962, 3), (500, 972, 4), (700, 968, 3), (392, 930, 3)):
        circle(cx, cy, cr, COOKIE_D)


# ------------------------------------------------------------- png output
def downscale():
    O = bytearray(OW * OW * 3)
    row = W * 3
    for y in range(OW):
        r0 = buf[(2 * y) * row:(2 * y + 1) * row]
        r1 = buf[(2 * y + 1) * row:(2 * y + 2) * row]
        o = bytearray(OW * 3)
        for x in range(OW):
            i = x * 6
            j = x * 3
            o[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
            o[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
            o[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
        O[y * OW * 3:(y + 1) * OW * 3] = o
    return O


def write_png(path, px, w, h):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += px[y * w * 3:(y + 1) * w * 3]

    def chunk(t, d):
        return (struct.pack('>I', len(d)) + t + d +
                struct.pack('>I', binascii.crc32(t + d) & 0xffffffff))

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    background()
    floor_details()
    counter()
    counter_props()
    dog_body()
    ladder()
    dog_head()
    flying_snacks()
    raccoon()

    px = downscale()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "entry.png")
    n = write_png(path, px, OW, OW)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass
    print(n)


if __name__ == "__main__":
    main()
