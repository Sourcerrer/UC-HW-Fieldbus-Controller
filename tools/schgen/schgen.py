"""Generate hierarchical KiCad 10 schematics from a Python description.

Connections are made with a short wire stub on each pin and a label at the
stub end (local, hierarchical, global, power symbol or no-connect).  Repeated
sheets are supported: one file, several sheet symbols, per-instance
references and units.
"""
import copy
import math
import uuid as _uuid

from sexpr import Q, dump

GRID = 1.27
STUB = 2.54
VERSION = "20260306"


def U():
    return Q(str(_uuid.uuid4()))


def snap(v):
    return round(round(v / GRID) * GRID, 4)


def font(size=1.27):
    return ["effects", ["font", ["size", size, size]]]


def prop(name, value, x, y, hide=False, angle=0, justify=None):
    p = ["property", Q(name), Q(value), ["at", x, y, angle]]
    if hide:
        p.append(["hide", "yes"])
    eff = font()
    if justify:
        eff.append(["justify"] + justify.split())
    p.append(eff)
    return p


# outward direction (sheet coords, y down) for a pin whose lib angle is a
OUT = {0: (-1, 0), 90: (0, 1), 180: (1, 0), 270: (0, -1)}
LABEL_ANGLE = {(-1, 0): 180, (1, 0): 0, (0, -1): 90, (0, 1): 270}


class Comp:
    def __init__(self, sheet, lib_id, ref, value, x, y, unit=1, footprint="", fields=None,
                 dnp=False, in_bom=True, ref_fixed=None, unit_per_instance=None, mirror=None):
        self.sheet, self.lib_id, self.ref, self.value = sheet, lib_id, ref, value
        self.x, self.y = snap(x), snap(y)
        self.unit = unit
        self.footprint = footprint
        self.fields = fields or {}
        self.dnp, self.in_bom = dnp, in_bom
        self.ref_fixed = ref_fixed
        self.unit_per_instance = unit_per_instance
        self.uuid = U()
        self.info = sheet.design.lib.get(lib_id)
        self.used = set()

    def pins(self):
        return [p for p in self.info["pins"] if p["unit"] in (0, self.unit)]

    def pin(self, num):
        for p in self.pins():
            if p["num"] == str(num) or (p["name"] == str(num) and p["name"] not in ("", "~")):
                return p
        raise KeyError("%s (%s) has no pin %s" % (self.ref, self.lib_id, num))

    def pin_xy(self, num):
        p = self.pin(num)
        return snap(self.x + p["x"]), snap(self.y - p["y"]), OUT[p["a"] % 360]


