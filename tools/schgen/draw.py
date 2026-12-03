"""Drawing toolkit: place parts, draw wires between pins, rails as power symbols, junctions added automatically.

A Block is one framed circuit on a board page. Coordinates are mm, snapped to the 1.27 mm grid.
"""
import math

from schgen import Comp, Sheet, U, snap
from sexpr import Q

G = 2.54
DIRS = {"r": (1, 0), "l": (-1, 0), "u": (0, -1), "d": (0, 1)}
LANG = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}


def rail_lib(name):
    if name == "GND":
        return "power:GND"
    if name.startswith("GND"):
        return "power:GNDREF"
    if name == "ETH_CHASSIS":
        return "power:Earth"
    if name == "+3V3":
        return "power:+3V3"
    if name in ("+5V", "5V_RLY", "VISO_485", "VISO_CAN"):
        return "power:+5V"
    if name == "24V_FIELD":
        return "power:+24V"
    return "power:VCC"


class Block:
    def __init__(self, design, name, title):
        self.design = design
        self.sheet = Sheet(design, name, title=title)
        self.title = title
        self.segs = []          # wire segments ((x1,y1),(x2,y2))
        self.extra = []         # labels, no-connects, texts (s-expr)
        self.warnings = []
        self.anchors = set()    # pin points placed on purpose (add_at), allowed to sit on a wire
        self.notes = []         # explanation lines placed under the block

    # ---------------------------------------------------------- parts
    def part(self, lib_id, ref, value, x, y, rot=0, fp="", f=None, dnp=False, unit=1, in_bom=True):
        c = Comp(self.sheet, lib_id, ref, value, x, y, unit=unit, footprint=fp, fields=f or {}, dnp=dnp,
                 in_bom=in_bom)
        c.rot = rot
        self.sheet.comps.append(c)
        return c

    def at(self, lib_id, ref, value, pin, pt, rot=0, **kw):
        """Place so that `pin` lands on point pt."""
        info = self.design.lib.get(lib_id)
        unit = kw.get("unit", 1)
        p = next(q for q in info["pins"] if q["unit"] in (0, unit) and (q["num"] == str(pin) or q["name"] == str(pin)))
        lx, ly = _rot(p["x"], p["y"], rot)
        self.anchors.add((snap(pt[0]), snap(pt[1])))
        return self.part(lib_id, ref, value, snap(pt[0] - lx), snap(pt[1] + ly), rot, **kw)

    def P(self, c, pin):
        p = c.pin(pin)
        lx, ly = _rot(p["x"], p["y"], c.rot)
        return (snap(c.x + lx), snap(c.y - ly))

    def out(self, c, pin):
        p = c.pin(pin)
        a = math.radians(p["a"] + c.rot)
        return (int(round(-math.cos(a))), int(round(math.sin(a))))

    def stub(self, c, pin, n=1):
        """Point n grid steps outward from a pin, with the wire drawn."""
        x, y = self.P(c, pin)
        dx, dy = self.out(c, pin)
        e = (snap(x + dx * G * n), snap(y + dy * G * n))
        self.w((x, y), e)
        return e

    # ---------------------------------------------------------- wires
    def _pt(self, p):
        if isinstance(p, tuple) and len(p) == 2 and isinstance(p[0], Comp):
            return self.P(p[0], p[1])
        return (snap(p[0]), snap(p[1]))

    def w(self, *pts, vh=False):
        pts = [self._pt(p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            if a[0] != b[0] and a[1] != b[1]:
                c = (a[0], b[1]) if vh else (b[0], a[1])
                self.segs.append((a, c))
                self.segs.append((c, b))
            else:
                self.segs.append((a, b))
        return pts[-1]

    # ---------------------------------------------------------- symbols and labels
    def rail(self, name, p, d="u"):
        x, y = self._pt(p)
        lib_id = rail_lib(name)
        dv = DIRS[d]
        c = Comp(self.sheet, lib_id, "#PWR", name, x, y, in_bom=False)
        up = lib_id in ("power:GND", "power:GNDREF", "power:Earth")
        base = {(0, -1): 0, (0, 1): 180, (-1, 0): 90, (1, 0): 270}[dv]
        c.rot = (base + 180) % 360 if up else base
        self.sheet.comps.append(c)
        return c

    def gnd(self, p, d="d", name="GND"):
        return self.rail(name, p, d)

    def flag(self, p, d="u"):
        x, y = self._pt(p)
        c = Comp(self.sheet, "power:PWR_FLAG", "#FLG", "PWR_FLAG", x, y, in_bom=False)
        c.rot = {"u": 0, "d": 180, "l": 90, "r": 270}[d]
        self.sheet.comps.append(c)
        return c

    def lab(self, name, p, d="r"):
        x, y = self._pt(p)
        ang = LANG[DIRS[d]]
        just = ["left", "bottom"] if ang in (0, 90) else ["right", "bottom"]
        self.extra.append(["label", Q(name), ["at", x, y, ang], ["fields_autoplaced", "yes"],
                           ["effects", ["font", ["size", 1.27, 1.27]], ["justify"] + just], ["uuid", U()]])

    def pin_lab(self, c, pin, name, n=1):
        """Short stub from a pin and a net label (for signals leaving the block)."""
        e = self.stub(c, pin, n)
        d = {v: k for k, v in DIRS.items()}[self.out(c, pin)]
        self.lab(name, e, d)
        return e

    def pin_rail(self, c, pin, name, n=0):
        e = self.stub(c, pin, n) if n else self.P(c, pin)
        d = {v: k for k, v in DIRS.items()}[self.out(c, pin)]
        self.rail(name, e, d)
        return e

    def nc(self, c, pin):
        x, y = self.P(c, pin)
        self.extra.append(["no_connect", ["at", x, y], ["uuid", U()]])

    def note(self, s, x, y, size=1.27):
        self.extra.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", snap(x), snap(y), 0],
                           ["effects", ["font", ["size", size, size]], ["justify", "left", "bottom"]], ["uuid", U()]])

    # ---------------------------------------------------------- finish
    def finish(self):
        """Split wires at T points, add junctions, emit everything into the sheet."""
        segs = list(self.segs)
        ends = [p for s in segs for p in s]
        pins = []
        for c in self.sheet.comps:
            for p in c.pins():
                lx, ly = _rot(p["x"], p["y"], getattr(c, "rot", 0))
                pins.append((snap(c.x + lx), snap(c.y - ly)))
        cuts = set(ends) | set(pins)
        # report part pins that sit inside a wire (an unintended connection unless it is a flag)
        owners = {}
        for c in self.sheet.comps:
            if c.lib_id.startswith("power:"):
                continue
            for p in c.pins():
                lx, ly = _rot(p["x"], p["y"], getattr(c, "rot", 0))
                owners.setdefault((snap(c.x + lx), snap(c.y - ly)), []).append("%s.%s" % (c.ref, p["num"]))
        for a, b in segs:
            for q, who in owners.items():
                if q in (a, b) or q in self.anchors:
                    continue
                inside = (a[0] == b[0] == q[0] and min(a[1], b[1]) < q[1] < max(a[1], b[1])) or \
                         (a[1] == b[1] == q[1] and min(a[0], b[0]) < q[0] < max(a[0], b[0]))
                if inside:
                    self.warnings.append("%s: pin %s lies inside a wire %s-%s" % (self.sheet.name, who, a, b))
        out = []
        for a, b in segs:
            pts = [a, b]
            for q in cuts:
                if q in (a, b):
                    continue
                if a[0] == b[0] == q[0] and min(a[1], b[1]) < q[1] < max(a[1], b[1]):
                    pts.append(q)
                elif a[1] == b[1] == q[1] and min(a[0], b[0]) < q[0] < max(a[0], b[0]):
                    pts.append(q)
            pts = sorted(set(pts))
            for u, v in zip(pts, pts[1:]):
                out.append((u, v))
        # remove duplicates
        uniq = []
        seen = set()
        for a, b in out:
            k = (min(a, b), max(a, b))
            if k not in seen:
                seen.add(k)
                uniq.append(k)
        deg = {}
        for a, b in uniq:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        for p in pins:
            if p in deg:
                deg[p] += 1
        for a, b in uniq:
            self.sheet.items.append(["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]],
                                     ["stroke", ["width", 0], ["type", "default"]], ["uuid", U()]])
        for p, n in deg.items():
            if n >= 3:
                self.sheet.items.append(["junction", ["at", p[0], p[1]], ["diameter", 0], ["color", 0, 0, 0, 0],
                                         ["uuid", U()]])
        self.sheet.items.extend(self.extra)
        if self.notes:
            xs = [p[0] for s_ in uniq for p in s_] + [c.x for c in self.sheet.comps]
            ys = [p[1] for s_ in uniq for p in s_] + [c.y for c in self.sheet.comps]
            x0, y1 = min(xs), max(ys) + 8
            self.sheet.items.append(["text", Q("\n".join(self.notes)), ["exclude_from_sim", "no"],
                                     ["at", snap(x0), snap(y1), 0],
                                     ["effects", ["font", ["size", 1.6, 1.6], ["color", 40, 40, 40, 1]],
                                      ["justify", "left", "top"]], ["uuid", U()]])
        for w_ in self.warnings:
            print("WARNING", w_)
        return self.sheet


