"""Route maps for brochures: inline SVG showing where a trip goes from the home base.

Land and borders come from Natural Earth (public domain) via the world-atlas package,
downloaded once into data/ and git-ignored. Straight lines and great-circle distances
only; travel times come from the brochure's own research.
Standard library only.
"""
import html
import json
import math
import urllib.request
from pathlib import Path

ATLAS_URL = "https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json"
ATLAS = Path(__file__).resolve().parent.parent / "data" / "countries-50m.json"
USER_AGENT = "tripster/2.0 (personal trip planning)"

# Labels for the region's countries and waters: (text, lng, lat, kind)
LABELS = [
    ("ARGENTINA", -61.2, -33.4, "country"), ("URUGUAY", -55.9, -32.9, "country"),
    ("BRAZIL", -52.6, -28.6, "country"), ("PARAGUAY", -56.6, -24.6, "country"),
    ("Río de la Plata", -57.2, -35.15, "water"), ("Atlantic Ocean", -55.6, -37.2, "water"),
]
# Towns shown faintly for orientation when they fall inside the frame
TOWNS = [
    ("Rosario", -60.6617, -32.9594), ("Mar del Plata", -57.5482, -37.9976),
    ("Colonia", -57.8434, -34.4699), ("Punta del Este", -54.9440, -34.9632),
    ("Montevideo", -56.1913, -34.9059), ("Posadas", -55.8961, -27.3671),
]
COMPASS = ["north", "north-northeast", "northeast", "east-northeast", "east", "east-southeast",
           "southeast", "south-southeast", "south", "south-southwest", "southwest", "west-southwest",
           "west", "west-northwest", "northwest", "north-northwest"]
MODES = {"road": "By road", "flight": "Flight", "ferry": "Ferry", "rail": "Train"}


def e(t):
    return html.escape(str(t or ""), quote=True)