class Sheet:
    """One .kicad_sch file."""

    def __init__(self, design, name, title=None, paper="A3"):
        self.design, self.name = design, name
        self.file = name + ".kicad_sch"
        self.title = title or name
        self.paper = paper
        self.uuid = U()
        self.comps, self.items, self.children = [], [], []
        self.hier = {}  # hierarchical label name -> shape
        self.instances = []  # paths where this sheet is used
        self._cursor = [25.4, 30.48]
        self._rowh = 0
        self.maxw = None  # limit auto-placement width (keeps child sheet symbols clear)

    # ----- placement -------------------------------------------------
    def place(self, lib_id, ref, value, x=None, y=None, **kw):
        info = self.design.lib.get(lib_id)
        unit = kw.get("unit", 1)
        pins = [p for p in info["pins"] if p["unit"] in (0, unit)]
        xs = [p["x"] for p in pins] or [0]
        ys = [p["y"] for p in pins] or [0]
        w = max(xs) - min(xs) + 2 * 22
        h = max(ys) - min(ys) + 2 * 6
        if x is None:
            maxw = self.maxw or {"A4": 280, "A3": 395, "A2": 570, "A1": 820}[self.paper]
            if self._cursor[0] + w > maxw:
                self._cursor = [25.4, self._cursor[1] + self._rowh + 5]
                self._rowh = 0
            x = self._cursor[0] - min(xs) + 22
            y = self._cursor[1] + max(ys) + 6
            self._cursor[0] += w + 5
            self._rowh = max(self._rowh, h)
        c = Comp(self, lib_id, ref, value, x, y, **kw)
        self.comps.append(c)
        return c

    def newrow(self, gap=5):
        self._cursor = [25.4, self._cursor[1] + self._rowh + gap]
        self._rowh = 0

    # ----- connections -----------------------------------------------
    def _stub(self, c, num, stub=STUB):
        x, y, (dx, dy) = c.pin_xy(num)
        ex, ey = snap(x + dx * stub), snap(y + dy * stub)
        self.items.append(["wire", ["pts", ["xy", x, y], ["xy", ex, ey]],
                           ["stroke", ["width", 0], ["type", "default"]], ["uuid", U()]])
        c.used.add(c.pin(num)["num"])
        return ex, ey, (dx, dy)

    def net(self, c, num, name, kind=None):
        """Connect pin `num` of comp `c` to net `name`.

        kind: None -> auto: power symbol for GND/+3V3/+5V, global for names in
        design.globals, hierarchical for names declared with port(), else local.
        """
        if kind is None:
            if name in POWER:
                kind = "power"
            elif name in self.design.globals:
                kind = "global"
            elif name in self.hier:
                kind = "hier"
            else:
                kind = "local"
        ex, ey, d = self._stub(c, num)
        ang = LABEL_ANGLE[d]
        just = "left" if ang in (0, 90) else "right"
        if kind == "power":
            self.power_symbol(name, ex, ey, d)
        elif kind == "global":
            self.items.append(["global_label", Q(name), ["shape", "passive"], ["at", ex, ey, ang],
                               ["fields_autoplaced", "yes"],
                               ["effects", ["font", ["size", 1.27, 1.27]], ["justify", just]],
                               ["uuid", U()],
                               ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"), ["at", ex, ey, 0],
                                ["hide", "yes"], ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left"]]]])
        elif kind == "hier":
            self.items.append(["hierarchical_label", Q(name), ["shape", self.hier[name]], ["at", ex, ey, ang],
                               ["fields_autoplaced", "yes"],
                               ["effects", ["font", ["size", 1.27, 1.27]], ["justify", just]], ["uuid", U()]])
        else:
            lj = "left bottom" if ang in (0, 90) else "right bottom"
            self.items.append(["label", Q(name), ["at", ex, ey, ang], ["fields_autoplaced", "yes"],
                               ["effects", ["font", ["size", 1.27, 1.27]], ["justify"] + lj.split()],
                               ["uuid", U()]])

    def nets(self, c, mapping):
        for num, name in mapping.items():
            if name is None:
                self.nc(c, num)
            else:
                self.net(c, num, name)

    def nc(self, c, num):
        x, y, _ = c.pin_xy(num)
        self.items.append(["no_connect", ["at", x, y], ["uuid", U()]])
        c.used.add(c.pin(num)["num"])

    def port(self, name, shape="passive"):
        """Declare a hierarchical label (sheet port)."""
        self.hier[name] = shape

    def power_symbol(self, name, x, y, d):
        lib_id = POWER[name]
        info = self.design.lib.get(lib_id)
        # rotate so the symbol body points away from the stub
        ang = {(0, -1): 0, (0, 1): 180, (-1, 0): 90, (1, 0): 270}[d]
        if name == "GND":
            ang = (ang + 180) % 360
        c = Comp(self, lib_id, "#PWR", name, x, y, in_bom=False)
        c.angle = ang
        self.comps.append(c)
        return c

    def flag(self, net):
        """PWR_FLAG on a net (placed as its own small symbol with a label)."""
        c = self.place("power:PWR_FLAG", "#FLG", "PWR_FLAG", in_bom=False)
        self.net(c, "1", net)
        return c

    def text(self, s, x, y, size=1.27):
        self.items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", snap(x), snap(y), 0],
                           ["effects", ["font", ["size", size, size]], ["justify", "left", "bottom"]],
                           ["uuid", U()]])

    def child(self, sheet, name, x, y, w=None, ports=None, ref_base=None):
        """Place a sheet symbol for `sheet` here. ports: dict port -> net in this sheet."""
        names = list(sheet.hier.keys())
        h = max(10.16, snap(2.54 * (len(names) + 2)))
        w = w or snap(max(30.48, 2.0 * max([len(n) for n in names] + [10]) + 10))
        ch = {"sheet": sheet, "name": name, "x": snap(x), "y": snap(y), "w": snap(w), "h": h,
              "uuid": U(), "ports": ports or {}, "ref_base": ref_base, "pins": [], "pin_items": []}
        for i, n in enumerate(names):
            py = snap(ch["y"] + 2.54 * (i + 1))
            px = ch["x"]
            ch["pins"].append((n, sheet.hier[n], px, py))
            net = ch["ports"].get(n)
            if net is None:
                raise ValueError("sheet %s port %s not connected in %s" % (name, n, self.name))
            # stub to the left, label
            ex = snap(px - STUB)
            ch["pin_items"].append(["wire", ["pts", ["xy", px, py], ["xy", ex, py]],
                               ["stroke", ["width", 0], ["type", "default"]], ["uuid", U()]])
            kind = "power" if net in POWER else ("global" if net in self.design.globals else
                                                ("hier" if net in self.hier else "local"))
            if kind == "power":
                self.power_symbol(net, ex, py, (-1, 0))
            elif kind == "global":
                ch["pin_items"].append(["global_label", Q(net), ["shape", "passive"], ["at", ex, py, 180],
                                   ["fields_autoplaced", "yes"],
                                   ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "right"]],
                                   ["uuid", U()],
                                   ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"), ["at", ex, py, 0],
                                    ["hide", "yes"], ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left"]]]])
            elif kind == "hier":
                ch["pin_items"].append(["hierarchical_label", Q(net), ["shape", self.hier[net]], ["at", ex, py, 180],
                                   ["fields_autoplaced", "yes"],
                                   ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "right"]], ["uuid", U()]])
            else:
                ch["pin_items"].append(["label", Q(net), ["at", ex, py, 180], ["fields_autoplaced", "yes"],
                                   ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "right", "bottom"]],
                                   ["uuid", U()]])
        self.children.append(ch)
        return ch