def _rot(x, y, rot):
    r = math.radians(rot)
    return (x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r))


# ---------------------------------------------------------------------- motif helpers (methods added to Block)
def _add(self, spec, ref, x, y, rot=0, unit=1):
    return self.part(spec["lib"], ref, spec["val"], x, y, rot, fp=spec["fp"], f=spec["f"], dnp=spec.get("dnp", False),
                     unit=unit, in_bom=spec.get("in_bom", True))


def _add_at(self, spec, ref, pin, pt, rot=0, unit=1):
    return self.at(spec["lib"], ref, spec["val"], pin, self._pt(pt), rot, fp=spec["fp"], f=spec["f"],
                   dnp=spec.get("dnp", False), unit=unit, in_bom=spec.get("in_bom", True))


def _series(self, spec, ref, start, gap=G, a="1", b="2", rot=90, d="r"):
    """Horizontal 2-pin part after point `start` (wire of length gap), returns the far pin point."""
    sx, sy = self._pt(start)
    dx = gap if d == "r" else -gap
    c = self.add_at(spec, ref, a, (sx + dx, sy), rot=rot)
    self.w((sx, sy), self.P(c, a))
    return c, self.P(c, b)


def _shunt(self, spec, ref, node, to="GND", drop=0, top="1", bot="2", rot=0):
    """Vertical part hanging from `node` (wire of length drop), bottom pin to a rail (GND by default)."""
    nx, ny = self._pt(node)
    c = self.add_at(spec, ref, top, (nx, ny + drop), rot=rot)
    self.w((nx, ny), self.P(c, top))
    if to:
        if to.startswith("GND") or to == "ETH_CHASSIS":
            self.gnd(self.P(c, bot), "d", to)
        else:
            self.w(self.P(c, bot), (self.P(c, bot)[0], self.P(c, bot)[1]))
            self.rail(to, self.P(c, bot), "d")
    return c


