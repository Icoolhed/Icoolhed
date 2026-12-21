"""The slices below the hero, top to bottom. Each project is a place in the same world.

  shore      Datorvakt     a lighthouse keeping watch over the bay
  house      Loopline, Jarvis, isak-sandbox    the rooms dug out under the cabin
  abyss      Abyss         a creature made of notes, changing shape
  formcraft  Formcraft     a submarine whose window is a form filling itself in
  seabed     contributions the last 12 months, one point per week

The rock and water come from backdrop.py and hold still; only what is drawn
here moves, and it keeps clear of the seams between the slices.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from backdrop import SLICES, W, WATERLINE, backdrop, cliff
from github_data import summarize
from hero import precipitation
from pixel import BLUE, BONE, EMBER, INK, NAVY, NIGHT, SAND, Canvas, apng, fbm, hash01, ramp, scatter, threshold
from sky import light_for

TAU = 2 * math.pi
MARGIN = 18  # left edge of the text, the same as the hero's


def _box(c: Canvas, x: int, y: int, w: int, h: int, colour: int) -> None:
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            c.set(xx, yy, colour)


def _frame(c: Canvas, x: int, y: int, w: int, h: int, colour: int) -> None:
    _box(c, x, y, w, 1, colour)
    _box(c, x, y + h - 1, w, 1, colour)
    _box(c, x, y, 1, h, colour)
    _box(c, x + w - 1, y, 1, h, colour)


def _title(c: Canvas, project: dict, x: int, y: int, size: int = 2) -> None:
    c.text(project["name"], x, y, BONE, size=size, outline=INK)
    c.text(project["line"], x + (size > 1), y + 7 * size + 4, SAND, outline=INK)


# --- shore: Datorvakt ---------------------------------------------------------------
TOWER_X, LAMP_Y, SKERRY_Y = 206, 22, 50  # local rows


def _skerry(c: Canvas) -> None:
    for x in range(TOWER_X - 24, TOWER_X + 25):
        top = SKERRY_Y + ((x - TOWER_X) / 9.5) ** 2 + 3 * (fbm(x / 5.0, seed=231) - 0.5)
        for y in range(int(top), SKERRY_Y + 8):
            c.set(x, y, ramp(0.75 - (y - top) / 7, [INK, NIGHT, BLUE], x, y))


def _tower(c: Canvas, lit: bool) -> None:
    for y in range(LAMP_Y + 3, SKERRY_Y + 1):
        half = 2 + (y - LAMP_Y) // 12
        for x in range(TOWER_X - half, TOWER_X + half + 1):
            c.set(x, y, EMBER if ((y - LAMP_Y) // 6) % 2 else BONE)
        c.set(TOWER_X + half, y, NIGHT)
    _box(c, TOWER_X - 4, LAMP_Y + 2, 9, 1, INK)
    _box(c, TOWER_X - 2, LAMP_Y - 2, 5, 4, BONE if lit else SAND)
    for k in range(3):
        _box(c, TOWER_X - 2 + k, LAMP_Y - 3 - k, 5 - 2 * k, 1, INK)


def _beam(c: Canvas, turn: float, power: float) -> None:
    """Two beams, seen from the side: long when they point across, short when they face us."""
    side, toward = math.cos(turn), math.sin(turn)
    y0 = SLICES["shore"][0]
    land = [cliff(y0 + y) + 3 for y in range(SKERRY_Y)]  # the rock stops the light
    flat = abs(side)
    reach = 14 + 190 * flat
    widen = 0.05 + 0.26 * (1 - flat) ** 2
    flare = max(0.0, toward) ** 8
    for x in range(W):
        d = abs(x - TOWER_X)
        if not 0 < d <= reach:
            continue
        strong = 1.0 if (x > TOWER_X) == (side >= 0) else 0.5
        for y in range(8, SKERRY_Y):
            across = 1 - abs(y - LAMP_Y) / (1.5 + d * widen)
            if across <= 0 or x > land[y]:
                continue
            mist = 0.5 + fbm(x / 20.0, y / 5.0, seed=77)
            tone = power * strong * (1 - d / reach) ** 0.8 * across ** 1.2 * (0.3 + 0.7 * flat) * mist
            if tone > threshold(x, y):
                c.px[y][x] = BONE if tone > 0.75 else SAND if tone > 0.3 else BLUE
    if flare > 0.05:
        for y in range(8, SKERRY_Y):
            for x in range(TOWER_X - 20, TOWER_X + 21):
                glow = flare * power * max(0.0, 1 - math.hypot(x - TOWER_X, y - LAMP_Y) / 18) ** 1.4
                if glow > threshold(x, y):
                    c.px[y][x] = BONE if glow > 0.5 else SAND


def shore(ctx: dict, light, projects: dict) -> bytes:
    frames_n = 60
    base = backdrop("shore", light)
    _skerry(base)
    _shaft(base, SLICES["shore"][0])
    bay = [(int(u * 232), 12 + int(v * 50), i) for i, (u, v) in enumerate(scatter(80, 2, seed=7))]
    power = 1.0 if light.dark else 0.45
    cond = ctx.get("cond") or {}
    cut = WATERLINE - SLICES["shore"][0]
    land = [math.ceil(cliff(SLICES["shore"][0] + y)) for y in range(base.h)]
    words = Canvas(W, base.h, fill=-1)
    _title(words, projects["datorvakt"], MARGIN, 30)
    frames = []
    for f in range(frames_n):
        c = base.copy()
        for x, y, i in bay:  # glitter
            if math.sin(TAU * (f / frames_n * (1 + i % 3) + hash01(i, 243))) > 0.8 and c.px[y][x] != INK:
                _box(c, x, y, 2 + i % 3, 1, BONE if light.elev > 0 else BLUE)
        turn = TAU * f / frames_n
        _beam(c, turn, power)
        _tower(c, abs(math.cos(turn)) < 0.5)
        precipitation(c, cond, f, frames_n)
        for y, edge in enumerate(land):  # rain and snow stop at the rock and the water
            edge = edge if y < cut else 0
            c.px[y][edge:] = base.px[y][edge:]
        _lay(c, words)
        frames.append(c)
    return apng(frames, 130)


def _lay(c: Canvas, layer: Canvas) -> None:
    for row, over in zip(c.px, layer.px):
        for x, v in enumerate(over):
            if v >= 0:
                row[x] = v


# --- house: the rooms under the cabin ------------------------------------------------
# room -> x, y (global), width, height
ROOMS = {"jarvis": (238, 263, 104, 34), "loopline": (124, 324, 104, 42), "isak-sandbox": (238, 324, 104, 42)}


def _shaft(c: Canvas, y0: int) -> None:
    """The way down from the cabin: a ladder, a short tunnel and two more ladders."""
    for x, y, w, h in ((299, 140, 8, 92), (299, 222, 41, 11), (332, 222, 8, 41), (332, 297, 8, 27), (228, 351, 10, 15)):
        _box(c, x, y - y0, w, h, INK)
    _box(c, 299, 232 - y0, 33, 1, BLUE)
    for x, top, bottom in ((299, 140, 232), (332, 233, 296), (332, 297, 365)):
        for y in range(top, bottom):
            if y0 <= y < y0 + c.h:
                c.set(x + 1, y - y0, NAVY)
                c.set(x + 6, y - y0, NAVY)
                if y % 4 == 0:
                    _box(c, x + 1, y - y0, 6, 1, BLUE)


def stockholm_hour(when: datetime) -> int:
    """Local hour, with the EU's summer time worked out by hand so no tz database is needed."""
    def last_sunday(month: int) -> datetime:
        d = when.replace(month=month, day=31, hour=1, minute=0, second=0, microsecond=0)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    summer = last_sunday(3) <= when < last_sunday(10)
    return (when + timedelta(hours=2 if summer else 1)).hour


