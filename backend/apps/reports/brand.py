"""Geometry of the Satyapan hexagon mark, shared by the HTML and PDF reports (same shape as the web app's BrandLogo).

Coordinates are SVG-style (0..100, y down). Two ivory and two coral segments of a hexagon, separated by four cuts that are
shifted off the centre (a pinwheel), around a rotated carbon core holding a check mark."""
import math

CORAL, IVORY, CARBON = "#F47A59", "#F4EEE7", "#0F1114"
C, OFF = 50.0, 9.0
CUTS = [-70, 20, 110, 200]


def _r(d):
    return math.radians(d)


def hexagon() -> list[tuple[float, float]]:
    return [(C + 43 * math.cos(_r(-90 + i * 60)), C + 43 * math.sin(_r(-90 + i * 60))) for i in range(6)]


def cut(a: float) -> tuple[tuple[float, float], tuple[float, float]]:
    sx, sy = C + OFF * math.cos(_r(a + 90)), C + OFF * math.sin(_r(a + 90))
    return (sx, sy), (sx + 90 * math.cos(_r(a)), sy + 90 * math.sin(_r(a)))


def region(i: int) -> list[tuple[float, float]]:
    a, b = CUTS[i], CUTS[(i + 1) % 4] + (360 if i == 3 else 0)
    (sa, ea), (sb, eb) = cut(a), cut(b)
    mid = (C + 120 * math.cos(_r((a + b) / 2)), C + 120 * math.sin(_r((a + b) / 2)))
    return [(C, C), sa, ea, mid, eb, sb]


def core(half: float) -> list[tuple[float, float]]:
    r = _r(14)
    return [(C + dx * math.cos(r) - dy * math.sin(r), C + dx * math.sin(r) + dy * math.cos(r)) for dx, dy in ((-half, -half), (half, -half), (half, half), (-half, half))]


CHECK = [(40.5, 50.5), (47, 57), (60.5, 43.5)]
SEGMENT_COLOURS = [CORAL, IVORY, CORAL, IVORY]


def _pts(ps):
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in ps)


def svg_mark(size: int = 64, brackets: bool = True, uid: str = "lm", tile: bool = False) -> str:
    """Standalone SVG markup of the mark (transparent gaps, so it works on any background)."""
    clips = "".join(f"<clipPath id='{uid}q{i}'><polygon points='{_pts(region(i))}'/></clipPath>" for i in range(4))
    gaps = "".join(f"<line x1='{s[0]:.2f}' y1='{s[1]:.2f}' x2='{e[0]:.2f}' y2='{e[1]:.2f}'/>" for s, e in (cut(a) for a in CUTS))
    hx = _pts(hexagon())
    segs = "".join(f"<polygon clip-path='url(#{uid}q{i})' points='{hx}' fill='{c}' stroke='{c}'/>" for i, c in enumerate(SEGMENT_COLOURS))
    hole = _pts(core(19))
    body = (f"<defs>{clips}<mask id='{uid}m' maskUnits='userSpaceOnUse' x='-20' y='-20' width='140' height='140'>"
            f"<rect x='-20' y='-20' width='140' height='140' fill='#fff'/><g stroke='#000' stroke-width='4.5'>{gaps}</g>"
            f"<polygon points='{hole}' fill='#000' stroke='#000' stroke-width='3' stroke-linejoin='round'/></mask></defs>"
            f"<g mask='url(#{uid}m)' stroke-width='7' stroke-linejoin='round'>{segs}</g>"
            f"<polygon points='{_pts(core(16))}' fill='{CARBON}' stroke='{CARBON}' stroke-width='3' stroke-linejoin='round'/>"
            f"<polyline points='{_pts(CHECK)}' fill='none' stroke='{IVORY}' stroke-width='4.6' stroke-linecap='round' stroke-linejoin='round'/>")
    if brackets:
        body += ("<g fill='none' stroke-width='4' stroke-linecap='round'><path d='M-8 12 V-8 H12' stroke='#F4EEE7' stroke-opacity='.75'/>"
                 "<path d='M88 -8 H108 V12' stroke='#8A8F93'/><path d='M-8 88 V108 H12' stroke='#8A8F93'/><path d='M88 108 H108 V88' stroke='#8A8F93'/></g>")
    if tile:
        return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100' width='{size}' height='{size}'><rect width='100' height='100' rx='22' fill='{CARBON}'/>"
                f"<g transform='translate(9 9) scale(.82)'>{body}</g></svg>")
    vb = "-14 -14 128 128" if brackets else "0 0 100 100"
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='{vb}' width='{size}' height='{size}' role='img' aria-label='Satyapan'>{body}</svg>"
