"""Assemble finished blocks onto one board page: framed, titled, packed in rows."""
import math
import re

from draw import _rot
from schgen import Sheet, U, snap
from sexpr import Q

BLUE = [0, 0, 194, 1]


def _bbox(sheet):
    pts = []
    for c in sheet.comps:
        rot = getattr(c, "rot", 0)
        for p in c.pins():
            lx, ly = _rot(p["x"], p["y"], rot)
            pts.append((c.x + lx, c.y - ly))
        pts.append((c.x, c.y))
        if c.lib_id.startswith("power:"):
            pts += [(c.x - 3, c.y - 6), (c.x + 3, c.y + 6)]
        else:
            pts.append((c.x + 12, c.y))
    for it in sheet.items:
        for sub in it:
            if isinstance(sub, list) and sub and sub[0] == "at" and len(sub) >= 3:
                x, y = sub[1], sub[2]
                pts.append((x, y))
                if it[0] == "label":
                    ln = 1.05 * len(str(it[1])) + 1.5
                    ang = int(sub[3]) if len(sub) > 3 else 0
                    dx, dy = {0: (ln, 0), 180: (-ln, 0), 90: (0, -ln), 270: (0, ln)}.get(ang, (ln, 0))
                    pts.append((x + dx, y + dy))
                elif it[0] == "text":
                    size = _font_size(it)
                    lines = str(it[1]).split("\n")
                    wdt = max(len(l) for l in lines) * size * 0.78
                    hgt = len(lines) * size * 1.65
                    top = _justified_top(it)
                    pts.append((x + wdt, y + hgt if top else y - hgt))
            if isinstance(sub, list) and sub and sub[0] == "pts":
                for xy in sub[1:]:
                    pts.append((xy[1], xy[2]))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs) - 6, min(ys) - 12, max(xs) + 6, max(ys) + 6


def _font_size(it):
    for sub in it:
        if isinstance(sub, list) and sub and sub[0] == "effects":
            for f in sub:
                if isinstance(f, list) and f and f[0] == "font":
                    for s in f:
                        if isinstance(s, list) and s and s[0] == "size":
                            return float(s[1])
    return 1.27


def _justified_top(it):
    for sub in it:
        if isinstance(sub, list) and sub and sub[0] == "effects":
            for f in sub:
                if isinstance(f, list) and f and f[0] == "justify" and "top" in f:
                    return True
    return False


def _shift(it, dx, dy):
    for sub in it:
        if isinstance(sub, list) and sub:
            if sub[0] == "at" and len(sub) >= 3:
                sub[1], sub[2] = snap(sub[1] + dx), snap(sub[2] + dy)
            elif sub[0] == "pts":
                for xy in sub[1:]:
                    xy[1], xy[2] = snap(xy[1] + dx), snap(xy[2] + dy)
            elif sub[0] == "property":
                _shift(sub, dx, dy)


def make_page(design, name, title, blocks, start_base, width=None, order=None):
    page = Sheet(design, name, title=title)
    boxes = []
    base = start_base
    count, glob_names = {}, {}           # one board: every prefix (C, R, U ...) counts from 1 (owner, 2026-12-07)
    for blk in blocks:
        names = {}
        local = []
        for c in blk.comps:
            if not c.lib_id.startswith("power:"):
                pre = c.ref.rstrip("0123456789")
                local.append((pre, int(c.ref[len(pre):]), c))
        for pre, num, c in sorted(local, key=lambda t: (t[0], t[1])):     # block order, then block-local order
            if c.ref not in names:
                count[pre] = count.get(pre, 0) + 1
                names[c.ref] = "%s%d" % (pre, count[pre])
            c.ref_fixed = names[c.ref]
        glob_names.update({(blk.name, k): v for k, v in names.items()})
        # notes name parts by their block-local reference: rewrite them to the board references
        rx = re.compile(r"(?<!:)\b(?:%s)\b(?! card)" % "|".join(sorted(map(re.escape, names), key=len, reverse=True))) if names else None
        if rx:
            for it in blk.items:
                if it and it[0] == "text":
                    it[1] = Q(rx.sub(lambda m: names[m.group(0)], str(it[1])))
            for c in blk.comps:
                if c.fields.get("Notes"):
                    c.fields = dict(c.fields, Notes=rx.sub(lambda m: names[m.group(0)], c.fields["Notes"]))
        x0, y0, x1, y1 = _bbox(blk)
        x1 = max(x1, x0 + len(blk.title) * 2.25 + 12)      # room for the block title
        boxes.append((blk, x0, y0, x1 - x0, y1 - y0))
        base += 100
    # a note may name a part of another block as {block:REF}, e.g. {battery:J1}
    tok = re.compile(r"\{(\w+):([A-Z]+[0-9]+)\}")
    for blk in blocks:
        for it in blk.items:
            if it and it[0] == "text" and "{" in str(it[1]):
                it[1] = Q(tok.sub(lambda m: glob_names[(m.group(1), m.group(2))], str(it[1])))
    total = sum(w * h for _, _, _, w, h in boxes)
    width = width or max(700.0, math.sqrt(total * 1.45))
    margin, gap = 20.32, 10.16
    cx, cy, rowh = margin, margin, 0.0
    for blk, x0, y0, w, h in boxes:
        if cx + w > width + margin and cx > margin:
            cx, cy, rowh = margin, cy + rowh + gap, 0.0
        dx, dy = snap(cx - x0), snap(cy - y0)
        for c in blk.comps:
            c.x, c.y = snap(c.x + dx), snap(c.y + dy)
            c.sheet = page
            page.comps.append(c)
        for it in blk.items:
            _shift(it, dx, dy)
            page.items.append(it)
        page.items.append(["rectangle", ["start", snap(cx), snap(cy)], ["end", snap(cx + w), snap(cy + h)],
                           ["stroke", ["width", 0.4], ["type", "solid"], ["color"] + BLUE], ["fill", ["type", "none"]],
                           ["uuid", U()]])
        page.items.append(["text", Q(blk.title), ["exclude_from_sim", "no"], ["at", snap(cx + w / 2), snap(cy + 6), 0],
                           ["effects", ["font", ["size", 2.5, 2.5], ["thickness", 0.5], ["bold", "yes"], ["color"] + BLUE]],
                           ["uuid", U()]])
        cx += w + gap
        rowh = max(rowh, h)
    page.page_w = snap(max(width + 2 * margin, cx + margin))
    page.page_h = snap(cy + rowh + margin + 45)
    return page, base
