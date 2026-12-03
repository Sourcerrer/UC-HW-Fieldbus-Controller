"""Load KiCad 10 symbols (.kicad_symdir or .kicad_sym), flatten 'extends', read pins."""
import copy
import os
from sexpr import parse, find, findall, Q


class SymLib:
    def __init__(self, roots):
        self.roots = roots  # list of dirs holding <Lib>.kicad_symdir or <Lib>.kicad_sym
        self._cache = {}

    def _load_file_symbols(self, path):
        tree = parse(open(path, encoding="utf-8").read())
        return {str(s[1]): s for s in findall(tree, "symbol")}

    def _raw(self, lib, name):
        for r in self.roots:
            d = os.path.join(r, lib + ".kicad_symdir")
            if os.path.isdir(d):
                f = os.path.join(d, name + ".kicad_sym")
                if os.path.isfile(f):
                    return self._load_file_symbols(f)[name]
            f = os.path.join(r, lib + ".kicad_sym")
            if os.path.isfile(f):
                syms = self._load_file_symbols(f)
                if name in syms:
                    return syms[name]
        raise KeyError("%s:%s not found" % (lib, name))

    def get(self, lib_id):
        if lib_id in self._cache:
            return self._cache[lib_id]
        lib, name = lib_id.split(":", 1)
        sym = copy.deepcopy(self._raw(lib, name))
        ext = find(sym, "extends")
        if ext:
            parent = copy.deepcopy(self.get(lib + ":" + str(ext[1]))["flat"])
            pname = str(parent[1]).split(":", 1)[-1]
            props = findall(sym, "property")
            flat = [x for x in parent if not (isinstance(x, list) and x and x[0] == "property")]
            # insert derived properties after the header atoms
            out = []
            inserted = False
            for x in flat:
                if isinstance(x, list) and x and x[0] == "symbol" and not inserted:
                    out.extend(props)
                    inserted = True
                if isinstance(x, list) and x and x[0] == "symbol":
                    x[1] = Q(str(x[1]).replace(pname + "_", name + "_", 1))
                out.append(x)
            if not inserted:
                out.extend(props)
            sym = out
            sym[1] = Q(name)
        sym = [x for x in sym if not (isinstance(x, list) and x and x[0] == "extends")]
        embedded = copy.deepcopy(sym)
        embedded[1] = Q(lib_id)
        pins = []
        units = set()
        for sub in findall(sym, "symbol"):
            sname = str(sub[1])
            parts = sname.rsplit("_", 2)
            unit, style = int(parts[-2]), int(parts[-1])
            if unit:
                units.add(unit)
            if style not in (0, 1):
                continue
            for p in findall(sub, "pin"):
                at = find(p, "at")
                pins.append({
                    "type": str(p[1]),
                    "num": str(find(p, "number")[1]),
                    "name": str(find(p, "name")[1]),
                    "x": float(at[1]), "y": float(at[2]), "a": int(float(at[3])) if len(at) > 3 else 0,
                    "unit": unit,
                    "hidden": any(isinstance(x, list) and x[0] == "hide" and x[1] == "yes" for x in p) or "hide" in p,
                })
        info = {"flat": sym, "embedded": embedded, "pins": pins, "units": sorted(units) or [1],
                "power": find(sym, "power") is not None}
        self._cache[lib_id] = info
        return info

    def unit_pins(self, lib_id, unit):
        return [p for p in self.get(lib_id)["pins"] if p["unit"] in (0, unit)]