POWER = {"GND": "power:GND", "+3V3": "power:+3V3", "+5V": "power:+5V"}


class Design:
    def __init__(self, project, lib, root_uuid=None):
        self.project = project
        self.lib = lib
        self.globals = set()
        self.root = None
        self.root_uuid = Q(root_uuid) if root_uuid else U()
        self._pwr = 0
        self._flg = 0

    def sheet(self, name, **kw):
        return Sheet(self, name, **kw)

    # ----- instance bookkeeping --------------------------------------
    def _walk(self, sheet, path, page, out, base):
        sheet.instances.append({"path": path, "page": page, "base": base})
        out.append((sheet, path))
        for ch in sheet.children:
            page[0] += 1
            ch["page"] = str(page[0])
            ch.setdefault("page_of", {})[path] = str(page[0])
            b = ch["ref_base"] if ch["ref_base"] is not None else page[0] * 100
            self._walk(ch["sheet"], path + "/" + ch["uuid"], page, out, b)

    def _ref(self, c, inst):
        if c.lib_id.startswith("power:"):
            if c.lib_id == "power:PWR_FLAG":
                self._flg += 1
                return "#FLG%03d" % self._flg
            self._pwr += 1
            return "#PWR%04d" % self._pwr
        if c.ref_fixed:
            return c.ref_fixed
        pre = c.ref.rstrip("0123456789")
        num = c.ref[len(pre):]
        if not num:
            raise ValueError("ref without number: " + c.ref)
        return "%s%d" % (pre, inst["base"] + int(num))

    def write(self, outdir, root_sheet):
        self.root = root_sheet
        root_sheet.uuid = self.root_uuid
        allsheets = []
        self._walk(root_sheet, "/" + self.root_uuid, [1], allsheets, 0)
        written = set()
        refs = {}
        for sheet, _ in allsheets:
            if sheet.file in written:
                continue
            written.add(sheet.file)
            txt = self._render(sheet, refs)
            open(outdir + "/" + sheet.file, "w", encoding="utf-8").write(txt)
        dup = {r: v for r, v in refs.items() if len(v) > 1 and not r.startswith("#")}
        return refs, dup

    def _render(self, sheet, refs):
        is_root = sheet is self.root
        libs = []
        seen = set()
        for c in sheet.comps:
            if c.lib_id not in seen:
                seen.add(c.lib_id)
                libs.append(copy.deepcopy(c.info["embedded"]))
        body = ["kicad_sch", ["version", VERSION], ["generator", Q("eeschema")],
                ["generator_version", Q("10.0")], ["uuid", sheet.uuid],
                (["paper", Q("User"), sheet.page_w, sheet.page_h] if getattr(sheet, "page_w", None) else ["paper", Q(sheet.paper)]),
                ["title_block", ["title", Q(sheet.title)], ["date", Q("2026-11-29")], ["rev", Q("draft")],
                 ["company", Q("Universal Controller")], ["comment", 1, Q("UC-HW-Fieldbus-Controller")],
                 ["comment", 2, Q("Generated by tools/schgen - edit the generator or take over in KiCad")]],
                ["lib_symbols"] + libs]
        for c in sheet.comps:
            body.append(self._render_comp(c, sheet, refs))
        body.extend(sheet.items)
        for ch in sheet.children:
            body.extend(ch.get("pin_items", []))
            body.append(self._render_sheet_symbol(ch, sheet))
        if is_root:
            body.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
        body.append(["embedded_fonts", "no"])
        return dump(body) + "\n"

    def _render_comp(self, c, sheet, refs):
        ang = getattr(c, "rot", None)
        if ang is None:
            ang = getattr(c, "angle", 0)
        first_unit = c.unit
        s = ["symbol", ["lib_id", Q(c.lib_id)], ["at", c.x, c.y, ang], ["unit", first_unit],
             ["exclude_from_sim", "no"], ["in_bom", "yes" if c.in_bom else "no"], ["on_board", "yes"],
             ["dnp", "yes" if c.dnp else "no"], ["fields_autoplaced", "yes"], ["uuid", c.uuid]]
        power = c.lib_id.startswith("power:")
        r = math.radians(ang)
        pts = []
        for p in c.pins():
            lx = p["x"] * math.cos(r) - p["y"] * math.sin(r)
            ly = p["x"] * math.sin(r) + p["y"] * math.cos(r)
            pts.append((c.x + lx, c.y - ly))
        if not pts:
            pts = [(c.x, c.y)]
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        if power:
            down = c.lib_id in ("power:GND", "power:GNDREF", "power:Earth")
            bx, by = (0, 1) if down else (0, -1)
            bxr = bx * math.cos(r) + by * math.sin(r)
            byr = -bx * math.sin(r) + by * math.cos(r)
            vx, vy = snap(c.x + bxr * 5.5), snap(c.y + byr * 5.5)
            s.append(prop("Reference", c.ref, c.x, c.y, hide=True, angle=ang % 180))
            s.append(prop("Value", c.value, vx, vy, hide=c.lib_id == "power:PWR_FLAG", angle=ang % 180))
        elif len(pts) == 2 and abs(xs[0] - xs[1]) > abs(ys[0] - ys[1]):      # horizontal 2-pin part
            s.append(prop("Reference", c.ref, c.x, snap(c.y - 2.54), angle=ang % 180))
            s.append(prop("Value", c.value, c.x, snap(c.y + 2.54), angle=ang % 180))
        elif len(pts) <= 3 and max(xs) - min(xs) < 6:                        # vertical 2/3-pin part
            # KiCad flips the justification of fields on a symbol rotated by 90 deg to keep the text upright,
            # so ask for "right" there to get the text to the right of the part
            j = "right" if ang % 360 == 90 else "left"
            s.append(prop("Reference", c.ref, snap(max(xs) + 2.54), snap(c.y - 1.27), justify=j, angle=ang % 180))
            s.append(prop("Value", c.value, snap(max(xs) + 2.54), snap(c.y + 1.27), justify=j, angle=ang % 180))
        else:                                                                # ICs, connectors, transistors
            s.append(prop("Reference", c.ref, snap(min(xs) + 2.54), snap(min(ys) - 2.54), justify="left bottom",
                          angle=ang % 180))
            s.append(prop("Value", c.value, snap(min(xs) + 2.54), snap(max(ys) + 2.54), justify="left top",
                          angle=ang % 180))
        for f in s:      # optional per-part field position: c.field_at = {"Value": (dx, dy, justify or None)}
            if isinstance(f, list) and f[:1] == ["property"] and f[1].strip('"') in getattr(c, "field_at", {}):
                dx, dy, jst = c.field_at[f[1].strip('"')]
                f[3] = ["at", snap(c.x + dx), snap(c.y + dy), 0]
                f[4:] = [x for x in f[4:] if not (isinstance(x, list) and x[:1] == ["effects"])] + \
                        [font() + ([["justify"] + jst.split()] if jst else [])]
        s.append(prop("Footprint", c.footprint, c.x, c.y, hide=True))
        s.append(prop("Datasheet", c.fields.get("Datasheet", "~"), c.x, c.y, hide=True))
        s.append(prop("Description", c.fields.get("Description", ""), c.x, c.y, hide=True))
        if not power:
            for k in ("MPN", "Manufacturer", "MPN_Alt", "LCSC", "Notes"):
                s.append(prop(k, c.fields.get(k, ""), c.x, c.y, hide=True))
        for p in c.info["pins"]:
            if p["unit"] in (0, c.unit):
                s.append(["pin", Q(p["num"]), ["uuid", U()]])
        inst = ["instances"]
        proj = ["project", Q(self.project)]
        for i, si in enumerate(sheet.instances):
            r = self._ref(c, si)
            u = c.unit_per_instance[i] if c.unit_per_instance else c.unit
            refs.setdefault(r, []).append((sheet.name, si["path"], u))
            proj.append(["path", Q(si["path"]), ["reference", Q(r)], ["unit", u]])
        inst.append(proj)
        s.append(inst)
        return s

    def _render_sheet_symbol(self, ch, parent):
        x, y, w, h = ch["x"], ch["y"], ch["w"], ch["h"]
        s = ["sheet", ["at", x, y], ["size", w, h], ["exclude_from_sim", "no"], ["in_bom", "yes"],
             ["on_board", "yes"], ["dnp", "no"], ["fields_autoplaced", "yes"],
             ["stroke", ["width", 0.1524], ["type", "solid"]], ["fill", ["color", 0, 0, 0, 0.0]],
             ["uuid", ch["uuid"]],
             prop("Sheetname", ch["name"], x, snap(y - 0.7), justify="left bottom"),
             prop("Sheetfile", ch["sheet"].file, x, snap(y + h + 0.6), justify="left top")]
        for n, shape, px, py in ch["pins"]:
            s.append(["pin", Q(n), shape, ["at", px, py, 180], ["uuid", U()],
                      ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left"]]])
        proj = ["project", Q(self.project)]
        for si in parent.instances:
            proj.append(["path", Q(si["path"]), ["page", Q(ch["page_of"].get(si["path"], ch["page"]))]])
        s.append(["instances", proj])
        return s
