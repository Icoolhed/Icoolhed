"""The world below the hero: bay, rock and water, in one shared coordinate system.

The README stacks hero.png and the slices from places.py edge to edge, so they
read as one tall picture. For the seams to meet, everything that does not move
is drawn here from the global y: 0 is the top of the hero, 140 its last row.
"""

from __future__ import annotations

from pixel import BLUE, BONE, INK, NAVY, NIGHT, Canvas, fbm, ramp, threshold

W = 360
# name -> (first global row, height)
SLICES = {
    "shore": (140, 100),
    "house": (240, 136),
    "abyss": (376, 150),
    "formcraft": (526, 100),
    "seabed": (626, 112),
}
FAR_SHORE = 147   # where the hero's near ridge meets the bay
WATERLINE = 206   # the bay is cut open here: above is its surface, below is the water itself
BOTTOM = 738

# Left edge of the rock the cabin stands on, as (global y, x).
CLIFF = [(140, 262), (150, 254), (190, 244), (206, 236), (240, 216), (272, 196), (302, 116), (330, 106),
         (368, 108), (386, 150), (404, 270), (424, 326), (470, 340), (560, 346), (738, 350)]


def cliff(y: int) -> float:
    for (y0, x0), (y1, x1) in zip(CLIFF, CLIFF[1:]):
        if y <= y1:
            t = (y - y0) / (y1 - y0)
            t = t * t * (3 - 2 * t)
            return x0 + (x1 - x0) * t + 13 * (fbm(y / 11.0, seed=201) - 0.5)
    return CLIFF[-1][1]


def _far_shore(x: int) -> float:
    return FAR_SHORE + 6 * (fbm(x / 24.0, seed=207) - 0.5)


def _bay(light, x: int, y: int) -> int:
    """The surface of the bay, seen from above: long flat streaks, brighter far out."""
    t = (y - FAR_SHORE) / (WATERLINE - FAR_SHORE)
    streak = fbm(x / 34.0, y / 1.6, seed=211) - 0.5
    return ramp(0.62 - 0.34 * t + 0.75 * streak * (1 - 0.4 * t), light.ramp("bay", x, y), x, y)


def _water(light, x: int, y: int) -> int:
    d = (y - WATERLINE) / (BOTTOM - WATERLINE)
    murk = 0.16 * (fbm(x / 40.0, y / 14.0, seed=217) - 0.5)
    tone = max(0.0, 1 - d / 0.62) ** 1.5 + murk
    # Shafts of light lean down from the surface and die out a little way down.
    shaft = max(0.0, fbm((x + 0.45 * y) / 13.0, seed=219) - 0.5) * 1.7 * max(0.0, 1 - d / 0.22)
    return ramp(tone + shaft, light.ramp("water", x, y), x, y)


def _rock(x: int, y: int, edge: float) -> int:
    strata = fbm(x / 26.0, (y + 5 * fbm(x / 40.0, seed=223)) / 4.0, seed=221)
    rim = max(0.0, 1 - (x - edge) / 5.0)
    settle = min(1.0, max(0.0, (y - 142) / 24.0))  # the hero ends in plain black
    return ramp(settle * (0.30 + 1.5 * (strata - 0.5) + 0.5 * rim), [INK, NIGHT, NAVY], x, y)


def backdrop(name: str, light) -> Canvas:
    y0, h = SLICES[name]
    c = Canvas(W, h)
    shore = [_far_shore(x) for x in range(W)]
    for row in range(h):
        y = y0 + row
        edge = cliff(y)
        for x in range(W):
            if x >= edge:
                colour = _rock(x, y, edge)
            elif y < shore[x]:
                colour = INK
            elif y < WATERLINE:
                colour = _bay(light, x, y)
            elif y == WATERLINE:
                colour = BONE if threshold(x, y) < 0.55 else BLUE
            else:
                colour = _water(light, x, y)
            c.px[row][x] = colour
    return c