def _wall(c: Canvas, room: tuple, y0: int, lamp: tuple[float, float], power: float, colours: list) -> None:
    rx, ry, rw, rh = room
    for y in range(ry, ry + rh):
        for x in range(rx, rx + rw):
            d = math.hypot(x - rx - lamp[0], (y - ry - lamp[1]) * 1.3)
            c.set(x, y - y0, ramp(power * max(0.0, 1 - d / 74), colours, x, y))
    _box(c, rx, ry + rh - y0, rw, 1, BLUE)  # the floor


def _person(c: Canvas, x: int, floor: int, f: int) -> None:
    """Sitting, facing left; the hands move."""
    _box(c, x + 1, floor - 17, 4, 4, SAND)       # head
    _box(c, x + 1, floor - 18, 5, 2, INK)        # hair
    _box(c, x + 5, floor - 17, 1, 3, INK)
    _box(c, x + 1, floor - 13, 5, 7, BLUE)       # jumper
    _box(c, x - 3, floor - 11 + (f // 3) % 2, 4, 1, SAND)
    _box(c, x - 1, floor - 6, 6, 2, NAVY)        # legs
    _box(c, x - 1, floor - 6, 2, 6, NAVY)
    _box(c, x + 6, floor - 13, 1, 9, BONE)       # chair
    _box(c, x + 1, floor - 4, 6, 1, BLUE)
    _box(c, x + 3, floor - 3, 1, 3, BLUE)


def _studio(c: Canvas, x: int, floor: int, p: float, on: bool) -> None:
    """Loopline: a track playing on the desk, between two speakers."""
    _box(c, x + 5, floor - 12, 74, 2, BLUE)
    for leg in (8, 74):
        _box(c, x + leg, floor - 10, 2, 10, NAVY)
    _box(c, x + 20, floor - 35, 44, 21, INK)
    _frame(c, x + 20, floor - 35, 44, 21, BLUE)
    _box(c, x + 40, floor - 14, 4, 2, BLUE)
    head = int(p * 40)
    for i in range(20):
        beat = 0.55 + 0.45 * math.sin(TAU * ((1 + i % 3) * p + hash01(i, 3))) if on else 0.5
        half = int(1 + 7 * (0.3 + 0.7 * abs(math.sin(i * 0.5) * math.cos(i * 0.23))) * beat)
        _box(c, x + 22 + i * 2, floor - 25 - half, 1, 2 * half, (SAND if i * 2 <= head else NAVY) if on else NIGHT)
    kick = on and (p * 16) % 1 < 0.35
    for sx in (8, 66):
        _box(c, x + sx, floor - 28, 10, 16, INK)
        _frame(c, x + sx, floor - 28, 10, 16, NAVY)
        _box(c, x + sx + 4, floor - 25, 2, 2, SAND)
        r = 3 if kick else 2
        _box(c, x + sx + 5 - r, floor - 18 - r, 2 * r, 2 * r, EMBER)
        _box(c, x + sx + 4, floor - 19, 2, 2, INK)


def _study(c: Canvas, x: int, floor: int, p: float) -> None:
    """Jarvis: notes leave the shelf one by one and end up in the thing that reads them."""
    for shelf in range(3):
        y = floor - 1 - shelf * 10
        _box(c, x + 4, y, 34, 1, BLUE)
        sx = x + 5
        i = 0
        while sx < x + 36:
            w, h = 1 + int(hash01(shelf, i, 5) * 3), 5 + int(hash01(shelf, i, 6) * 3)
            _box(c, sx, y - h, min(w, x + 37 - sx), h, (NAVY, BLUE, SAND, EMBER, NAVY, BONE)[int(hash01(shelf, i, 7) * 6)])
            sx += w + (hash01(shelf, i, 8) > 0.7)
            i += 1
    cx, cy = x + 72, floor - 17
    for y in range(cy - 15, cy + 16):
        for xx in range(cx - 17, cx + 18):
            d = math.hypot(xx - cx, y - cy)
            if d <= 15:
                ring = 0.5 + 0.5 * math.sin(d * 0.9 - TAU * 3 * p)
                tone = (1 - d / 15) ** 0.9 * (0.45 + 0.55 * ring) if d > 4 else 1.0
                if tone > threshold(xx, y) * 0.9:
                    c.set(xx, y, ramp(tone, [NAVY, BLUE, BONE], xx, y))
    for k in range(5):
        q = (p * 2 + k / 5) % 1
        sy = floor - 6 - (k % 3) * 10
        nx = x + 38 + q * 22
        ny = sy + (cy - sy) * q - 5 * math.sin(math.pi * q)
        _box(c, int(nx), int(ny), 2, 2, BONE)


def _servers(c: Canvas, x: int, floor: int, p: float) -> None:
    """isak-sandbox: three racks. The middle one goes down, smokes, and comes back."""
    for rack in range(3):
        rx = x + 3 + rack * 25
        _box(c, rx, floor - 36, 22, 36, INK)
        _frame(c, rx, floor - 36, 22, 36, BLUE)
        for u in range(6):
            uy = floor - 33 + u * 5 + (u > 2)
            _box(c, rx + 2, uy, 18, 4, NIGHT)
            for led in range(4):
                on = hash01(int(p * 24), rack, u, led) > 0.35
                colour = SAND if on else NAVY
                if rack == 1 and 0.3 < p < 0.8:
                    back = (p - 0.62) / 0.18 * 6
                    colour = SAND if back > 6 - u else (EMBER if led == 0 and int(p * 48) % 2 else NIGHT)
                _box(c, rx + 3 + led * 3, uy + 1, 2, 2, colour)
    if 0.32 < p < 0.66:
        for k in range(5):
            age = ((p - 0.32) * 9 + k / 5) % 1
            c.set(x + 39 + int(3 * math.sin(age * 6 + k)), int(floor - 37 - age * 5), BLUE)


def _fish(c: Canvas, p: float) -> None:
    """A small shoal that swims in from the left, turns and leaves again."""
    a = TAU * p
    for i in range(11):
        lag = a - 0.16 * hash01(i, 251) * 4
        x = 46 + 34 * math.cos(lag) + 22 * (hash01(i, 252) - 0.5)
        y = 44 + 13 * math.sin(lag) + 20 * (hash01(i, 253) - 0.5)
        way = -1 if math.sin(lag) > 0 else 1
        x, y = int(x), int(y)
        _box(c, x - 1, y, 3, 1, BONE if i % 4 else EMBER)
        c.set(x - 2 * way, y - 1, BLUE)
        c.set(x - 2 * way, y + 1, BLUE)


def house(ctx: dict, light, projects: dict) -> bytes:
    frames_n = 96
    y0 = SLICES["house"][0]
    hour = stockholm_hour(ctx["when"])
    where = "isak-sandbox" if 8 <= hour < 17 else "loopline" if 17 <= hour < 23 else None
    base = backdrop("house", light)
    _shaft(base, y0)
    warm = [INK, NIGHT, EMBER, SAND]
    _wall(base, ROOMS["loopline"], y0, (86, 5), 0.62 if where == "loopline" else 0.36, warm)
    _wall(base, ROOMS["jarvis"], y0, (72, 16), 0.75, [INK, NIGHT, NAVY])
    _wall(base, ROOMS["isak-sandbox"], y0, (86, 5), 0.62 if where == "isak-sandbox" else 0.6,
          warm if where == "isak-sandbox" else [INK, NIGHT, NAVY])
    _shaft_ends(base, y0)
    if where:  # the lamp over whoever is down there
        lx, ly = ROOMS[where][0] + 86, ROOMS[where][1] - y0
        _box(base, lx, ly, 1, 4, BLUE)
        _box(base, lx - 2, ly + 4, 5, 2, BONE)
    for slug, (x, y, _, _) in ROOMS.items():
        base.text(projects[slug]["name"], x + 1, y - y0 - 19, BONE, outline=INK)
        base.text(projects[slug]["line"], x + 1, y - y0 - 10, SAND, outline=INK)
    floor = {slug: y + h - y0 for slug, (_, y, _, h) in ROOMS.items()}
    frames = []
    for f in range(frames_n):
        p = f / frames_n
        c = base.copy()
        _fish(c, p)
        _studio(c, ROOMS["loopline"][0], floor["loopline"], p, where == "loopline")
        _study(c, ROOMS["jarvis"][0], floor["jarvis"], p)
        _servers(c, ROOMS["isak-sandbox"][0], floor["isak-sandbox"], p)
        if where:
            _person(c, ROOMS[where][0] + (88 if where == "loopline" else 82), floor[where], f)
        frames.append(c)
    return apng(frames, 120)


def _shaft_ends(c: Canvas, y0: int) -> None:
    """The ladders carry on through the rooms down to their floors."""
    for top, bottom in ((263, 297), (324, 366)):
        for y in range(top, bottom):
            c.set(333, y - y0, NAVY)
            c.set(338, y - y0, NAVY)
            if y % 4 == 0:
                _box(c, 333, y - y0, 6, 1, BLUE)


# --- abyss: the vault as particles ----------------------------------------------------
NOTES = 760
PLACE = scatter(NOTES, 6, seed=3)


def _jellyfish(i: int, p: float) -> tuple[float, float, float]:
    u, v = PLACE[i][:2]
    pulse = math.sin(TAU * 4 * p)
    if i % 5 < 3:  # the bell
        a = TAU * v + TAU * p
        h = u if i % 5 else 1.0  # a fifth of them mark the rim
        r = (46 + 4 * pulse) * math.sqrt(max(0.0, 1 - (1 - h) ** 2))
        return r * math.cos(a), -54 + (42 - 3 * pulse) * h + 7 * math.sin(a) * h, math.sin(a)
    arm = i % 9
    s = u
    x = (arm - 4) * 9.0 * (1 - 0.3 * s) + 7 * s * math.sin(TAU * (1.1 * s - 2 * p) + arm * 0.8)
    return x, -8 + s * (50 + 22 * PLACE[arm][2]), 0.2 - s


def _saturn(i: int, p: float) -> tuple[float, float, float]:
    u, v = PLACE[i][2:4]
    if i % 5 < 2:  # the planet
        z = 2 * u - 1
        a = TAU * v + TAU * p
        r = 28 * math.sqrt(1 - z * z)
        x, y, depth = r * math.cos(a), 28 * z, math.sin(a)
    else:
        a = TAU * v + TAU * p * (2 if u > 0.4 else 1)
        r = 40 + 23 * u + (4 if u > 0.55 else 0)
        x, y, depth = r * math.cos(a), r * 0.26 * math.sin(a), math.sin(a)
        if depth < 0 and abs(x) < 28 and abs(y) < 24:
            depth = -2  # behind the planet
    tilt = -0.32
    return x * math.cos(tilt) - y * math.sin(tilt), x * math.sin(tilt) + y * math.cos(tilt), depth


def _galaxy(i: int, p: float) -> tuple[float, float, float]:
    u = PLACE[i][4] ** 0.8
    a = (i % 2) * math.pi + 5.2 * u + 0.9 * (PLACE[i][5] - 0.5) * (1.3 - u) + TAU * p
    r = 3 + 62 * u
    return r * math.cos(a), r * 0.52 * math.sin(a) + 4 * (PLACE[i][0] - 0.5), math.sin(a)


def _creature(i: int, p: float) -> tuple[float, float, float]:
    """Where note i is at time p: holding one shape, or on its way to the next."""
    shapes = (_jellyfish, _saturn, _galaxy)
    k = p * 3
    now = int(k) % 3
    t = (k - int(k) - 0.62 - 0.12 * PLACE[i][5]) / 0.26
    a = shapes[now](i, p)
    if t <= 0:
        return a
    b = shapes[(now + 1) % 3](i, p)
    t = min(1.0, t)
    t = t * t * (3 - 2 * t)
    swirl = 16 * math.sin(math.pi * t)
    turn = TAU * PLACE[i][1]
    return (a[0] + (b[0] - a[0]) * t + swirl * math.cos(turn),
            a[1] + (b[1] - a[1]) * t + swirl * math.sin(turn), a[2] + (b[2] - a[2]) * t)


def abyss(ctx: dict, light, projects: dict) -> bytes:
    frames_n = 150
    base = backdrop("abyss", light)
    cx, cy = 258, 78
    for u, v in scatter(70, 2, seed=5):  # drifting specks that never quite formed anything
        x, y = int(u * 330), 34 + int(v * 110)
        base.set(x, y, NAVY)
    _title(base, projects["abyss"], MARGIN, 58, size=3)
    frames = []
    for f in range(frames_n):
        p = f / frames_n
        c = base.copy()
        spots = [_creature(i, p) for i in range(NOTES)]
        for i, (x, y, depth) in sorted(enumerate(spots), key=lambda s: s[1][2]):
            px, py = int(cx + x), int(cy + y)
            if not 3 <= py < c.h - 3 or depth <= -1.9:
                continue
            pick = (i * 0.618034) % 1
            colour = BONE if pick < 0.38 else SAND if pick < 0.55 else EMBER if pick < 0.64 else BLUE
            if depth < -0.35:
                colour = NAVY if pick > 0.3 else BLUE
            c.set(px, py, colour)
            if i % 23 == 0 and depth > -0.35:  # the notes with the most links
                _box(c, px, py, 2, 2, colour)
        frames.append(c)
    return apng(frames, 100)


# --- formcraft: the submarine ---------------------------------------------------------
def _submarine(c: Canvas, ox: int, oy: int, f: int, frames_n: int) -> None:
    rx, ry = 60, 29
    for y in range(-ry, ry + 1):
        for x in range(-rx, rx + 1):
            d = (abs(x) / rx) ** 2.6 + (abs(y) / ry) ** 2.6
            if d <= 1:
                tone = 0.62 - 0.55 * y / ry - 0.25 * d
                c.set(ox + x, oy + y, ramp(tone, [NIGHT, EMBER, SAND, SAND, BONE], ox + x, y + 64))
    for y in range(12):  # conning tower and periscope
        _box(c, ox - 14 - y // 4, oy - ry - 11 + y, 26 + y // 2, 1, SAND if y > 1 else BONE)
    _box(c, ox + 2, oy - ry - 19, 2, 8, BLUE)
    _box(c, ox + 2, oy - ry - 19, 6, 2, BLUE)
    for k in range(12):  # tail fins
        _box(c, ox - rx - 7 + k // 2, oy - 14 + k, 6, 1, EMBER)
        _box(c, ox - rx - 7 + k // 2, oy + 14 - k, 6, 1, EMBER)
    blade = (11, 8, 4, 8)[f % 4]
    _box(c, ox - rx - 10, oy - blade, 2, 2 * blade + 1, BLUE)
    _box(c, ox + rx - 1, oy + 3, 5, 6, BONE)  # headlamp

    wx, wy, ww, wh = ox - 41, oy - 20, 84, 41  # the window
    _box(c, wx - 2, wy - 1, ww + 4, wh + 2, NAVY)
    _box(c, wx - 1, wy - 2, ww + 2, wh + 4, NAVY)
    _box(c, wx, wy, ww, wh, INK)
    beat = f * 30 // frames_n
    for row in range(2):
        y = wy + 4 + row * 12
        _frame(c, wx + 5, y, ww - 10, 9, BLUE)
        typed = max(0, min((11, 8)[row], beat - row * 11))
        for k in range(typed):
            _box(c, wx + 8 + k * 6, y + 3, 4, 3, BONE)
        if row * 11 <= beat < row * 11 + 11 and f % 6 < 3:
            _box(c, wx + 8 + typed * 6, y + 2, 1, 5, SAND)
    y = wy + 29
    _frame(c, wx + 5, y, 9, 9, BLUE)
    if beat >= 21:
        for dx, dy in ((2, 4), (3, 5), (4, 4), (5, 3), (6, 2)):
            c.set(wx + 5 + dx, y + dy, SAND)
            c.set(wx + 5 + dx, y + dy + 1, SAND)
    sent = beat >= 24
    _box(c, wx + 47, y, 32, 9, EMBER if sent else NIGHT)
    c.text("send", wx + 52, y + 1, BONE if sent else BLUE)


def formcraft(ctx: dict, light, projects: dict) -> bytes:
    frames_n = 80
    base = backdrop("formcraft", light)
    ox, oy = 98, 56
    for y in range(oy, base.h):  # the headlamp's cone, falling towards the sea floor
        for x in range(ox + 62, 340):
            d = x - ox - 62
            across = 1 - abs(y - (oy + 6 + 0.16 * d)) / (3 + 0.17 * d)
            tone = max(0.0, across) ** 0.8 * (1 - d / 190) * 0.75 if d < 190 else 0
            if tone > threshold(x, y):
                base.px[y][x] = BLUE if tone > 0.45 else NAVY
    _title(base, projects["formcraft"], 200, 22)
    frames = []
    for f in range(frames_n):
        c = base.copy()
        bob = round(1.4 * math.sin(TAU * f / frames_n))
        _submarine(c, ox, oy + bob, f, frames_n)
        for k in range(7):  # bubbles from the propeller
            q = (f / frames_n * 2 + k / 7) % 1
            x, y = int(24 - 8 * q + 3 * math.sin(9 * q + k)), int(52 - 44 * q)
            _box(c, x, y, 2 if k % 3 == 0 else 1, 2 if k % 3 == 0 else 1, BLUE)
        frames.append(c)
    return apng(frames, 130)


# --- seabed: the contribution graph ----------------------------------------------------
LEFT, RIGHT, GROUND, PEAK = 12, 340, 94, 60
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def _curve(values: list[float]) -> list[float]:
    """Cosine-interpolate one value per week into one height per pixel column."""
    span = (RIGHT - LEFT) / max(1, len(values) - 1)
    out = []
    for x in range(W):
        p = min(max((x - LEFT) / span, 0.0), len(values) - 1.0)
        i = min(int(p), len(values) - 2)
        t = (1 - math.cos((p - i) * math.pi)) / 2
        out.append(values[i] * (1 - t) + values[i + 1] * t)
    return out


def seabed(ctx: dict, light, projects: dict) -> bytes | None:
    """Height is the square root of the week's count, so a quiet week still shows next to a busy one."""
    data = ctx.get("data")
    if not data:
        return None
    s = summarize(data)
    weeks = s["weeks"]
    if len(weeks) < 2:
        return None
    top = max(1, max(w["count"] for w in weeks))
    front = [math.sqrt(w["count"] / top) for w in weeks]
    kernel = (1, 2, 3, 2, 1)  # the hills behind are the same weeks, blurred
    back = [sum(k * front[min(max(i + j - 2, 0), len(front) - 1)] for j, k in enumerate(kernel)) / 9
            for i in range(len(front))]
    c = backdrop("seabed", light)
    for x, v in enumerate(_curve(back)):
        crest = int(GROUND - 3 - 3 * fbm(x / 18.0, seed=63) - v * (PEAK + 8))
        for y in range(crest, GROUND):
            c.px[y][x] = ramp(0.2 + 0.6 * (1 - (y - crest) / max(1, GROUND - crest)), [INK, NIGHT, NAVY], x, y)
    for x, v in enumerate(_curve(front)):
        crest = int(GROUND - v * PEAK)
        for y in range(crest, c.h):
            if y >= GROUND:
                c.px[y][x] = ramp(0.55 * (1 - (y - GROUND) / (c.h - GROUND)), [INK, NIGHT, NAVY], x, y)
                continue
            lit = 1 - (y - crest) / max(1, GROUND - crest)
            grain = 0.25 * (fbm(x / 9.0, y / 4.0, seed=61) - 0.5)
            c.px[y][x] = ramp(0.15 + 0.85 * lit ** 1.5 + grain, [NIGHT, NAVY, EMBER, SAND, BONE], x, y)
    span = (RIGHT - LEFT) / (len(weeks) - 1)
    seen = None
    for i, w in enumerate(weeks):
        d = date.fromisoformat(w["start_date"])
        if d.month != seen and (seen is not None or d.day <= 7):
            x = int(LEFT + i * span)
            if x + 17 < W:
                c.text(MONTHS[d.month - 1], x, GROUND + 7, BLUE, outline=INK)
        seen = d.month
    c.text(f"{s['total']:,} contributions", MARGIN, 26, BONE, outline=INK)
    c.text("last 12 months, one point per week", MARGIN, 37, SAND, outline=INK)

    # Sparks rise from the weeks that had something in them, more from the busy ones.
    vents = [(int(LEFT + i * span), v) for i, v in enumerate(front) if v > 0.12]
    frames_n = 48
    frames = []
    for f in range(frames_n):
        frame = c.copy()
        for n in range(26 if vents else 0):
            x, v = vents[int(hash01(n, 361) * len(vents))]
            q = (f / frames_n + hash01(n, 362)) % 1
            if q > 0.35 + 0.65 * v:
                continue
            frame.set(int(x + 4 * math.sin(5 * q + n)), int(GROUND - v * PEAK - 2 - 26 * q),
                      SAND if q < 0.25 else EMBER if q < 0.55 else NAVY)
        frames.append(frame)
    return apng(frames, 140)


def render(ctx: dict) -> dict:
    light = light_for(ctx)
    projects = {p["slug"]: p for p in ctx["content"]["projects"]}
    out = {}
    for name, draw in (("shore", shore), ("house", house), ("abyss", abyss),
                       ("formcraft", formcraft), ("seabed", seabed)):
        png = draw(ctx, light, projects)
        if png:
            out[f"{name}.png"] = png
    return out