def _pullup(self, spec, ref, node, to="+3V3", rise=0, top="1", bot="2", rot=0):
    """Vertical part standing on `node`, top pin to a rail."""
    nx, ny = self._pt(node)
    c = self.add_at(spec, ref, bot, (nx, ny - rise), rot=rot)
    self.w((nx, ny), self.P(c, bot))
    self.rail(to, self.P(c, top), "u")
    return c


def _decap(self, spec, ref, x, y, rail="+3V3", gnd="GND"):
    """Stand-alone decoupling capacitor: rail symbol on top, ground below."""
    c = self.add(spec, ref, x, y)
    self.rail(rail, self.P(c, "1"), "u")
    self.gnd(self.P(c, "2"), "d", gnd)
    return c


def _divider(self, top_spec, top_ref, bot_spec, bot_ref, x, y, rail="+3V3", gnd="GND"):
    """Stacked divider: rail - top - tap - bottom - ground. Returns (top, bottom, tap point)."""
    t = self.add(top_spec, top_ref, x, y)
    self.rail(rail, self.P(t, "1"), "u")
    b = self.add_at(bot_spec, bot_ref, "1", self.P(t, "2"))
    self.gnd(self.P(b, "2"), "d", gnd)
    return t, b, self.P(t, "2")


Block.add = _add
Block.add_at = _add_at
Block.series = _series
Block.shunt = _shunt
Block.pullup = _pullup
Block.decap = _decap
Block.divider = _divider


def _explain(self, *lines):
    self.notes.extend(lines)


Block.explain = _explain


def _fanout(self, pts, side="l", pitch=2 * G, first=G, step=G, anchor="center"):
    """Spread pin end points (top to bottom, all on one side) onto rows `pitch` apart without crossings.

    anchor: "center" spreads both ways; "bottom" keeps the lowest row and spreads upwards (pins below stay free);
    "top" keeps the highest row and spreads downwards. Returns the new row start points."""
    n = len(pts)
    ys = [p[1] for p in pts]
    if anchor == "bottom":
        targets = [snap(ys[-1] - (n - 1 - i) * pitch) for i in range(n)]
    elif anchor == "top":
        targets = [snap(ys[0] + i * pitch) for i in range(n)]
    else:
        c = (ys[0] + ys[-1]) / 2.0
        targets = [snap(c + (i - (n - 1) / 2.0) * pitch) for i in range(n)]
    sgn = -1 if side == "l" else 1
    out = []
    for i, (p, ty) in enumerate(zip(pts, targets)):
        # rows that move furthest jog nearest the pins
        rank = {"bottom": i, "top": n - 1 - i}.get(anchor, min(i, n - 1 - i))
        x = snap(p[0] + sgn * (first + rank * step))
        if ty == p[1]:
            out.append(self.w(p, (x, p[1])))
        else:
            self.w(p, (x, p[1]), (x, ty))
            out.append((x, ty))
    return out


Block.fanout = _fanout
