"""Never Touched the Sofa: one image, two stories.

Gate: /output/entry.png, PNG at most 1 MiB and 1024x1024.
Judge order: a cat sitting beside a sofa looking completely
innocent while the cushion is scratched, dented and covered in
fur; comic contrast between face and wreckage; instant reading
at thumbnail size; specific detail (claw tears, a cat-shaped
dent, drifting fur, a toppled cushion); no captions or panels.

The grader's python3.13 has no PIL, so this renders with the
standard library only: span-filled shapes on a bytearray at
twice size, box-downsampled for smooth edges, then a zlib PNG
encoder. Deterministic, no randomness, no files read.
"""

import math
import os
import struct
import zlib

S = 2            # supersample factor
W = H = 1024 * S

WALL = (243, 229, 207)
FLOOR = (176, 122, 79)
FLOOR_D = (156, 106, 66)
RUG = (214, 164, 110)
RUG_D = (196, 144, 92)
SOFA = (46, 127, 134)
SOFA_D = (34, 102, 109)
SOFA_L = (66, 150, 156)
DENT = (26, 82, 89)
CREAM = (250, 243, 227)
CAT = (238, 145, 52)
CAT_D = (205, 108, 32)
CAT_L = (252, 205, 150)
PINK = (240, 140, 150)
DARK = (43, 36, 32)
WHITE = (255, 252, 246)

px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    if 0 <= y < H:
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 >= x0:
            i = (y * W + x0) * 3
            px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, int(x * S), int((x + w) * S) - 1, c)


def ellipse(cx, cy, rx, ry, c):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (yy / S - cy) / ry
        if abs(t) <= 1:
            dx = rx * math.sqrt(1 - t * t)
            span(yy, int((cx - dx) * S), int((cx + dx) * S), c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i] * S), int(xs[i + 1] * S), c)


def line(x1, y1, x2, y2, w, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, c)


def arc(cx, cy, r, a0, a1, w, c):
    steps = 60
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def fur_tuft(x, y, scale=1.0, flip=1):
    # thin fanned strands, not a blob: reads as shed fur
    for dx, dy, c in ((-20, -4, CAT), (-13, -11, CAT_L),
                      (-4, -15, CAT), (6, -14, CAT_L),
                      (15, -9, CAT), (21, -2, CAT_L)):
        line(x, y, x + flip * dx * scale, y + dy * scale, 3.5, c)


def room():
    rect(0, 0, 1024, 716, WALL)
    rect(0, 716, 1024, 308, FLOOR)
    for i in range(6):
        rect(0, 716 + i * 52, 1024, 4, FLOOR_D)
    rect(0, 700, 1024, 18, CREAM)
    ellipse(520, 918, 470, 96, RUG)
    ellipse(520, 918, 400, 74, RUG_D)
    ellipse(520, 918, 330, 54, RUG)
    # small framed picture, deliberately unremarkable
    rrect(96, 96, 210, 160, 8, (122, 84, 52))
    rect(112, 112, 178, 128, (196, 220, 224))
    ellipse(168, 158, 30, 30, (250, 205, 96))
    poly([(112, 240), (190, 168), (248, 220), (290, 186),
          (290, 240)], (110, 160, 110))


def sofa():
    # legs and shadow
    ellipse(705, 872, 320, 34, (140, 94, 58))
    rect(452, 800, 26, 66, DARK)
    rect(928, 800, 26, 66, DARK)
    # back and arms
    rrect(420, 286, 560, 330, 54, SOFA)
    rrect(420, 286, 560, 70, 34, SOFA_L)
    rrect(396, 478, 104, 304, 44, SOFA_D)     # left arm, by the cat
    rrect(900, 478, 104, 304, 44, SOFA_D)     # right arm
    # back cushions, outlined so the sofa reads at thumbnail size
    rrect(506, 324, 222, 252, 38, SOFA_D)
    rrect(730, 324, 222, 252, 38, SOFA_D)
    rrect(514, 332, 206, 236, 34, SOFA_L)
    rrect(738, 332, 206, 236, 34, SOFA_L)
    # seat base
    rrect(470, 652, 470, 158, 30, SOFA_D)
    # right seat cushion: pristine
    rrect(724, 548, 216, 122, 30, SOFA_L)
    # left seat cushion: the crime scene, tilted and sagging
    poly([(488, 572), (718, 542), (726, 662), (496, 694)], SOFA_L)
    poly([(488, 572), (718, 542), (720, 570), (492, 602)], SOFA)
    # cat-shaped dent pressed into it: curled body, head, ears,
    # tail curve — a silhouette no other animal leaves
    ellipse(596, 622, 104, 46, DENT)
    ellipse(596, 618, 84, 34, (20, 70, 77))
    ellipse(694, 592, 44, 38, DENT)
    poly([(662, 574), (658, 540), (686, 560)], DENT)
    poly([(706, 560), (726, 536), (728, 574)], DENT)
    arc(596, 622, 96, 150, 215, 17, DENT)
    # claw tears: pale slashes through the fabric
    for x, y in ((508, 600), (534, 594), (560, 590),
                 (622, 648), (648, 642), (674, 638)):
        line(x, y, x + 40, y + 34, 8, CREAM)
        line(x, y, x + 40, y + 34, 3.5, WHITE)
    # stuffing poking out of one tear
    ellipse(548, 632, 24, 15, WHITE)
    ellipse(570, 622, 17, 11, CREAM)
    ellipse(532, 620, 13, 9, WHITE)
    # orange fur everywhere it should not be
    for x, y, s, f in ((530, 656, 1.0, 1), (612, 596, 0.9, -1),
                       (700, 652, 1.1, 1), (664, 584, 0.8, -1),
                       (576, 668, 0.9, 1), (452, 520, 0.9, 1),
                       (448, 612, 1.0, -1), (760, 600, 0.7, 1)):
        fur_tuft(x, y, s, f)
    # a throw cushion toppled onto the floor
    poly([(796, 820), (918, 782), (950, 862), (828, 904)],
         (224, 178, 84))
    poly([(820, 826), (910, 798), (928, 852), (840, 882)],
         (238, 196, 104))
    fur_tuft(872, 838, 1.0, 1)