# ---------- geometry ----------
def km(a, b):
    (lng1, lat1), (lng2, lat2) = a, b
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def bearing(a, b):
    (lng1, lat1), (lng2, lat2) = a, b
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lng2 - lng1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def compass(deg):
    return COMPASS[int((deg + 11.25) // 22.5) % 16]


def _load_atlas():
    if not ATLAS.is_file():
        ATLAS.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(ATLAS_URL, headers={"User-Agent": USER_AGENT})
        ATLAS.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    topo = json.loads(ATLAS.read_text(encoding="utf-8"))
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x, y = x + dx, y + dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(idx):
        out = []
        for i in idx:
            pts = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(pts if not out else pts[1:])
        return out

    polys = []
    for g in topo["objects"]["countries"]["geometries"]:
        if g["type"] == "Polygon":
            polys.append([ring(r) for r in g["arcs"]])
        elif g["type"] == "MultiPolygon":
            polys.extend([ring(r) for r in p] for p in g["arcs"])
    return polys


_POLYS = None


def _clip(ring, x0, y0, x1, y1):
    """Sutherland-Hodgman against a rectangle; keeps fills correct inside the frame."""
    def cut(pts, inside, inter):
        out = []
        for i, cur in enumerate(pts):
            prev = pts[i - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(inter(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(inter(prev, cur))
        return out

    def ix(xv):
        return lambda a, b: (xv, a[1] + (b[1] - a[1]) * (xv - a[0]) / (b[0] - a[0]))

    def iy(yv):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (yv - a[1]) / (b[1] - a[1]), yv)

    pts = ring
    for inside, inter in ((lambda p: p[0] >= x0, ix(x0)), (lambda p: p[0] <= x1, ix(x1)),
                          (lambda p: p[1] >= y0, iy(y0)), (lambda p: p[1] <= y1, iy(y1))):
        if not pts:
            break
        pts = cut(pts, inside, inter)
    return pts


# ---------- drawing ----------
class Frame:
    def __init__(self, points, width=560, min_span_km=380, aspect=(0.95, 1.3)):
        lngs, lats = [p[0] for p in points], [p[1] for p in points]
        self.k = math.cos(math.radians(sum(lats) / len(lats)))
        w = (max(lngs) - min(lngs)) * self.k
        h = max(lats) - min(lats)
        span = max(w, h, min_span_km / 111.0)
        pad = span * 0.22
        w, h = max(w, 0.01) + 2 * pad, max(h, 0.01) + 2 * pad
        lo, hi = aspect
        if w / h < lo:
            w = h * lo
        if w / h > hi:
            h = w / hi
        cx, cy = (max(lngs) + min(lngs)) / 2 * self.k, (max(lats) + min(lats)) / 2
        self.x0, self.x1 = cx - w / 2, cx + w / 2
        self.y0, self.y1 = cy - h / 2, cy + h / 2
        self.W, self.H = width, round(width * h / w)
        self.s = width / w

    def xy(self, lng, lat):
        return ((lng * self.k - self.x0) * self.s, (self.y1 - lat) * self.s)

    def inside(self, lng, lat, margin=0.0):
        x, y = self.xy(lng, lat)
        return margin <= x <= self.W - margin and margin <= y <= self.H - margin

    def land(self):
        global _POLYS
        if _POLYS is None:
            _POLYS = _load_atlas()
        lng0, lng1 = self.x0 / self.k, self.x1 / self.k
        m = 0.5
        d = []
        for poly in _POLYS:
            for r in poly:
                if not any(lng0 - 3 < x < lng1 + 3 and self.y0 - 3 < y < self.y1 + 3 for x, y in r[::8] + r[-1:]):
                    continue
                c = _clip(r, lng0 - m, self.y0 - m, lng1 + m, self.y1 + m)
                if len(c) < 3:
                    continue
                pts = [self.xy(x, y) for x, y in c]
                simp = [pts[0]]
                for p in pts[1:]:
                    if abs(p[0] - simp[-1][0]) + abs(p[1] - simp[-1][1]) >= 1.2:
                        simp.append(p)
                if len(simp) >= 3:
                    d.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in simp) + "Z")
        return "".join(d)

    def scalebar(self):
        km_px = self.s / 111.0
        for step in (25, 50, 100, 200, 250, 500):
            if step * km_px >= self.W * 0.14:
                break
        L = step * km_px
        x, y = 18, self.H - 20
        return (f'<g class="rm-scale"><path d="M{x} {y - 5}V{y}H{x + L:.1f}V{y - 5}"/>'
                f'<text x="{x + L + 6:.1f}" y="{y}">{step} km</text></g>')

    def north(self):
        x, y = self.W - 28, 30
        return (f'<g class="rm-north"><path d="M{x} {y - 16}L{x + 7} {y + 4}L{x} {y}L{x - 7} {y + 4}Z"/>'
                f'<text x="{x}" y="{y + 20}">N</text></g>')


class Labels:
    """Places labels around points without overlapping each other or the markers."""
    SIZE = {"rm-homel": 17, "rm-destl": 17, "rm-vial": 15, "rm-townl": 13, "rm-country": 13, "rm-water": 13}

    def __init__(self, fr):
        self.fr, self.boxes, self.out = fr, [], []

    def box(self, x, y, w, h, anchor):
        x0 = x - w if anchor == "end" else x - w / 2 if anchor == "middle" else x
        return (x0, y - h, x0 + w, y + 3)

    def free(self, b):
        fr = self.fr
        if b[0] < 4 or b[1] < 4 or b[2] > fr.W - 4 or b[3] > fr.H - 30:
            return False
        return not any(b[0] < o[2] and b[2] > o[0] and b[1] < o[3] and b[3] > o[1] for o in self.boxes)

    def reserve(self, x, y, r):
        self.boxes.append((x - r, y - r, x + r, y + r))

    def add(self, text, x, y, cls, r=8, required=True, center=False):
        fs = self.SIZE.get(cls, 14)
        w, h = len(text) * fs * (0.62 if cls == "rm-country" else 0.54), fs
        if center:
            cands = [(x, y + fs / 2 - 2, "middle")]
        else:
            g = r + 5
            cands = [(x + g, y + fs / 2 - 2, "start"), (x - g, y + fs / 2 - 2, "end"),
                     (x, y - g, "middle"), (x, y + g + fs - 2, "middle"),
                     (x + g * .7, y - g * .7, "start"), (x - g * .7, y - g * .7, "end"),
                     (x + g * .7, y + g + fs * .4, "start"), (x - g * .7, y + g + fs * .4, "end")]
        for cx, cy, a in cands:
            b = self.box(cx, cy, w, h, a)
            if self.free(b):
                break
        else:
            if not required:
                return False
            cx, cy, a = cands[0]
            b = self.box(cx, cy, w, h, a)
        self.boxes.append(b)
        self.out.append(f'<text class="{cls}" x="{cx:.1f}" y="{cy:.1f}" text-anchor="{a}">{e(text)}</text>')
        return True

    def context(self, used):
        fr, out = self.fr, []
        for name, lng, lat in TOWNS:
            if name in used or not fr.inside(lng, lat, 20):
                continue
            if any(km((lng, lat), u) < 40 for u in used.values()):
                continue
            x, y = fr.xy(lng, lat)
            if self.add(name, x, y, "rm-townl", r=3, required=False):
                out.append(f'<circle class="rm-town" cx="{x:.1f}" cy="{y:.1f}" r="2.5"/>')
        for text, lng, lat, kind in LABELS:
            if fr.inside(lng, lat, 30):
                self.add(text, *fr.xy(lng, lat), f"rm-{kind}", required=False, center=True)
        return "".join(out)


def _leg(fr, a, b, mode, cls="rm-leg"):
    (x1, y1), (x2, y2) = fr.xy(*a), fr.xy(*b)
    if mode == "flight":
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        cx, cy = mx - (y2 - y1) * 0.18, my + (x2 - x1) * 0.18
        d = f"M{x1:.1f} {y1:.1f}Q{cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}"
    else:
        d = f"M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}"
    return f'<path class="{cls} m-{e(mode)}" d="{d}"/>'


def _svg(fr, inner, title):
    return (f'<svg class="rm" viewBox="0 0 {fr.W} {fr.H}" role="img" aria-label="{e(title)}">'
            f'<rect class="rm-sea" width="{fr.W}" height="{fr.H}"/><path class="rm-land" d="{fr.land()}"/>'
            f'{inner}{fr.scalebar()}{fr.north()}</svg>')


def route_map(home, route):
    """home: {name, lat, lng}. route: {stops: [{name, lat, lng}], legs: [{mode, label}]}.
    Returns (svg, facts) where facts describes distance and direction from home."""
    h = (home["lng"], home["lat"])
    names = [s["name"] for s in route["stops"]]
    stops = [(s["lng"], s["lat"]) for s in route["stops"]]
    legs = route.get("legs") or [{"mode": "road"}] * len(stops)
    chain = [h] + stops
    fr = Frame(chain)
    lab = Labels(fr)
    lines, dots = [], []
    for (a, b), leg in zip(zip(chain, chain[1:]), legs):
        lines.append(_leg(fr, a, b, leg.get("mode", "road")))
    for i, p in enumerate([h] + stops):
        lab.reserve(*fr.xy(*p), 8)
    for i, (n, p) in enumerate(zip(["home"] + names, chain)):
        x, y = fr.xy(*p)
        if i == 0:
            dots.append(f'<circle class="rm-home" cx="{x:.1f}" cy="{y:.1f}" r="7"/>')
            lab.add(home["name"], x, y, "rm-homel")
        elif i == len(chain) - 1:
            dots.append(f'<circle class="rm-dest" cx="{x:.1f}" cy="{y:.1f}" r="7"/>')
            lab.add(n, x, y, "rm-destl")
        else:
            dots.append(f'<circle class="rm-via" cx="{x:.1f}" cy="{y:.1f}" r="5"/>')
            lab.add(n, x, y, "rm-vial")
    towns = lab.context({home["name"]: h, **dict(zip(names, stops))})
    dest = stops[-1]
    facts = {"km": round(km(h, dest)), "dir": compass(bearing(h, dest)),
             "legs": [{"mode": l.get("mode", "road"), "label": l.get("label", ""), "km": round(km(a, b)), "from": n0, "to": n1}
                      for l, a, b, n0, n1 in zip(legs, chain, chain[1:], [home["name"]] + names, names)]}
    title = f'Map: {names[-1]} is {facts["km"]} km {facts["dir"]} of {home["name"]}'
    return _svg(fr, towns + "".join(lines) + "".join(dots) + "".join(lab.out), title), facts


def overview_map(home, dests):
    """dests: [{n, name, lat, lng, id, mode}]. Flights that would stretch the frame
    are drawn as an arrow at the edge pointing toward them."""
    h = (home["lng"], home["lat"])
    near = [d for d in dests if d.get("mode") != "flight"]
    fr = Frame([h] + [(d["lng"], d["lat"]) for d in near], aspect=(1.0, 1.5))
    lab = Labels(fr)
    hx, hy = fr.xy(*h)
    lines, dots = [], []
    lab.reserve(hx, hy, 8)
    for d in dests:
        p = (d["lng"], d["lat"])
        acc = f"acc-{e(d['id'])}"
        if d in near:
            x, y = fr.xy(*p)
            lines.append(_leg(fr, h, p, d.get("mode", "road"), f"rm-leg {acc}"))
            lab.reserve(x, y, 12)
            dots.append((d, x, y))
        else:
            b = math.radians(bearing(h, p))
            dx, dy = math.sin(b), -math.cos(b)
            t = min(((fr.W - 34 - hx) / dx if dx > 0 else (34 - hx) / dx if dx < 0 else 1e9),
                    ((fr.H - 34 - hy) / dy if dy > 0 else (34 - hy) / dy if dy < 0 else 1e9))
            x, y = hx + dx * t, hy + dy * t
            lines.append(f'<path class="rm-leg m-flight {acc}" d="M{hx:.1f} {hy:.1f}L{x:.1f} {y:.1f}"/>')
            lab.reserve(x, y, 12)
            dots.append((dict(d, name=f'{d["name"]}, {round(km(h, p)):,} km'), x, y))
    out = []
    for d, x, y in dots:
        out.append(f'<a href="#{e(d["id"])}" class="acc-{e(d["id"])}"><circle class="rm-num" cx="{x:.1f}" cy="{y:.1f}" r="11"/>'
                   f'<text class="rm-numt" x="{x:.1f}" y="{y + 4.5:.1f}" text-anchor="middle">{d["n"]}</text></a>')
        lab.add(d["name"], x, y, "rm-destl", r=12)
    out.append(f'<circle class="rm-home" cx="{hx:.1f}" cy="{hy:.1f}" r="7"/>')
    lab.add(home["name"], hx, hy, "rm-homel")
    towns = lab.context({home["name"]: h, **{d["name"]: (d["lng"], d["lat"]) for d in dests}})
    return _svg(fr, towns + "".join(lines) + "".join(out) + "".join(lab.out), f"Map of all trips from {home['name']}")


CSS = r"""
.rm-wrap{background:var(--card);border:1px solid var(--rule);border-radius:12px;overflow:hidden}
.rm{display:block;width:100%;height:auto;max-height:80vh;margin:0 auto}
.rm-sea{fill:var(--sea)}
.rm-land{fill:var(--land);stroke:var(--border);stroke-width:.8;stroke-linejoin:round}
.rm text{font-family:var(--ui)}
.rm-country{font-size:13px;font-weight:600;letter-spacing:.18em;fill:var(--muted);opacity:.75}
.rm-water{font-size:13px;font-style:italic;fill:var(--seaink)}
.rm-town{fill:var(--muted)}
.rm-townl{font-size:13px;fill:var(--muted)}
.rm-leg{fill:none;stroke:var(--acc);stroke-width:3;stroke-linecap:round}
.rm-leg.m-flight{stroke-dasharray:2 7}
.rm-leg.m-ferry{stroke-dasharray:9 6}
.rm-home{fill:var(--ink);stroke:var(--card);stroke-width:2.5}
.rm-dest{fill:var(--acc);stroke:var(--card);stroke-width:2.5}
.rm-via{fill:var(--card);stroke:var(--acc);stroke-width:2.5}
.rm-homel,.rm-destl{font-size:17px;font-weight:600;fill:var(--ink);paint-order:stroke;stroke:var(--land);stroke-width:4px;stroke-linejoin:round}
.rm-vial{font-size:15px;font-weight:500;fill:var(--ink);paint-order:stroke;stroke:var(--land);stroke-width:4px}
.rm-num{fill:var(--acc);stroke:var(--card);stroke-width:2}
.rm-numt{font-size:13px;font-weight:700;fill:var(--card)}
.rm a:hover .rm-num{stroke:var(--ink)}
.rm-scale path{fill:none;stroke:var(--ink);stroke-width:1.5}
.rm-scale text,.rm-north text{font-size:12px;fill:var(--ink)}
.rm-scale text{dominant-baseline:auto}
.rm-north path{fill:var(--ink)}
.rm-north text{text-anchor:middle;font-weight:600}
.rm-facts{display:flex;flex-direction:column;gap:6px;padding:14px 16px;border-top:1px solid var(--rule);font-family:var(--ui);font-size:15px;line-height:1.45}
.rm-big{font-family:var(--display);font-size:22px;font-weight:700}
.rm-legs{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:4px;color:var(--ink)}
.rm-legs li{display:flex;gap:10px;align-items:baseline}
.rm-key{flex:none;width:30px;height:0;border-top:3px solid var(--acc);transform:translateY(-4px)}
.rm-key.m-flight{border-top-style:dotted}
.rm-key.m-ferry{border-top-style:dashed}
.rm-note{color:var(--muted);font-size:13px}
"""

TOKENS_LIGHT = "--sea:#dbe8ef; --land:#f7f5ef; --border:#b9c2c8; --seaink:#55798e;"
TOKENS_DARK = "--sea:#0d1c26; --land:#1f272d; --border:#3b4750; --seaink:#7fa3b8;"