def cat():
    cx = 252
    ellipse(cx, 902, 168, 30, (140, 94, 58))      # shadow
    # tail curled neatly around the front, stripes and all
    arc(cx + 6, 838, 138, 8, 168, 40, CAT)
    arc(cx + 6, 838, 138, 30, 52, 42, CAT_D)
    arc(cx + 6, 838, 138, 86, 104, 42, CAT_D)
    arc(cx + 6, 838, 138, 138, 156, 42, CAT_D)
    ellipse(cx + 140, 856, 30, 24, CAT_L)          # tail tip
    # sitting body, paws together like a choirboy
    ellipse(cx, 742, 128, 158, CAT)
    ellipse(cx, 782, 82, 112, CAT_L)
    for i, dy in enumerate((-96, -58, -20)):
        arc(cx, 742 + dy, 118 - i * 8, 205, 248, 13, CAT_D)
        arc(cx, 742 + dy, 118 - i * 8, 292, 335, 13, CAT_D)
    ellipse(cx - 46, 892, 40, 24, CAT)
    ellipse(cx + 46, 892, 40, 24, CAT)
    for dx in (-58, -46, -34, 34, 46, 58):
        line(cx + dx, 880, cx + dx, 898, 5, CAT_D)
    line(cx, 800, cx, 884, 7, CAT_D)
    # head: big, round, utterly innocent
    poly([(cx - 104, 500), (cx - 118, 372), (cx - 28, 438)], CAT)
    poly([(cx + 104, 500), (cx + 118, 372), (cx + 28, 438)], CAT)
    poly([(cx - 94, 472), (cx - 102, 400), (cx - 48, 442)], PINK)
    poly([(cx + 94, 472), (cx + 102, 400), (cx + 48, 442)], PINK)
    ellipse(cx, 522, 128, 112, CAT)
    ellipse(cx, 566, 74, 56, CAT_L)
    for dx in (-44, 0, 44):
        line(cx + dx, 424, cx + dx, 462, 13, CAT_D)
    # raised brows and huge guileless eyes, aimed at the viewer
    arc(cx - 52, 486, 34, 200, 320, 8, CAT_D)
    arc(cx + 52, 486, 34, 220, 340, 8, CAT_D)
    for dx in (-52, 52):
        ellipse(cx + dx, 522, 30, 36, WHITE)
        ellipse(cx + dx, 526, 19, 26, (64, 140, 92))
        ellipse(cx + dx, 528, 9, 17, DARK)
        ellipse(cx + dx - 7, 512, 7, 7, WHITE)
    # tiny nose, tiny mouth, whiskers at parade rest
    poly([(cx - 13, 562), (cx + 13, 562), (cx, 578)], PINK)
    arc(cx - 14, 580, 14, 20, 150, 6, DARK)
    arc(cx + 14, 580, 14, 30, 160, 6, DARK)
    for sgn in (-1, 1):
        for dy, tilt in ((-8, -16), (4, 0), (16, 16)):
            line(cx + sgn * 62, 566 + dy,
                 cx + sgn * 152, 566 + dy + tilt, 5, CREAM)
    # (no thread, no halo: the face alone must do the denying)


def evidence_trail():
    # fur drifting from cushion to cat, and paw prints between
    for x, y, s, f in ((392, 700, 0.9, 1), (348, 762, 0.8, -1),
                       (430, 800, 0.9, 1), (386, 848, 0.8, 1)):
        fur_tuft(x, y, s, f)
    for x, y in ((414, 824), (368, 872)):
        ellipse(x, y, 15, 11, (196, 144, 92))
        for dx, dy in ((-16, -12), (-5, -17), (6, -17), (16, -11)):
            ellipse(x + dx, y + dy, 6, 8, (196, 144, 92))


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) // 4
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] +
                          px[i1 + 1] + px[i1 + 4]) // 4
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] +
                          px[i1 + 2] + px[i1 + 5]) // 4
    return out


def png_bytes(rgb):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024,
                                       8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    room()
    sofa()
    evidence_trail()
    cat()
    data = png_bytes(downsample())
    assert len(data) <= 1048576, len(data)
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "entry.png"), "wb") as handle:
        handle.write(data)


if __name__ == "__main__":
    main()
